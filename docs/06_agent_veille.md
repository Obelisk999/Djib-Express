# 06 — Agent IA de veille sur les fraudes

Les fraudeurs changent de méthode plus vite qu'on ne réentraîne un modèle. L'agent ferme cette boucle : il lit en
continu les nouvelles techniques publiées, les traduit en règles testables, mesure leur coût **avant** de les
proposer, et déclenche un ré-entraînement quand une technique n'a pas d'exemple dans les données.

## Boucle (une exécution)

```
1. collecter    flux RSS : Krebs on Security, BleepingComputer, The Hacker News,
                3 requêtes Google News (mobile money, SIM-swap, arnaques Afrique de l'Est)
2. filtrer      score de pertinence par mots-clés (fraude, mobile money, OTP, mule…)
                + empreinte du titre : un article n'est jamais analysé deux fois
3. analyser     Claude (claude-opus-5-5, sortie JSON contrainte par un schéma)
                ou analyseur heuristique hors ligne (7 techniques connues)
4. traduire     règle dans le DSL du moteur ; features et opérateurs non autorisés retirés,
                poids borné à [0,05 ; 0,6], action « block » interdite
5. backtester   rejouer la règle sur 82 557 opérations étiquetées :
                faux positifs, fraudes touchées, nouvelles détections, rappel par scénario
6. publier      envoyer au Centre de Contrôle (statut « Règle proposée ») ;
                l'administrateur approuve ou rejette, ce qui crée une nouvelle version des règles
7. ré-entraîner si la technique n'est couverte par aucun scénario synthétique → ct_request.json
                → le workflow agent.yml déclenche ct.yml
```

Le code est découpé en modules ([`agent/`](../agent)) : `sources.py` (1–2), `analyst.py` (3–4), `backtest.py` (5),
`backend.py` (6), `state.py` (déduplication, demande de CT), `__main__.py` (orchestration).

## Pourquoi c'est sûr

| Risque | Parade |
|---|---|
| Article piégé (*prompt injection*) | le texte est traité comme une donnée ; la sortie est un JSON validé par schéma, puis filtré champ par champ |
| Règle qui exécute du code | impossible : le DSL n'a pas d'`eval`, seulement des opérateurs listés |
| Règle trop agressive | poids ≤ 0,6, jamais `block`, et garde-fou de faux positifs (≤ 0,2 % des clients normaux) |
| Doublon d'une règle existante | une proposition dont la condition existe déjà n'est pas envoyée |
| Publication sans contrôle | validation humaine par défaut ; `--auto-publish` force l'action `review` et l'origine `agent` |
| Coût de l'API | 15 articles maximum par exécution, effort `low`, *prompt caching* du prompt système |
| Pas de clé API | repli automatique sur l'analyseur heuristique : la veille ne s'arrête jamais |

## Utilisation

```bash
python -m agent run --offline --dry-run            # flux de démonstration, rien n'est envoyé
python -m agent run --offline                      # démonstration envoyée au site local
python -m agent run                                # vrais flux RSS
python -m agent run --engine claude                # analyse par Claude
python -m agent run --watch 60                     # en continu, toutes les 60 minutes
```

Pour activer l'analyse par Claude, connectez-vous une fois avec `ant auth login`, ou exportez `ANTHROPIC_API_KEY`.
Sans identifiants, l'agent utilise l'analyseur heuristique.

## Résultat sur le flux de démonstration

Le flux contient 6 articles **fictifs**, clairement étiquetés : 5 sur la fraude, 1 sur le football. Le football
est écarté par le filtre de pertinence. Pour les 5 autres :

| Technique | Faux positifs | Résultat |
|---|---|---|
| SIM-swap | 0 | 100 % du scénario SIM-swap détecté : publiable |
| Vishing OTP | 1,45 % | garde-fou dépassé : non publiable sans décision explicite |
| Mules | 0 | publiable |
| Voix clonée par IA | 0 | publiable (touche une partie des arnaques au virement) |
| Logiciel malveillant bancaire | 0 | rappel nul, car aucun scénario dans les données : **demande de ré-entraînement** |

Le dernier cas illustre la boucle CT. Une technique nouvelle sans exemple ne peut pas être évaluée. L'agent le
détecte et demande au pipeline d'ajouter un scénario puis de réentraîner. Le nouveau modèle arrive en *staging*,
jamais directement en production.

## Mise à jour des applications

Quand une règle est approuvée, une nouvelle `RuleSetVersion` devient active.

* **Site** : effet immédiat (cache du moteur invalidé).
* **Service FastAPI** : il recharge les règles actives toutes les 30 s.
* **App Flutter** : elle sonde `GET /api/v1/rules/version/` toutes les 30 s, affiche un bandeau
  « Protection mise à jour » et recharge ses écrans.

Aucune publication sur les stores n'est nécessaire : le moteur tourne côté serveur.
