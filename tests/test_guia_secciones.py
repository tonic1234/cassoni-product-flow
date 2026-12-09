# -*- coding: utf-8 -*-
"""9-dic: guía de secciones por tipo de producto, sacada de las 10 fichas de Alex."""
import json
from pathlib import Path

import pytest

from cassoni.redactor import GUIAS_DE_SECCIONES, _bloque_secciones, guia_de_secciones


@pytest.mark.parametrize("tipo,categorias,ejemplo", [
    ("outdoor sofa", (), "Cruise Teak Outdoor Sofa"),
    ("sectional sofa", ("Sofas & Sectionals",), "Club Sofa with Brass Tube Frame"),
    ("sofa", (), "Club Sofa with Brass Tube Frame"),
    ("king bed", (), "Hermes Maxi Upholstered King Bed"),
    ("chandelier", (), "Illan LED Wall Sconce"),
    ("pendant light", (), "Illan LED Wall Sconce"),
    ("floor lamp", (), "Illan LED Wall Sconce"),
    ("wall mirror", (), "Tiffany Large Rectangular Wall Mirror"),
    ("coffee table", (), "Rock Marble Coffee Table"),
    ("side table", (), "Rock Marble Coffee Table"),
    ("console table", (), "Rock Marble Coffee Table"),
    ("dining table", (), "Bakkarat Round Glass Dining Table"),
    ("bar stool", (), "Cleopatra Wood and Leather Dining Chair"),
    ("dining chair", (), "Cleopatra Wood and Leather Dining Chair"),
    ("tv stand", (), ""),
    ("desk", (), ""),
])
def test_cada_tipo_tiene_su_guia(tipo, categorias, ejemplo):
    guia, ej = guia_de_secciones(tipo, categorias)
    assert guia and ej == ejemplo


def test_el_tipo_manda_sobre_la_categoria():
    # una silla dentro de una categoría de mesas sigue siendo silla
    assert guia_de_secciones("dining chair", ("Dining Room", "Fixed Tables"))[1] == \
        "Cleopatra Wood and Leather Dining Chair"


def test_sin_tipo_se_usa_la_categoria():
    assert guia_de_secciones("", ("Mirrors",))[1] == "Tiffany Large Rectangular Wall Mirror"


def test_tipo_desconocido_no_agrega_bloque():
    assert guia_de_secciones("piano", ()) == ("", "")
    assert _bloque_secciones({"tipo": "piano", "categorias": []}) == ""


def test_los_ejemplos_nombrados_existen_en_la_referencia_de_alex():
    ref = json.loads((Path(__file__).resolve().parent.parent / "evidencia"
                      / "referencia-seo.json").read_text(encoding="utf-8"))
    h1s = " | ".join(e["h1_seo"] for e in ref)
    for _, _, ejemplo in GUIAS_DE_SECCIONES:
        assert not ejemplo or ejemplo in h1s, ejemplo


def test_el_bloque_dice_temas_y_ejemplo():
    b = _bloque_secciones({"tipo": "chandelier", "categorias": []})
    assert "LA LUZ" in b and "Illan LED Wall Sconce" in b and "nunca inventes" in b


@pytest.mark.parametrize("categoria", [
    "Sofas & Sectionals", "Coffee & Side Tables", "Fixed Tables",
    "Chandeliers & Suspension Lamps", "Mirrors", "Office Desks & Drawers",
    "Consoles & Foyer Tables", "Bar Stools & Counter Stools", "Floor Lamps", "TV Stands"])
def test_las_diez_categorias_de_alex_tienen_guia(categoria):
    assert guia_de_secciones("", (categoria,))[0]
