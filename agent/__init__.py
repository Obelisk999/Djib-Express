"""
Agent IA de veille anti-fraude de Djib Express.

Boucle (toutes les heures en production, cf. .github/workflows/agent.yml) :

    1. COLLECTE    sources.py   flux RSS sécurité / fraude + mobile money (et un flux local hors-ligne)
    2. FILTRE      sources.py   pertinence par mots-clés, déduplication par empreinte (état + backend)
    3. ANALYSE     analyst.py   Claude (sortie JSON structurée) → technique, gravité, indicateurs,
                                règle proposée dans le DSL du moteur ; repli heuristique sans clé API
    4. GARDE-FOUS  analyst.py   la règle n'utilise que des signaux connus, action ≤ « hold »,
                                validation par le moteur (anti-injection)
    5. BACKTEST    backtest.py  rejouée sur l'historique : taux de faux positifs sur le trafic normal,
                                fraudes détectées, fraudes NOUVELLES (manquées par les règles actuelles)
    6. PUBLICATION backend.py   envoyée au Centre de Contrôle (revue humaine) ; auto-publication possible
                                uniquement en mode « review » et si le backtest est sûr
    7. CT          state.py     demande de ré-entraînement (Continuous Training) si une nouvelle
                                famille de fraude apparaît

Lancer :  python -m agent run [--offline] [--auto-publish] [--engine claude|heuristic|auto]
"""
