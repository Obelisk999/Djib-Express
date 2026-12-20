"""
Orchestrateur de l'agent de veille :  python -m agent run [options]

Options
  --offline         lit agent/samples/feed.xml au lieu d'Internet (démo, tests, soutenance)
  --engine          auto (Claude si identifiants, sinon heuristique) | claude | heuristic
  --auto-publish    publie directement les règles SÛRES, en mode « review » uniquement
  --dry-run         n'envoie rien au backend, affiche les résultats
  --watch N         relance toutes les N minutes (sinon : une exécution, pour cron / GitHub Actions)
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
import time

from . import config, sources, state
from .analyst import ClaudeAnalyst, ClaudeUnavailable, HeuristicAnalyst
from .backend import Backend
from .backtest import backtest

log = logging.getLogger("agent")

# Familles déjà couvertes par le générateur de données synthétiques (fraudml/synthetic.py).
# Une règle publiée sur une AUTRE famille déclenche une demande de ré-entraînement (CT).
COVERED = {"account_takeover", "sim_swap", "social_engineering", "mule", "structuring", "velocity",
           "synthetic_identity"}


def _canon(when) -> str:
    return json.dumps(when, sort_keys=True)


def pick_engine(name: str):
    if name == "heuristic":
        return HeuristicAnalyst()
    try:
        return ClaudeAnalyst()
    except Exception as exc:  # noqa: BLE001 — SDK absent ou mal configuré
        if name == "claude":
            raise
        log.info("Claude indisponible (%s) → moteur heuristique", exc)
        return HeuristicAnalyst()


def run(offline=False, engine="auto", auto_publish=False, dry_run=False, backend: Backend | None = None) -> dict:
    t0 = time.time()
    backend = None if dry_run else (backend or Backend())
    ctx = backend.context() if backend else {"fingerprints": [], "rules": None}
    known = set(ctx["fingerprints"]) | (set() if dry_run else state.load_seen())
    existing = {_canon(r["when"]) for r in (ctx["rules"] or {}).get("rules", [])}

    articles = sources.select(sources.fetch(offline), known, config.MAX_ITEMS_PER_RUN)
    analyst = pick_engine(engine)
    stats = {"fetched": len(articles), "new_items": 0, "proposals": 0, "published": 0, "log": []}
    fallback = HeuristicAnalyst()
    results = []

    for a in articles:
        try:
            an = analyst.analyse(a)
        except ClaudeUnavailable as exc:
            log.warning("Claude indisponible (%s) : bascule heuristique pour la suite", exc)
            analyst = fallback
            an = analyst.analyse(a)
        if an.rule and _canon(an.rule["when"]) in existing:
            stats["log"].append(f"{a.title[:60]} → technique déjà couverte par une règle active")
            an.rule = None
        payload = an.to_payload(a)
        if an.rule:
            payload["backtest"] = backtest(an.rule, ctx.get("rules"))
            stats["proposals"] += 1
        stats["new_items"] += 1
        results.append(payload)

        if backend:
            res = backend.push(payload, auto_publish=auto_publish)
            if res.get("published_version"):
                stats["published"] += 1
                if an.category not in COVERED:
                    state.request_retraining(f"Nouvelle famille publiée : {an.technique}", [an.category])
        stats["log"].append(f"[{payload['status']}] {an.technique or a.title[:60]}"
                            + (f" · FP {payload['backtest']['fp_rate']:.4%}" if an.rule else ""))
        known.add(a.fingerprint)

    if not dry_run:                     # un essai à blanc ne doit pas marquer les articles comme traités
        state.save_seen(known)
    stats["engine"] = getattr(analyst, "name", "")
    stats["duration_s"] = round(time.time() - t0, 1)
    if backend:
        backend.report_run({**stats, "log": "\n".join(stats["log"])})
    stats["results"] = results
    return stats


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m agent", description="Agent IA de veille anti-fraude Djib Express")
    p.add_argument("command", choices=["run"])
    p.add_argument("--offline", action="store_true")
    p.add_argument("--engine", default=config.ENGINE, choices=["auto", "claude", "heuristic"])
    p.add_argument("--auto-publish", action="store_true")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--watch", type=int, default=0, metavar="MINUTES")
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    while True:
        s = run(args.offline, args.engine, args.auto_publish, args.dry_run)
        print(f"\n{s['new_items']} menaces analysées · {s['proposals']} règles proposées · "
              f"{s['published']} publiées · moteur {s['engine']} · {s['duration_s']} s")
        for line in s["log"]:
            print("  ", line)
        if not args.watch:
            return 0
        time.sleep(args.watch * 60)


if __name__ == "__main__":
    sys.exit(main())
