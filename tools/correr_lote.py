# -*- coding: utf-8 -*-
"""Corre un lote de fichas EN SECO (nada se escribe en WooCommerce) y guarda el
resultado completo en un JSON de evidencia, con el hash del commit.

    ./venv/bin/python tools/correr_lote.py --urls lista.txt --out evidencia/X.json
"""
from __future__ import annotations

import argparse
import json
import logging
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from cassoni.config import Config            # noqa: E402
from cassoni.orchestrator import Pipeline    # noqa: E402


def procesar(pipe, u: str) -> dict:
    """Una ficha en seco, con todo lo que la página de revisión necesita."""
    t0 = time.time()
    r = pipe.process(u)
    fila = pipe.db.get_state(u)
    return {
        "url": u, "status": r.status, "reason": r.reason,
        "h1_original": getattr(fila, "original_h1", None),
        "h1": r.edited_h1, "descripcion": r.edited_description,
        "descripcion_original": getattr(fila, "original_description", None),
        "keywords": [k["keyword"] for k in r.selected],
        "keywords_detalle": r.selected,
        "seleccion": getattr(fila, "selection_reason", None),
        "validacion": json.loads(fila.validation_result) if getattr(
            fila, "validation_result", None) else None,
        "intentos": getattr(fila, "validation_attempts", None),
        "segundos": round(time.time() - t0, 1),
        # si el tope de DataForSEO se agotó, la ficha salió sin datos de Google:
        # no es un resultado del agente, hay que volver a correrla
        "dfs_sin_presupuesto": bool(getattr(pipe, "dfs_sin_presupuesto", False))}


TOPE_BASE_USD = 0.20       # la precarga: 1-2 pedidos de volumen
TOPE_POR_FICHA_USD = 0.02  # una consulta «marca modelo» (US$ 0,012) con margen


def tope_de_la_corrida(fichas: int, pedido: float | None, presupuesto: float) -> float:
    """Tope de DataForSEO del lote: el pedido explícito o US$ 0,20 + 0,02 por ficha, y
    nunca más que el presupuesto general (0 = sin presupuesto general)."""
    tope = pedido if pedido is not None else TOPE_BASE_USD + TOPE_POR_FICHA_USD * fichas
    if presupuesto:
        tope = min(tope, presupuesto)
    return round(tope, 2)


def _frenar_dataforseo(pipe, fichas: int, pedido: float | None):
    """9-dic (70 fichas costaron US$ 9,90): el tope de la corrida se calcula por la
    cantidad de fichas y se aplica a la conexión que comparten todos los hilos."""
    fetcher = getattr(getattr(pipe, "volumenes", None), "fetcher", None)
    if fetcher is None:
        return None
    fetcher.cfg.dfs_presupuesto_usd = tope_de_la_corrida(
        fichas, pedido, float(getattr(fetcher.cfg, "dfs_presupuesto_usd", 0) or 0))
    return fetcher


def _compartir_dataforseo(base, otro) -> None:
    """Los hilos usan la MISMA conexión a DataForSEO que el pipeline base: el tope de
    gasto (CASSONI_DFS_PRESUPUESTO_USD) es de la corrida, no de cada hilo (9-dic: con
    5 hilos el tope de US$ 3 dejaba gastar hasta US$ 15). Los costos de DataForSEO
    se toman de `base` (los de los hilos son los mismos)."""
    fetcher = getattr(getattr(base, "volumenes", None), "fetcher", None)
    if fetcher is None:
        return
    if getattr(otro, "volumenes", None) is not None:
        otro.volumenes.fetcher = fetcher
    if getattr(otro, "competidores", None) is not None:
        otro.competidores.fetcher = fetcher


def _tope_genericas(pipe, tope, sembrar: str, urls: list[str]):
    """El registro de genéricas (D-035) que comparten todos los hilos: el del pipeline
    base, con la base de datos. `sembrar`: un JSON de corridas hechas antes del registro;
    sus fichas (salvo las que se rehacen ahora) quedan cargadas en la base."""
    from cassoni.relacion import TopeGenericas
    if tope is not None:
        pipe.tope_genericas = TopeGenericas(tope, db=pipe.db) if tope else None
    t = getattr(pipe, "tope_genericas", None)
    if t is None or not sembrar:
        return t
    rehacer = {u.rstrip("/") for u in urls}
    datos = json.loads(Path(sembrar).read_text(encoding="utf-8"))
    cargadas = 0
    for f in datos.get("fichas") or []:
        url = (f.get("url") or "").rstrip("/") + "/"
        if f.get("status") != "processed" or url.rstrip("/") in rehacer:
            continue
        # sin el producto a mano: fuera las que nombran la marca o el modelo del H1
        h1 = (f.get("h1") or "").lower()
        marca = h1.rsplit(" by ", 1)[-1] if " by " in h1 else ""
        modelo = (f.get("h1_original") or "").lower().split()[:1]
        for k in f.get("keywords") or []:
            kl = k.lower()
            if (marca and marca.split()[0] in kl) or (modelo and modelo[0] in kl.split()):
                continue
            t.registrar([k], None, url, "carga inicial")
            cargadas += 1
    print(f"Registro de genéricas: {cargadas} cargadas de {sembrar}", flush=True)
    return t


def _sumar_costos(costos: list[dict]) -> dict:
    """Costos de varios pipelines (uno por hilo) en uno solo."""
    total: dict = {}
    for c in costos:
        for k, v in c.items():
            if k == "dfs_por_tipo":
                d = total.setdefault(k, {})
                for tipo, t in v.items():
                    a = d.setdefault(tipo, {"pedidos": 0, "usd": 0.0})
                    a["pedidos"] += t.get("pedidos", 0)
                    a["usd"] = round(a["usd"] + t.get("usd", 0.0), 6)
            elif isinstance(v, (int, float)):
                total[k] = round(total.get(k, 0) + v, 8)
    return total


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--urls", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--env", default="prod")
    ap.add_argument("--dfs-tope", type=float, default=None,
                    help="tope de DataForSEO de la corrida en US$ (por defecto US$ 0,20 + "
                         "US$ 0,02 por ficha, y nunca más que CASSONI_DFS_PRESUPUESTO_USD)")
    ap.add_argument("--paralelo", type=int, default=0,
                    help="fichas a la vez (por defecto CASSONI_LOTE_PARALELO, 1)")
    ap.add_argument("--tope-genericas", type=int, default=None,
                    help="fichas de toda la tienda que pueden llevar la misma genérica "
                         "(por defecto CASSONI_TOPE_GENERICAS, 1; 0 = sin registro)")
    ap.add_argument("--sembrar-genericas", default="",
                    help="JSON de una corrida anterior al registro: sus genéricas quedan "
                         "cargadas en la base (las fichas que se rehacen ahora no)")
    a = ap.parse_args()
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")
    cfg = Config.load(a.env, dry_run=True)
    paralelo = max(1, a.paralelo or getattr(cfg, "lote_paralelo", 1))
    pipe = Pipeline(cfg, dry_run=True, forzar=True)
    # la lista acepta «url» o «url url_vieja» por línea: la vieja suma su Search Console
    urls = []
    for linea in Path(a.urls).read_text(encoding="utf-8").splitlines():
        partes = linea.split()
        if not partes or partes[0].startswith("#"):
            continue
        urls.append(partes[0])
        for vieja in partes[1:2]:
            from cassoni.orchestrator import _clave_url
            pipe._redirecciones.setdefault(_clave_url(partes[0]), []).append(vieja)
    commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True,
                            text=True).stdout.strip()
    sucio = bool(subprocess.run(["git", "status", "--porcelain", "cassoni"],
                                capture_output=True, text=True).stdout.strip())
    fetcher = _frenar_dataforseo(pipe, len(urls), a.dfs_tope)
    pipe.precargar(urls)          # volumen en un pedido por cada 1.000 keywords, para todo el lote
    if fetcher is not None:
        fetcher.volumen_cerrado = True
        print(f"DataForSEO: precarga US$ {fetcher.costo_usd:.2f}; volumen cerrado para el resto "
              f"de la corrida (tope US$ {fetcher.cfg.dfs_presupuesto_usd:.2f})", flush=True)
    tope_gen = _tope_genericas(pipe, a.tope_genericas, a.sembrar_genericas, urls)
    pipes = [pipe]
    if paralelo > 1:
        # un pipeline por hilo (cada uno con su conexión a la base); el volumen ya quedó
        # en la caché de la base con la precarga, así que los hilos no lo vuelven a pagar
        import threading
        from concurrent.futures import ThreadPoolExecutor
        local = threading.local()
        lock = threading.Lock()

        def _pipe_del_hilo():
            if not hasattr(local, "pipe"):
                p = Pipeline(cfg, dry_run=True, forzar=True)
                p._redirecciones = pipe._redirecciones
                _compartir_dataforseo(pipe, p)
                p.tope_genericas = tope_gen
                with lock:
                    pipes.append(p)
                local.pipe = p
            return local.pipe

        hechas = [0]

        def _una(u):
            f = procesar(_pipe_del_hilo(), u)
            with lock:
                hechas[0] += 1
                print(f"[{hechas[0]}/{len(urls)}] {f['status']:9} {f['h1']}  kw={f['keywords']}"
                      + ("  ⚠ DataForSEO sin presupuesto" if f["dfs_sin_presupuesto"] else ""),
                      flush=True)
            return f

        with ThreadPoolExecutor(max_workers=paralelo) as ex:
            fichas = list(ex.map(_una, urls))         # mismo orden que la lista
    else:
        fichas = []
        for u in urls:
            fichas.append(procesar(pipe, u))
            print(f"[{len(fichas)}/{len(urls)}] {fichas[-1]['status']:9} {fichas[-1]['h1']}  "
                  f"kw={fichas[-1]['keywords']}"
                  + ("  ⚠ DataForSEO sin presupuesto" if fichas[-1]["dfs_sin_presupuesto"] else ""),
                  flush=True)
    costos = _sumar_costos([p._costos() for p in pipes])
    # DataForSEO es UNA conexión compartida por los hilos: se cuenta una sola vez
    costos.update({k: v for k, v in pipe._costos().items() if k.startswith("dfs_")})
    out = {"meta": {"modo": cfg.modo_descripcion, "llm": cfg.llm_editor_model,
                    "commit": commit, "codigo_con_cambios_sin_commit": sucio,
                    "dry_run": True, "paralelo": paralelo,
                    "relleno": f"{cfg.relleno_keywords} (< {cfg.relleno_si_menos_de})",
                    "costos": costos},
           "fichas": fichas}
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print("guardado en", a.out)
    print("DataForSEO por tipo:", json.dumps(costos.get("dfs_por_tipo", {}), ensure_ascii=False))
    if fetcher is not None and fetcher.volumen_bloqueadas:
        print(f"DataForSEO: {fetcher.volumen_bloqueadas} keywords quedaron sin volumen por el "
              "cierre tras la precarga (no se pagaron)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
