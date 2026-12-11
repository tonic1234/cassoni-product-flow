# -*- coding: utf-8 -*-
"""Controles en código sobre el texto redactado (devolución de Alex, 11-dic).

- Envíos y plazos: Cassoni ya los muestra junto al botón de compra y en la pestaña
  Shipping. Una descripción que dice «available for quick ship» queda vieja y puede
  contradecir a la tienda.
- Rayas (—): fuera. Se cambian en código por coma, sin pedirle nada al LLM.
- Formas y materiales: el control de números no ve «curved, elliptical top» (Hermes,
  la mesa es rectangular). Toda forma o material que nombra la descripción tiene que
  estar en la ficha, contando las familias (walnut → wood, marble → stone).
"""
from __future__ import annotations

import html
import re

from .investigacion import _MATERIALES, _plano

_ENVIO = re.compile(
    r"\b(quick[- ]?ship\w*|ships?|shipping|shipped|deliver(?:y|ies|ed|s)?|lead[- ]times?|"
    r"in stock|ready to ship|dispatch(?:ed)?|business days|weeks? to arrive)\b", re.I)

# formas: si la descripción la dice, la ficha también
FORMAS = frozenset({
    "elliptical", "ellipse", "oval", "round", "circular", "rectangular", "rectangle", "square",
    "curved", "rounded", "triangular", "hexagonal", "octagonal", "cylindrical", "conical",
    "spherical", "arched", "wavy", "boat", "barrel", "tapered", "trapezoidal", "kidney"})

# familias: el nombre general está respaldado por cualquiera de sus miembros
FAMILIAS = {
    "wood": {"wood", "wooden", "walnut", "oak", "ash", "teak", "ebony", "rosewood", "mahogany",
             "plywood", "beech", "cherry", "maple", "zebrano", "eucalyptus", "canaletto",
             "veneer", "mdf", "briar", "heat-treated"},
    "glass": {"glass", "crystal", "murano", "tempered", "smoked"},
    "metal": {"metal", "steel", "aluminum", "aluminium", "brass", "iron", "chrome", "copper",
              "bronze", "titanium", "nickel", "zinc", "metallic"},
    "stone": {"stone", "marble", "granite", "travertine", "onyx", "quartzite", "slate", "porcelain",
              "ceramic", "sintered"},
    "fabric": {"fabric", "velvet", "boucle", "linen", "textile", "cotton", "wool", "chenille",
               "upholstery", "upholstered"},
}
_FAMILIA_DE = {"wooden": "wood", **{k: k for k in FAMILIAS}}
_MATERIAL_SUELTO = {m for m in _MATERIALES if " " not in m} | set(FAMILIAS) | {"wooden"}


_ALIAS = {"aluminium": "aluminum", "colour": "color", "grey": "gray", "rectangle": "rectangular",
          "ellipse": "elliptical", "circle": "circular"}


def _sing(w: str) -> str:
    w = _ALIAS.get(w, w)
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 3 and w.endswith("s") and not w.endswith(("ss", "us")):
        return _ALIAS.get(w[:-1], w[:-1])
    return w


def _palabras(texto: str) -> set[str]:
    return {_sing(w) for w in re.split(r"[^a-z0-9\-]+", _plano(texto or "")) if w}


def envios(texto: str) -> list[str]:
    """Las menciones a envío o plazos de entrega."""
    return sorted({m.group(0).lower() for m in _ENVIO.finditer(texto or "")})


def sin_rayas(texto: str) -> str:
    """'A — B' → 'A, B'. La raya corta entre números (47–55) se deja."""
    t = re.sub(r"\s*—\s*", ", ", texto or "")
    t = re.sub(r"(?<!\d)\s+–\s+(?!\d)", ", ", t)
    return re.sub(r",\s*,", ",", t)


def _respaldada(w: str, fuente: set[str]) -> bool:
    if w in fuente:
        return True
    fam = _FAMILIA_DE.get(w)
    return bool(fam and FAMILIAS[fam] & fuente)


def sin_filtros(atributos) -> list[str]:
    """En los atributos «Filter by …» (el buscador de la tienda) las cubetas combinadas y los
    rangos de medidas no respaldan nada: «Top Shape: Curved & Elliptical» en una mesa rectangular (Hermes, 11-dic).
    Las cubetas simples sí («Top Material: Wood, Glass», Bach no tiene otra fuente)."""
    out = []
    for a in atributos or []:
        texto = html.unescape(a)
        if not _plano(texto).startswith("filter by") or ":" not in texto:
            out.append(a)
            continue
        nombre, valores = texto.split(":", 1)
        # fuera las cubetas combinadas y los rangos («Top Size: 47" - 55"», Su&Giù, 11-dic:
        # la descripción los dio como medidas)
        buenos = [v.strip() for v in valores.split(",") if v.strip()
                  and not re.search(r"&|/| and |\d\D*\s[-–]\s|[<>]", v)]
        if buenos:
            out.append(f"{nombre}: {', '.join(buenos)}")
    return out


def formas_y_materiales_sin_respaldo(desc: str, fuentes: str) -> list[str]:
    """Formas y materiales que dice la descripción y la ficha no."""
    fuente = _palabras(fuentes)
    # «round» de «all-round», «around» no cuentan: las palabras se cortan en guiones
    dichas = {w for w in re.split(r"[^a-z0-9]+", _plano(desc or "")) if w}
    dichas = {_sing(w) for w in dichas}
    sueltas = {w for w in re.split(r"[^a-z0-9]+", _plano(fuentes or "")) if w}
    fuente |= {_sing(w) for w in sueltas}
    malas = [w for w in sorted(dichas)
             if (w in FORMAS or w in _MATERIAL_SUELTO) and not _respaldada(w, fuente)]
    return malas


# construcción o función que cambia qué busca la gente («extendable dining table»)
FUNCIONES = frozenset({"capitonne", 
    "extendable", "extending", "transformable", "modular", "swivel", "reclining", "recliner",
    "sleeper", "stackable", "adjustable", "folding", "nesting", "convertible", "rotating",
    "upholstered", "tufted", "quilted", "cantilever", "cantilevered", "armless", "freestanding"})
_FORMA_CANONICA = {"rectangle": "rectangular", "ellipse": "oval", "elliptical": "oval",
                   "circular": "round", "rounded": "round", "circle": "round"}
_FORMAS_VARIANTE = {"round", "oval", "rectangular", "square", "curved"}


def rasgos_de_la_ficha(fuentes: str) -> tuple[list[str], list[str]]:
    """(formas, funciones) que la ficha dice, sin las cubetas de los filtros: el que llama
    pasa las fuentes ya limpias (`sin_filtros`)."""
    ws = [w for w in re.split(r"[^a-z0-9]+", _plano(fuentes or "")) if w]
    formas, funciones = [], []
    for w in ws:
        f = _FORMA_CANONICA.get(w, w)
        if f in _FORMAS_VARIANTE and f not in formas:
            formas.append(f)
        if w in FUNCIONES and w not in funciones:
            funciones.append(w)
    return formas[:3], funciones[:3]


def variantes_especificas(nucleo: str, materiales, formas, funciones,
                          max_palabras: int = 4) -> list[str]:
    """D-035 (Alex, 11-dic): cuando la genérica ya la usa otra ficha, una más precisa
    armada SOLO con datos de esta ficha: «round marble dining table», «extendable dining
    table». De 2 a 4 palabras; el volumen de DataForSEO solo desempata (en búsquedas
    largas marca 0 aunque se busquen: se mide en Search Console)."""
    nucleo = " ".join((nucleo or "").lower().split())
    if not nucleo:
        return []
    cabeza = nucleo.split()[-1]
    mats = [" ".join(m.lower().split()) for m in materiales or [] if m][:3]
    out: list[str] = []
    # con un tipo de dos palabras, la cabeza sola cambia el producto («folding table» no es
    # una mesa de centro): siempre el tipo completo
    for r in list(formas or []) + list(funciones or []):
        out.append(f"{r} {nucleo}")
        for m in mats:
            out.append(f"{r} {m} {nucleo}" if len(nucleo.split()) == 1
                       or len(f"{r} {m} {nucleo}".split()) <= max_palabras else f"{r} {m} {cabeza}")
    for m in mats:
        out.append(f"{m} {nucleo}")
    vistas, limpio = set(), []
    for v in out:
        n = len(v.split())
        if 2 <= n <= max_palabras and v not in vistas:
            vistas.add(v)
            limpio.append(v)
    return limpio


def descriptivas() -> frozenset:
    """Forma, función y material: describen, no identifican un modelo («Fang Round Table»)."""
    return FORMAS | FUNCIONES | frozenset(w for ws in FAMILIAS.values() for w in ws) | {"leather"}


def respaldo_con_rasgo(h1: str, marca: str, fuentes: str) -> str:
    """El H1 de respaldo (el nombre + marca) con un rasgo que la ficha dice, antes del
    tipo: «Tudor Sofa» → «Tudor Tufted Sofa». Alex (D-033): modelo + tipo solo no alcanza,
    tampoco cuando el H1 del redactor falla el control y se usa el de respaldo (Tudor y
    Larsen, tanda 2). Sin rasgo en la ficha, queda como estaba."""
    base, sep, resto = h1.rpartition(" by ")
    if not sep:
        base, resto = h1, ""
    palabras = base.split()
    if len(palabras) < 2:
        return h1
    tiene = {w.lower() for w in palabras}
    formas, funciones = rasgos_de_la_ficha(fuentes)
    rasgo = next((r for r in [*funciones, *formas] if r not in tiene), "")
    if not rasgo or tiene & (FORMAS | FUNCIONES):
        return h1
    nuevo = " ".join([*palabras[:-1], {"capitonne": "Capitonné"}.get(rasgo, rasgo.capitalize()),
                      palabras[-1]])
    return f"{nuevo} by {resto}" if sep else nuevo
