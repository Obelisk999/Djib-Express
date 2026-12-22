#!/bin/sh
# Démarrage du site sur Render (image infra/docker/Dockerfile.backend, lancé depuis /app/backend).
# La base SQLite vit dans /tmp (SQLITE_PATH) : elle est recréée et repeuplée à chaque redéploiement.
# Les mots de passe de démo viennent de DJIB_ADMIN_PASSWORD et DJIB_DEMO_PASSWORD (variables Render).
set -e
python manage.py migrate --noinput
python manage.py seed_demo
python manage.py seed_fraudsters
# Un seul processus (instance gratuite, 512 Mo) avec des threads : le modèle n'est chargé qu'une fois.
exec gunicorn djib_express.wsgi -b "0.0.0.0:${PORT:-8000}" -w 1 --threads 4 --timeout 120
