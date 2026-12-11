# -*- coding: utf-8 -*-
"""Que cada keyword sea de ESTE producto (9-dic, revisión de las 100 fichas de Alex).

En las 100 salieron keywords de otra cosa: «crystal light» (una bebida) en una lámpara,
«ceiling light» en una lámpara de pie, «oak console» en una consola de nogal de la marca
OAK, «velvet sectional sofas» en el sofá Velvet (que es de tela o cuero), «italian
stand» en un mueble de TV, «painted feet» en un sofá. Cuatro filtros, del más barato
al más completo:

1. `motivo_no_relacionada`: reglas en código, gratis. La keyword nombra el producto
   (modelo o marca) o su tipo; no habla de otro tipo de producto; cada material que
   dice está en la ficha (sin contar el nombre de la marca o del modelo).
2. El tipo sale de la categoría de la tienda cuando el nombre engaña (en `h1.tipo_ee_uu`).
3. `revisar_con_llm`: una pregunta corta a DeepSeek por ficha, para lo que las reglas no
   pueden saber (que «crystal light» es una bebida).
4. `prohibidas`: un archivo que mantienen Alex y el equipo (config/keywords-prohibidas.txt).
"""
from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Optional

from .investigacion import _COMPUESTOS, _MATERIALES, _TIPOS, _plano

log = logging.getLogger(__name__)

RUTA_PROHIBIDAS = Path(__file__).resolve().parent.parent / "config" / "keywords-prohibidas.txt"

# palabras que no cambian de qué producto se habla
_NEUTRAS = frozenset({
    "italian", "italy", "luxury", "modern", "contemporary", "designer", "design", "furniture",
    "high", "end", "collection", "made", "in", "and", "with", "for", "the", "of", "by", "a",
    "&", "to", "buy", "shop", "best", "new", "home", "living", "room", "unique", "custom",
    "style", "styled", "piece", "pieces"})
# el mismo tipo dicho de otra forma (EE. UU.)
_EQUIVALENTES = {"side": {"end"}, "end": {"side"}, "coffee": {"cocktail"},
                 "suspension": {"pendant"}, "pendant": {"suspension", "hanging"},
                 "sofa": {"couch"}, "couch": {"sofa"}, "sectional": {"sofa", "couch"},
                 "lamp": {"light", "lighting"}, "light": {"lamp", "lighting"}, "chandelier": {"light", "lamp", "pendant"},
                 "console": {"entry", "foyer", "entryway"}, "stool": {"counter", "bar"},
                 "desk": {"office", "writing"}, "mirror": {"wall"}, "sconce": {"wall", "light"}}
# cabezas que solas no dicen qué producto es («italian stand»)
_CABEZAS_AMBIGUAS = frozenset({"stand", "unit", "set", "base", "top", "system"})
_MADERAS = {"wood", "wooden", "walnut", "oak", "ash", "teak", "ebony", "rosewood", "mahogany",
            "plywood", "beech", "cherry", "maple", "zebrano", "eucalyptus", "canaletto"}
_VIDRIOS = {"glass", "crystal", "murano"}
# palabras que comparten muchas marcas («Glas Italia», «MDF Italia»): solas no son la marca
_MARCA_COMUN = frozenset({"italia", "home", "design", "collection", "studio", "group", "casa"})
_MATERIAL_SUELTO = {m for m in _MATERIALES if " " not in m} | {"wooden"}


def _sing(w: str) -> str:
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 3 and w.endswith("es") and w[:-2].endswith(("ss", "sh", "ch", "x")):
        return w[:-2]
    if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
        return w[:-1]
    return w


def _palabras(s: str) -> list[str]:
    return [_sing(w) for w in re.split(r"[^a-z0-9&]+", _plano(s or "")) if w]


@dataclass
class Producto:
    """Lo que la ficha dice de sí misma, en palabras sueltas."""
    slug: str = ""
    modelo: set = field(default_factory=set)
    marca: set = field(default_factory=set)
    tipo: set = field(default_factory=set)        # tipo, categoría y su forma en EE. UU.
    estructura: set = field(default_factory=set)  # valores de atributos (wall-mounted, ...)
    texto: set = field(default_factory=set)       # atributos y descripción, sin marca ni modelo
    resumen: str = ""
    # solo el tipo (sin las categorías): para decidir si una keyword es «el tipo solo»
    # en el registro de genéricas («Round Wood Dining Tables» como categoría no hace de
    # «round wood dining table» un tipo, 11-dic)
    tipo_base: set = field(default_factory=set)

    @classmethod
    def de_ficha(cls, *, nombre: str, marca: str, tipo: str, categorias: Iterable[str],
                 atributos: Iterable[str], descripcion: str, slug: str = "",
                 modelo: str = "") -> "Producto":
        from .h1 import modelo_de, sin_codigos
        modelo = modelo or modelo_de(nombre, marca)
        mod_w = set(_palabras(sin_codigos(modelo)))
        mar_w = set(_palabras(marca))
        atributos = list(atributos)
        nom_w = _palabras(sin_codigos(nombre))
        tipo_w = set(_palabras(tipo))
        base_w = set(tipo_w)
        for w in list(base_w):
            base_w |= _EQUIVALENTES.get(w, set())
        for c in categorias:
            tipo_w |= set(_palabras(c)) - _NEUTRAS
        # el tipo que dice el nombre («Sofa Chaise Lounge», «TV Mirror»)
        # (solo sustantivos de tipo: «ceiling» en «Floor to Ceiling Lamp» no hace de techo)
        tipo_w |= {w for w in nom_w if w in _TIPOS} - mod_w
        for w in list(tipo_w):
            tipo_w |= _EQUIVALENTES.get(w, set())
        estructura = set()
        for a in atributos:
            valor = a.split(":", 1)[-1]
            estructura |= set(_palabras(valor))
        texto = set(_palabras(" ".join([*atributos, re.sub(r"<[^>]+>", " ", descripcion or "")])))
        resumen = (f"{nombre} by {marca}. Tipo: {tipo}. Categorías: {', '.join(categorias)}. "
                   f"Atributos: {'; '.join(atributos)[:600]}. "
                   f"Descripción: {re.sub(r'<[^>]+>', ' ', descripcion or '')[:900]}")
        return cls(slug=slug, modelo=mod_w, marca=mar_w, tipo=tipo_w, estructura=estructura,
                   texto=texto - mod_w - mar_w, resumen=re.sub(r"\s+", " ", resumen),
                   tipo_base=base_w)


def _material_respaldado(m: str, p: Producto) -> bool:
    if m in p.texto:
        return True
    if m in ("wood", "wooden"):
        return bool(_MADERAS & p.texto)
    if m == "glass":
        return bool(_VIDRIOS & p.texto)
    return False


def motivo_no_relacionada(kw: str, p: Producto, prohibidas: Optional[dict] = None) -> str:
    """Por qué la keyword no es de este producto, o "" si lo es."""
    k = " ".join(_plano(kw).split())
    if prohibidas:
        alcance = prohibidas.get(k)
        if alcance is not None and (not alcance or any(s in p.slug for s in alcance)):
            return "está en la lista de keywords prohibidas"
    W = _palabras(kw)
    if not W:
        return "vacía"
    con_modelo = bool(set(W) & p.modelo)
    con_marca = bool((set(W) & p.marca) - _MARCA_COMUN)
    tipos = set(W) & p.tipo
    if not (con_modelo or con_marca or tipos):
        return "no nombra el producto ni su tipo"
    if con_marca and not con_modelo and not tipos:
        return "nombra la marca pero no este producto ni su tipo"
    ajenos = [w for w in W if (w in _TIPOS or w in _COMPUESTOS) and w not in p.tipo
              and w not in p.estructura and w not in p.modelo and w not in p.marca]
    if ajenos:
        return f"habla de otro tipo de producto («{', '.join(ajenos)}»)"
    if tipos and tipos <= _CABEZAS_AMBIGUAS and not con_modelo:
        return f"el tipo recortado («{' '.join(sorted(tipos))}») no dice qué producto es"
    for w in W:
        # «dv home velvet sectional»: con la marca al lado, «velvet» es el modelo, no la tela
        if (w in p.modelo and con_marca) or (w in p.marca and con_modelo):
            continue
        if w in _MATERIAL_SUELTO and not _material_respaldado(w, p):
            de_nombre = " (es parte del nombre de la marca o del modelo)" if (
                w in p.marca or w in p.modelo) else ""
            return f"dice «{w}» y la ficha no lo tiene como material{de_nombre}"
    return ""


def cargar_prohibidas(ruta: Path | str = RUTA_PROHIBIDAS) -> dict[str, list[str]]:
    """{keyword: [slugs]} — lista vacía = en todas las fichas. Formato, una por línea:
        crystal light
        oak console @ lexington          (solo en fichas cuyo slug contiene «lexington»)
        # comentario"""
    out: dict[str, list[str]] = {}
    try:
        lineas = Path(ruta).read_text(encoding="utf-8").splitlines()
    except OSError:
        return out
    for linea in lineas:
        linea = linea.split("#", 1)[0].strip()
        if not linea:
            continue
        kw, _, alcance = linea.partition("@")
        kw = " ".join(_plano(kw).split())
        slugs = [s.strip().lower() for s in alcance.split(",") if s.strip()]
        if kw in out and (not out[kw] or not slugs):
            out[kw] = []
        else:
            out.setdefault(kw, []).extend(slugs)
    return out


def filtrar(candidatas: list[dict], p: Producto, prohibidas: Optional[dict] = None
            ) -> tuple[list[dict], list[dict]]:
    """(las que son de este producto, [{keyword, motivo}] descartadas)."""
    ok, fuera = [], []
    for c in candidatas or []:
        motivo = motivo_no_relacionada(c.get("keyword", ""), p, prohibidas)
        if motivo:
            fuera.append({"keyword": c.get("keyword", ""), "motivo": motivo})
        else:
            ok.append(c)
    return ok, fuera


CONTROL_LLM = """Sos un especialista en SEO de una tienda de muebles de diseño italiano en
EE. UU. Te paso un producto y keywords candidatas para su ficha. Para cada keyword
decidí si quien la busca en Google quiere comprar o conocer ESTE producto (o uno igual:
mismo tipo, mismo material, misma marca o modelo).

Rechazala si la búsqueda es mayormente de OTRA cosa: otro tipo de producto, una marca o
un producto de otro rubro con el mismo nombre (una bebida, un auto, una película), un
material o rasgo que este producto no tiene, o una frase que nadie usaría para buscarlo.
No rechaces una keyword solo por ser genérica («marble table», «pendant light») si el
producto la cumple: esas sirven."""


def revisar_con_llm(llm, model: str, p: Producto, keywords: list[str]) -> dict[str, str]:
    """{keyword: motivo} de las que no son de este producto. Si DeepSeek falla, {} (las
    reglas en código ya filtraron; no se frena la ficha por esto)."""
    if not keywords or llm is None:
        return {}
    user = (f"Producto: {p.resumen}\n\nKeywords: {json.dumps(keywords, ensure_ascii=False)}\n\n"
            'Respondé con JSON: {"rechazadas": [{"keyword": "...", "motivo": "<breve, en '
            'español>"}]} (lista vacía si todas sirven).')
    try:
        out = llm.complete_json(CONTROL_LLM, user, model=model, max_tokens=4000)
    except Exception as exc:                     # noqa: BLE001
        log.warning("Control de keywords con el LLM no disponible (%s)", exc)
        return {}
    pedidas = {" ".join(_plano(k).split()): k for k in keywords}
    res = {}
    for r in (out or {}).get("rechazadas") or []:
        k = pedidas.get(" ".join(_plano(str((r or {}).get("keyword", ""))).split()))
        if k:
            res[k] = str(r.get("motivo") or "no es de este producto")
    return res


class TopeGenericas:
    """Registro de genéricas (D-035, Alex 11-dic). Una genérica (sin el modelo ni la marca)
    va a `tope` fichas de toda la tienda: con 1, a una sola; la ficha siguiente busca otra,
    más específica (`variantes_especificas`). El tipo solo («pendant light», «wall
    mirror») no cuenta: Alex lo acepta si la frase dice algo. Una búsqueda que la ficha
    ya trae de Search Console es suya aunque otra la tenga. Con `db`, el registro vive en
    la base (todas las tandas); sin `db`, solo en memoria. Lo comparten los hilos del lote."""

    def __init__(self, tope: int = 1, db=None):
        import threading
        from collections import defaultdict
        self.tope = tope
        self.db = db
        self.duenos: "defaultdict[str, set]" = defaultdict(set)
        self._lock = threading.Lock()
        self._anon = 0
        if db is not None:
            for clave, url in db.genericas_asignadas():
                self.duenos[clave].add(url)

    @property
    def uso(self) -> dict:
        return {k: len(v) for k, v in self.duenos.items()}

    @staticmethod
    def clave(kw: str) -> str:
        return " ".join(_palabras(kw))

    @staticmethod
    def es_generica(kw: str, p: Producto) -> bool:
        ws = set(_palabras(kw)) - {"by", "in", "and", "with", "for", "the", "a", "of"}
        # el modelo sin las palabras del tipo: en «Mondial Transformable Coffee Table to …»
        # el modelo traía «table» y «italian table» parecía nombrarlo (11-dic)
        # ni las palabras descriptivas: «Fang Round Table» trae «round» en el modelo y
        # «round wood dining table» no lo nombra (11-dic)
        from .control_texto import descriptivas
        propio = (p.modelo - p.tipo - _NEUTRAS - descriptivas()) | (p.marca - _MARCA_COMUN)
        if not ws or ws & propio:
            return False
        # «italian» viene de categorías como «Italian Tables»: no es parte del tipo
        # («italian table» en Mondial, 11-dic)
        return not ws <= ((p.tipo_base or p.tipo) - _NEUTRAS)

    def agotada(self, kw: str, p: Producto, url: str = "") -> bool:
        with self._lock:
            otras = self.duenos.get(self.clave(kw), set()) - {url}
            return self.es_generica(kw, p) and len(otras) >= self.tope

    def dueno(self, kw: str, url: str = "") -> str:
        with self._lock:
            otras = sorted(self.duenos.get(self.clave(kw), set()) - {url})
        return otras[0] if otras else ""

    def registrar(self, keywords: Iterable[str], p: Optional[Producto] = None, url: str = "",
                  origen: str = "") -> None:
        with self._lock:
            for kw in keywords:
                if p is not None and not self.es_generica(kw, p):
                    continue
                dueno = url
                if not dueno:
                    self._anon += 1
                    dueno = f"#{self._anon}"
                self.duenos[self.clave(kw)].add(dueno)
                if self.db is not None and url:
                    try:
                        self.db.asignar_generica(self.clave(kw), kw, url, origen)
                    except Exception as exc:          # el registro no frena una ficha
                        log.warning("No se pudo guardar la genérica %r (%s)", kw, exc)

    def reclamar(self, kw: str, p: Producto, url: str, origen: str = "") -> bool:
        """Mira y reserva en un solo paso (con el lote en paralelo, dos fichas no se llevan
        la misma: «fabric sofa» en Mate y en Tudor, 11-dic). True si la ficha puede usarla."""
        if not self.es_generica(kw, p):
            return True
        with self._lock:
            otras = self.duenos.get(self.clave(kw), set()) - {url}
            if origen != "gsc" and len(otras) >= self.tope:
                return False
            self.duenos[self.clave(kw)].add(url or f"#{id(kw)}")
        if self.db is not None and url:
            try:
                self.db.asignar_generica(self.clave(kw), kw, url, origen)
            except Exception as exc:
                log.warning("No se pudo guardar la genérica %r (%s)", kw, exc)
        return True

    def liberar(self, url: str) -> None:
        """La ficha se rehace: sus genéricas vuelven a estar libres."""
        with self._lock:
            for urls in self.duenos.values():
                urls.discard(url)
            if self.db is not None and url:
                try:
                    self.db.liberar_genericas(url)
                except Exception as exc:
                    log.warning("No se pudieron liberar las genéricas de %s (%s)", url, exc)

    def filtrar(self, cands: list[dict], p: Producto, url: str = "") -> tuple[list[dict], list[dict]]:
        ok, fuera = [], []
        for c in cands:
            kw = c.get("keyword") or ""
            # Search Console manda: si la ficha ya aparece por esa búsqueda, es suya
            if c.get("origen") != "gsc" and self.agotada(kw, p, url):
                quien = self.dueno(kw, url)
                fuera.append({"keyword": kw, "motivo": "genérica que ya usa otra ficha"
                              + (f" ({quien})" if quien and not quien.startswith("#") else "")})
            else:
                ok.append(c)
        return ok, fuera


RUTA_H1_EQUIPO = Path(__file__).resolve().parent.parent / "config" / "h1-equipo.txt"


def cargar_h1_equipo(ruta) -> dict:
    """{fragmento del slug: H1 sin «by Marca»} desde config/h1-equipo.txt. Una línea por
    ficha: `slug = H1`. Es el H1 que decidió el equipo SEO (Alex, 11-dic: «Square
    Vertical Glass Pendant Light» sale del PDF, no de la ficha): el agente no lo cambia."""
    out: dict[str, str] = {}
    try:
        texto = Path(ruta).read_text(encoding="utf-8")
    except (OSError, TypeError):
        return out
    for linea in texto.splitlines():
        linea = linea.split("#", 1)[0].strip()
        if "=" not in linea:
            continue
        slug, h1 = (x.strip() for x in linea.split("=", 1))
        if slug and h1:
            out[slug.strip("/").lower()] = " ".join(h1.split())
    return out


def h1_del_equipo(url: str, h1s: Optional[dict]) -> str:
    """El H1 del equipo para esta ficha, o "". El fragmento tiene que ser el slug completo."""
    if not h1s:
        return ""
    slug = (url or "").rstrip("/").rsplit("/", 1)[-1].lower()
    return h1s.get(slug, "")
