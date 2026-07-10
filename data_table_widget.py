# -*- coding: utf-8 -*-
"""
data_table_widget.py
=====================

Widget d'affichage du contenu d'un DataFrame pandas dans un QTableView,
via un modèle Qt dédié (`PandasTableModel`). Permet de parcourir facilement
de grands tableaux de mesures grâce au défilement natif de Qt (les données
ne sont pas dupliquées : le modèle interroge directement le DataFrame).
"""

from typing import Optional

import pandas as pd
from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt
from PySide6.QtWidgets import QHeaderView, QTableView, QVBoxLayout, QWidget


class PandasTableModel(QAbstractTableModel):
    """
    Modèle Qt en lecture seule exposant un DataFrame pandas à un QTableView.
    """

    def __init__(self, dataframe: Optional[pd.DataFrame] = None, parent=None):
        super().__init__(parent)
        self._dataframe = dataframe if dataframe is not None else pd.DataFrame()

    def set_dataframe(self, dataframe: pd.DataFrame) -> None:
        """Remplace le DataFrame affiché et notifie la vue de la mise à jour."""
        self.beginResetModel()
        self._dataframe = dataframe
        self.endResetModel()

    # -- API requise par QAbstractTableModel -----------------------------
    def rowCount(self, parent=QModelIndex()) -> int:
        if parent.isValid():
            return 0
        return len(self._dataframe.index)

    def columnCount(self, parent=QModelIndex()) -> int:
        if parent.isValid():
            return 0
        return len(self._dataframe.columns)

    def data(self, index: QModelIndex, role: int = Qt.DisplayRole):
        if not index.isValid():
            return None
        if role == Qt.DisplayRole:
            value = self._dataframe.iat[index.row(), index.column()]
            if pd.isna(value):
                return ""
            # Formatage compact des nombres flottants pour la lisibilité.
            if isinstance(value, float):
                return f"{value:.4g}"
            return str(value)
        return None

    def headerData(self, section: int, orientation: Qt.Orientation, role: int = Qt.DisplayRole):
        if role != Qt.DisplayRole:
            return None
        if orientation == Qt.Horizontal:
            return str(self._dataframe.columns[section])
        return str(self._dataframe.index[section])


class DataTableWidget(QWidget):
    """
    Widget composite : encapsule un QTableView préconfiguré (en-têtes
    redimensionnables, tri visuel) pour afficher un DataFrame pandas.
    """

    def __init__(self, parent=None):
        super().__init__(parent)

        self.model = PandasTableModel()
        self.table_view = QTableView(self)
        self.table_view.setModel(self.model)
        self.table_view.setAlternatingRowColors(True)
        self.table_view.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        self.table_view.horizontalHeader().setStretchLastSection(False)
        self.table_view.verticalHeader().setVisible(True)
        self.table_view.setSortingEnabled(False)  # tri désactivé : on garde l'ordre des mesures de terrain

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.table_view)

    def set_dataframe(self, dataframe: pd.DataFrame) -> None:
        """Met à jour le contenu affiché et ajuste la largeur des colonnes."""
        self.model.set_dataframe(dataframe)
        self.table_view.resizeColumnsToContents()
