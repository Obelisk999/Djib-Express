"""Client de l'API du backend Django (endpoints /api/v1/agent/*, authentifiés par jeton)."""
from __future__ import annotations

import logging

import httpx

from . import config

log = logging.getLogger("agent.backend")


class Backend:
    def __init__(self, base_url: str = config.BACKEND_URL, token: str = config.AGENT_TOKEN, client=None):
        self.http = client or httpx.Client(base_url=base_url, timeout=15, headers={"X-Agent-Token": token})

    def context(self) -> dict:
        """Empreintes déjà connues (déduplication) + règles actives (pour comparer et backtester)."""
        r = self.http.get("/api/v1/agent/intel/")
        r.raise_for_status()
        return r.json()

    def push(self, payload: dict, auto_publish: bool = False) -> dict:
        r = self.http.post("/api/v1/agent/intel/", json=payload | {"auto_publish": auto_publish})
        r.raise_for_status()
        return r.json()

    def report_run(self, stats: dict) -> None:
        try:
            self.http.post("/api/v1/agent/runs/", json=stats).raise_for_status()
        except httpx.HTTPError as exc:
            log.warning("Compte rendu d'exécution non envoyé : %s", exc)
