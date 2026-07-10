# -*- coding: utf-8 -*-
"""
excel_manager.py
================

Encapsule toute la logique de chargement et d'accès aux données issues du
fichier Excel de mesures le long du cours d'eau.

La classe `ExcelManager` ne dépend d'aucun composant graphique : elle peut
donc être testée et réutilisée indépendamment de l'interface Qt. Elle
s'appuie sur pandas (moteur openpyxl) pour la lecture du fichier .xlsx.
"""

from typing import List, Optional

import pandas as pd


class ExcelManager:
    """
    Charge un fichier Excel de mesures et expose ses données sous forme de
    DataFrame pandas, ainsi que quelques méthodes utilitaires pour
    interroger les colonnes disponibles.
    """

    def __init__(self) -> None:
        # DataFrame contenant les données actuellement chargées (None tant
        # qu'aucun fichier n'a été ouvert).
        self._dataframe: Optional[pd.DataFrame] = None
        # Chemin du dernier fichier chargé avec succès.
        self._file_path: Optional[str] = None

    # ------------------------------------------------------------------
    # Chargement
    # ------------------------------------------------------------------
    def load_file(self, file_path: str, sheet_name=0) -> pd.DataFrame:
        """
        Charge un fichier Excel (.xlsx) et le stocke en interne.

        Paramètres
        ----------
        file_path : str
            Chemin du fichier .xlsx à charger.
        sheet_name : str ou int, optionnel
            Nom ou index de la feuille à lire (première feuille par défaut).

        Retourne
        --------
        pandas.DataFrame
            Les données chargées, avec la première ligne interprétée comme
            en-tête de colonnes.

        Lève
        ----
        ValueError
            Si le fichier ne contient aucune colonne exploitable.
        Exception
            Toute exception levée par pandas/openpyxl est propagée telle
            quelle (fichier corrompu, format non supporté, etc.) afin que
            l'appelant puisse l'afficher à l'utilisateur.
        """
        dataframe = pd.read_excel(file_path, sheet_name=sheet_name, engine="openpyxl")

        if dataframe.empty or len(dataframe.columns) == 0:
            raise ValueError(
                "Le fichier Excel ne contient aucune donnée exploitable."
            )

        # On nettoie les noms de colonnes (espaces superflus en tête/fin)
        # sans quoi une colonne "pH " et "pH" seraient traitées comme deux
        # colonnes distinctes lors de sélections ultérieures.
        dataframe.columns = [str(c).strip() for c in dataframe.columns]

        self._dataframe = dataframe
        self._file_path = file_path
        return dataframe

    # ------------------------------------------------------------------
    # Accesseurs
    # ------------------------------------------------------------------
    def is_loaded(self) -> bool:
        """Indique si des données sont actuellement chargées."""
        return self._dataframe is not None

    def get_dataframe(self) -> Optional[pd.DataFrame]:
        """Retourne le DataFrame courant (ou None si rien n'est chargé)."""
        return self._dataframe

    def get_file_path(self) -> Optional[str]:
        """Retourne le chemin du dernier fichier chargé."""
        return self._file_path

    def get_columns(self) -> List[str]:
        """
        Retourne la liste des noms de colonnes détectées dans le fichier.

        Le nombre et la nature des colonnes sont entièrement dynamiques :
        aucune colonne n'est supposée présente à l'avance, ce qui permet de
        traiter des fichiers de mesures très variés (paramètres physico-
        chimiques différents d'une campagne à l'autre).
        """
        if self._dataframe is None:
            return []
        return list(self._dataframe.columns)

    def get_numeric_columns(self) -> List[str]:
        """
        Retourne uniquement les colonnes numériques (utilisables comme axes
        d'un graphique). Les colonnes textuelles (ex. commentaires, nom du
        point de mesure) sont exclues.
        """
        if self._dataframe is None:
            return []
        numeric_df = self._dataframe.select_dtypes(include="number")
        return list(numeric_df.columns)

    def get_row_count(self) -> int:
        """Retourne le nombre de lignes (points de mesure) chargées."""
        if self._dataframe is None:
            return 0
        return len(self._dataframe)
