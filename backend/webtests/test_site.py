"""
Tests du backend Djib Express.

Ce qu'on vérifie (les garanties promises au client et à l'analyste) :
  1. PRÉ-AUTORISATION : le score est calculé AVANT tout mouvement d'argent ;
     un refus (block) ne débite rien, une réservation (hold) gèle les fonds.
  2. Résolution des alertes : libération / remboursement, IDEMPOTENTS.
  3. Le vrai moteur (règles + modèle) arrête un scénario de prise de contrôle.
  4. L'aperçu de risque (jauge en direct) ne déplace jamais d'argent.
  5. Sécurité d'accès : Centre de Contrôle réservé aux administrateurs, endpoint agent protégé par jeton.
  6. Boucle agent → règle : une proposition sûre est publiée en mode « review » seulement.
  7. Écrans d'origine du Centre de Contrôle : dépôt, retrait, blocage, décision d'alerte.
"""
from datetime import timedelta
from decimal import Decimal
from types import SimpleNamespace
from unittest import mock

from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import Device, User
from fraud import services as fraud_services
from fraud.models import RiskAssessment, RuleSetVersion, Watchlist
from transactions import services
from transactions.models import AnomalyAlert, DepositRequest, Transaction, WithdrawalRequest


def make_user(name, balance=100_000, **kw):
    u = User.objects.create_user(email=f"{name.lower()}@test.dj", password="Test-Djib-2026", full_name=f"{name} Test",
                                 phone=f"77{abs(hash(name)) % 10**6:06d}", address="Djibouti", **kw)
    User.objects.filter(pk=u.pk).update(balance=Decimal(balance), created_at=timezone.now() - timedelta(days=200))
    u.refresh_from_db()
    return u


def fake_score(decision, score):
    """Remplace le moteur par une décision imposée, pour tester la mécanique du portefeuille seule."""
    def _score(user, **kw):
        ra = RiskAssessment.objects.create(user=user, tx_type=kw["tx_type"], amount=kw["amount"], score=score,
                                           rule_score=score, ml_score=0, decision=decision,
                                           hits=[{"id": "TEST", "name": "Test", "score": score, "action": decision}],
                                           rules_version="test", model_version="test")
        return SimpleNamespace(decision=decision, score=score), ra, {}
    return _score


class PreAuthorisationTests(TestCase):
    def setUp(self):
        fraud_services.reset_cache()
        self.a, self.b = make_user("Amina"), make_user("Bilan", balance=0)

    def _send(self, decision, score, amount=40_000):
        with mock.patch.object(services, "score_operation", fake_score(decision, score)):
            return services.transfer(self.a, self.b.djib_id, Decimal(amount), "test")

    def test_allow_moves_money(self):
        out = self._send("allow", 0.1)
        self.a.refresh_from_db(); self.b.refresh_from_db()
        self.assertEqual(out.transaction.status, "completed")
        self.assertEqual((self.a.balance, self.b.balance), (60_000, 40_000))
        self.assertFalse(AnomalyAlert.objects.exists())

    def test_block_moves_nothing(self):
        out = self._send("block", 0.95)
        self.a.refresh_from_db(); self.b.refresh_from_db()
        self.assertEqual(out.transaction.status, "rejected")
        self.assertEqual((self.a.balance, self.a.held_balance, self.b.balance), (100_000, 0, 0))
        self.assertEqual(AnomalyAlert.objects.get().priority, 4)

    def test_hold_freezes_funds_then_release(self):
        out = self._send("hold", 0.8)
        self.a.refresh_from_db(); self.b.refresh_from_db()
        self.assertEqual((self.a.balance, self.a.held_balance, self.b.balance), (60_000, 40_000, 0))
        services.release_held(out.transaction)
        services.release_held(out.transaction)          # double clic : sans effet
        self.a.refresh_from_db(); self.b.refresh_from_db()
        self.assertEqual((self.a.held_balance, self.b.balance), (0, 40_000))

    def test_hold_then_reverse_is_idempotent(self):
        out = self._send("hold", 0.8)
        services.reverse_held(out.transaction)
        services.reverse_held(out.transaction)
        self.a.refresh_from_db()
        self.assertEqual((self.a.balance, self.a.held_balance), (100_000, 0))
        self.assertEqual(Transaction.objects.get().status, "reversed")

    def test_wallet_errors(self):
        with self.assertRaises(services.WalletError):
            services.transfer(self.a, self.a.djib_id, Decimal(10))
        with self.assertRaises(services.WalletError):
            services.transfer(self.a, "Djib00000", Decimal(10))
        with self.assertRaises(services.WalletError):
            services.transfer(self.a, self.b.djib_id, Decimal(1_000_000))
        self.a.is_blocked = True; self.a.save()
        with self.assertRaises(services.WalletError):
            services.transfer(self.a, self.b.djib_id, Decimal(10))


class RealEngineTests(TestCase):
    """Le vrai moteur (YAML + modèle du registre) sur des situations caractéristiques."""

    def setUp(self):
        fraud_services.reset_cache()
        self.victim, self.mule = make_user("Victime", balance=150_000), make_user("Mule", balance=0)
        self.friend = make_user("Ami", balance=0)
        Device.objects.create(user=self.victim, device_id="phone-1", trusted=True)
        Device.objects.filter(device_id="phone-1").update(first_seen=timezone.now() - timedelta(days=150))
        start = timezone.now() - timedelta(days=30)
        for i in range(12):        # un historique banal : petits envois au même ami, en journée
            services.transfer(self.victim, self.friend.djib_id, Decimal(3000 + 100 * i), "courses", "phone-1",
                              at=start + timedelta(days=2 * i, hours=10))

    def test_rules_loaded_into_database(self):
        self.assertTrue(RuleSetVersion.objects.filter(is_active=True).exists())

    def test_normal_transfer_passes(self):
        out = services.transfer(self.victim, self.friend.djib_id, Decimal(3500), "courses", "phone-1")
        self.assertIn(out.decision, ("allow", "review"))
        self.assertEqual(out.transaction.status, "completed")

    def test_sim_swap_drain_is_stopped(self):
        self.victim.sim_swap_at = timezone.now() - timedelta(hours=3)
        self.victim.save()
        out = services.transfer(self.victim, self.mule.djib_id, Decimal(100_000), "urgent", "new-phone-xyz")
        self.assertIn(out.decision, ("hold", "block"))
        self.mule.refresh_from_db()
        self.assertEqual(self.mule.balance, 0)        # la mule ne touche rien
        self.assertTrue(any("SIM" in h for h in out.reasons))


class WebAndApiTests(TestCase):
    def setUp(self):
        fraud_services.reset_cache()
        self.a, self.b = make_user("Client"), make_user("Autre", balance=0)
        self.admin = make_user("Admin", is_admin=True)

    def test_preview_never_moves_money(self):
        self.client.force_login(self.a)
        r = self.client.post(reverse("api-risk-preview"), {"amount": 90000, "recipient_id": self.b.djib_id,
                                                            "description": "gagnant loterie"}, content_type="application/json")
        self.assertEqual(r.status_code, 200)
        self.assertIn(r.json()["decision"], ("allow", "review", "hold", "block"))
        self.a.refresh_from_db()
        self.assertEqual(self.a.balance, 100_000)
        self.assertFalse(Transaction.objects.exists())
        self.assertTrue(RiskAssessment.objects.get().is_preview)
        self.assertFalse(AnomalyAlert.objects.exists())

    def test_mobile_security_api(self):
        """L'app Flutter : jeton, appareils, changement de mot de passe horodaté (signal ATO)."""
        from rest_framework.authtoken.models import Token
        tok = Token.objects.create(user=self.a)
        h = {"HTTP_AUTHORIZATION": f"Token {tok.key}", "HTTP_X_DEVICE_ID": "app-test-123"}
        r = self.client.get("/api/v1/security/", **h)
        self.assertEqual(r.status_code, 200)
        self.assertIn("devices", r.json())
        bad = self.client.post("/api/v1/security/password/", {"old_password": "faux", "new_password1": "x",
                                                             "new_password2": "y"}, content_type="application/json", **h)
        self.assertEqual(bad.status_code, 400)
        self.assertIn("old_password", bad.json()["errors"])
        ok = self.client.post("/api/v1/security/password/", {"old_password": "Test-Djib-2026", "new_password1": "Nouveau-Djib-2027",
                                                            "new_password2": "Nouveau-Djib-2027"}, content_type="application/json", **h)
        self.assertEqual(ok.status_code, 200, ok.content)
        self.a.refresh_from_db()
        self.assertIsNotNone(self.a.password_changed_at)

    def test_client_cannot_open_risk_center(self):
        self.client.force_login(self.a)
        self.assertRedirects(self.client.get("/admin-panel/"), "/dashboard/", fetch_redirect_response=False)

    def test_pages_render(self):
        self.client.force_login(self.a)
        for url in ("/", "/dashboard/", "/dashboard/transfer/", "/dashboard/deposit/", "/dashboard/withdraw/",
                    "/dashboard/history/", "/dashboard/my-deposits/", "/dashboard/my-withdrawals/", "/dashboard/alerts/",
                    "/accounts/profile/"):
            self.assertEqual(self.client.get(url, follow=url == "/").status_code, 200, url)
        self.client.force_login(self.admin)
        for url in ("/admin-panel/", "/admin-panel/deposits/", "/admin-panel/withdrawals/", "/admin-panel/users/",
                    f"/admin-panel/users/{self.a.pk}/", "/admin-panel/alerts/", "/admin-panel/transactions/",
                    "/admin-panel/rules/", "/admin-panel/models/", "/admin-panel/monitoring/", "/admin-panel/intel/"):
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_web_transfer_flow(self):
        self.client.force_login(self.a)
        r = self.client.post("/dashboard/transfer/", {"recipient_id": self.b.djib_id, "amount": "2500", "description": "repas"})
        tx = Transaction.objects.get()
        self.assertRedirects(r, f"/dashboard/receipt/{tx.reference}/", fetch_redirect_response=False)
        self.assertEqual(tx.amount, 2500)
        self.assertEqual(self.client.get(r.url).status_code, 200)

    def test_logout_requires_post(self):
        self.client.force_login(self.a)
        self.assertEqual(self.client.get("/accounts/logout/").status_code, 405)
        self.assertEqual(self.client.post("/accounts/logout/").status_code, 302)

    def test_rules_version_is_public(self):
        r = self.client.get("/api/v1/rules/version/")
        self.assertEqual(r.status_code, 200)
        self.assertIn("version", r.json())


@override_settings(FRAUD={**__import__("django.conf").conf.settings.FRAUD, "AGENT_TOKEN": "secret-test"})
class AgentEndpointTests(TestCase):
    RULE = {"id": "R90_TEST_AGENT", "name": "Test agent", "category": "scam", "score": 0.4, "action": "hold",
            "description": "Proposée par l'agent", "when": {"feature": "keyword_hits", "op": ">=", "value": 2}}

    def setUp(self):
        fraud_services.reset_cache()

    def _post(self, token, **extra):
        body = {"fingerprint": "abc123", "title": "Nouvelle arnaque", "source": "test", "summary": "…",
                "proposed_rule": self.RULE, "backtest": {"safe": True, "fp_rate": 0.0005}, "status": "proposed", **extra}
        return self.client.post("/api/v1/agent/intel/", body, content_type="application/json", HTTP_X_AGENT_TOKEN=token)

    def test_token_required(self):
        self.assertEqual(self._post("mauvais").status_code, 403)

    def test_auto_publish_forces_review_mode(self):
        before = fraud_services.active_rules().version
        r = self._post("secret-test", auto_publish=True)
        self.assertEqual(r.status_code, 201)
        fraud_services.reset_cache()
        engine = fraud_services.active_rules()
        self.assertNotEqual(engine.version, before)
        rule = next(x for x in engine.rules if x.id == "R90_TEST_AGENT")
        self.assertEqual(rule.action, "review")       # jamais hold/block sans validation humaine
        self.assertEqual(rule.origin, "agent")

    def test_dedup_by_fingerprint(self):
        self._post("secret-test")
        self.assertEqual(self._post("secret-test").status_code, 200)


class ControlCenterTests(TestCase):
    """Les écrans d'origine du Centre de Contrôle, branchés sur les services atomiques."""

    def setUp(self):
        fraud_services.reset_cache()
        self.admin = make_user("Chef", is_admin=True)
        self.c = make_user("Hodan", balance=50_000)
        self.client.force_login(self.admin)

    def test_deposit_approval_credits_once(self):
        dep = DepositRequest.objects.create(user=self.c, amount=Decimal(20_000), platform="waafi",
                                            sender_number="77 11 22 33")
        url = f"/admin-panel/deposits/{dep.pk}/process/"
        self.client.post(url, {"action": "approve"})
        self.client.post(url, {"action": "approve"})          # double clic : pas de double crédit
        self.c.refresh_from_db(); dep.refresh_from_db()
        self.assertEqual((self.c.balance, dep.status), (70_000, "approved"))
        self.assertEqual(Transaction.objects.filter(transaction_type="deposit").count(), 1)

    def test_withdrawal_reserved_then_refunded_on_reject(self):
        out = services.request_withdrawal(self.c, Decimal(10_000), "dmoney", "77 00 00 01")
        self.c.refresh_from_db()
        self.assertEqual(self.c.balance, 40_000)               # mis de côté dès la demande
        wd = WithdrawalRequest.objects.get()
        self.client.post(f"/admin-panel/withdrawals/{wd.pk}/process/", {"action": "reject"})
        self.c.refresh_from_db(); wd.refresh_from_db()
        self.assertEqual((self.c.balance, wd.status), (50_000, "rejected"))
        self.assertIn(out.decision, ("allow", "review", "hold"))

    def test_withdrawal_approve(self):
        services.request_withdrawal(self.c, Decimal(10_000), "waafi", "77 00 00 02")
        wd = WithdrawalRequest.objects.get()
        self.client.post(f"/admin-panel/withdrawals/{wd.pk}/process/", {"action": "approve"})
        self.c.refresh_from_db(); wd.refresh_from_db()
        self.assertEqual((self.c.balance, wd.status), (40_000, "approved"))

    def test_block_and_unblock_user(self):
        url = f"/admin-panel/users/{self.c.pk}/"
        self.client.post(url, {"action": "block", "reason": "Test"})
        self.c.refresh_from_db()
        self.assertTrue(self.c.is_blocked)
        self.assertEqual(self.c.blocked_by, self.admin)
        self.client.force_login(self.c)
        self.assertRedirects(self.client.get("/dashboard/transfer/"), "/dashboard/", fetch_redirect_response=False)
        self.client.force_login(self.admin)
        self.client.post(url, {"action": "unblock"})
        self.c.refresh_from_db()
        self.assertFalse(self.c.is_blocked)

    def test_alert_decision_confirm_freezes_funds_and_account(self):
        b = make_user("Mule2", balance=0)
        with mock.patch.object(services, "score_operation", fake_score("hold", 0.8)):
            out = services.transfer(self.c, b.djib_id, Decimal(30_000), "test")
        alert = AnomalyAlert.objects.get()
        self.assertEqual((alert.decision, alert.priority, alert.status), ("hold", 3, "open"))
        r = self.client.post(f"/admin-panel/alerts/{alert.pk}/decision/", {"action": "confirm", "notes": "appel client"})
        self.assertEqual(r.status_code, 302)
        alert.refresh_from_db(); self.c.refresh_from_db(); out.transaction.refresh_from_db()
        self.assertEqual((alert.status, alert.is_resolved, alert.analyst), ("confirmed", True, self.admin))
        # Sécurité maximale : le transfert reste bloqué (ni rendu, ni envoyé) et tout le solde est gelé.
        b.refresh_from_db()
        self.assertEqual((self.c.balance, self.c.held_balance, out.transaction.status), (0, 50_000, "frozen"))
        self.assertEqual((self.c.is_frozen, self.c.is_blocked, self.c.frozen_balance), (True, True, 20_000))
        self.assertEqual(b.balance, 0)
        self.assertTrue(Watchlist.objects.filter(user=b).exists())
        # Le compte gelé ne peut plus ni envoyer, ni recevoir, ni être crédité.
        other = make_user("Autre", balance=10_000)
        with self.assertRaises(services.WalletError):
            services.transfer(self.c, other.djib_id, Decimal(1_000))
        with self.assertRaises(services.WalletError):
            services.transfer(other, self.c.djib_id, Decimal(1_000))
        dep = DepositRequest.objects.create(user=self.c, amount=Decimal(5_000), platform="waafi", sender_number="1")
        self.client.post(f"/admin-panel/deposits/{dep.pk}/process/", {"action": "approve"})
        dep.refresh_from_db(); self.c.refresh_from_db()
        self.assertEqual((dep.status, self.c.balance), ("pending", 0))
        # Levée du gel par l'admin : le solde gelé revient, le transfert frauduleux reste saisi.
        self.client.post(f"/admin-panel/users/{self.c.pk}/", {"action": "unblock"})
        self.c.refresh_from_db(); out.transaction.refresh_from_db()
        self.assertEqual((self.c.is_frozen, self.c.balance, self.c.held_balance, out.transaction.status),
                         (False, 20_000, 30_000, "frozen"))

    def test_seed_fraudsters_creates_ten_frozen_accounts(self):
        from fraud.management.commands.seed_fraudsters import create_frozen_fraudsters
        made = create_frozen_fraudsters()
        self.assertEqual(len(made), 10)
        for email, pwd in made:
            u = User.objects.get(email=email)
            self.assertTrue(u.check_password(pwd))
            self.assertTrue(u.is_frozen and u.is_blocked)
            self.assertEqual(u.balance, 0)
            self.assertTrue(AnomalyAlert.objects.filter(user=u, status="confirmed").exists())
            self.assertTrue(Transaction.objects.filter(sender=u, status="frozen").exists())
        self.assertEqual(create_frozen_fraudsters(), [])  # idempotent

    def test_admin_api_mirrors_control_center(self):
        from rest_framework.authtoken.models import Token
        h = {"HTTP_AUTHORIZATION": f"Token {Token.objects.create(user=self.admin).key}"}
        dep = DepositRequest.objects.create(user=self.c, amount=Decimal(5_000), platform="cac", sender_number="1")
        self.assertEqual(self.client.get("/api/v1/admin/deposits/?status=pending", **h).json()[0]["id"], dep.pk)
        r = self.client.post(f"/api/v1/admin/deposits/{dep.pk}/process/", {"action": "approve"},
                             content_type="application/json", **h)
        self.assertEqual(r.json()["status"], "approved")
        self.assertEqual(self.client.get("/api/v1/risk/overview/", **h).status_code, 200)
        client_h = {"HTTP_AUTHORIZATION": f"Token {Token.objects.create(user=self.c).key}"}
        self.assertEqual(self.client.get("/api/v1/admin/users/", **client_h).status_code, 403)

    def test_admin_api_freeze_and_unfreeze(self):
        """L'app mobile gèle et dégèle un compte comme le site : solde immobilisé, puis rendu."""
        from rest_framework.authtoken.models import Token
        h = {"HTTP_AUTHORIZATION": f"Token {Token.objects.create(user=self.admin).key}"}
        client_h = {"HTTP_AUTHORIZATION": f"Token {Token.objects.create(user=self.c).key}"}
        url = f"/api/v1/admin/users/{self.c.pk}/"
        u = self.client.post(url, {"action": "freeze"}, content_type="application/json", **h).json()["user"]
        self.assertEqual((u["is_frozen"], u["is_blocked"], Decimal(u["balance"]), Decimal(u["frozen_balance"])),
                         (True, True, 0, 50_000))
        me = self.client.get("/api/v1/dashboard/", **client_h).json()      # ce que voit le client
        self.assertTrue(me["user"]["is_frozen"])
        self.assertIn("gelé", me["user"]["blocked_reason"])
        self.assertTrue(me["support_number"])
        u = self.client.post(url, {"action": "unblock"}, content_type="application/json", **h).json()["user"]
        self.assertEqual((u["is_frozen"], u["is_blocked"], Decimal(u["balance"]), Decimal(u["held_balance"])),
                         (False, False, 50_000, 0))
