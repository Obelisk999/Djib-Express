# Données brutes (non versionnées dans git)

Placez ici `creditcard.csv`, le jeu [Credit Card Fraud Detection (Kaggle)](https://www.kaggle.com/datasets/mlg-ulb/creditcardfraud) tel que fourni dans le projet (séparateur `;`).

Pour vérifier que vous avez **exactement** la même version que celle utilisée pour entraîner les modèles, comparez l'empreinte de votre fichier à celle du manifeste :

```bash
python -c "from fraudml.data import file_sha256; print(file_sha256('data/raw/creditcard.csv'))"
# à comparer avec "raw_sha256" dans data/processed/manifest.json
```

Puis reconstruisez le Parquet versionné : `cd ml && python -m fraudml.data`.
