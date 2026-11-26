# Collecte de données sur les bateaux-écoles

Ce script Python parcourt les pages départementales de [bateauxecoles.com](https://www.bateauxecoles.com) et exporte les établissements trouvés dans un fichier CSV dédoublonné. Il utilise Requests et Beautiful Soup. La collecte dépend de la disponibilité et de la structure du site source ; son résultat peut être incomplet ou devenir obsolète.

Les options `--delay` et `--timeout` règlent respectivement le délai entre les requêtes et le délai maximal d'attente. Utiliser les données et la collecte conformément aux conditions applicables du site source.

Ce dossier contient un script qui recupere les bateaux-ecoles en France et cree un tableau CSV.

Fichier final genere par defaut : `bateaux_ecoles_france.csv`

## 1) Installation (a faire une seule fois)

1. Ouvrir `Terminal` sur Mac.
2. Aller dans le dossier du projet :

```bash
cd /chemin/vers/le/dossier/BOAT
```

3. Autoriser les scripts shell :

```bash
chmod +x setup_scraping_env.sh run_scraping.sh
```

4. Lancer l'installation :

```bash
./setup_scraping_env.sh
```

Ce script va :
- creer un environnement virtuel `.venv`
- installer les packages necessaires (`requests`, `beautifulsoup4`)

## 2) Lancer le scraping (quand tu veux)

Toujours depuis le dossier du projet :

```bash
./run_scraping.sh
```

Le script peut prendre un peu de temps (il parcourt tous les departements).

## 3) Recuperer le resultat

Le tableau est ecrit ici :

`/chemin/vers/le/dossier/BOAT/bateaux_ecoles_france.csv`

Tu peux l'ouvrir avec Excel, Numbers ou Google Sheets.

## 4) Option: changer le nom du fichier de sortie

Exemple :

```bash
./run_scraping.sh -o mon_tableau.csv
```

## 5) Problemes frequents

- `Permission denied` :

```bash
chmod +x setup_scraping_env.sh run_scraping.sh
```

- `python3 not found` :
Installer Python 3 puis relancer `./setup_scraping_env.sh`.

- Pas de resultat / erreur reseau :
Verifier la connexion internet puis relancer `./run_scraping.sh`.
