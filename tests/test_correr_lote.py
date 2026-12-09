# -*- coding: utf-8 -*-
"""9-dic: el lote en seco suma los costos de cada hilo y conserva el orden."""
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "correr_lote", Path(__file__).resolve().parent.parent / "tools" / "correr_lote.py")
correr_lote = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(correr_lote)


def test_sumar_costos_de_varios_hilos():
    a = {"usd": 0.1, "llamadas": 4, "dfs_usd": 0.09,
         "dfs_por_tipo": {"volumen": {"pedidos": 1, "usd": 0.09}}}
    b = {"usd": 0.2, "llamadas": 3, "dfs_usd": 0.016,
         "dfs_por_tipo": {"sugerencias": {"pedidos": 1, "usd": 0.016}}}
    c = {"usd": 0.05, "llamadas": 1, "dfs_usd": 0.016,
         "dfs_por_tipo": {"sugerencias": {"pedidos": 1, "usd": 0.016}}}
    t = correr_lote._sumar_costos([a, b, c])
    assert t["usd"] == 0.35 and t["llamadas"] == 8
    assert t["dfs_usd"] == 0.122
    assert t["dfs_por_tipo"] == {"volumen": {"pedidos": 1, "usd": 0.09},
                                 "sugerencias": {"pedidos": 2, "usd": 0.032}}
