# -*- coding: utf-8 -*-
"""9-dic: keywords de otra cosa que salieron en las 100 fichas de Alex."""
from cassoni.h1 import tipo_ee_uu
from cassoni.relacion import (Producto, cargar_prohibidas, filtrar, motivo_no_relacionada,
                              revisar_con_llm)


def _p(nombre, marca, tipo, cats, attrs=(), desc="", slug=""):
    return Producto.de_ficha(nombre=nombre, marca=marca, tipo=tipo, categorias=cats,
                             atributos=list(attrs), descripcion=desc, slug=slug)


BALI = _p("Bali Sofa", "Presotto", "sofa", ["Sofas & Sectionals"],
          ["Feet: Peltro painted"], "Multilayer wood frame, fabric or leather cover.")
VELVET = _p("Velvet Sectional", "DV Home Collection", "sectional", ["Sofas & Sectionals"],
            ["Cover: Fabric, Leather"], "The Velvet sectional has a solid wood frame.")
LEXINGTON = _p("Lexington Console", "OAK", "console", ["Consoles & Foyer Tables"],
               [], "Walnut wood top, nubuck leather details.", slug="cas-oak-lexington-01")
MAMI = _p("Mami Floor to Ceiling Lamp", "Penta", "floor lamp", ["Floor Lamps"],
          [], "An extendable floor-to-ceiling lamp in blown glass.")
TOTEM = _p("Totem TV Stand", "Pacini & Cappellini", "tv stand", ["TV Stands"], [], "Wood.")
MASSAS = _p("M.a.s.s.a.s Sectional", "Moroso", "sectional", ["Sofas & Sectionals"],
            [], "Removable covers in Moroso fabrics.")


def test_las_keywords_de_otra_cosa_no_pasan():
    assert motivo_no_relacionada("painted feet", BALI)
    assert "velvet" in motivo_no_relacionada("velvet sectional sofas", VELVET)
    assert "oak" in motivo_no_relacionada("oak console", LEXINGTON)
    assert "ceiling" in motivo_no_relacionada("ceiling light", MAMI)
    assert "recortado" in motivo_no_relacionada("italian stand", TOTEM)
    assert "marca" in motivo_no_relacionada("moroso fabrics", MASSAS)


def test_las_buenas_pasan():
    assert motivo_no_relacionada("bali sofa", BALI) == ""
    assert motivo_no_relacionada("italian sofa", BALI) == ""
    assert motivo_no_relacionada("dv home velvet sectional", VELVET) == ""
    assert motivo_no_relacionada("lexington console table", LEXINGTON) == ""
    assert motivo_no_relacionada("walnut console", LEXINGTON) == ""
    assert motivo_no_relacionada("penta mami floor lamp", MAMI) == ""
    assert motivo_no_relacionada("italian tv stand", TOTEM) == ""
    assert motivo_no_relacionada("moroso couch", MASSAS) == ""


def test_las_keywords_de_alex_pasan():
    rock = _p("Rock Coffee Table", "Rugiano", "coffee table", ["Coffee & Side Tables"],
              [], "Top in marble or wood, base in brass.")
    for kw in ("marble table", "rugiano coffee table", "wood table"):
        assert motivo_no_relacionada(kw, rock) == "", kw
    illan = _p("Illan Wall Lamp", "Luceplan", "wall sconce", ["Wall Lamps & Sconces"])
    for kw in ("luceplan illan", "wall light", "wall sconce"):
        assert motivo_no_relacionada(kw, illan) == "", kw
    tulip = _p("Tulip Side Table", "Sovet Italia", "side table", ["Coffee & Side Tables"])
    assert motivo_no_relacionada("tulip end table", tulip) == ""


def test_el_tipo_de_una_lampara_lo_da_la_categoria():
    assert tipo_ee_uu("Mami Floor to Ceiling Lamp", ["lighting", "floor-lamps"]) == "floor lamp"
    assert tipo_ee_uu("Totem TV Stand", ["furniture", "tv-stands"]) == "tv stand"


def test_lista_de_prohibidas(tmp_path):
    f = tmp_path / "p.txt"
    f.write_text("# x\ncrystal light  # bebida\noak console @ lexington\n", encoding="utf-8")
    pro = cargar_prohibidas(f)
    assert pro == {"crystal light": [], "oak console": ["lexington"]}
    hermes = _p("Hermes Suspension Lamp", "DV Home Collection", "pendant light",
                ["Chandeliers & Suspension Lamps"], [], "Crystal pendants.")
    assert "prohibidas" in motivo_no_relacionada("Crystal Light", hermes, pro)
    otra = _p("Miro Console", "Foo", "console", ["Consoles"], [], "Solid oak.", slug="otra")
    assert motivo_no_relacionada("oak console", otra, pro) == ""


def test_filtrar_separa_y_explica():
    ok, fuera = filtrar([{"keyword": "bali sofa"}, {"keyword": "painted feet"}], BALI)
    assert [c["keyword"] for c in ok] == ["bali sofa"]
    assert fuera[0]["keyword"] == "painted feet" and fuera[0]["motivo"]


def test_control_con_llm():
    class LLM:
        def complete_json(self, system, user, **kw):
            return {"rechazadas": [{"keyword": "Crystal Light", "motivo": "es una bebida"},
                                   {"keyword": "inventada", "motivo": "x"}]}
    hermes = _p("Hermes Suspension Lamp", "DV", "pendant light", ["Suspension Lamps"])
    out = revisar_con_llm(LLM(), "m", hermes, ["crystal light", "hermes chandelier"])
    assert out == {"crystal light": "es una bebida"}

    class Roto:
        def complete_json(self, *a, **k):
            raise RuntimeError("402")
    assert revisar_con_llm(Roto(), "m", hermes, ["crystal light"]) == {}


def test_tope_de_genericas_del_lote():
    """11-dic (Alex): «italian table» en 18 fichas. El tipo solo y la marca no cuentan."""
    from cassoni.relacion import Producto, TopeGenericas
    p = Producto.de_ficha(nombre="Hermes Table", marca="DV Home Collection", tipo="dining table",
                          categorias=["Dining Tables"], atributos=[], descripcion="A marble table.")
    t = TopeGenericas(2)
    t.registrar(["italian table", "italian table", "dining table", "dv home table"])
    assert t.agotada("italian table", p)
    assert not t.agotada("dining table", p)          # el tipo solo
    assert not t.agotada("dv home collection table", p)  # con la marca
    ok, fuera = t.filtrar([{"keyword": "italian table"}, {"keyword": "marble table"}], p)
    assert [c["keyword"] for c in ok] == ["marble table"] and fuera[0]["keyword"] == "italian table"


def test_h1_del_equipo(tmp_path):
    """D-034: el H1 que decidió el equipo SEO para una ficha, por slug completo."""
    from cassoni.relacion import cargar_h1_equipo, h1_del_equipo
    f = tmp_path / "h1.txt"
    f.write_text("# comentario\ncas-pen-mami-01 = Mami  Extendable Lamp   # nota\n", encoding="utf-8")
    h = cargar_h1_equipo(f)
    assert h1_del_equipo("https://cassoni.com/product/cas-pen-mami-01/", h) == "Mami Extendable Lamp"
    assert h1_del_equipo("https://cassoni.com/product/cas-pen-mami-01-b/", h) == ""
    assert cargar_h1_equipo(tmp_path / "no-existe.txt") == {}
