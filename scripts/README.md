# Scripts de lancement (PC avec Docker et Flutter)

Ces scripts servent à vérifier sur un autre PC ce qui n'a pas pu l'être sur le poste de développement :
la pile Docker complète, puis l'application Flutter (analyse, tests, exécution).
Chaque script existe en deux versions : `.ps1` pour Windows (PowerShell) et `.sh` pour Linux, macOS ou Git Bash.

## En une commande

Windows (PowerShell, à la racine du dépôt) :

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run_all.ps1
```

Linux / macOS :

```bash
chmod +x scripts/*.sh && ./scripts/run_all.sh
```

`run_all` enchaîne : vérification des outils, pile Docker, préparation et tests Flutter, puis ouverture
de l'app Flutter dans Chrome. Les étapes peuvent aussi être lancées une par une.

## Étape par étape

| Script | Rôle |
|---|---|
| `check_env` | Vérifie Git, Docker (et que le moteur tourne), `docker compose`, Python, Flutter et `flutter doctor`, et repère les ports 8000/8001 déjà pris. |
| `docker_up` | Crée `.env` s'il manque (secrets aléatoires), construit et démarre Postgres, le site, le service de scoring et l'agent, attend qu'ils répondent, remplit la démo, puis lance des vérifications de fumée. |
| `flutter_setup` | Génère `android/` et `web/` (le dépôt ne contient que le code), autorise Internet et l'API en http sur Android, puis `flutter pub get`, `flutter analyze`, `flutter test`. |
| `flutter_run` | Lance l'app branchée sur l'API Docker : `web`, `emulator`, `device` (téléphone en USB) ou `apk`. |
| `python_check` | Hors Docker : `.venv`, installation, tests Python et Django, `ruff`. Avec `-Train` / `--train` : données et entraînement (MLflow). Avec `-MlflowUi` / `--mlflow` : interface MLflow sur le port 5001. |

Options utiles :

```powershell
.\scripts\docker_up.ps1 -Reset        # base de démo neuve
.\scripts\docker_up.ps1 -Logs         # journaux en direct
.\scripts\docker_up.ps1 -Down         # arrêt (les données restent dans les volumes)
.\scripts\flutter_run.ps1 emulator    # API vue de l'émulateur : http://10.0.2.2:8000
.\scripts\flutter_run.ps1 device -Ip 192.168.1.20
```

## Adresses et comptes

| Service | Adresse |
|---|---|
| Site et Centre de Contrôle | http://localhost:8000 |
| Service de scoring (OpenAPI) | http://localhost:8001/docs |
| App Flutter (version web) | http://localhost:5000 |
| Interface MLflow | http://localhost:5001 |

| Rôle | E-mail | Mot de passe |
|---|---|---|
| Client | `demo@djibexpress.dj` | `Demo-Djib-2026` |
| Administrateur | `admin@djibexpress.dj` | `Admin2024!` |

## À savoir

* **`.env` généré** : `DJANGO_DEBUG=false`, comme en production, mais `DJANGO_SECURE_COOKIES=false` parce que la démo
  tourne en http. Derrière un vrai HTTPS, remettez `true`. Le fichier n'est jamais commité.
* **Téléphone sur le wifi** : le script ajoute l'IP du PC aux hôtes autorisés. Si le téléphone n'atteint pas
  `http://IP-du-PC:8000`, autorisez le port 8000 dans le pare-feu de Windows.
* **Sans le CSV Kaggle** : Docker et l'app fonctionnent, car les modèles entraînés sont dans `ml/registry/`. Seul
  le réentraînement (`-Train`) demande `data/raw/creditcard.csv` (voir `data/raw/README.md`). Le remote DVC du poste
  de développement est local : `dvc pull` ne marchera pas ailleurs.
* **Analyse par Claude dans l'agent** : facultative. Sans `ANTHROPIC_API_KEY` dans `.env`, l'agent utilise son
  analyseur heuristique.
* **Premier lancement** : la construction des images Docker et `flutter pub get` prennent plusieurs minutes.
