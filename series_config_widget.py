# -*- coding: utf-8 -*-
"""
series_config_widget.py
========================

Widget représentant le panneau de configuration d'une série individuelle
(une variable Y affichée sur le graphique). Chaque instance de
`SeriesConfigWidget` correspond à une `SeriesConfig` du `GraphManager` et
émet un signal `changed` à chaque modification, afin que la fenêtre
principale puisse redessiner le graphique.
"""

from PySide6.QtCore import Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDoubleSpinBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)
from PySide6.QtCore import Qt

from graph_manager import SeriesConfig
from utils.constants import DISPLAY_MODES, LINE_STYLES, MARKERS


class SeriesConfigWidget(QFrame):
    """
    Panneau de configuration compact pour une série. Affiché dans une liste
    déroulante (une instance par variable Y active).
    """

    # Émis à chaque changement de configuration (aucune donnée transmise :
    # l'appelant relit self.config).
    changed = Signal()
    # Émis lorsque l'utilisateur demande la suppression de cette série.
    remove_requested = Signal(str)  # transmet le nom de la colonne

    def __init__(self, config: SeriesConfig, parent=None):
        super().__init__(parent)
        self.config = config

        self.setFrameShape(QFrame.StyledPanel)
        self.setStyleSheet(
            "SeriesConfigWidget { border: 1px solid #ccc; border-radius: 6px; margin: 2px; }"
        )

        self._build_ui()
        self._load_config_into_ui()
        self._connect_signals()

    # ------------------------------------------------------------------
    # Construction de l'interface
    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(8, 6, 8, 6)
        main_layout.setSpacing(4)

        # -- Ligne 1 : nom de colonne, label de légende, bouton supprimer --
        row1 = QHBoxLayout()
        title = QLabel(f"<b>{self.config.column}</b>")
        row1.addWidget(title)

        row1.addWidget(QLabel("Légende :"))
        self.label_edit = QLineEdit()
        self.label_edit.setPlaceholderText("Nom affiché dans la légende")
        row1.addWidget(self.label_edit, stretch=1)

        self.visible_checkbox = QCheckBox("Visible")
        row1.addWidget(self.visible_checkbox)

        self.remove_button = QPushButton("✕")
        self.remove_button.setFixedWidth(28)
        self.remove_button.setToolTip("Retirer cette variable du graphique")
        row1.addWidget(self.remove_button)

        main_layout.addLayout(row1)

        # -- Ligne 2 : couleur, mode d'affichage, style de ligne --
        row2 = QHBoxLayout()

        self.color_button = QPushButton()
        self.color_button.setFixedSize(28, 22)
        self.color_button.setToolTip("Choisir la couleur")
        row2.addWidget(QLabel("Couleur :"))
        row2.addWidget(self.color_button)

        row2.addWidget(QLabel("Mode :"))
        self.mode_combo = QComboBox()
        self.mode_combo.addItems(list(DISPLAY_MODES.keys()))
        row2.addWidget(self.mode_combo)

        row2.addWidget(QLabel("Style :"))
        self.linestyle_combo = QComboBox()
        self.linestyle_combo.addItems(list(LINE_STYLES.keys()))
        row2.addWidget(self.linestyle_combo)

        main_layout.addLayout(row2)

        # -- Ligne 3 : épaisseur, marqueur, taille marqueur --
        row3 = QHBoxLayout()

        row3.addWidget(QLabel("Épaisseur :"))
        self.linewidth_spin = QDoubleSpinBox()
        self.linewidth_spin.setRange(0.1, 10.0)
        self.linewidth_spin.setSingleStep(0.25)
        row3.addWidget(self.linewidth_spin)

        row3.addWidget(QLabel("Marqueur :"))
        self.marker_combo = QComboBox()
        self.marker_combo.addItems(list(MARKERS.keys()))
        row3.addWidget(self.marker_combo)

        row3.addWidget(QLabel("Taille marqueur :"))
        self.markersize_spin = QDoubleSpinBox()
        self.markersize_spin.setRange(1.0, 30.0)
        self.markersize_spin.setSingleStep(0.5)
        row3.addWidget(self.markersize_spin)

        main_layout.addLayout(row3)

        # -- Ligne 4 : transparence --
        row4 = QHBoxLayout()
        row4.addWidget(QLabel("Transparence :"))
        self.alpha_slider = QSlider(Qt.Horizontal)
        self.alpha_slider.setRange(5, 100)  # évite l'invisibilité totale (0%)
        row4.addWidget(self.alpha_slider)
        self.alpha_value_label = QLabel("100%")
        self.alpha_value_label.setFixedWidth(40)
        row4.addWidget(self.alpha_value_label)

        main_layout.addLayout(row4)

    # ------------------------------------------------------------------
    # Chargement / synchronisation avec self.config
    # ------------------------------------------------------------------
    def _load_config_into_ui(self) -> None:
        """Initialise les widgets avec les valeurs de self.config, sans
        déclencher le signal `changed` (les connexions ne sont pas encore
        établies à ce stade)."""
        self.label_edit.setText(self.config.label)
        self.visible_checkbox.setChecked(self.config.visible)
        self._set_button_color(self.config.color)
        self.mode_combo.setCurrentText(self.config.mode)
        self.linestyle_combo.setCurrentText(self.config.linestyle)
        self.linewidth_spin.setValue(self.config.linewidth)
        self.marker_combo.setCurrentText(self.config.marker)
        self.markersize_spin.setValue(self.config.markersize)
        alpha_pct = int(round(self.config.alpha * 100))
        self.alpha_slider.setValue(alpha_pct)
        self.alpha_value_label.setText(f"{alpha_pct}%")

    def _connect_signals(self) -> None:
        self.label_edit.textChanged.connect(self._on_any_change)
        self.visible_checkbox.toggled.connect(self._on_any_change)
        self.color_button.clicked.connect(self._on_pick_color)
        self.mode_combo.currentTextChanged.connect(self._on_any_change)
        self.linestyle_combo.currentTextChanged.connect(self._on_any_change)
        self.linewidth_spin.valueChanged.connect(self._on_any_change)
        self.marker_combo.currentTextChanged.connect(self._on_any_change)
        self.markersize_spin.valueChanged.connect(self._on_any_change)
        self.alpha_slider.valueChanged.connect(self._on_alpha_change)
        self.remove_button.clicked.connect(
            lambda: self.remove_requested.emit(self.config.column)
        )

    def _set_button_color(self, hex_color: str) -> None:
        self.color_button.setStyleSheet(
            f"background-color: {hex_color}; border: 1px solid #555;"
        )

    # ------------------------------------------------------------------
    # Gestionnaires d'évènements
    # ------------------------------------------------------------------
    def _on_pick_color(self) -> None:
        chosen = QColorDialog.getColor(QColor(self.config.color), self, "Choisir une couleur")
        if chosen.isValid():
            self.config.color = chosen.name()
            self._set_button_color(self.config.color)
            self.changed.emit()

    def _on_alpha_change(self, value: int) -> None:
        self.alpha_value_label.setText(f"{value}%")
        self._on_any_change()

    def _on_any_change(self, *_args) -> None:
        """Recopie l'état courant des widgets vers self.config puis notifie."""
        self.config.label = self.label_edit.text()
        self.config.visible = self.visible_checkbox.isChecked()
        self.config.mode = self.mode_combo.currentText()
        self.config.linestyle = self.linestyle_combo.currentText()
        self.config.linewidth = self.linewidth_spin.value()
        self.config.marker = self.marker_combo.currentText()
        self.config.markersize = self.markersize_spin.value()
        self.config.alpha = self.alpha_slider.value() / 100.0
        self.changed.emit()
