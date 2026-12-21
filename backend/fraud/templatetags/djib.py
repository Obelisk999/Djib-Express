"""
Filtres de gabarit partagés par le site client et le centre de risque.

    {{ 125000|fdj }}          → « 125 000 »  (espace fine insécable, usage djiboutien/français)
    {{ user.full_name|initials }} → « AH »
    {{ 0.83|pct }}            → « 83 »
    {{ 0.83|score_class }}    → « score-hi » (couleur de la pastille)
"""
from django import template
from django.utils.safestring import mark_safe

register = template.Library()


@register.filter
def fdj(value):
    try:
        n = round(float(value))
    except (TypeError, ValueError):
        return value
    return f"{n:,}".replace(",", "\u00a0")


@register.filter
def money(value):
    """Montant + devise, mis en forme pour .money (la devise est plus petite)."""
    return mark_safe(f'{fdj(value)}<span class="cur">Fdj</span>')


@register.filter
def initials(name):
    parts = [p for p in str(name or "?").split() if p]
    return "".join(p[0] for p in parts[:2]).upper() or "?"


@register.filter
def firstname(name):
    """Premier mot du nom complet : « Abdoulrazack Houssein » → « Abdoulrazack »."""
    parts = str(name or "").split()
    return parts[0] if parts else ""


@register.filter
def pct(value):
    try:
        return round(float(value) * 100)
    except (TypeError, ValueError):
        return "–"


@register.filter
def score_class(value):
    try:
        v = float(value)
    except (TypeError, ValueError):
        return "score-lo"
    return "score-hi" if v >= 0.7 else "score-mid" if v >= 0.5 else "score-lo"


@register.filter
def get(d, key):
    try:
        return d.get(key)
    except AttributeError:
        return None


@register.filter
def bar(value, maximum):
    """Largeur (%) d'une barre horizontale."""
    try:
        return min(100, round(100 * float(value) / float(maximum))) if float(maximum) else 0
    except (TypeError, ValueError):
        return 0


_OPS = {">=": "≥", "<=": "≤", "==": "=", "!=": "≠", "in": "∈", "between": "entre", "contains_any": "contient"}


@register.filter
def cond(when):
    """Rend une condition du DSL lisible : {'all': [...]} → « a ≥ 5 et b = 1 »."""
    if not isinstance(when, dict):
        return str(when)
    for key, word in (("all", " et "), ("any", " ou ")):
        if key in when:
            parts = [cond(c) for c in when[key]]
            inner = word.join(parts)
            return f"({inner})" if len(parts) > 1 else inner
    v = when.get("value")
    if isinstance(v, float):
        v = f"{v:g}"
    if isinstance(v, list):
        v = " – ".join(map(str, v)) if when.get("op") == "between" else ", ".join(map(str, v))
    return f"{when.get('feature')} {_OPS.get(when.get('op'), when.get('op'))} {v}"


@register.filter
def score(value):
    """Score 0–1 → pastille « 83 » + mini-barre colorée selon les seuils revue / réservation / refus."""
    try:
        v = max(0.0, min(1.0, float(value)))
    except (TypeError, ValueError):
        return "–"
    color = ("var(--danger)" if v >= 0.9 else "#F08A3C" if v >= 0.7 else "var(--warning)" if v >= 0.5
             else "var(--success)")
    return mark_safe(f'<span class="score" style="--w:{round(v * 100)}%;--c:{color}">'
                     f'{round(v * 100)}<i aria-hidden="true"></i></span>')
