# -*- coding: utf-8 -*-
"""
project_io.py
=============

Fonctions de sauvegarde et de chargement d'un "projet" de l'application au
format JSON.

Un projet contient :
    - le chemin vers le fichier Excel source ;
    - la colonne utilisée comme axe des X ;
    - la configuration complète de chaque série tracée (colonne, couleur,
      style de ligne, marqueur, etc.) ;
    - les options générales du graphique (titre, grille, légende...).

Le format JSON est choisi pour sa lisibilité, sa portabilité et l'absence de
dépendance externe (module `json` de la bibliothèque standard).
"""

import json
from typing import Any, Dict


# Version du format de fichier projet. Permet de gérer une éventuelle
# migration si la structure évolue dans une future version de l'application.
PROJECT_FORMAT_VERSION = 1


def save_project(path: str, project_data: Dict[str, Any]) -> None:
    """
    Sauvegarde le dictionnaire `project_data` dans un fichier JSON.

    Paramètres
    ----------
    path : str
        Chemin du fichier de destination (extension conseillée : .rvproj).
    project_data : dict
        Dictionnaire contenant l'état du projet à sauvegarder.

    Lève
    ----
    OSError
        Si l'écriture du fichier échoue.
    """
    payload = {
        "format_version": PROJECT_FORMAT_VERSION,
        "data": project_data,
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


def load_project(path: str) -> Dict[str, Any]:
    """
    Charge un projet depuis un fichier JSON.

    Paramètres
    ----------
    path : str
        Chemin du fichier projet à charger.

    Retourne
    --------
    dict
        Le dictionnaire `project_data` tel que sauvegardé par `save_project`.

    Lève
    ----
    OSError
        Si le fichier ne peut pas être lu.
    ValueError
        Si le contenu du fichier n'est pas un projet JSON valide.
    """
    with open(path, "r", encoding="utf-8") as f:
        payload = json.load(f)

    if "data" not in payload:
        raise ValueError(
            "Fichier de projet invalide : la clé 'data' est absente."
        )

    return payload["data"]
