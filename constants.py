# -*- coding: utf-8 -*-
"""
constants.py
============

Constantes partagées par l'ensemble de l'application :
- correspondance entre les noms affichés (français, lisibles) et les codes
  Matplotlib pour les styles de ligne et les marqueurs ;
- palette de couleurs par défaut attribuée automatiquement aux nouvelles séries ;
- valeurs par défaut pour la configuration d'une série.

Centraliser ces éléments ici évite de dupliquer des chaînes magiques dans le
reste du code et facilite l'ajout futur de nouveaux styles.
"""

# ---------------------------------------------------------------------------
# Styles de ligne : nom affiché dans l'interface -> code Matplotlib
# ---------------------------------------------------------------------------
LINE_STYLES = {
    "Continue": "-",
    "Pointillée": ":",
    "Tirets": "--",
    "Tirets-points": "-.",
}

# ---------------------------------------------------------------------------
# Marqueurs : nom affiché -> code Matplotlib
# ---------------------------------------------------------------------------
MARKERS = {
    "Cercle": "o",
    "Carré": "s",
    "Triangle": "^",
    "Losange": "D",
    "Croix": "x",
    "Étoile": "*",
    "Plus": "+",
    "Triangle bas": "v",
    "Hexagone": "h",
}

# ---------------------------------------------------------------------------
# Modes d'affichage d'une série
# ---------------------------------------------------------------------------
DISPLAY_MODES = {
    "Ligne seule": "line",
    "Points seuls": "markers",
    "Ligne + points": "both",
    "Masqué": "hidden",
}

# ---------------------------------------------------------------------------
# Palette de couleurs par défaut (cycle attribué automatiquement aux
# nouvelles séries, dans l'ordre). Palette qualitative à fort contraste,
# choisie pour rester lisible même avec de nombreux axes simultanés.
# ---------------------------------------------------------------------------
DEFAULT_COLOR_CYCLE = [
    "#1f77b4",  # bleu
    "#d62728",  # rouge
    "#2ca02c",  # vert
    "#ff7f0e",  # orange
    "#9467bd",  # violet
    "#8c564b",  # brun
    "#e377c2",  # rose
    "#17becf",  # cyan
    "#bcbd22",  # olive
    "#7f7f7f",  # gris
]

# ---------------------------------------------------------------------------
# Décalage (en fraction de la largeur des axes) appliqué entre deux axes Y
# empilés à droite du graphique. Une valeur trop faible ferait se chevaucher
# les échelles ; une valeur trop grande gaspillerait de l'espace.
# ---------------------------------------------------------------------------
AXIS_OFFSET_STEP = 0.09

# Valeurs par défaut appliquées à toute nouvelle série ajoutée au graphique
DEFAULT_SERIES_CONFIG = {
    "linestyle": "Continue",
    "linewidth": 1.5,
    "marker": "Cercle",
    "markersize": 5.0,
    "alpha": 1.0,
    "mode": "Ligne seule",
    "visible": True,
}
