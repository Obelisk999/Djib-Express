"""
Tests de l'agent de veille — sans réseau ni appel facturé :
  * le client Claude est remplacé par un faux objet qui renvoie une réponse JSON structurée ;
  * le backend est simulé par httpx.MockTransport.
"""
import json
from types import SimpleNamespace

import httpx
import pytest

from agent import analyst, backtest, sources
from agent.__main__ import run
from agent.backend import Backend


def _fake_claude(payload: dict, stop="end_turn"):
    calls = []

    def create(**kw):
        calls.append(kw)
        return SimpleNamespace(stop_reason=stop, content=[SimpleNamespace(type="text", text=json.dumps(payload))])
    return SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(create=create))), calls


LLM_OUT = {
    "relevant": True, "technique": "Fraude au QR code marchand", "category": "social_engineering",
    "severity": "high", "relevance": 1.7, "summary_fr": "Faux QR collés sur les comptoirs.", "indicators": ["QR"],
    "propose_rule": True,
    "rule": {"name": "QR suspect", "description": "…", "combine": "all", "score": 0.95, "action": "block",
             "keywords": ["qr", "scan"],
             "conditions": [{"feature": "new_recipient", "op": "==", "value": 1},
                            {"feature": "os.system('rm -rf /')", "op": "==", "value": 1}]},
}
ART = sources.Article("QR code fraud", "https://example.org/qr", "test", "Fraud with fake QR codes on wallets", None)


def test_claude_output_is_sanitised():
    client, calls = _fake_claude(LLM_OUT)
    an = analyst.ClaudeAnalyst(client=client).analyse(ART)
    r = an.rule
    assert r["action"] == "review"                      # « block » refusé à une machine
    assert r["score"] == 0.6                            # score borné
    assert "os.system" not in json.dumps(r)             # feature inconnue retirée
    assert r["_keywords"] and an.relevance == 1.0
    kw = calls[0]
    assert kw["model"] == "claude-opus-5-5" and kw["output_config"]["format"]["type"] == "json_schema"
    assert kw["fallbacks"] == "default" and "temperature" not in kw


def test_refusal_is_handled():
    client, _ = _fake_claude(LLM_OUT, stop="refusal")
    an = analyst.ClaudeAnalyst(client=client).analyse(ART)
    assert an.relevant is False and an.rule is None


def test_relevance_filter():
    feed = sources.fetch(offline=True)
    kept = sources.select(feed, set(), 10)
    assert len(feed) == 6 and len(kept) == 5
    assert all("football" not in a.title.lower() for a in kept)


def test_backtest_flags_noisy_rule():
    noisy = analyst.to_rule({"name": "trop large", "combine": "all", "score": 0.3, "action": "review",
                             "conditions": [{"feature": "new_recipient", "op": "==", "value": 1}]}, "Large", "other")
    res = backtest.backtest(noisy)
    assert res["safe"] is False and res["fp_rate"] > 0.002


def test_end_to_end_with_mock_backend(tmp_path, monkeypatch):
    monkeypatch.setattr("agent.config.STATE_DIR", tmp_path)
    monkeypatch.setattr("agent.state.SEEN", tmp_path / "seen.json")
    monkeypatch.setattr("agent.state.CT_REQUEST", tmp_path / "ct.json")
    posted = []

    def handler(req: httpx.Request):
        assert req.headers["X-Agent-Token"] == "t"
        if req.method == "GET":
            return httpx.Response(200, json={"fingerprints": [], "rules": None, "rules_version": "x"})
        body = json.loads(req.content)
        posted.append((req.url.path, body))
        if req.url.path.endswith("/intel/"):
            ok = body.get("backtest", {}).get("safe") and body["auto_publish"]
            return httpx.Response(201, json={"id": 1, "published_version": "v-test" if ok else None})
        return httpx.Response(201, json={})

    be = Backend(client=httpx.Client(base_url="http://test", headers={"X-Agent-Token": "t"},
                                     transport=httpx.MockTransport(handler)))
    s = run(offline=True, engine="heuristic", auto_publish=True, backend=be)
    assert s["new_items"] == 5 and s["published"] >= 3
    assert posted[-1][0].endswith("/runs/")
    assert (tmp_path / "ct.json").exists()             # le malware n'est pas couvert → demande de CT
    s2 = run(offline=True, engine="heuristic", backend=be)
    assert s2["new_items"] == 0                         # rien n'est analysé deux fois
