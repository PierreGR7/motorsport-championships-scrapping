# motorsport-data-pipeline

**Version : 0.1.1**

Pipeline ETL pour collecter des données structurées sur les championnats, équipes, circuits et événements du sport automobile (sources Wikipedia en priorité, extension vers sites officiels).

## Prérequis

- Python 3.10+

## Installation

### Windows (PowerShell / CMD)

Sur Windows, **`python3` n’est souvent pas disponible** (alias Microsoft Store ou absence du lanceur). Utilisez le **Python Launcher** ou **`python`** :

```bat
cd motorsport-data-pipeline
py -3 -m venv .venv
.venv\Scripts\activate
py -3 -m pip install -r requirements.txt
```

Si `py` n’existe pas, essayez `python -m venv .venv` puis `python -m pip install -r requirements.txt`.  
Pour supprimer l’invite d’installation depuis le Microsoft Store : *Paramètres → Applications → Paramètres avancés d’exécution des applications → Alias d’exécution des applications* et désactiver les alias `python.exe` / `python3.exe`.

### Linux / macOS / WSL

```bash
cd motorsport-data-pipeline
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
```

## Exécution

### Windows

```bat
py -3 pipelines/build_dataset.py
```

Options utiles :

```bat
py -3 pipelines/build_dataset.py --only wiki
py -3 pipelines/build_dataset.py --skip-teams
```

Dashboard :

```bat
py -3 -m streamlit run dashboard/streamlit_app.py
```

### Linux / macOS / WSL

```bash
python3 pipelines/build_dataset.py
python3 pipelines/build_dataset.py --only wiki
python3 -m streamlit run dashboard/streamlit_app.py
```

## Structure

| Dossier | Rôle |
|---------|------|
| `scrapers/` | Extraction (Wikipedia, sites cibles) |
| `pipelines/` | Nettoyage et orchestration |
| `data/raw/` | Données brutes (CSV), non versionnées par défaut |
| `data/processed/` | CSV normalisés générés par le pipeline |
| `database/` | Schéma SQL et `motorsport.db` (généré) |
| `notebooks/` | Analyses exploratoires |
| `dashboard/` | Application Streamlit |

## Sources Wikipedia (championnats)

Les pages « List of … series » citées dans le PRD peuvent ne plus exister (404). Le scraper utilise des articles équivalents (`Auto_racing`, WEC, WRC, `Karting_World_Championship`) qui exposent des `wikitable`. Vous pouvez ajuster la liste dans `scrapers/wiki_scraper.py`.

## Scraping — bonnes pratiques

- Utiliser un `User-Agent` identifiable et des délais raisonnables entre requêtes.
- Respecter les fichiers `robots.txt` et les conditions d’utilisation des sites hors Wikipedia.
- Les données sont à usage personnel / portfolio ; vérifier les licences des sources.
