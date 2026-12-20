"""
fraudml — bibliothèque partagée de détection de fraude de Djib Express.

Ce paquet est le cœur réutilisable du projet (principe « Reusability », slide 19) :
le même code est importé par
  * les notebooks (exploration, rapports),
  * le backend Django (scoring en temps réel, model-in-service),
  * le micro-service FastAPI (model-as-a-service),
  * l'agent IA de veille (backtest des nouvelles règles).

Une seule définition des features et des règles => pas de « training/serving skew ».
"""

__version__ = "2.0.0"
