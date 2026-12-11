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
