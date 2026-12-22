# Cluster HDFS et serveur MLflow

Ce dossier lance un petit cluster Hadoop HDFS dans Docker : 1 NameNode et 2 DataNodes. Il y dépose les données
et les modèles du projet, puis y fait tourner une tâche de scoring qui lit et écrit sur le cluster. Un serveur
MLflow est disponible dans le même réseau.

HDFS n'est pas au programme des séances 1 à 6. Nous l'avons ajouté pour montrer où vivraient les données d'un
opérateur mobile money qui dépasse la taille d'un disque. DVC reste la référence des versions : HDFS en est une
copie distribuée et contrôlée.

## Rôles

| Service | Rôle |
|---|---|
| `namenode` | Garde l'arborescence et la carte des blocs (métadonnées), pas les données. Interface : http://localhost:9870 |
| `datanode1`, `datanode2` | Stockent les blocs de 128 Mo. Avec une réplication 2, chaque bloc existe sur les deux nœuds : la perte d'un nœud ne perd rien |
| `hdfs-load` | Tâche ponctuelle : dépose les données et les modèles, puis compare le SHA-256 de chaque fichier relu depuis HDFS à l'original et aux manifestes d'entraînement |
| `mlflow` | Serveur de suivi MLflow sur http://localhost:5000 (profil `mlflow`) |

## Commandes

```bash
# 1. Démarrer le cluster (≈ 30 s)
docker compose -f infra/hdfs/docker-compose.hdfs.yml up -d

# 2. Charger les données et les modèles, avec vérification des empreintes
docker compose -f infra/hdfs/docker-compose.hdfs.yml --profile jobs run --rm hdfs-load

# 3. Tâche de scoring par lot sur les données du cluster (depuis ml/)
cd ml && python -m fraudml.hdfs_io ls /djib
cd ml && python -m fraudml.hdfs_io batch

# 4. Serveur MLflow (facultatif)
docker compose -f infra/hdfs/docker-compose.hdfs.yml --profile mlflow up -d mlflow

# Arrêter (les blocs sont effacés par « down » ; « stop » les garde)
docker compose -f infra/hdfs/docker-compose.hdfs.yml down
```

Sous Git Bash, préfixez la commande 3 de `MSYS_NO_PATHCONV=1`. Sans cela, `/djib` est converti en chemin Windows.

## Arborescence dans HDFS

```
/djib/raw/creditcard.csv                       données brutes Kaggle (2 blocs, réplication 2)
/djib/processed/creditcard.parquet             données préparées
/djib/synthetic/djib_transactions.parquet      transactions Djib (synthétiques)
/djib/models/<modèle>/<v1|v2|v3>/              artefacts du registre + model cards
/djib/models/registry.json                     index du registre (stages, historique)
/djib/reports/                                 manifestes et métriques d'entraînement
/djib/scores/<run>/                            sorties de la tâche de scoring (Parquet + résumé JSON)
```

## Ce qui a été vérifié sur le poste de développement (22/12/2026)

- Le cluster a démarré avec 2 DataNodes vivants.
- `hdfs-load` a vérifié **26 fichiers identiques, 0 en échec**. Les trois jeux de données ont le même SHA-256 que
  dans les manifestes d'entraînement.
- `fsck` : `HEALTHY`, 27 blocs, réplication moyenne 2,0, aucun bloc sous-répliqué ni corrompu.
- La tâche `batch` a lu les transactions **depuis HDFS** et noté 23 289 opérations avec le modèle en production
  (djib-behavior v2). Elle a retrouvé la PR-AUC de l'entraînement : **0,8242**, à moins de 10⁻³. Les scores sont
  réécrits dans `/djib/scores/`.
- `model.joblib` a le même SHA-256 en v1, v2 et v3 de djib-behavior : le réentraînement à l'identique produit le
  même artefact, octet pour octet.
- Le serveur MLflow (profil `mlflow`) a démarré : un run envoyé depuis l'hôte avec
  `MLFLOW_TRACKING_URI=http://localhost:5000` y est enregistré puis relu. Les runs de référence restent dans
  `ml/mlflow.db` ; il suffit de pointer `MLFLOW_TRACKING_URI` vers le serveur pour les partager.

## Limites

- Les blocs vivent dans les conteneurs : `down` efface le cluster. C'est voulu pour une démonstration ; en
  production, on monterait des volumes persistants sur chaque DataNode.
- Un seul NameNode : pas de haute disponibilité (il faudrait un NameNode standby et des JournalNodes).
- Le calcul tourne sur la machine hôte et lit HDFS par WebHDFS. Un vrai traitement distribué (Spark, YARN)
  n'est pas mis en place.
