# Analyse morphologique et physico-chimique d'un cours d'eau

Application de bureau (PySide6) pour visualiser et analyser des données de
mesures le long d'un cours d'eau (X, Y, Z, pH, température, conductivité,
O₂, débit, etc.), chargées depuis un fichier Excel.

## Installation

```bash
python -m venv venv
source venv/bin/activate   # Windows : venv\Scripts\activate
pip install -r requirements.txt
```

## Lancement

```bash
python main.py
```

## Utilisation

### Onglet 1 — Données
Cliquez sur **Charger un fichier Excel (.xlsx)** et sélectionnez votre
fichier. La première ligne doit contenir les noms des colonnes (paramètres
mesurés). Le nombre et la nature des colonnes sont détectés automatiquement.

### Onglet 2 — Graphique
1. Choisissez la colonne à utiliser comme **axe des X** (distance, temps,
   coordonnée X, etc.).
2. Sélectionnez une variable dans la liste **Ajouter une variable** et
   cliquez sur **Ajouter ➕** : un nouvel axe Y, à droite du graphique, est
   créé pour cette variable — sans limite de nombre.
3. Pour chaque variable ajoutée, une carte de configuration permet de
   régler indépendamment : couleur, style de ligne, épaisseur, marqueur,
   taille de marqueur, transparence, mode d'affichage (ligne / points /
   les deux / masqué), visibilité et nom affiché dans la légende. L'axe Y
   correspondant reprend automatiquement la couleur de la courbe.
4. Utilisez la barre d'outils Matplotlib pour zoomer, vous déplacer dans le
   graphique, ou réinitialiser la vue.
5. Personnalisez le titre du graphique, le titre de l'axe X, la grille et
   la légende dans le bandeau **Options du graphique**.
6. Exportez le graphique en **PNG**, **SVG** ou **PDF**.
7. **Sauvegardez le projet** (fichier `.rvproj`, format JSON) pour
   retrouver plus tard exactement la même configuration de graphique ; le
   chemin du fichier Excel source est mémorisé et rechargé automatiquement.

## Architecture

```
main.py                        Point d'entrée
interface.py                   Fenêtre principale, onglets Données/Graphique
excel_manager.py                Chargement et introspection du fichier Excel (pandas)
graph_manager.py                Moteur graphique multi-axes (Matplotlib intégré à Qt)
widgets/
    data_table_widget.py       Tableau de données (modèle Qt pour DataFrame pandas)
    series_config_widget.py    Panneau de configuration d'une série
utils/
    constants.py                Styles de ligne, marqueurs, palette de couleurs
    project_io.py               Sauvegarde / chargement de projet (JSON)
```

### Choix techniques

- **PySide6** plutôt que PyQt6 : licence LGPL, API identique.
- **Matplotlib** plutôt que pyqtgraph pour le graphique : permet d'empiler
  un nombre illimité d'axes Y à droite du tracé via `twinx()` et le
  décalage de spine (`spines['right'].set_position(('axes', offset))`),
  avec un export vectoriel PNG/SVG/PDF natif et de haute qualité.
- **pandas + openpyxl** pour une lecture robuste et une détection
  automatique des colonnes, quel que soit leur nombre ou leur nature.
- **JSON** pour la sauvegarde de projet : format simple, lisible, sans
  dépendance supplémentaire.
