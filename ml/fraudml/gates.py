"""
QUALITY GATE — séance 3 (« pipelines, tests, évaluation ») et TP03.

Une porte de qualité est une liste de conditions vérifiables, TOUTES
bloquantes, évaluées avant qu'une version puisse devenir candidate :

  1. contrat de données respecté (validation bloquante) ;
  2. métrique ≥ seuil métier fixé AVANT l'expérience (params.yaml) ;
  3. strictement meilleure que la ligne de base, sur le même test ;
  4. non-régression : Δ ≥ −0,02 par rapport au champion en production ;
  5. robustesse (bruit faible) et garde-fous métier.

Chaque condition est enregistrée avec sa valeur observée, son seuil et son
verdict : le rapport sert de PREUVE (TD01 « preuves à conserver », TD04).
Le TP03 demande de vérifier que la porte échoue vraiment : le test
`test_gate_fails_with_impossible_threshold` la rejoue avec un seuil de 1,01.
"""
from __future__ import annotations

import operator
from dataclasses import asdict, dataclass

_OPS = {">=": operator.ge, ">": operator.gt, "<=": operator.le, "<": operator.lt, "==": operator.eq}


@dataclass
class Check:
    name: str
    value: float | bool | str
    op: str
    threshold: float | bool | str
    passed: bool = False

    def __post_init__(self):
        self.passed = bool(_OPS[self.op](self.value, self.threshold))


class QualityGate:
    def __init__(self, name: str):
        self.name, self.checks = name, []

    def require(self, name: str, value, op: str, threshold) -> QualityGate:
        self.checks.append(Check(name, value, op, threshold))
        return self

    @property
    def passed(self) -> bool:
        return bool(self.checks) and all(c.passed for c in self.checks)

    def as_flags(self) -> dict[str, bool]:
        """Format historique {condition: bool} lu par le site et la CI."""
        return {c.name: c.passed for c in self.checks}

    def to_dict(self) -> dict:
        return {"gate": self.name, "passed": self.passed,
                "checks": [{**asdict(c), "value": _num(c.value), "threshold": _num(c.threshold)}
                           for c in self.checks]}

    def summary(self) -> str:
        lines = [f"Quality gate « {self.name} » : {'OK' if self.passed else 'ÉCHEC'}"]
        for c in self.checks:
            lines.append(f"  {'✔' if c.passed else '✘'} {c.name} : {_fmt(c.value)} {c.op} {_fmt(c.threshold)}")
        return "\n".join(lines)


def non_regression(new_value: float, champion_value: float | None, tolerance: float) -> tuple[float, float]:
    """
    Renvoie (Δ, seuil). Sans champion, Δ = 0 (premier modèle). La règle du cours :
    Δ = nouveau − référence ≥ −tolérance (0,02 par défaut).
    """
    if champion_value is None:
        return 0.0, -tolerance
    return float(new_value - champion_value), -tolerance


def _num(v):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else v


def _fmt(v):
    return f"{v:.4f}" if isinstance(v, float) else str(v)
