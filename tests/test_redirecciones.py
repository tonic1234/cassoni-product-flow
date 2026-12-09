# -*- coding: utf-8 -*-
"""9-dic: las fichas que cambiaron de dirección suman en Search Console las búsquedas
de la dirección vieja (18 de las 340 fichas de Alex solo tenían datos ahí)."""
from cassoni.config import Config
from cassoni.orchestrator import Pipeline, cargar_redirecciones, unir_filas_gsc

NUEVA = "https://cassoni.com/product/gambler-bold-high-end-table-arketipo/"
VIEJA = "https://cassoni.com/product/cas-ark-gambler-table-01/"


def test_cargar_redirecciones(tmp_path):
    f = tmp_path / "r.csv"
    f.write_text(f"# vieja,nueva\nurl_vieja,url_nueva\n{VIEJA},{NUEVA}\n{NUEVA} {NUEVA}\n",
                 encoding="utf-8")
    r = cargar_redirecciones(str(f))
    assert r == {NUEVA.rstrip("/").lower(): [VIEJA]}


def test_sin_archivo_no_hay_redirecciones(tmp_path):
    assert cargar_redirecciones("") == {}
    assert cargar_redirecciones(str(tmp_path / "no-existe.csv")) == {}


def test_unir_suma_impresiones_y_pondera_la_posicion():
    a = [{"keyword": "gambler table", "impressions": 30, "clicks": 3, "position": 10}]
    b = [{"keyword": "Gambler Table", "impressions": 10, "clicks": 1, "position": 2},
         {"keyword": "arketipo gambler", "impressions": 5, "clicks": 0, "position": 4}]
    out = unir_filas_gsc([a, b])
    assert [r["keyword"] for r in out] == ["gambler table", "arketipo gambler"]
    assert out[0]["impressions"] == 40 and out[0]["clicks"] == 4
    assert out[0]["position"] == (30 * 10 + 10 * 2) / 40


class _GSC:
    def __init__(self, datos):
        self.datos, self.pedidas = datos, []

    def top_keywords_for_url(self, url):
        self.pedidas.append(url)
        return self.datos.get(url, [])


def _pipe(gsc, redirecciones):
    p = object.__new__(Pipeline)
    p.cfg = Config(env="staging")
    p.gsc = gsc
    p._gsc_cache = {}
    p._redirecciones = redirecciones
    return p


def test_gsc_de_suma_la_direccion_vieja():
    gsc = _GSC({NUEVA: [{"keyword": "gambler table", "impressions": 2, "position": 9}],
                VIEJA: [{"keyword": "arketipo gambler", "impressions": 50, "position": 3}]})
    p = _pipe(gsc, {NUEVA.rstrip("/").lower(): [VIEJA]})
    filas = p._gsc_de(NUEVA)
    assert [f["keyword"] for f in filas] == ["arketipo gambler", "gambler table"]
    assert gsc.pedidas == [NUEVA, VIEJA]
    p._gsc_de(NUEVA)
    assert gsc.pedidas == [NUEVA, VIEJA]                  # en caché


def test_gsc_de_sin_redireccion_no_cambia():
    gsc = _GSC({NUEVA: [{"keyword": "gambler table", "impressions": 2, "position": 9}]})
    p = _pipe(gsc, {})
    assert p._gsc_de(NUEVA) == [{"keyword": "gambler table", "impressions": 2, "position": 9}]
    assert gsc.pedidas == [NUEVA]
