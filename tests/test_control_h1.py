# -*- coding: utf-8 -*-
"""9-dic: H1 mal armados que el validador dejó pasar en las 100 fichas de Alex."""
import pytest

from cassoni.reglas_seo import h1_de_respaldo, problemas_del_nombre, revisar_h1


@pytest.mark.parametrize("h1,nombre,marca", [
    ("Mami Floor to Glass Ceiling Lamp by Penta", "Mami Floor to Ceiling Lamp", "Penta"),
    ("Totem TV Wood Stand by Pacini & Cappellini", "Totem TV Stand", "Pacini & Cappellini"),
    ("Prisma TV Glass Wall Mirror by Reflex", "Prisma TV Mirror", "Reflex"),
    ("Match Sofa-Back/Console Canaletto Walnut Console by Swan Italia",
     "Match Sofa-Back/Console", "Swan Italia"),
    ("Rock Coffee Marble Table by Bross", "Rock Coffee Table", "Bross"),
])
def test_h1_mal_armados(h1, nombre, marca):
    assert revisar_h1(h1, nombre, marca)


@pytest.mark.parametrize("h1,nombre,marca", [
    ("Pacific Curved Fabric Sofa by Moroso", "Pacific Sofa", "Moroso"),
    ("Rock Marble Coffee Table by Bross", "Rock Coffee Table", "Bross"),
    ("Ellis Transformable Coffee Table to Wood Dining Table by Ozzio Italia",
     "Ellis Transformable Coffee Table to Dining Table", "Ozzio Italia"),
    ("Rificolona Pendant Light by Miniforms", "Rificolona Suspension Lamp", "Miniforms"),
    ("Square Glass Pendant Light by Stillux", "Square Suspension Lamp", "Stillux"),
    ("Giolino & Giolo Wood Wall Mirror by Porada", "Giolino &amp; Giolo Mirror", "Porada"),
    ("Air Table by Lago", "Air Table - Glass", "Lago"),
])
def test_h1_bien_armados(h1, nombre, marca):
    assert revisar_h1(h1, nombre, marca) == []


def test_respaldo_es_el_nombre_tal_cual():
    assert h1_de_respaldo("Totem TV Stand", "Horm") == "Totem TV Stand by Horm"
    assert h1_de_respaldo("Giolino &amp; Giolo Mirror", "Porada") == "Giolino & Giolo Mirror by Porada"


def test_nombre_sin_modelo_o_roto_no_se_redacta():
    assert problemas_del_nombre("WE-014 Sectional Sofa", "WAYNE Enterprises", "sofa")
    assert problemas_del_nombre("WE-188 Console", "WAYNE Enterprises", "console")
    assert problemas_del_nombre("Su&Gi� Table", "Ozzio Italia", "table")
    assert problemas_del_nombre("Square Suspension Lamp", "Stillux", "suspension lamp") == []
    assert problemas_del_nombre("Smart Sofa", "Costantini Pietro", "sofa") == []
