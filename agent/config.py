"""Réglages de l'agent (variables d'environnement, valeurs par défaut sûres)."""
import os
from pathlib import Path

AGENT_DIR = Path(__file__).resolve().parent
STATE_DIR = Path(os.environ.get("AGENT_STATE_DIR", AGENT_DIR / "state"))

BACKEND_URL = os.environ.get("DJIB_BACKEND_URL", "http://127.0.0.1:8000").rstrip("/")
AGENT_TOKEN = os.environ.get("FRAUD_AGENT_TOKEN", "dev-agent-token")

ENGINE = os.environ.get("AGENT_ENGINE", "auto")          # auto | claude | heuristic
CLAUDE_MODEL = os.environ.get("AGENT_CLAUDE_MODEL", "claude-opus-5-5")
CLAUDE_EFFORT = os.environ.get("AGENT_CLAUDE_EFFORT", "low")   # extraction : « low » suffit et coûte moins
MAX_ITEMS_PER_RUN = int(os.environ.get("AGENT_MAX_ITEMS", "15"))

# Garde-fou du backtest : une règle qui alerterait plus de 0,2 % du trafic légitime est jugée trop bruyante
MAX_FP_RATE = float(os.environ.get("AGENT_MAX_FP_RATE", "0.002"))

FEEDS = [
    # Presse sécurité généraliste (méthodes de fraude, malwares bancaires, SIM-swap…)
    "https://krebsonsecurity.com/feed/",
    "https://www.bleepingcomputer.com/feed/",
    "https://feeds.feedburner.com/TheHackersNews",
    # Recherches ciblées mobile money / Afrique de l'Est (Google News RSS)
    "https://news.google.com/rss/search?q=mobile+money+fraud&hl=en&gl=US&ceid=US:en",
    "https://news.google.com/rss/search?q=fraude+mobile+money+Afrique&hl=fr&gl=FR&ceid=FR:fr",
    "https://news.google.com/rss/search?q=SIM+swap+fraud&hl=en&gl=US&ceid=US:en",
]
OFFLINE_FEED = AGENT_DIR / "samples" / "feed.xml"
