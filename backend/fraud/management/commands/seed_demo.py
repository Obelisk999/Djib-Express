"""
Peuple la base avec un jeu de démonstration réaliste :
  * l'administrateur du Centre de Contrôle + 1 client de démo aux identifiants connus ;
  * ~60 clients djiboutiens avec 30 jours d'historique ;
  * ~200 opérations « live » passées par le vrai moteur de risque, étalées sur 24 h ;
  * les 7 scénarios d'attaque du simulateur ;
  * quelques menaces de veille (si l'agent n'a pas encore tourné).

Usage : python manage.py seed_demo [--reset]
"""
import os
import random
from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import Device, LoginEvent, User
from fraud.models import RiskAssessment
from fraud.simulator import SCENARIOS, run_scenario
from transactions import services
from transactions.models import AnomalyAlert, DepositRequest, Transaction, WithdrawalRequest, new_reference

FIRST = ["Abdourahman", "Hodan", "Fatouma", "Moussa", "Ayan", "Ismaël", "Kadra", "Omar", "Hasna", "Ali", "Nasra",
         "Ibrahim", "Saada", "Youssouf", "Amina", "Daher", "Zahra", "Mohamed", "Deka", "Houssein", "Roukia", "Aden",
         "Fardoussa", "Idriss", "Mariam", "Said", "Halima", "Robleh", "Ifrah", "Elmi"]
LAST = ["Ahmed", "Ali", "Hassan", "Omar", "Djama", "Guelleh", "Farah", "Robleh", "Aden", "Waberi", "Doualeh",
        "Egueh", "Bouh", "Kamil", "Moussa", "Abdi", "Houmed", "Awaleh"]
MOTIFS = ["", "", "loyer", "courses", "famille", "facture EDD", "scolarité", "transport", "pharmacie", "cadeau",
          "remboursement", "khat", "Tabaski"]
QUARTIERS = ["Djibouti, Balbala", "Djibouti, Héron", "Djibouti, Quartier 7", "Djibouti, Arhiba", "Djibouti, Gabode",
             "Djibouti, Salines Ouest", "Ali Sabieh", "Tadjourah", "Dikhil", "Arta", "Obock"]


class Command(BaseCommand):
    help = "Crée un jeu de données de démonstration (clients, historique, fraudes simulées)."

    def add_arguments(self, p):
        p.add_argument("--reset", action="store_true")
        p.add_argument("--clients", type=int, default=60)

    def handle(self, *args, reset=False, clients=60, **kw):
        random.seed(2026)
        if reset:
            for m in (AnomalyAlert, RiskAssessment, Transaction, DepositRequest, WithdrawalRequest, LoginEvent, Device):
                m.objects.all().delete()
            User.objects.all().delete()
        if User.objects.filter(email="admin@djibexpress.dj").exists():
            self.stdout.write("Déjà peuplé (utilisez --reset).")
            return
        now = timezone.now()
        # Mots de passe par variables d'environnement en ligne ; valeurs connues seulement pour le poste local.
        User.objects.create_superuser("admin@djibexpress.dj", os.environ.get("DJIB_ADMIN_PASSWORD", "Admin2024!"), full_name="Administrateur Djib",
                                      phone="77000001", address="Djibouti, Plateau du Serpent")
        demo = User.objects.create_user("demo@djibexpress.dj", os.environ.get("DJIB_DEMO_PASSWORD", "Demo-Djib-2026"), full_name="Abdoulrazack Houssein",
                                        phone="77000002", address="Djibouti, Haramous", balance=Decimal(185000))
        User.objects.filter(pk=demo.pk).update(created_at=now - timedelta(days=420))
        demo.refresh_from_db()
        people = [demo]
        for i in range(clients):
            u = User.objects.create_user(f"client{i}@exemple.dj", "Client-Djib-2026",
                                         full_name=f"{random.choice(FIRST)} {random.choice(LAST)}",
                                         phone=f"77{100000 + i:06d}", address=random.choice(QUARTIERS),
                                         balance=Decimal(random.randint(20, 400) * 1000))
            age = random.choice([random.randint(40, 900)] * 9 + [random.randint(1, 10)])
            User.objects.filter(pk=u.pk).update(created_at=now - timedelta(days=age))
            u.refresh_from_db()
            people.append(u)
        for u in people:
            Device.objects.create(device_id=f"dev-{u.pk}", user=u, trusted=True)
            Device.objects.filter(user=u).update(first_seen=u.created_at)
            u.contacts = random.sample([p for p in people if p.pk != u.pk], random.randint(3, 7))
            u.typical = random.choice([2000, 3500, 5000, 8000, 12000, 20000])

        self.stdout.write("Historique 30 jours…")
        with transaction.atomic():
            rows = []
            for u in people:
                for _ in range(random.randint(10, 35)):
                    to = random.choice(u.contacts)
                    when = now - timedelta(days=random.uniform(1.2, 30), hours=random.uniform(-4, 4))
                    when = when.replace(hour=random.choice(range(7, 23)))
                    rows.append(Transaction(reference=new_reference(), sender=u, receiver=to, transaction_type="transfer",
                                            amount=Decimal(round(u.typical * random.lognormvariate(0, 0.45), -2)),
                                            description=random.choice(MOTIFS), device_id=f"dev-{u.pk}", created_at=when))
                rows.append(Transaction(reference=new_reference(), receiver=u, transaction_type="deposit",
                                        amount=Decimal(u.typical * 10), description="Dépôt Waafi",
                                        created_at=now - timedelta(days=random.uniform(5, 28))))
            Transaction.objects.bulk_create(rows)

        self.stdout.write("Trafic des dernières 24 h via le moteur de risque…")
        # Rejoué à des heures réalistes (journée djiboutienne) : chaque opération n'utilise
        # que l'historique antérieur → les règles de vélocité restent pertinentes.
        moments = sorted(now - timedelta(minutes=random.uniform(30, 24 * 60)) for _ in range(220))
        for when in moments:
            u = random.choice(people)
            u.refresh_from_db()
            amt = round(u.typical * random.lognormvariate(0, 0.5), -2)
            if u.balance > amt:
                try:
                    services.transfer(u, random.choice(u.contacts).djib_id, Decimal(amt), random.choice(MOTIFS),
                                      f"dev-{u.pk}", at=when)
                except services.WalletError:
                    pass
        for name in SCENARIOS:
            self.stdout.write("  " + run_scenario(name))

        DepositRequest.objects.create(user=demo, amount=Decimal(50000), platform="waafi", sender_number="77 11 22 33")  # sans capture : démo
        DepositRequest.objects.create(user=people[3], amount=Decimal(120000), platform="dmoney", sender_number="77 44 55 66")
        LoginEvent.objects.create(email=demo.email, user=demo, success=True, device_id=f"dev-{demo.pk}")
        self.stdout.write(self.style.SUCCESS(
            f"OK : {User.objects.count()} comptes, {Transaction.objects.count()} opérations, "
            f"{AnomalyAlert.objects.count()} alertes IA.\n"
            "  Admin  : admin@djibexpress.dj / "
            + ("(DJIB_ADMIN_PASSWORD)" if os.environ.get("DJIB_ADMIN_PASSWORD") else "Admin2024!") + "\n"
            "  Client : demo@djibexpress.dj / "
            + ("(DJIB_DEMO_PASSWORD)" if os.environ.get("DJIB_DEMO_PASSWORD") else "Demo-Djib-2026")))
