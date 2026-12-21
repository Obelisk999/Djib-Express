# 04 — Règles de détection des fraudes

Le moteur de règles complète le modèle non supervisé. Il couvre les schémas **connus et explicables**, ceux qu'un
analyste, un régulateur ou un client doit pouvoir comprendre. Le fichier source est
[`ml/fraudml/rules/fraud_rules.yaml`](../ml/fraudml/rules/fraud_rules.yaml), version `2026.12.20-1`.

## Principes de robustesse

1. **Déclaratif et versionné.** Les règles sont des données, pas du code. Chaque modification produit une nouvelle
   version (`AAAA.MM.JJ-n`) stockée en base avec son auteur et son motif. Un retour arrière se fait en un clic.
2. **Langage sûr.** Le DSL n'accepte que des opérateurs listés (`==`, `!=`, `>`, `>=`, `<`, `<=`, `between`, `in`, `contains_any`)
   combinés par `all` / `any`, avec une profondeur limitée à 6 niveaux. Aucun `eval` : une règle proposée par l'agent IA
   ne peut pas exécuter de code.
3. **Combinaison en « OU bruité ».** `score = 1 − Π(1 − sᵢ)`. Les signaux faibles (part des fonds envoyée en 24 h,
   montant hors profil) ne déclenchent rien seuls, mais renforcent les autres.
4. **Action minimale par règle.** `flag` (signal), `review` (revue a posteriori), `hold` (fonds réservés **avant**
   débit), `block` (refus). Seule la liste de surveillance, alimentée par des fraudes *confirmées par un humain*, bloque.
5. **Seuils relatifs au client.** Les montants sont jugés par rapport à l'historique du client (z-score robuste
   médiane / MAD, part du solde) plutôt qu'en valeur absolue : 50 000 Fdj n'a pas le même sens pour tout le monde.
6. **Garde-fou ML.** Le modèle comportemental peut faire monter un score jusqu'à *revue*, jamais jusqu'au gel :
   on ne gèle pas l'argent d'un client sans raison lisible.
7. **Testées.** Chaque règle a un test unitaire (`ml/tests/test_rules.py`) qui vérifie qu'elle se déclenche sur
   son scénario et pas sur un client normal. Le CI exécute aussi un backtest sur l'historique étiqueté.

## Les 21 règles en production

| ID | Nom | Catégorie | Poids | Action | Description |
|---|---|---|---|---|---|
| `R01_BURST_10MIN` | Rafale de transferts | velocity | 0.55 | hold | ≥ 5 transferts en 10 minutes : comportement d'automate ou de compte compromis. |
| `R02_HIGH_FREQ_1H` | Fréquence horaire anormale | velocity | 0.4 | review | ≥ 8 transferts sortants dans l'heure. |
| `R03_DAILY_SHARE` | Part des fonds envoyée en 24 h | velocity | 0.25 | flag | Plus de 90 % des fonds disponibles envoyés en 24 h, avec au moins 3 opérations (signal faible : renforce les autres). |
| `R04_AMOUNT_OUTLIER` | Montant hors profil | amount | 0.3 | flag | Montant à plus de 10 écarts robustes (MAD) de la médiane du client (historique ≥ 5). Signal faible seul : un achat exceptionnel légitime existe ; combiné au ML ou à une autre règle il déclenche une revue. |
| `R05_ACCOUNT_DRAIN` | Vidage du compte | amount | 0.45 | review | Un seul transfert de plus de 90 % du solde vers un destinataire jamais payé. |
| `R06_STRUCTURING` | Structuring sous le seuil de déclaration | aml | 0.6 | hold | Montant entre 85 000 et 99 999 Fdj alors qu'un autre montant de cette tranche a déjà été envoyé dans les 24 h (contournement du seuil de 100 000). |
| `R07_SMURFING` | Smurfing (montants identiques répétés) | aml | 0.55 | hold | ≥ 3 transferts précédents du même montant (±5 %) dans l'heure, montant ≥ 5 000 Fdj. |
| `R08_FAN_OUT` | Distribution vers de nouveaux comptes (fan-out) | network | 0.5 | hold | ≥ 3 destinataires distincts en 1 h, dont le destinataire courant jamais payé. |
| `R09_FAN_IN_MULE` | Compte collecteur (fan-in) | network | 0.55 | hold | Le destinataire a reçu de ≥ 4 expéditeurs différents dans l'heure : compte mule probable. |
| `R10_PASS_THROUGH` | Transit rapide des fonds (mule) | network | 0.5 | hold | ≥ 80 % de l'argent reçu dans les 2 dernières heures est renvoyé aussitôt vers un destinataire jamais payé. |
| `R11_ROUND_TRIP` | Aller-retour (round-tripping) | aml | 0.4 | review | Le destinataire a envoyé de l'argent à l'expéditeur dans les 24 h (circuit fermé). |
| `R12_YOUNG_RECEIVER` | Destinataire très récent et montant élevé | network | 0.4 | review | Destinataire créé il y a moins de 3 jours et montant ≥ 50 000 Fdj. |
| `R13_WATCHLIST` | Destinataire sur liste de surveillance | network | 0.9 | block | Le destinataire a déjà été confirmé frauduleux par un administrateur. |
| `R14_ATO_SIGNALS` | Prise de contrôle de compte (ATO) | account_takeover | 0.75 | hold | Nouvel appareil + identifiants modifiés < 24 h (ou ≥ 3 échecs de connexion) + transfert vers un nouveau destinataire. |
| `R15_SIM_SWAP` | SIM-swap récent | account_takeover | 0.8 | hold | Changement de carte SIM signalé par l'opérateur il y a moins de 72 h, puis transfert. |
| `R16_CREDENTIAL_STUFFING` | Échecs de connexion en série | account_takeover | 0.45 | review | ≥ 5 échecs de connexion dans l'heure précédant l'opération. |
| `R17_DEVICE_FARM` | Ferme d'appareils / identités synthétiques | identity | 0.55 | hold | L'appareil est utilisé par ≥ 3 comptes différents. |
| `R18_SCAM_KEYWORDS` | Arnaque au virement (mots-clés) | social_engineering | 0.5 | hold | Motif contenant des mots typiques d'arnaques (investissement, lot gagnant, douane, code OTP…) vers un nouveau destinataire. |
| `R19_NIGHT_NEW_ACCOUNT` | Nuit inhabituelle + compte récent | behaviour | 0.35 | review | Opération entre 0 h et 5 h pour un client qui n'opère jamais la nuit, sur un compte de moins de 30 jours ou un nouvel appareil. |
| `R20_CASH_OUT` | Retrait éclair après dépôt | aml | 0.55 | hold | Retrait de ≥ 90 % des fonds reçus dans les 2 h, montant ≥ 50 000 Fdj (encaissement de fonds volés). |
| `R21_FOREIGN_IP_NEW_DEVICE` | Connexion étrangère sur nouvel appareil | account_takeover | 0.5 | hold | IP hors Djibouti, nouvel appareil et montant ≥ 20 000 Fdj. |

## Décision finale

```
risque = 1 − (1 − score_règles) × (1 − 0,5 × score_ML)

allow  < 0,50 ≤ review < 0,70 ≤ hold < 0,90 ≤ block
décision = max(décision par seuil, action minimale des règles déclenchées)
```

Les seuils sont dans `ml/params.yaml` (`decision`). Ils ont été calibrés sur la période d'entraînement pour que
**moins de 1 % des clients légitimes** voient leur argent réservé. C'est un *quality gate* du pipeline.

## Résultats (période de test chronologique, 23 289 opérations)

| Approche | Précision | Rappel | PR-AUC |
|---|---|---|---|
| Règles seules | 0,71 | 0,81 | 0,76 |
| Isolation Forest seul | 0,49 | 0,77 | 0,72 |
| **Hybride** | 0,41 | **0,86** | **0,82** |

Le rappel par scénario (notebook 03) montre la complémentarité. Les règles couvrent parfaitement SIM-swap, arnaques
et retraits éclair. Le ML rattrape le *smurfing* et les identités synthétiques, que les règles détectent mal.

## Évolution par l'agent de veille

L'agent IA ([06_agent_veille.md](06_agent_veille.md)) propose de nouvelles règles dans ce même DSL. Une règle
proposée est filtrée (features et opérateurs autorisés, poids ≤ 0,6, jamais `block`), puis rejouée sur 82 557
opérations étiquetées. Elle n'est publiée qu'après **validation humaine**, sauf mode auto-publication explicite,
et elle est alors forcée en `review`.
