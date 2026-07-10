# -*- coding: utf-8 -*-
"""
main.py
=======

Point d'entrée de l'application. Initialise l'application Qt et affiche la
fenêtre principale.

Lancement :
    python main.py
"""

import sys

from PySide6.QtWidgets import QApplication

from interface import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Analyse Cours d'Eau")
    app.setStyle("Fusion")  # rendu homogène sur toutes les plateformes

    window = MainWindow()
    window.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
