"""Collecte des articles (RSS) et pré-filtre de pertinence, avant tout appel coûteux à un LLM."""
from __future__ import annotations

import hashlib
import html
import logging
import re
from dataclasses import dataclass
from datetime import datetime, timezone

import feedparser

from . import config

log = logging.getLogger("agent.sources")

# Un article n'est envoyé à l'analyse que s'il parle de fraude ET d'un vecteur qui concerne un portefeuille mobile.
FRAUD_WORDS = ["fraud", "scam", "fraude", "arnaque", "escroquer", "phishing", "smishing", "vishing", "hameçonnage",
               "theft", "stolen", "mule", "laundering", "blanchiment", "takeover", "sim swap", "sim-swap", "otp"]
PAYMENT_WORDS = ["mobile money", "wallet", "portefeuille", "m-pesa", "mpesa", "bank", "banque", "payment", "paiement",
                 "transfer", "virement", "sim", "otp", "account", "compte", "card", "carte", "fintech", "crypto",
                 "waafi", "d-money", "orange money", "airtel money"]


@dataclass
class Article:
    title: str
    url: str
    source: str
    summary: str
    published_at: str | None

    @property
    def fingerprint(self) -> str:
        """Empreinte stable : même article publié par deux flux = une seule analyse."""
        key = re.sub(r"\W+", " ", self.title.lower()).strip()
        return hashlib.sha256(key.encode()).hexdigest()[:32]

    @property
    def text(self) -> str:
        return f"{self.title}\n\n{self.summary}"


def _clean(s: str) -> str:
    s = re.sub(r"<[^>]+>", " ", s or "")
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def relevance_score(a: Article) -> float:
    t = a.text.lower()
    f = sum(w in t for w in FRAUD_WORDS)
    p = sum(w in t for w in PAYMENT_WORDS)
    return min(1.0, 0.25 * f + 0.15 * p) if f else 0.0


def fetch(offline: bool = False) -> list[Article]:
    feeds = [str(config.OFFLINE_FEED)] if offline else config.FEEDS
    out: list[Article] = []
    for url in feeds:
        try:
            d = feedparser.parse(url, agent="DjibExpressFraudWatch/1.0")
        except Exception as exc:  # noqa: BLE001 — une source en panne ne bloque pas les autres
            log.warning("Flux %s illisible : %s", url, exc)
            continue
        src = _clean(d.feed.get("title", url))[:120]
        for e in d.entries[:40]:
            pub = None
            if e.get("published_parsed"):
                pub = datetime(*e.published_parsed[:6], tzinfo=timezone.utc).isoformat()
            out.append(Article(title=_clean(e.get("title", ""))[:300], url=e.get("link", ""), source=src,
                               summary=_clean(e.get("summary", ""))[:4000], published_at=pub))
    log.info("%d articles collectés sur %d flux", len(out), len(feeds))
    return out


def select(articles: list[Article], known: set[str], limit: int) -> list[Article]:
    """Déduplique, écarte ce qui est déjà connu, garde les plus pertinents."""
    seen, keep = set(), []
    for a in articles:
        fp = a.fingerprint
        if fp in known or fp in seen or relevance_score(a) < 0.4:
            continue
        seen.add(fp)
        keep.append(a)
    keep.sort(key=relevance_score, reverse=True)
    return keep[:limit]
