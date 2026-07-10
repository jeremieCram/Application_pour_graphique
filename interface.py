# -*- coding: utf-8 -*-
"""
interface.py
============

Définit l'interface graphique complète de l'application :
    - `MainWindow`  : fenêtre principale, héberge les onglets et l'unique
                      instance d'`ExcelManager` partagée entre eux.
    - `DataTab`     : onglet 1, chargement et visualisation tabulaire.
    - `GraphTab`    : onglet 2, construction du graphique multi-axes et
                      configuration détaillée de chaque série.
"""

from __future__ import annotations

import os
from typing import Optional

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QCheckBox,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSplitter,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)
from PySide6.QtCore import Qt

from matplotlib.backends.backend_qtagg import NavigationToolbar2QT

from excel_manager import ExcelManager
from graph_manager import GraphManager, GraphOptions, SeriesConfig
from utils import project_io
from widgets.data_table_widget import DataTableWidget
from widgets.series_config_widget import SeriesConfigWidget


# =============================================================================
# Onglet 1 : Chargement et visualisation des données
# =============================================================================
class DataTab(QWidget):
    """
    Onglet permettant de charger un fichier Excel et d'en parcourir le
    contenu sous forme de tableau.
    """

    # Émis après un chargement réussi, afin que les autres onglets (le
    # graphique notamment) puissent se mettre à jour.
    data_loaded = Signal()

    def __init__(self, excel_manager: ExcelManager, parent=None):
        super().__init__(parent)
        self.excel_manager = excel_manager

        layout = QVBoxLayout(self)

        # -- Barre d'outils : bouton de chargement + informations fichier --
        toolbar_layout = QHBoxLayout()
        self.load_button = QPushButton("📂 Charger un fichier Excel (.xlsx)")
        self.load_button.clicked.connect(self._on_load_clicked)
        toolbar_layout.addWidget(self.load_button)

        self.file_label = QLabel("Aucun fichier chargé.")
        self.file_label.setStyleSheet("color: #555;")
        toolbar_layout.addWidget(self.file_label, stretch=1)

        layout.addLayout(toolbar_layout)

        # -- Tableau de données --
        self.table_widget = DataTableWidget(self)
        layout.addWidget(self.table_widget, stretch=1)

        # -- Barre d'information (nombre de lignes/colonnes) --
        self.info_label = QLabel("")
        self.info_label.setStyleSheet("color: #555;")
        layout.addWidget(self.info_label)

    def _on_load_clicked(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Sélectionner un fichier Excel",
            "",
            "Fichiers Excel (*.xlsx)",
        )
        if not file_path:
            return
        self.load_file(file_path)

    def load_file(self, file_path: str) -> None:
        """Charge un fichier Excel donné et met à jour l'affichage."""
        try:
            dataframe = self.excel_manager.load_file(file_path)
        except Exception as exc:  # on affiche toute erreur de lecture à l'utilisateur
            QMessageBox.critical(
                self,
                "Erreur de chargement",
                f"Impossible de charger le fichier :\n{exc}",
            )
            return

        self.table_widget.set_dataframe(dataframe)
        self.file_label.setText(os.path.basename(file_path))
        n_rows = self.excel_manager.get_row_count()
        n_cols = len(self.excel_manager.get_columns())
        self.info_label.setText(
            f"{n_rows} ligne(s) de mesure · {n_cols} colonne(s) détectée(s) : "
            + ", ".join(self.excel_manager.get_columns())
        )

        self.data_loaded.emit()


# =============================================================================
# Onglet 2 : Création de graphiques
# =============================================================================
class GraphTab(QWidget):
    """
    Onglet principal de l'application : construction d'un graphique
    multi-axes entièrement personnalisable à partir des données chargées.
    """

    def __init__(self, excel_manager: ExcelManager, parent=None):
        super().__init__(parent)
        self.excel_manager = excel_manager
        self.graph_manager = GraphManager()

        # Un widget de configuration par série active, indexé par colonne.
        self._series_widgets: dict[str, SeriesConfigWidget] = {}

        self._build_ui()

    # ------------------------------------------------------------------
    # Construction de l'interface
    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        root_layout = QHBoxLayout(self)

        splitter = QSplitter(Qt.Horizontal)
        root_layout.addWidget(splitter)

        # ---------------- Panneau de gauche : sélection des séries -------
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)

        # Sélection de l'axe des X
        x_group = QGroupBox("Axe des X")
        x_layout = QHBoxLayout(x_group)
        self.x_combo = QComboBox()
        self.x_combo.currentTextChanged.connect(self._on_x_column_changed)
        x_layout.addWidget(self.x_combo)
        left_layout.addWidget(x_group)

        # Ajout d'une nouvelle variable Y
        add_group = QGroupBox("Ajouter une variable (axe Y)")
        add_layout = QHBoxLayout(add_group)
        self.add_column_combo = QComboBox()
        add_layout.addWidget(self.add_column_combo, stretch=1)
        self.add_button = QPushButton("Ajouter ➕")
        self.add_button.clicked.connect(self._on_add_series_clicked)
        add_layout.addWidget(self.add_button)
        left_layout.addWidget(add_group)

        # Liste déroulante des séries actives (une carte de configuration
        # par variable ajoutée)
        series_group = QGroupBox("Variables affichées")
        series_group_layout = QVBoxLayout(series_group)
        self.series_scroll_area = QScrollArea()
        self.series_scroll_area.setWidgetResizable(True)
        self.series_container = QWidget()
        self.series_container_layout = QVBoxLayout(self.series_container)
        self.series_container_layout.addStretch(1)
        self.series_scroll_area.setWidget(self.series_container)
        series_group_layout.addWidget(self.series_scroll_area)
        left_layout.addWidget(series_group, stretch=1)

        left_panel.setMinimumWidth(360)
        left_panel.setMaximumWidth(480)
        splitter.addWidget(left_panel)

        # ---------------- Panneau central : graphique ---------------------
        center_panel = QWidget()
        center_layout = QVBoxLayout(center_panel)

        # Options générales du graphique
        options_group = QGroupBox("Options du graphique")
        options_layout = QHBoxLayout(options_group)

        options_layout.addWidget(QLabel("Titre :"))
        self.title_edit = QLineEdit()
        self.title_edit.textChanged.connect(self._on_options_changed)
        options_layout.addWidget(self.title_edit)

        options_layout.addWidget(QLabel("Titre axe X :"))
        self.x_label_edit = QLineEdit()
        self.x_label_edit.textChanged.connect(self._on_options_changed)
        options_layout.addWidget(self.x_label_edit)

        self.grid_checkbox = QCheckBox("Grille")
        self.grid_checkbox.setChecked(True)
        self.grid_checkbox.toggled.connect(self._on_options_changed)
        options_layout.addWidget(self.grid_checkbox)

        self.legend_checkbox = QCheckBox("Légende")
        self.legend_checkbox.setChecked(True)
        self.legend_checkbox.toggled.connect(self._on_options_changed)
        options_layout.addWidget(self.legend_checkbox)

        center_layout.addWidget(options_group)

        # Barre d'outils Matplotlib (zoom, déplacement, réinitialisation...)
        self.nav_toolbar = NavigationToolbar2QT(self.graph_manager.canvas, self)
        center_layout.addWidget(self.nav_toolbar)

        center_layout.addWidget(self.graph_manager.canvas, stretch=1)

        # Barre d'actions : export et projet
        actions_layout = QHBoxLayout()

        self.reset_zoom_button = QPushButton("🔄 Réinitialiser le zoom")
        self.reset_zoom_button.clicked.connect(self.graph_manager.reset_zoom)
        actions_layout.addWidget(self.reset_zoom_button)

        actions_layout.addStretch(1)

        export_png_button = QPushButton("Exporter PNG")
        export_png_button.clicked.connect(lambda: self._on_export_clicked("png"))
        actions_layout.addWidget(export_png_button)

        export_svg_button = QPushButton("Exporter SVG")
        export_svg_button.clicked.connect(lambda: self._on_export_clicked("svg"))
        actions_layout.addWidget(export_svg_button)

        export_pdf_button = QPushButton("Exporter PDF")
        export_pdf_button.clicked.connect(lambda: self._on_export_clicked("pdf"))
        actions_layout.addWidget(export_pdf_button)

        actions_layout.addSpacing(20)

        save_project_button = QPushButton("💾 Sauvegarder le projet")
        save_project_button.clicked.connect(self._on_save_project_clicked)
        actions_layout.addWidget(save_project_button)

        load_project_button = QPushButton("📁 Charger un projet")
        load_project_button.clicked.connect(self._on_load_project_clicked)
        actions_layout.addWidget(load_project_button)

        center_layout.addLayout(actions_layout)

        splitter.addWidget(center_panel)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)

    # ------------------------------------------------------------------
    # Mise à jour suite au chargement de nouvelles données
    # ------------------------------------------------------------------
    def refresh_columns(self) -> None:
        """
        Appelé lorsque de nouvelles données ont été chargées dans
        l'ExcelManager partagé : met à jour les listes déroulantes de
        colonnes disponibles et repart d'un graphique vide (les séries
        précédentes référençaient potentiellement d'autres colonnes).
        """
        columns = self.excel_manager.get_columns()

        self.x_combo.blockSignals(True)
        self.x_combo.clear()
        self.x_combo.addItems(columns)
        self.x_combo.blockSignals(False)

        self._clear_all_series()
        self._refresh_add_column_combo()

        if columns:
            self.x_combo.setCurrentIndex(0)
            self.graph_manager.x_column = columns[0]

        self._replot()

    def _refresh_add_column_combo(self) -> None:
        """Recalcule la liste des colonnes pouvant encore être ajoutées
        (colonnes numériques, non utilisées comme X, non déjà affichées)."""
        current_x = self.x_combo.currentText()
        available = [
            c
            for c in self.excel_manager.get_numeric_columns()
            if c != current_x and c not in self._series_widgets
        ]
        self.add_column_combo.clear()
        self.add_column_combo.addItems(available)

    # ------------------------------------------------------------------
    # Gestion des séries
    # ------------------------------------------------------------------
    def _on_add_series_clicked(self) -> None:
        column = self.add_column_combo.currentText()
        if not column:
            return
        self._add_series(column)
        self._refresh_add_column_combo()
        self._replot()

    def _add_series(self, column: str, existing_config: Optional[SeriesConfig] = None) -> None:
        """Crée une nouvelle série (et son widget de configuration associé)
        pour la colonne donnée. Si `existing_config` est fourni (cas d'un
        chargement de projet), il est utilisé tel quel."""
        if column in self._series_widgets:
            return

        if existing_config is not None:
            config = existing_config
        else:
            config = SeriesConfig(
                column=column,
                label=column,
                color=self.graph_manager.next_default_color(),
            )

        self.graph_manager.add_series(config)

        widget = SeriesConfigWidget(config)
        widget.changed.connect(self._replot)
        widget.remove_requested.connect(self._on_remove_series)

        # Insertion juste avant le "stretch" final de la liste.
        insert_index = self.series_container_layout.count() - 1
        self.series_container_layout.insertWidget(insert_index, widget)
        self._series_widgets[column] = widget

    def _on_remove_series(self, column: str) -> None:
        widget = self._series_widgets.pop(column, None)
        if widget is not None:
            self.series_container_layout.removeWidget(widget)
            widget.deleteLater()
        self.graph_manager.remove_series(column)
        self._refresh_add_column_combo()
        self._replot()

    def _clear_all_series(self) -> None:
        for widget in list(self._series_widgets.values()):
            self.series_container_layout.removeWidget(widget)
            widget.deleteLater()
        self._series_widgets.clear()
        self.graph_manager.clear_series()

    # ------------------------------------------------------------------
    # Réaction aux changements d'options
    # ------------------------------------------------------------------
    def _on_x_column_changed(self, column: str) -> None:
        self._refresh_add_column_combo()
        self._replot()

    def _on_options_changed(self, *_args) -> None:
        self.graph_manager.options = GraphOptions(
            title=self.title_edit.text(),
            x_label=self.x_label_edit.text(),
            show_grid=self.grid_checkbox.isChecked(),
            show_legend=self.legend_checkbox.isChecked(),
        )
        self._replot()

    def _replot(self) -> None:
        """Redessine le graphique à partir de l'état courant."""
        dataframe = self.excel_manager.get_dataframe()
        x_column = self.x_combo.currentText()
        if dataframe is None or not x_column:
            return
        self.graph_manager.plot(dataframe, x_column)

    # ------------------------------------------------------------------
    # Export du graphique
    # ------------------------------------------------------------------
    def _on_export_clicked(self, fmt: str) -> None:
        if not self.excel_manager.is_loaded():
            QMessageBox.warning(self, "Aucune donnée", "Chargez d'abord un fichier Excel.")
            return

        filters = {
            "png": "Image PNG (*.png)",
            "svg": "Image vectorielle SVG (*.svg)",
            "pdf": "Document PDF (*.pdf)",
        }
        file_path, _ = QFileDialog.getSaveFileName(
            self, f"Exporter en {fmt.upper()}", f"graphique.{fmt}", filters[fmt]
        )
        if not file_path:
            return
        try:
            self.graph_manager.export(file_path)
        except Exception as exc:
            QMessageBox.critical(self, "Erreur d'export", f"L'export a échoué :\n{exc}")
            return
        QMessageBox.information(self, "Export réussi", f"Graphique exporté :\n{file_path}")

    # ------------------------------------------------------------------
    # Sauvegarde / chargement de projet
    # ------------------------------------------------------------------
    def _on_save_project_clicked(self) -> None:
        if not self.excel_manager.is_loaded():
            QMessageBox.warning(self, "Aucune donnée", "Chargez d'abord un fichier Excel.")
            return

        file_path, _ = QFileDialog.getSaveFileName(
            self, "Sauvegarder le projet", "projet.rvproj", "Projet rivière (*.rvproj)"
        )
        if not file_path:
            return

        project_data = {
            "excel_file_path": self.excel_manager.get_file_path(),
            "x_column": self.x_combo.currentText(),
            "options": self.graph_manager.options.to_dict(),
            "series": [s.to_dict() for s in self.graph_manager.series],
        }
        try:
            project_io.save_project(file_path, project_data)
        except Exception as exc:
            QMessageBox.critical(self, "Erreur de sauvegarde", f"Échec de la sauvegarde :\n{exc}")
            return
        QMessageBox.information(self, "Projet sauvegardé", f"Projet sauvegardé :\n{file_path}")

    def _on_load_project_clicked(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Charger un projet", "", "Projet rivière (*.rvproj)"
        )
        if not file_path:
            return

        try:
            project_data = project_io.load_project(file_path)
        except Exception as exc:
            QMessageBox.critical(self, "Erreur de chargement", f"Projet invalide :\n{exc}")
            return

        excel_path = project_data.get("excel_file_path")
        if not excel_path or not os.path.exists(excel_path):
            QMessageBox.warning(
                self,
                "Fichier Excel introuvable",
                "Le fichier Excel associé à ce projet est introuvable.\n"
                "Veuillez le recharger manuellement dans l'onglet Données, "
                "puis rouvrez ce projet.",
            )
            return

        # Recharge les données puis reconstruit l'état du graphique.
        try:
            self.excel_manager.load_file(excel_path)
        except Exception as exc:
            QMessageBox.critical(self, "Erreur de chargement", f"Impossible de recharger le fichier Excel :\n{exc}")
            return

        columns = self.excel_manager.get_columns()
        self.x_combo.blockSignals(True)
        self.x_combo.clear()
        self.x_combo.addItems(columns)
        x_column = project_data.get("x_column", "")
        if x_column in columns:
            self.x_combo.setCurrentText(x_column)
        self.x_combo.blockSignals(False)

        self._clear_all_series()

        options_dict = project_data.get("options", {})
        self.graph_manager.options = GraphOptions.from_dict(options_dict) if options_dict else GraphOptions()
        self.title_edit.blockSignals(True)
        self.title_edit.setText(self.graph_manager.options.title)
        self.title_edit.blockSignals(False)
        self.x_label_edit.blockSignals(True)
        self.x_label_edit.setText(self.graph_manager.options.x_label)
        self.x_label_edit.blockSignals(False)
        self.grid_checkbox.blockSignals(True)
        self.grid_checkbox.setChecked(self.graph_manager.options.show_grid)
        self.grid_checkbox.blockSignals(False)
        self.legend_checkbox.blockSignals(True)
        self.legend_checkbox.setChecked(self.graph_manager.options.show_legend)
        self.legend_checkbox.blockSignals(False)

        for series_dict in project_data.get("series", []):
            config = SeriesConfig.from_dict(series_dict)
            self._add_series(config.column, existing_config=config)

        self._refresh_add_column_combo()
        self._replot()

        QMessageBox.information(self, "Projet chargé", "Le projet a été chargé avec succès.")


# =============================================================================
# Fenêtre principale
# =============================================================================
class MainWindow(QMainWindow):
    """
    Fenêtre principale de l'application : héberge l'ExcelManager partagé et
    les deux onglets (Données / Graphique).
    """

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Analyse morphologique et physico-chimique d'un cours d'eau")
        self.resize(1400, 900)

        self.excel_manager = ExcelManager()

        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)

        self.data_tab = DataTab(self.excel_manager)
        self.graph_tab = GraphTab(self.excel_manager)

        self.tabs.addTab(self.data_tab, "1. Données")
        self.tabs.addTab(self.graph_tab, "2. Graphique")

        # Quand un nouveau fichier est chargé dans l'onglet Données, on
        # rafraîchit les listes de colonnes disponibles dans l'onglet
        # Graphique.
        self.data_tab.data_loaded.connect(self.graph_tab.refresh_columns)
