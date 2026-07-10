# -*- coding: utf-8 -*-
"""
graph_manager.py
================

Cœur graphique de l'application : gère une figure Matplotlib intégrée dans
Qt, capable de superposer un nombre illimité d'axes Y, chacun placé à droite
du graphique et coloré selon la couleur de sa courbe.

Principe technique
-------------------
Matplotlib ne propose pas nativement plus de deux axes Y (gauche/droite).
On construit donc manuellement des axes supplémentaires avec `twinx()`, puis
on décale la position de leur "spine" (bordure) droite vers l'extérieur à
l'aide de `spines['right'].set_position(('axes', offset))`. Chaque axe
supplémentaire est ainsi visible indépendamment, empilé horizontalement à
droite du tracé principal, sans jamais se superposer aux autres échelles.

Un axe "hôte" invisible (sans données) porte l'axe des X commun à toutes les
séries ainsi que la grille ; toutes les séries de données sont tracées sur
leur propre axe Y (twin) dédié pour respecter la consigne d'avoir un axe par
variable, y compris pour la première série.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional

import matplotlib

matplotlib.use("QtAgg")

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure

from utils.constants import (
    AXIS_OFFSET_STEP,
    DEFAULT_COLOR_CYCLE,
    LINE_STYLES,
    MARKERS,
)


@dataclass
class SeriesConfig:
    """
    Représente la configuration complète d'une série (une variable Y)
    affichée sur le graphique. Cette structure est indépendante de Qt et de
    Matplotlib afin de pouvoir être sérialisée facilement (sauvegarde de
    projet).
    """

    column: str                                 # nom de la colonne source
    label: str                                   # nom affiché dans la légende
    color: str = "#1f77b4"                       # couleur (hex)
    linestyle: str = "Continue"                  # clé de LINE_STYLES
    linewidth: float = 1.5
    marker: str = "Cercle"                       # clé de MARKERS
    markersize: float = 5.0
    alpha: float = 1.0
    mode: str = "Ligne seule"                    # "Ligne seule" / "Points seuls" / "Ligne + points" / "Masqué"
    visible: bool = True

    def to_dict(self) -> dict:
        """Conversion en dictionnaire simple (pour sauvegarde JSON)."""
        return {
            "column": self.column,
            "label": self.label,
            "color": self.color,
            "linestyle": self.linestyle,
            "linewidth": self.linewidth,
            "marker": self.marker,
            "markersize": self.markersize,
            "alpha": self.alpha,
            "mode": self.mode,
            "visible": self.visible,
        }

    @staticmethod
    def from_dict(data: dict) -> "SeriesConfig":
        """Reconstruction depuis un dictionnaire (chargement de projet)."""
        return SeriesConfig(**data)


@dataclass
class GraphOptions:
    """Options générales du graphique (hors configuration des séries)."""

    title: str = ""
    x_label: str = ""
    show_grid: bool = True
    show_legend: bool = True

    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "x_label": self.x_label,
            "show_grid": self.show_grid,
            "show_legend": self.show_legend,
        }

    @staticmethod
    def from_dict(data: dict) -> "GraphOptions":
        return GraphOptions(**data)


class GraphManager:
    """
    Gère la figure Matplotlib, le canevas Qt associé, et l'ensemble des
    axes Y empilés correspondant aux séries actives.
    """

    def __init__(self) -> None:
        # Figure et canevas Qt : le canevas est l'objet à insérer dans un
        # layout Qt par le code appelant (interface.py).
        self.figure = Figure(figsize=(8, 5), dpi=100)
        self.canvas = FigureCanvasQTAgg(self.figure)

        # Axe hôte : porte l'axe des X et la grille, ne trace aucune donnée.
        self._host_ax = None

        # Un axe Y (twin) par série active, indexé par nom de colonne.
        self._series_axes: Dict[str, "matplotlib.axes.Axes"] = {}

        # Compteur du nombre d'axes Y créés (sert au calcul du décalage).
        self._axis_count = 0

        self.x_column: Optional[str] = None
        self.series: List[SeriesConfig] = []
        self.options = GraphOptions()

        self._next_color_index = 0

        self._init_empty_figure()

    # ------------------------------------------------------------------
    # Initialisation / réinitialisation
    # ------------------------------------------------------------------
    def _init_empty_figure(self) -> None:
        """Prépare une figure vierge avec un unique axe hôte."""
        self.figure.clear()
        self._host_ax = self.figure.add_subplot(111)
        self._host_ax.yaxis.set_visible(False)
        self._series_axes = {}
        self._axis_count = 0

    def next_default_color(self) -> str:
        """
        Retourne la prochaine couleur de la palette par défaut, en bouclant
        si le nombre de séries dépasse la taille de la palette.
        """
        color = DEFAULT_COLOR_CYCLE[self._next_color_index % len(DEFAULT_COLOR_CYCLE)]
        self._next_color_index += 1
        return color

    # ------------------------------------------------------------------
    # Gestion des séries
    # ------------------------------------------------------------------
    def add_series(self, config: SeriesConfig) -> None:
        """Ajoute une nouvelle série à la liste des séries à tracer."""
        self.series.append(config)

    def remove_series(self, column: str) -> None:
        """Retire la série associée à la colonne donnée."""
        self.series = [s for s in self.series if s.column != column]

    def get_series(self, column: str) -> Optional[SeriesConfig]:
        """Retourne la configuration de la série associée à `column`."""
        for s in self.series:
            if s.column == column:
                return s
        return None

    def clear_series(self) -> None:
        """Vide entièrement la liste des séries."""
        self.series = []
        self._next_color_index = 0

    # ------------------------------------------------------------------
    # Construction des axes empilés
    # ------------------------------------------------------------------
    def _create_axis_for_series(self, color: str):
        """
        Crée un nouvel axe Y (twin de l'axe hôte), décalé vers la droite en
        fonction du nombre d'axes déjà créés, et coloré pour correspondre à
        la couleur de la série qu'il porte.
        """
        ax = self._host_ax.twinx()
        self._axis_count += 1

        # Le premier axe créé reste à la position par défaut (bord droit du
        # tracé). Chaque axe suivant est décalé davantage vers l'extérieur.
        offset = 1.0 + (self._axis_count - 1) * AXIS_OFFSET_STEP
        ax.spines["right"].set_position(("axes", offset))

        # On rend visible uniquement la bordure droite (celle qu'on vient de
        # positionner) et on masque le fond pour ne pas cacher les autres
        # courbes.
        ax.set_frame_on(True)
        ax.patch.set_visible(False)
        for spine_name, spine in ax.spines.items():
            spine.set_visible(spine_name == "right")

        # Couleur de la bordure, des graduations et du label -> couleur de
        # la courbe, pour une identification immédiate.
        ax.spines["right"].set_color(color)
        ax.tick_params(axis="y", colors=color)
        ax.yaxis.label.set_color(color)

        return ax

    def _compute_right_margin(self) -> float:
        """
        Calcule la marge droite de la figure à réserver pour accueillir tous
        les axes empilés, afin qu'aucun ne soit coupé par le bord de la
        figure.
        """
        n_visible_axes = sum(1 for s in self.series if s.mode != "Masqué")
        if n_visible_axes <= 1:
            return 0.85
        margin = 0.85 - (n_visible_axes - 1) * AXIS_OFFSET_STEP
        # On garde toujours une zone de tracé minimale exploitable.
        return max(0.25, margin)

    # ------------------------------------------------------------------
    # Tracé
    # ------------------------------------------------------------------
    def plot(self, dataframe, x_column: str) -> None:
        """
        (Re)construit entièrement le graphique à partir du DataFrame fourni,
        de la colonne choisie comme axe des X, et de la liste courante de
        séries configurées.

        La figure est intégralement recréée à chaque appel : plus simple et
        plus robuste à maintenir qu'une mise à jour incrémentale, et
        suffisamment rapide pour des jeux de données de mesures de terrain
        (quelques centaines à quelques milliers de points).
        """
        self.x_column = x_column
        self._init_empty_figure()

        if dataframe is None or x_column not in dataframe.columns:
            self.canvas.draw_idle()
            return

        x_values = dataframe[x_column]

        legend_handles = []
        legend_labels = []

        for series in self.series:
            if series.mode == "Masqué" or not series.visible:
                continue
            if series.column not in dataframe.columns:
                continue

            y_values = dataframe[series.column]

            ax = self._create_axis_for_series(series.color)
            self._series_axes[series.column] = ax

            linestyle_code = LINE_STYLES.get(series.linestyle, "-")
            marker_code = MARKERS.get(series.marker, "o")

            # Détermination du style de tracé selon le mode choisi.
            if series.mode == "Points seuls":
                plot_linestyle = "None"
                plot_marker = marker_code
            elif series.mode == "Ligne + points":
                plot_linestyle = linestyle_code
                plot_marker = marker_code
            else:  # "Ligne seule"
                plot_linestyle = linestyle_code
                plot_marker = "None"

            (line,) = ax.plot(
                x_values,
                y_values,
                color=series.color,
                linestyle=plot_linestyle,
                linewidth=series.linewidth,
                marker=plot_marker,
                markersize=series.markersize,
                alpha=series.alpha,
                label=series.label or series.column,
            )

            ax.set_ylabel(series.label or series.column, color=series.color)

            legend_handles.append(line)
            legend_labels.append(series.label or series.column)

        # Axe des X porté par l'axe hôte, partagé par toutes les séries.
        self._host_ax.set_xlabel(self.options.x_label or x_column)
        self._host_ax.set_xlim(x_values.min(), x_values.max()) if len(x_values) else None

        if self.options.show_grid:
            self._host_ax.grid(True, which="major", linestyle="--", alpha=0.4)
        else:
            self._host_ax.grid(False)

        if self.options.title:
            self._host_ax.set_title(self.options.title)

        if self.options.show_legend and legend_handles:
            self._host_ax.legend(
                legend_handles,
                legend_labels,
                loc="upper left",
                bbox_to_anchor=(0.0, -0.12),
                ncol=min(4, len(legend_handles)),
                frameon=True,
                fontsize=9,
            )

        # Réserve l'espace nécessaire à droite pour tous les axes empilés.
        right_margin = self._compute_right_margin()
        try:
            self.figure.subplots_adjust(right=right_margin, bottom=0.28)
        except ValueError:
            # Cas limite : trop d'axes pour la largeur disponible, on ne
            # bloque pas l'affichage pour autant.
            pass

        self.canvas.draw_idle()

    # ------------------------------------------------------------------
    # Export
    # ------------------------------------------------------------------
    def export(self, path: str, dpi: int = 300) -> None:
        """
        Exporte la figure courante dans le fichier `path`. Le format est
        déduit automatiquement de l'extension par Matplotlib (.png, .svg,
        .pdf sont tous supportés nativement).
        """
        self.figure.savefig(path, dpi=dpi, bbox_inches="tight")

    # ------------------------------------------------------------------
    # Réinitialisation du zoom
    # ------------------------------------------------------------------
    def reset_zoom(self) -> None:
        """Réinitialise le zoom/déplacement de tous les axes du graphique."""
        for ax in self.figure.axes:
            ax.relim()
            ax.autoscale()
        self.canvas.draw_idle()
