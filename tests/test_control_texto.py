# -*- coding: utf-8 -*-
"""Devolución de Alex (11-dic): envíos, rayas, formas y materiales sin respaldo."""
from cassoni.control_texto import envios, formas_y_materiales_sin_respaldo, sin_filtros, sin_rayas


def test_envios():
    assert envios("This sofa is available for quick ship.") == ["quick ship"]
    assert envios("All options ship quick.") == ["ship"]
    assert envios("A relationship between wood and glass.") == []


def test_rayas():
    assert sin_rayas("Two widths — 87\" or 124\".") == "Two widths, 87\" or 124\"."
    assert sin_rayas("from 47–55\"") == "from 47–55\""


def test_hermes_forma_de_un_filtro_combinado_no_cuenta():
    attrs = ["Size: 94\"1/2W", "Filter by Top Shape: Curved &amp; Elliptical",
             "Filter by Top Material: Marble, Wood"]
    fuente = "Hermes Table " + " ".join(sin_filtros(attrs))
    assert formas_y_materiales_sin_respaldo("with a curved, elliptical top", fuente) == [
        "curved", "elliptical"]
    # una cubeta simple sí respalda (Bach no tiene otra fuente del material)
    assert formas_y_materiales_sin_respaldo("a marble top", fuente) == []


def test_familias_y_alias():
    fuente = "Base in canaletto walnut. Feet in polished aluminium cast."
    assert formas_y_materiales_sin_respaldo("A wood base and aluminum feet.", fuente) == []
    assert formas_y_materiales_sin_respaldo("An oak base.", fuente) == ["oak"]
    assert formas_y_materiales_sin_respaldo("It goes around the room.", fuente) == []


def test_hermanas_misma_marca_mismo_modelo_misma_clase():
    from cassoni.woo import WooCommerce, _clase

    assert _clase("Air Table - Glass") == "table"
    assert _clase("Square Suspension Lamp (-01)") == "lamp"

    class Falso(WooCommerce):
        def __init__(self):
            pass

        def _get(self, endpoint, params=None):
            return [
                {"id": 1, "name": "Air Table - Glass", "brands": [{"name": "Lago"}]},
                {"id": 2, "name": "Air Table - Wood", "brands": [{"name": "Lago"}],
                 "attributes": [{"name": "Version", "options": ["Wood"]}]},
                {"id": 3, "name": "Air Coffee Table", "brands": [{"name": "Lago"}]},
                {"id": 4, "name": "Air Lamp", "brands": [{"name": "Lago"}]},
                {"id": 5, "name": "Air Table", "brands": [{"name": "Otra"}]},
            ]

    h = Falso().mismo_nombre("Air Table - Glass", 1, marca="Lago")
    assert [x["name"] for x in h] == ["Air Table - Wood", "Air Coffee Table"]
    assert h[0]["datos"] == "Version: Wood"


def test_rangos_de_un_filtro_no_son_medidas():
    """Su&Giù (11-dic): «47 to 55"» salió de «Filter by Top Size: 47" - 55"»."""
    attrs = ['Size: 45"1/4W x 29"1/2D', 'Filter by Top Size: 47" - 55", 55" - 63"',
             "Filter by Top Material: Wood"]
    assert sin_filtros(attrs) == ['Size: 45"1/4W x 29"1/2D', "Filter by Top Material: Wood"]


def test_variantes_especificas():
    """D-035: «round marble dining table», de 2 a 4 palabras, solo con datos de la ficha."""
    from cassoni.control_texto import rasgos_de_la_ficha, variantes_especificas
    formas, funciones = rasgos_de_la_ficha("An extendable table with a round marble top.")
    assert formas == ["round"] and funciones == ["extendable"]
    v = variantes_especificas("dining table", ["marble"], formas, funciones)
    assert "round marble dining table" in v and "extendable dining table" in v
    assert all(2 <= len(x.split()) <= 4 for x in v)
    assert variantes_especificas("", ["marble"], ["round"], []) == []


def test_registro_de_genericas_en_la_base(tmp_path):
    """D-035: una genérica, una ficha, en toda la tienda; Search Console manda; rehacer libera."""
    from cassoni.config import Config
    from cassoni.db import DB
    from cassoni.relacion import Producto, TopeGenericas
    db = DB(Config(env="staging", db_url=f"sqlite:///{tmp_path / 'r.db'}"))
    p = Producto.de_ficha(nombre="Rock Table", marca="Rugiano", tipo="coffee table",
                          categorias=["Coffee Tables"], atributos=[], descripcion="Marble top.")
    t = TopeGenericas(1, db=db)
    t.registrar(["marble table", "rugiano table"], p, "https://x/a/")
    t2 = TopeGenericas(1, db=db)                       # otra tanda: lo lee de la base
    assert t2.agotada("marble table", p, "https://x/b/")
    assert not t2.agotada("marble table", p, "https://x/a/")   # la suya
    assert not t2.agotada("rugiano table", p, "https://x/b/")  # con la marca no cuenta
    ok, fuera = t2.filtrar([{"keyword": "marble table", "origen": "gsc"},
                            {"keyword": "marble table", "origen": "generica"}], p, "https://x/b/")
    assert [c["origen"] for c in ok] == ["gsc"] and "https://x/a/" in fuera[0]["motivo"]
    t2.liberar("https://x/a/")
    assert not TopeGenericas(1, db=db).agotada("marble table", p, "https://x/b/")


def test_reclamar_es_atomico():
    """11-dic: «fabric sofa» quedó en Mate y en Tudor (dos hilos a la vez)."""
    from cassoni.relacion import Producto, TopeGenericas
    p = Producto.de_ficha(nombre="Tudor Sofa", marca="4 Mariani", tipo="sofa",
                          categorias=["Sofas"], atributos=[], descripcion="Fabric or leather.")
    t = TopeGenericas(1)
    assert t.reclamar("fabric sofa", p, "https://x/mate/")
    assert not t.reclamar("fabric sofa", p, "https://x/tudor/")
    assert t.reclamar("fabric sofa", p, "https://x/tudor/", "gsc")   # Search Console manda
    assert t.reclamar("tudor sofa", p, "https://x/otra/")             # el modelo no cuenta


def test_italian_de_la_categoria_no_hace_tipo():
    """11-dic: «italian table» pasaba en Mondial porque su categoría dice «Italian …»."""
    from cassoni.relacion import Producto, TopeGenericas
    p = Producto.de_ficha(nombre="Mondial Coffee Table", marca="Ozzio Italia", tipo="coffee table",
                          categorias=["Italian Transformable Tables"], atributos=[], descripcion="")
    assert TopeGenericas.es_generica("italian table", p)
    assert not TopeGenericas.es_generica("coffee table", p)


def test_modelo_con_palabras_del_tipo_no_libera_la_generica():
    from cassoni.relacion import Producto, TopeGenericas
    p = Producto.de_ficha(nombre="Mondial Transformable Coffee Table to Dining Table",
                          marca="Ozzio Italia", tipo="dining table",
                          categorias=["Coffee & Side Tables"], atributos=[], descripcion="")
    assert TopeGenericas.es_generica("italian table", p)
    assert not TopeGenericas.es_generica("mondial table", p)
    assert not TopeGenericas.es_generica("ozzio table", p)


def test_la_categoria_no_convierte_una_variante_en_tipo():
    """11-dic: «round wood dining table» quedó en Pivot y en Fang (categoría «Round … Tables»)."""
    from cassoni.relacion import Producto, TopeGenericas
    p = Producto.de_ficha(nombre="Fang Table", marca="Giorgetti", tipo="dining table",
                          categorias=["Round Dining Tables", "Wood Dining Tables"],
                          atributos=[], descripcion="")
    assert TopeGenericas.es_generica("round wood dining table", p)
    assert not TopeGenericas.es_generica("dining table", p)


def test_palabra_de_forma_en_el_modelo_no_libera_la_variante():
    """11-dic: «Fang Round Table» se llevaba «round wood dining table» que ya tenía Pivot."""
    from cassoni.relacion import Producto, TopeGenericas
    p = Producto.de_ficha(nombre="Fang Round Table", marca="Giorgetti", tipo="dining table",
                          categorias=["Fixed Tables"], atributos=[], descripcion="")
    assert TopeGenericas.es_generica("round wood dining table", p)
    assert not TopeGenericas.es_generica("fang table", p)


def test_respaldo_con_rasgo():
    """Tanda 2: Tudor y Larsen quedaban «modelo + tipo» al usar el H1 de respaldo."""
    from cassoni.control_texto import respaldo_con_rasgo
    assert respaldo_con_rasgo("Tudor Sofa by 4 Mariani", "4 Mariani",
                              "Tudor Sofa. Capitonné with large diamonds.") == \
        "Tudor Capitonné Sofa by 4 Mariani"
    assert respaldo_con_rasgo("Larsen Sectional by Verzelloni", "Verzelloni",
                              "Modular elements, armless option.") == \
        "Larsen Modular Sectional by Verzelloni"
    # ya tiene rasgo, o la ficha no dice ninguno: igual
    assert respaldo_con_rasgo("Mate Modular Sofa by X", "X", "modular, round") == "Mate Modular Sofa by X"
    assert respaldo_con_rasgo("Belt Sofa by Y", "Y", "Comfortable sofa.") == "Belt Sofa by Y"
