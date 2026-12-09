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


def test_los_hilos_comparten_dataforseo_y_su_tope():
    """9-dic: cada hilo tenía su conexión y su tope de US$ 3: 5 hilos podían gastar 15."""
    from types import SimpleNamespace as NS
    f_base, f_otro = object(), object()
    base = NS(volumenes=NS(fetcher=f_base), competidores=NS(fetcher=f_base))
    otro = NS(volumenes=NS(fetcher=f_otro), competidores=NS(fetcher=f_otro))
    correr_lote._compartir_dataforseo(base, otro)
    assert otro.volumenes.fetcher is f_base and otro.competidores.fetcher is f_base
    sin = NS(volumenes=None, competidores=None)
    correr_lote._compartir_dataforseo(sin, otro)      # sin DataForSEO no toca nada
    assert otro.volumenes.fetcher is f_base


def test_tope_de_la_corrida():
    assert correr_lote.tope_de_la_corrida(100, None, 3.0) == 2.2
    assert correr_lote.tope_de_la_corrida(340, None, 3.0) == 3.0     # nunca más que el general
    assert correr_lote.tope_de_la_corrida(340, None, 0) == 7.0
    assert correr_lote.tope_de_la_corrida(30, 0.5, 3.0) == 0.5
