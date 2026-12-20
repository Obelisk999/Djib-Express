# 01 — Audit de l'existant (version d'avril 2026)

Le projet de départ (archive `PROJET TP.zip`) contient :

| Élément | Contenu | Verdict |
|---|---|---|
| `projet5_detection_anomalies.ipynb` | EDA, Isolation Forest, LOF, PCA, profils | Bonne base pédagogique, mais erreurs méthodologiques |
| `app.py` (Streamlit, ~2 000 lignes) | Démo interactive des deux modèles | Monolithique, recalcule tout à chaque clic |
| `Djib Expresse/` (Django) | Portefeuille mobile money : transferts, dépôts, retraits, admin | Fonctionnel mais risqué en production |
| `generate_rapport.py`, `generate_pptx.py` | Génération DOCX / PPTX | Rapport de 10 Mo, hors format (sujet : PDF 4–7 pages) |

## 1. Ce qui fonctionnait bien
- Le jeu de données Kaggle (284 807 transactions, 492 fraudes, 0,17 %) est correctement chargé malgré le séparateur `;`.
- Le split 70/20/10 stratifié est présent dans la 2ᵉ partie du notebook.
- Isolation Forest donne un ROC-AUC d'environ 0,95 : il sépare bien les classes, même si le seuil retenu est mauvais.
- Le site Django a un vrai parcours métier : identifiant `DjibXXXXX`, wallets locaux (Waafi, Saba, CAC, D-Money), validation des dépôts par l'admin.
- Il contient déjà sept règles heuristiques (z-score, fréquence, smurfing, vidage de compte…).

## 2. Défauts critiques identifiés

### 2.1 Machine learning
1. **LOF évalué avec une fuite de données.** Le sous-échantillon d'entraînement contient *toutes* les fraudes (344/5 344 = 6,4 %), alors que la réalité est à 0,17 %. Le modèle prédit ensuite 94 % de la validation comme anomalie (précision 0,00, rappel 1,00). Les résultats ne sont pas exploitables.
2. **`contamination` fixé avec les labels.** Le taux de fraude réel est injecté dans un modèle censé être non supervisé. C'est une fuite d'information, et ce seuil n'est pas optimal (F1 = 0,25).
3. **Scaler ajusté sur tout le dataset avant le split**, ce qui fait fuir les statistiques du test.
4. **Doublons non traités** : le dataset Kaggle contient 1 081 lignes dupliquées.
5. **Métriques mal choisies** : l'*accuracy* à 1,00 n'a aucun sens avec un déséquilibre de 1/578. Il faut la PR-AUC et le rappel pour un budget d'alertes donné.
6. **Le sujet exige OCSVM *ou* LOF, mais les deux auraient dû être comparés proprement.** One-Class SVM est absent.
7. **Aucun lien entre le modèle Kaggle et l'application.** Le site n'utilise pas le modèle : les variables V1 à V28 (issues d'une PCA anonymisée) n'existent pas dans un portefeuille mobile.

### 2.2 Application Django
1. **Le score de fraude est calculé *après* le débit.** `transfer()` débite l'expéditeur et crédite le destinataire, *puis* appelle `check_and_flag_anomaly`. L'argent est déjà parti quand la fraude est détectée.
2. **Blocage automatique du compte dès un score ≥ 0,70**, sans revue humaine. Les faux positifs bloquent donc des clients légitimes : c'est un risque d'*accès aux services essentiels*, cas d'IA à haut risque (slide 34).
3. **Conditions de concurrence (race conditions) :** le solde est lu puis écrit sans `select_for_update`, ce qui permet une double dépense.
4. **Secrets en clair** : `SECRET_KEY` et mot de passe admin dans `start.bat`, plus `DEBUG=True` et `ALLOWED_HOSTS=['*']`.
5. **Aucun test** : `tests.py` est vide dans chaque application.
6. **Aucun versionnement** des règles ou des modèles, et aucune traçabilité (« quelle règle a bloqué ce client, et dans quelle version ? »).
7. **Pas d'API** : impossible de brancher une application mobile.
8. **Pas de suivi des appareils et connexions**, donc aucune détection de prise de contrôle de compte (*account takeover*).
9. Fichiers parasites (`__pycache__`, `staticfiles`, `server.log`, une archive ZIP de 71 Mo imbriquée).

### 2.3 Processus (au regard du cours MLOps)
| Mauvaise pratique (slide 5) | Constat dans le projet |
|---|---|
| Travail manuel répétitif | Les figures sont régénérées à la main, et le rapport aussi |
| Suivi d'expériences désordonné | Deux versions contradictoires des résultats dans le même notebook |
| Données, modèles et code non versionnés | Pas de git, pas de hash des données, pas de registre |
| Pas de tests ni de revue de code | Aucun test |
| Focalisation sur une seule métrique | ROC-AUC mis en avant alors que la précision est de 0,26 |

**Conclusion :** le projet s'arrêtait à l'étape *Deployment = ?????* de CRISP-DM (slide 6). La refonte le fait passer de « ça marchait dans Jupyter » à un **système MLOps de bout en bout**.
