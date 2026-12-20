"""
Génère et exécute les 3 notebooks du projet (sources versionnées en Python
plutôt qu'en JSON : diffs lisibles, revue de code possible).

    python ml/notebooks/build_notebooks.py           # génère + exécute
    python ml/notebooks/build_notebooks.py --no-run  # génère seulement

Les notebooks n'écrivent RIEN dans le registre de modèles : ils lisent,
réentraînent en mémoire et expliquent. La seule source de vérité des
modèles en production reste `python -m fraudml.train` (pipeline CT).
"""
from __future__ import annotations

import sys
from pathlib import Path

import nbformat as nbf

HERE = Path(__file__).resolve().parent

SETUP = """\
import sys, warnings
from pathlib import Path
ROOT = Path.cwd().resolve().parents[1]          # racine du dépôt (ml/notebooks → ..)
for p in (ROOT / "ml", ROOT):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
warnings.filterwarnings("ignore")

import numpy as np, pandas as pd, matplotlib.pyplot as plt
pd.set_option("display.max_columns", 40); pd.set_option("display.width", 160)
plt.rcParams.update({"figure.dpi": 110, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.prop_cycle": plt.cycler(color=["#0B7A86", "#D7263D", "#6AB2E7", "#1F9D5C", "#D98A0B"])})
GHOUBBET, ETOILE, LAGON, ACACIA, AMBRE = "#0B7A86", "#D7263D", "#6AB2E7", "#1F9D5C", "#D98A0B"
"""


def md(s: str):
    return nbf.v4.new_markdown_cell(s.strip())


def code(s: str):
    return nbf.v4.new_code_cell(s.strip())


# ============================================================================ 01
NB1 = [
    md("""
# 01 — Données : exploration, validation, versionnement

**Projet 5 : détection d'anomalies (fraude bancaire)** · Djib Express · M2 *Déploiement des modèles d'IA*
Binôme : **Abdoulrazak Houssein Mahamoud** & co-auteur·e

Ce notebook couvre la **première étape du pipeline MLOps** (cours *Intro to MLOps*, slides 12 et 28) :
*les données avant le modèle*. On y répond à trois questions :

1. **Que contiennent les données ?** Exploration du jeu Kaggle *Credit Card Fraud* (284 807 transactions européennes, 2013).
2. **Peut-on leur faire confiance ?** Tests de données automatiques, à la façon de Great Expectations.
3. **Peut-on reproduire l'expérience ?** Empreinte SHA-256 et manifeste, pour versionner les données comme le code (*version everything*).

On présente aussi le **jeu synthétique Djib Express** : des transactions mobile money en francs Djibouti (Fdj),
avec 12 scénarios de fraude étiquetés. Le jeu Kaggle sert de banc d'essai académique. Ses variables V1…V28 sont des
composantes ACP anonymisées, donc on ne peut pas en tirer de règle métier. Le jeu Djib sert au produit réel.
"""),
    code(SETUP),
    md("""
## 1. Chargement robuste

Le CSV fourni avec le sujet a deux pièges : le séparateur `;` et une colonne `Time` mal typée.
`build_kaggle_dataset()` les corrige, supprime les doublons exacts et écrit un **Parquet**
(lecture environ 20 fois plus rapide, types conservés). Si le Parquet existe déjà, il est relu tel quel.
"""),
    code("""
from fraudml.data import build_kaggle_dataset, data_version, FEATURES_KAGGLE
df = build_kaggle_dataset()
print(f"{len(df):,} transactions · {df.Class.sum():,} fraudes ({df.Class.mean():.3%}) · version des données {data_version()}")
df.head()
"""),
    md("""
## 2. Tests de données (*data validation*)

Avant tout entraînement, le pipeline vérifie le **schéma**, les **plages de valeurs**, l'absence de valeurs manquantes
et un **taux de fraude plausible**. Si un test critique échoue, la CI s'arrête : on n'entraîne jamais sur des données
corrompues. C'est le premier *quality gate* du cours.
"""),
    code("""
from fraudml.validation import validate_kaggle
rep = validate_kaggle(df)
print(rep.summary())
"""),
    md("""
## 3. Le déséquilibre : la difficulté centrale

Il y a **0,17 % de fraudes** : un modèle qui répond toujours « normal » obtient 99,83 % d'*accuracy*.
L'accuracy n'a donc aucun sens ici. On utilisera la **PR-AUC**, le **rappel à budget d'alertes fixé** et le **coût métier**.
"""),
    code("""
fig, ax = plt.subplots(1, 3, figsize=(14, 3.6))
df.Class.value_counts().rename({0: "normal", 1: "fraude"}).plot.bar(ax=ax[0], color=[GHOUBBET, ETOILE], rot=0)
ax[0].set_yscale("log"); ax[0].set_title("Effectifs (échelle log)")
for c, col, lab in ((0, GHOUBBET, "normal"), (1, ETOILE, "fraude")):
    ax[1].hist(np.log1p(df.loc[df.Class == c, "Amount"]), bins=60, alpha=.6, density=True, color=col, label=lab)
    ax[2].hist(df.loc[df.Class == c, "hour"], bins=24, alpha=.6, density=True, color=col, label=lab)
ax[1].set_title("log(1 + montant)"); ax[2].set_title("Heure de la journée"); ax[1].legend()
plt.tight_layout()
"""),
    md("""
**Lecture.**
* Les fraudes ne sont pas plus chères en moyenne. Le montant seul ne suffit pas.
* Elles sont **surreprésentées la nuit** (entre 1 h et 5 h), quand le trafic normal est au plus bas.
  On encode donc l'heure de façon **cyclique** (`hour_sin`, `hour_cos`) : 23 h et 1 h sont proches.
"""),
    code("""
# Quelles composantes séparent le mieux les classes ? (écart des médianes normalisé)
sep = ((df[df.Class == 1][FEATURES_KAGGLE].median() - df[df.Class == 0][FEATURES_KAGGLE].median()).abs()
       / df[FEATURES_KAGGLE].std()).sort_values(ascending=False)
top = sep.index[:6].tolist()
print("Variables les plus discriminantes :", top)
fig, axes = plt.subplots(1, 6, figsize=(16, 2.8))
for a, f in zip(axes, top):
    for c, col in ((0, GHOUBBET), (1, ETOILE)):
        a.hist(df.loc[df.Class == c, f].clip(-15, 15), bins=50, alpha=.55, density=True, color=col)
    a.set_title(f); a.set_yticks([])
plt.tight_layout()
"""),
    md("""
V14, V17, V12, V10… : les fraudes occupent les **queues** des distributions. C'est le principe de la détection
d'anomalies, et la raison pour laquelle un **Isolation Forest** convient : il isole en peu de coupures les points
situés loin de la masse.

## 4. Versionnement des données

Le manifeste enregistre l'empreinte du CSV brut et du Parquet. Chaque modèle du registre stocke cette empreinte
(`data_version`). Six mois plus tard, on sait donc exactement sur quelles données il a été entraîné.
En production, le même rôle est tenu par **DVC** (`ml/dvc.yaml`) avec un stockage distant.
"""),
    code("""
import json
print(json.dumps(json.loads((ROOT / "data/processed/manifest.json").read_text(encoding="utf-8")), indent=2, ensure_ascii=False)[:900])
"""),
    md("""
## 5. Le jeu Djib Express (mobile money, Fdj)

Les données réelles d'un portefeuille mobile ne sont pas publiques. On a donc écrit un **simulateur**
(`fraudml/synthetic.py`) : 1 500 clients, 60 jours, des habitudes individuelles (montant typique, contacts, heures),
et **220 campagnes de fraude** réparties en 12 scénarios documentés : SIM-swap, prise de contrôle de compte,
mules, *smurfing*, structuration sous les seuils, arnaque au virement, identité synthétique…
"""),
    code("""
dj = pd.read_parquet(ROOT / "data/synthetic/djib_transactions.parquet")
print(f"{len(dj):,} opérations · {dj.label.mean():.2%} frauduleuses · {dj.sender_id.nunique():,} émetteurs")
sc = dj[dj.label == 1].groupby("scenario").agg(operations=("tx_id", "size"), montant_median=("amount", "median"),
                                              nouvel_appareil=("new_device", "mean")).sort_values("operations", ascending=False)
sc.round(2)
"""),
    code("""
from fraudml.validation import validate_djib
print(validate_djib(dj).summary())
fig, ax = plt.subplots(figsize=(10, 3.4))
sc.operations.plot.barh(ax=ax, color=ETOILE); ax.invert_yaxis(); ax.set_title("Opérations frauduleuses par scénario")
plt.tight_layout()
"""),
    md("""
## À retenir

| Constat | Conséquence pour la suite |
|---|---|
| 0,17 % de fraudes | métriques PR-AUC et rappel à budget, pas d'accuracy |
| Fraudes dans les queues des V* | détecteurs d'anomalies (IF, OCSVM, LOF) pertinents |
| Fraudes plus fréquentes la nuit | heure encodée cycliquement |
| Données versionnées et validées | entraînement reproductible, CI bloquante |
| Variables Kaggle anonymisées | règles métier construites sur le jeu Djib |

➡️ Notebook **02** : les modèles non supervisés.
"""),
]

# ============================================================================ 02
NB2 = [
    md("""
# 02 — Modèles non supervisés : Isolation Forest, One-Class SVM, LOF

Exigence du sujet : **détecter les fraudes sans utiliser les étiquettes pour apprendre**.
Les étiquettes servent seulement à **évaluer** et à **choisir le seuil** sur la validation.

Corrections par rapport à la version précédente du projet :
* **pas de fuite** : le `RobustScaler` est ajusté sur le *train* seulement, et LOF est utilisé en mode `novelty=True`
  (l'ancien notebook l'évaluait sur les points mêmes qui servaient à l'ajuster) ;
* **seuil choisi par budget d'alertes** (« les analystes peuvent revoir 0,2 % des transactions »)
  au lieu d'un paramètre `contamination` arbitraire ;
* **plafond supervisé** (XGBoost) affiché uniquement pour situer les résultats.
"""),
    code(SETUP),
    code("""
from sklearn.preprocessing import RobustScaler
from sklearn.ensemble import IsolationForest
from sklearn.svm import OneClassSVM
from sklearn.linear_model import SGDOneClassSVM
from sklearn.kernel_approximation import Nystroem
from sklearn.pipeline import make_pipeline
from sklearn.neighbors import LocalOutlierFactor
from fraudml.config import load_params
from fraudml.data import build_kaggle_dataset, stratified_split, temporal_split, FEATURES_KAGGLE
from fraudml.evaluate import full_report, threshold_for_budget, metrics_at_threshold, robustness_test

P = load_params(); kp, seed = P["kaggle"], P["seed"]
df = build_kaggle_dataset()
tr, va, te = stratified_split(df, 0.7, 0.2, seed)
scaler = RobustScaler().fit(tr[FEATURES_KAGGLE])            # ajusté sur le TRAIN uniquement
Xtr, Xva, Xte = (scaler.transform(d[FEATURES_KAGGLE]) for d in (tr, va, te))
ytr, yva, yte = tr.Class.values, va.Class.values, te.Class.values
print(f"train {len(tr):,} · val {len(va):,} · test {len(te):,} — fraudes test : {yte.sum()}")
"""),
    md("""
## 1. Isolation Forest

**Idée.** On construit 300 arbres qui coupent l'espace au hasard. Un point *anormal* est isolé en **peu de coupures** :
son chemin moyen est court. Le score d'anomalie vaut `−score_samples` (plus il est grand, plus le point est anormal).
Le modèle est rapide, passe à l'échelle, ne suppose aucune distribution et ne demande pas de normalisation fine.
"""),
    code("""
ip = kp["isolation_forest"]
iso = IsolationForest(n_estimators=ip["n_estimators"], max_samples=ip["max_samples"], random_state=seed, n_jobs=-1).fit(Xtr)
S_val, S_te = {"if": -iso.score_samples(Xva)}, {"if": -iso.score_samples(Xte)}
"""),
    md("""
## 2. One-Class SVM (approximé)

Un OCSVM à noyau RBF exact coûte O(n²) : il serait inutilisable sur 200 000 lignes. On **approxime le noyau**
(Nystroem, 300 composantes) puis on résout un OCSVM linéaire par descente de gradient (`SGDOneClassSVM`).
Le résultat est proche, en quelques secondes. `nu = 1 %` borne la fraction de points traités comme atypiques.
"""),
    code("""
op = kp["ocsvm"]; rng = np.random.default_rng(seed)
idx = rng.choice(len(Xtr), size=op["fit_sample"], replace=False)
ocsvm = make_pipeline(Nystroem(gamma=op["gamma"], n_components=op["nystroem_components"], random_state=seed),
                      SGDOneClassSVM(nu=op["nu"], random_state=seed)).fit(Xtr[idx])
S_val["ocsvm"], S_te["ocsvm"] = -ocsvm.score_samples(Xva), -ocsvm.score_samples(Xte)
"""),
    md("""
## 3. Local Outlier Factor, mode *novelty*

LOF compare la densité locale d'un point à celle de ses 35 voisins. Avec `novelty=True`, on l'ajuste sur le passé
et on score des points **jamais vus**, comme en production.
"""),
    code("""
lp = kp["lof"]
idx = rng.choice(len(Xtr), size=lp["fit_sample"], replace=False)
lof = LocalOutlierFactor(n_neighbors=lp["n_neighbors"], novelty=True, n_jobs=-1).fit(Xtr[idx])
S_val["lof"], S_te["lof"] = -lof.score_samples(Xva), -lof.score_samples(Xte)

from xgboost import XGBClassifier      # plafond SUPERVISÉ, à titre de comparaison seulement
xgb = XGBClassifier(n_estimators=300, max_depth=4, learning_rate=0.08, subsample=0.8, eval_metric="aucpr",
                    scale_pos_weight=(ytr == 0).sum() / (ytr == 1).sum(), random_state=seed, n_jobs=-1).fit(Xtr, ytr)
S_val["xgb"], S_te["xgb"] = xgb.predict_proba(Xva)[:, 1], xgb.predict_proba(Xte)[:, 1]
"""),
    md("""
## 4. Évaluation adaptée au déséquilibre

* **ROC-AUC** : capacité à classer une fraude avant un normal. Elle est flatteuse quand les classes sont très déséquilibrées.
* **PR-AUC** : précision moyenne sur tous les rappels. C'est la métrique honnête ici ; le hasard vaut 0,0017.
* **Budget d'alertes** : on fixe le seuil sur la **validation** pour alerter sur *b* % des transactions,
  puis on mesure précision et rappel sur le **test**.
"""),
    code("""
budgets = kp["alert_budgets"]
R = {k: full_report(yva, S_val[k], yte, S_te[k], budgets, te.Amount.values) for k in S_te}
NAMES = {"if": "Isolation Forest", "ocsvm": "One-Class SVM", "lof": "LOF (novelty)", "xgb": "XGBoost (supervisé)"}
tab = pd.DataFrame({NAMES[k]: {"ROC-AUC": r["roc_auc"], "PR-AUC": r["pr_auc"],
                               "précision @0,2 %": r["budgets"]["0.002"]["precision"],
                               "rappel @0,2 %": r["budgets"]["0.002"]["recall"],
                               "rappel @1 %": r["budgets"]["0.01"]["recall"]} for k, r in R.items()}).T
tab.round(3)
"""),
    code("""
from sklearn.metrics import precision_recall_curve
fig, ax = plt.subplots(1, 2, figsize=(13, 4))
for k, col in zip(S_te, [GHOUBBET, LAGON, AMBRE, "#999"]):
    p, r, _ = precision_recall_curve(yte, S_te[k]); ax[0].plot(r, p, label=f"{NAMES[k]} ({R[k]['pr_auc']:.2f})", color=col)
    ax[1].plot([b * 100 for b in budgets], [R[k]["budgets"][str(b)]["recall"] for b in budgets], "o-", color=col, label=NAMES[k])
ax[0].set(xlabel="rappel", ylabel="précision", title="Courbes précision-rappel (test)"); ax[0].legend(fontsize=8)
ax[1].set(xlabel="budget d'alertes (% des transactions revues)", ylabel="rappel", title="Rappel selon le budget"); ax[1].legend(fontsize=8)
plt.tight_layout()
"""),
    md("""
**Lecture.**
* L'**Isolation Forest est le meilleur modèle non supervisé** (PR-AUC ≈ 0,28, soit 160 fois le hasard).
  En revoyant 1 % des transactions, il attrape environ 64 % des fraudes.
* L'OCSVM approché suit. LOF souffre de la haute dimension (31 variables) : la notion de « voisinage » s'y dilue.
* XGBoost (PR-AUC ≈ 0,76) montre ce qu'apporteraient des étiquettes. C'est l'argument pour le **ré-entraînement continu**
  (CT) : chaque dossier tranché par un analyste devient une étiquette.

## 5. Visualisation : où sont les anomalies ?
"""),
    code("""
from sklearn.decomposition import PCA
sub = np.r_[np.where(yte == 0)[0][:6000], np.where(yte == 1)[0]]
Z = PCA(2, random_state=seed).fit_transform(Xte[sub])
fig, ax = plt.subplots(1, 2, figsize=(13, 4.4))
ax[0].scatter(*Z[yte[sub] == 0].T, s=4, alpha=.3, color=GHOUBBET, label="normal")
ax[0].scatter(*Z[yte[sub] == 1].T, s=18, color=ETOILE, label="fraude"); ax[0].legend(); ax[0].set_title("Vraies étiquettes (ACP 2D)")
sc = ax[1].scatter(*Z.T, c=S_te["if"][sub], s=5, cmap="viridis"); plt.colorbar(sc, ax=ax[1]); ax[1].set_title("Score Isolation Forest")
for a in ax: a.set_xlim(np.percentile(Z[:, 0], [0.5, 99.9])); a.set_ylim(np.percentile(Z[:, 1], [0.5, 99.9]))
plt.tight_layout()
"""),
    md("""
## 6. Tests de modèle (cours, slide 29)

* **Robustesse** : on ajoute 1 % de bruit gaussien. Le classement des scores doit rester stable (Spearman proche de 1).
* **Dérive temporelle** : on réentraîne sur un split *chronologique* (le passé pour apprendre, le futur pour tester).
"""),
    code("""
rob = robustness_test(lambda X: -iso.score_samples(X), Xte, yte)
print(f"Robustesse : Spearman = {rob['spearman']:.4f} · baisse de PR-AUC = {rob['pr_auc_drop']:+.4f}")

ttr, tva, tte = temporal_split(df, 0.7, 0.2)
tsc = RobustScaler().fit(ttr[FEATURES_KAGGLE])
tiso = IsolationForest(n_estimators=ip["n_estimators"], max_samples=ip["max_samples"], random_state=seed, n_jobs=-1).fit(tsc.transform(ttr[FEATURES_KAGGLE]))
tr_ = full_report(tva.Class.values, -tiso.score_samples(tsc.transform(tva[FEATURES_KAGGLE])),
                  tte.Class.values, -tiso.score_samples(tsc.transform(tte[FEATURES_KAGGLE])), budgets)
print(f"PR-AUC split stratifié = {R['if']['pr_auc']:.3f}  →  split temporel = {tr_['pr_auc']:.3f}")
print("Taux de fraude par période :", {k: f"{d.Class.mean():.3%}" for k, d in (("train", ttr), ("val", tva), ("test", tte))})
"""),
    md("""
**Constat important (dérive de concept).** En split chronologique, la PR-AUC s'effondre. Le taux de fraude du
dernier jour est **deux fois plus faible** et les fraudes y ressemblent moins à celles du début. Le jeu ne couvre
que 48 heures : un modèle figé vieillit vite. Ce résultat justifie la partie MLOps du projet :
**surveillance de la dérive (PSI)**, **ré-entraînement planifié (CT)** et **agent de veille** qui ajoute des règles
quand une nouvelle technique apparaît.

➡️ Notebook **03** : du modèle au produit.
"""),
]

# ============================================================================ 03
NB3 = [
    md("""
# 03 — Pipeline MLOps : règles + ML, registre, ONNX, dérive, agent de veille

Ce notebook suit le parcours d'un modèle **jusqu'à la production** et le relie aux notions du cours :

| Étape | Notion du cours | Code |
|---|---|---|
| Features comportementales | *feature store* | `fraudml/features.py` |
| Règles déclaratives versionnées | *version everything* | `fraudml/rules/fraud_rules.yaml` |
| Score hybride et décision avant débit | IA à haut risque, humain dans la boucle | `fraudml/scoring.py` |
| Registre, *quality gates*, champion / challenger | *model registry*, CD | `fraudml/registry.py` |
| Export ONNX | empaquetage, portabilité | `fraudml/export_onnx.py` |
| PSI | *continuous monitoring* (CM) | `fraudml/monitoring.py` |
| Agent de veille, backtest | *continuous training* (CT) | `agent/` |
"""),
    code(SETUP),
    md("""
## 1. Le moteur de règles

Les règles sont du **YAML** relu par un mini-langage sûr : pas d'`eval`, seulement des opérateurs listés.
Chaque règle a un identifiant, une explication en français, un poids et une action minimale.
Les scores se combinent en **« OU bruité »** : `1 − Π(1 − sᵢ)`. Deux signaux faibles indépendants pèsent plus qu'un seul.
"""),
    code("""
from fraudml.rules import RuleEngine
engine = RuleEngine.default()
print(f"Version {engine.version} · {len(engine.rules)} règles")
pd.DataFrame([{"id": r.id, "catégorie": r.category, "poids": r.score, "action": r.action, "nom": r.name}
              for r in engine.rules]).head(21)
"""),
    code("""
# Un SIM-swap typique : SIM changée il y a 6 h, nouvel appareil, 95 % du solde vers un inconnu, à 2 h du matin
from fraudml.features import ML_FEATURES
f = {k: 0.0 for k in ML_FEATURES} | {"sim_swap_recent": 1, "new_device": 1, "new_recipient": 1, "amount_to_balance": 0.95,
                                     "out_sum_24h_share": 0.95, "amount": 120000, "night_unusual": 1, "recipient_age_days": 2,
                                     "account_age_days": 400, "description": "", "tx_type": "transfer", "history_len": 40}
score, action, hits = engine.evaluate(f)
print(f"score règles = {score:.3f} · action minimale = {action}")
for h in hits: print(f"  · {h.id:<26} {h.name}  (poids {h.score})")
"""),
    md("""
## 2. Score hybride sur la période de test

On reprend le **split chronologique 70 / 30** du pipeline d'entraînement et le **modèle en production** lu dans le registre.
Trois variantes sont comparées : règles seules, ML seul, hybride.
Garde-fou : **le ML seul ne peut jamais geler l'argent**. Sans règle explicable, la décision est au plus *revue*.
"""),
    code("""
from fraudml import registry
from fraudml.config import load_params
from fraudml.scoring import FraudScorer
P = load_params()
model = registry.load("djib-behavior")
meta = registry.describe("djib-behavior")
print(f"Production : djib-behavior {meta['version']} · données {meta['data_version']} · règles {meta.get('rules_version')}")

feats = pd.read_parquet(ROOT / "data/synthetic/_features.parquet")
feats = feats[feats.tx_type.isin(["transfer", "withdrawal"])].sort_values("timestamp").reset_index(drop=True)
cut = int(len(feats) * 0.7); tr, te = feats.iloc[:cut], feats.iloc[cut:]
res = FraudScorer(engine, model, P["decision"]).score_frame(te)
rules_only = FraudScorer(engine, None, P["decision"]).score_frame(te, use_ml=False)
y = te.label.values
print(f"Test : {len(te):,} opérations, {y.sum()} fraudes")
"""),
    code("""
from fraudml.evaluate import metrics_at_threshold, ranking_metrics
ml_flag = res.ml_score.values >= model.pct_to_risk(np.array([1 - P["djib"]["operating_budget"]]))[0]
rows = {}
for name, flag, s in (("Règles seules", rules_only.decision != "allow", rules_only.score),
                      ("ML seul (IF)", pd.Series(ml_flag), res.ml_score),
                      ("Hybride", res.decision != "allow", res.score)):
    m = metrics_at_threshold(y, np.asarray(flag, float), 0.5, te.amount.values) | ranking_metrics(y, s.values)
    rows[name] = {"précision": m["precision"], "rappel": m["recall"], "taux d'alerte": m["alert_rate"],
                  "PR-AUC": m["pr_auc"], "fraude manquée (Fdj)": m["missed_fraud_amount"]}
pd.DataFrame(rows).T.round(3)
"""),
    code("""
per = te.assign(regles=(rules_only.decision != "allow").values, ml=ml_flag, hybride=(res.decision != "allow").values)
by_sc = per[per.label == 1].groupby("scenario")[["regles", "ml", "hybride"]].mean().sort_values("hybride")
by_sc.plot.barh(figsize=(10, 4.6), color=[AMBRE, LAGON, GHOUBBET], width=.8)
plt.title("Rappel par scénario de fraude"); plt.xlabel("part des fraudes détectées"); plt.tight_layout()
print(res.decision.value_counts().to_dict(),
      f"· clients légitimes gelés : {((res.decision.isin(['hold','block'])) & (y == 0)).mean():.2%}")
"""),
    md("""
**Lecture.** Les deux approches se complètent :
* les règles dominent les schémas connus et explicables (SIM-swap, arnaque au virement, retrait d'espèces) ;
* le ML rattrape ce qui n'a pas de règle mais sort des habitudes (smurfing, identités synthétiques) ;
* l'hybride atteint le meilleur rappel (environ 86 %) **et** gèle moins de 1 % des clients légitimes, le *quality gate* produit.

## 3. Registre de modèles et promotion

Chaque entraînement enregistre une version avec ses **métriques**, ses **hyperparamètres**, l'**empreinte des données**,
le **commit git** et une **fiche modèle**. Une version n'est promue en production que si les *quality gates* passent
**et** qu'elle bat le champion en place (*champion / challenger*). Sinon, elle reste en *staging*.
On peut revenir en arrière en une commande : `python -m fraudml.registry rollback djib-behavior`.
"""),
    code("""
idx = registry.load_index()
pd.DataFrame([{"modèle": n, "version": v["version"], "stage": v.get("stage"), "créé": v.get("created_at", "")[:16],
               **{k: round(x, 3) for k, x in v.get("metrics", {}).items() if isinstance(x, float)}}
              for n, e in idx["models"].items() for v in e["versions"]]).fillna("")
"""),
    md("""
## 4. Export ONNX : un modèle portable

Le pipeline `RobustScaler + IsolationForest` du benchmark Kaggle est exporté en **ONNX**. Le service FastAPI le sert
avec `onnxruntime`, sans scikit-learn. Le test de **parité** vérifie que les deux runtimes donnent les mêmes scores.
"""),
    code("""
import onnxruntime as ort
from fraudml.data import build_kaggle_dataset, FEATURES_KAGGLE
kag = registry.load("kaggle-isoforest")
Xs = build_kaggle_dataset()[FEATURES_KAGGLE].sample(2000, random_state=0).values
sess = ort.InferenceSession(str(ROOT / "ml/registry/kaggle-isoforest/model.onnx"), providers=["CPUExecutionProvider"])
onnx_scores = np.asarray(sess.run(None, {sess.get_inputs()[0].name: Xs.astype(np.float32)})[1]).ravel()
diff = np.abs(onnx_scores - kag.estimator.decision_function(Xs)).max()
print(f"Écart maximal sklearn ↔ ONNX : {diff:.2e} → parité {'OK' if diff < 1e-3 else 'KO'}")
"""),
    md("""
## 5. Surveillance de la dérive : le PSI

Le **Population Stability Index** compare la distribution d'une feature en production à celle de l'entraînement :
moins de 0,10, stable ; entre 0,10 et 0,25, à surveiller ; au-delà de 0,25, alerte et ré-entraînement à envisager.
"""),
    code("""
from fraudml.monitoring import drift_report
rep = drift_report(tr, te, ML_FEATURES)
d = pd.DataFrame(rep["features"]).head(8)
fig, ax = plt.subplots(figsize=(9, 3.4))
ax.barh(d.feature, d.psi, color=[ETOILE if s == "alert" else AMBRE if s == "warning" else ACACIA for s in d.status])
ax.axvline(.10, ls="--", c="#999"); ax.axvline(.25, ls="--", c=ETOILE); ax.invert_yaxis(); ax.set_title("PSI train → test (8 plus fortes)")
plt.tight_layout(); print("Statut global :", rep["overall"])
"""),
    md("""
**Interprétation honnête.** L'alerte sur `history_len_log` est un **artefact de démarrage**. Au début de la simulation,
personne n'a d'historique ; au jour 40, tout le monde en a. Ce n'est pas une dérive du comportement, mais un biais
de la fenêtre d'observation. Le PSI signale ; un humain qualifie. C'est pour cela que le monitoring déclenche
une **alerte**, pas un ré-entraînement automatique aveugle.

## 6. L'agent de veille et la boucle de ré-entraînement

L'agent (`python -m agent run`) lit des flux de cybersécurité (RSS), extrait la technique de fraude avec **Claude**
(sortie JSON contrainte par un schéma), ou avec un analyseur heuristique hors ligne, puis **propose une règle** dans
le même DSL. Avant qu'un humain la voie, la règle est **rejouée sur tout l'historique** : combien de clients honnêtes
dérangés, combien de fraudes en plus ? Ci-dessous, l'analyse hors ligne du flux de démonstration (sans appel payant).
"""),
    code("""
from agent.sources import fetch, select
from agent.analyst import HeuristicAnalyst
from agent.backtest import backtest
items = select(fetch(offline=True), known=set(), limit=15)
print(f"{len(items)} articles pertinents retenus sur le flux de démonstration")
rows = []
for art in items:
    a = HeuristicAnalyst().analyse(art)
    if not a.rule: continue
    bt = backtest(a.rule)
    rows.append({"technique": a.technique, "catégorie": a.category, "FP / 10 000": round(bt["fp_rate"] * 1e4, 1),
                 "fraudes touchées": bt["hits_fraud"], "nouvelles détections": bt["new_catches"], "publiable": bt["safe"]})
pd.DataFrame(rows)
"""),
    md("""
**Lecture.**
* Une règle qui dérange trop de clients honnêtes (plus de 0,2 %) est marquée **non publiable**. Elle ne peut être publiée
  qu'avec une décision explicite de l'analyste (« Publier malgré le garde-fou »).
* Une technique **sans exemple dans les données** (rappel nul, par exemple un logiciel malveillant) déclenche une
  **demande de ré-entraînement**. Le workflow GitHub `ct.yml` régénère alors les données avec un nouveau scénario,
  réentraîne, applique les *quality gates* et ouvre une *pull request* : le modèle arrive en **staging**, jamais
  directement en production.
* Une fois la règle approuvée, la version des règles change. Le site, l'app Flutter et le service FastAPI la prennent
  en compte en moins de 30 secondes, **sans redéploiement**.

## Conclusion

Le livrable n'est pas « un modèle », mais **un système** :
données validées et versionnées → modèles non supervisés évalués honnêtement → règles explicables →
décision **avant** le débit avec un humain dans la boucle → registre et promotion contrôlée → surveillance →
veille automatisée qui fait évoluer règles et modèles. C'est le cycle CI / CD / CT / CM du cours, appliqué de bout en bout.
"""),
]


def build(run: bool = True) -> None:
    from nbconvert.preprocessors import ExecutePreprocessor
    for name, cells in (("01_donnees_exploration.ipynb", NB1), ("02_modeles_non_supervises.ipynb", NB2),
                        ("03_pipeline_mlops.ipynb", NB3)):
        nb = nbf.v4.new_notebook(cells=cells, metadata={
            "kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
            "language_info": {"name": "python"}})
        if run:
            print("exécution de", name, "…", flush=True)
            ExecutePreprocessor(timeout=1800, kernel_name="python3").preprocess(nb, {"metadata": {"path": str(HERE)}})
        nbf.write(nb, HERE / name)
        print("écrit", HERE / name)


if __name__ == "__main__":
    build(run="--no-run" not in sys.argv)
