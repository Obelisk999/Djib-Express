"""Pages « Pilotage MLOps » : accès réservé, rendu, flux JSON et présence en temps réel."""
from django.test import TestCase
from django.urls import reverse

from accounts.models import User

PAGES = ["live", "governance", "reproducibility", "models_metrics"]


class PilotageMLOpsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_superuser("admin-test@djib.dj", "Test2024!x", full_name="Admin Test", phone="77000001")
        cls.client_user = User.objects.create_user("client-test@djib.dj", "Test2024!x", full_name="Client Test", phone="77000002")

    def test_pages_admin(self):
        self.client.force_login(self.admin)
        for name in PAGES:
            with self.subTest(page=name):
                self.assertEqual(self.client.get(reverse(name)).status_code, 200)

    def test_pages_refusees_au_client(self):
        self.client.force_login(self.client_user)
        for name in PAGES + ["live_feed"]:
            with self.subTest(page=name):
                self.assertNotEqual(self.client.get(reverse(name)).status_code, 200)

    def test_flux_json_et_presence(self):
        c = self.client_class()
        c.force_login(self.client_user)
        c.get("/")                                  # le middleware enregistre la présence
        self.client_user.refresh_from_db()
        self.assertIsNotNone(self.client_user.last_seen)
        self.client.force_login(self.admin)
        data = self.client.get(reverse("live_feed")).json()
        for key in ("online", "ops_hour", "decisions", "per_min", "users", "events"):
            self.assertIn(key, data)
        self.assertEqual(len(data["per_min"]), 30)
        self.assertGreaterEqual(data["online"], 1)

    def test_controle_integrite(self):
        self.client.force_login(self.admin)
        r = self.client.post(reverse("reproducibility"), follow=True)
        self.assertEqual(r.status_code, 200)
