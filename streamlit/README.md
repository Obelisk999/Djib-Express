# Application Streamlit d'analyse (projet d'origine)

C'est l'application `app.py` du projet TP. Elle garde ses 6 onglets (Exploration, Modèles, Résultats, Analyse,
Comparaison, Guide du projet) et son thème brun et or. Elle sert de laboratoire d'exploration sur le jeu
Kaggle `creditcard.csv`. Le séparateur est `;`, comme dans le fichier fourni.

```bash
pip install -r streamlit/requirements.txt
streamlit run streamlit/app.py
```

## Corrections de méthode apportées (cours de déploiement)

| Avant | Problème | Maintenant |
|---|---|---|
| `y = y[:len(X)]` après `dropna()` | Étiquettes décalées dès qu'une ligne du milieu est supprimée | Masque commun à `X` et `y` |
| `StandardScaler().fit_transform(X)` sur tout le jeu, puis découpage | Les statistiques du test fuient dans l'apprentissage | Découpage d'abord, scaler ajusté sur le train seulement |
| Contamination de l'Isolation Forest = proportion de fraudes du train | Les étiquettes servent à régler un modèle « non supervisé » | Contamination = valeur du curseur |
| Métriques IF sur tout le jeu (train compris) | Score optimiste | Métriques sur le jeu de test, jamais vu |
| LOF sur un échantillon aléatoire, IF sur tout le jeu | Comparaison inéquitable | LOF `novelty=True` appris sur le train, évalué sur le même test |
| ROC-AUC sur la prédiction 0/1 | Perte de l'information de classement | ROC-AUC sur le score continu |
| — | — | One-Class SVM en option (troisième méthode du cours) |

Le modèle mis en production (`ml/`, package `fraudml`) suit le même protocole. Il est versionné dans le
registre, servi par FastAPI et branché sur le site Django.
