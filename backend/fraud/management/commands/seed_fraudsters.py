"""
Crée 10 comptes fraudeurs, chacun pris par les règles anti-fraude, avec une
enquête close « fraude confirmée » : le transfert suspect reste bloqué et le
compte est gelé (sécurité maximale : ni envoi, ni réception, ni retrait,
solde immobilisé).

Idempotent : un compte déjà présent est laissé tel quel.
Usage : python manage.py seed_fraudsters
"""
from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import Device, LoginEvent, User
from fraud.models import Watchlist
from transactions import services
from transactions.models import AnomalyAlert, Transaction, new_reference

# (e-mail, mot de passe, nom, solde, montant envoyé, motif, pays, appareil, règles déclenchées)
FRAUDSTERS = [
    ("fraudeur01@exemple.dj", "Gel-Ato-4821", "Ahmed Kassim Dirieh", 320000, 290000, "", "NG", "new",
     "Prise de contrôle de compte : 4 échecs de connexion depuis l'étranger puis vidage du compte"),
    ("fraudeur02@exemple.dj", "Gel-Sim-7310", "Fathia Mohamed Ali", 250000, 200000, "", "DJ", "new",
     "SIM-swap signalé par l'opérateur il y a 2 h puis gros transfert depuis un nouvel appareil"),
    ("fraudeur03@exemple.dj", "Gel-Smurf-5527", "Hassan Daher Robleh", 120000, 9000, "", "DJ", "known",
     "Smurfing : montants identiques de 9 000 Fdj répétés vers le même compte"),
    ("fraudeur04@exemple.dj", "Gel-Mule-6604", "Kadra Omar Waberi", 400000, 380000, "frais de dossier", "DJ", "known",
     "Compte mule : reçoit de 5 clients différents puis renvoie tout en quelques minutes"),
    ("fraudeur05@exemple.dj", "Gel-Crypto-1189", "Ismaël Abdi Farah", 210000, 150000,
     "investissement crypto urgent - doubler votre argent", "DJ", "known",
     "Arnaque au faux investissement : mots-clés « crypto », « urgent », « doubler »"),
    ("fraudeur06@exemple.dj", "Gel-Struct-3942", "Saada Guelleh Bouh", 450000, 98000, "", "DJ", "known",
     "Structuring : trois transferts juste sous le seuil de 100 000 Fdj"),
    ("fraudeur07@exemple.dj", "Gel-Bot-8076", "Youssouf Egueh Aden", 60000, 500, "", "DJ", "new",
     "Rafale de micro-transferts depuis un appareil robotisé"),
    ("fraudeur08@exemple.dj", "Gel-Phish-2458", "Hasna Djama Houmed", 180000, 170000, "code de vérification", "AE", "new",
     "Hameçonnage : connexion depuis un pays inhabituel et envoi de presque tout le solde"),
    ("fraudeur09@exemple.dj", "Gel-Fake-9133", "Robleh Moussa Kamil", 300000, 275000, "remboursement", "DJ", "new",
     "Compte créé il y a 2 jours, nouvel appareil, montant très au-dessus du profil"),
    ("fraudeur10@exemple.dj", "Gel-Night-6721", "Mariam Awaleh Doualeh", 230000, 220000, "", "ET", "new",
     "Transfert à 3 h du matin depuis l'étranger vers un compte sous surveillance"),
]


def _admin():
    return User.objects.filter(is_superuser=True).order_by("pk").first()


def _mule():
    """Compte destinataire des fonds (créé si besoin, mis sous surveillance par l'enquête)."""
    mule, _ = User.objects.get_or_create(
        email="mule.collecteur@exemple.dj",
        defaults={"full_name": "Compte collecteur", "phone": "77999000", "address": "Djibouti, Balbala"})
    return mule


def create_frozen_fraudsters(stdout=None):
    admin, mule, now, made = _admin(), _mule(), timezone.now(), []
    for i, (email, pwd, name, balance, amount, motif, country, dev, reason) in enumerate(FRAUDSTERS, 1):
        if User.objects.filter(email=email).exists():
            continue
        u = User.objects.create_user(email, pwd, full_name=name, phone=f"7790{i:04d}",
                                     address="Djibouti", balance=Decimal(balance))
        User.objects.filter(pk=u.pk).update(created_at=now - timedelta(days=2 if dev == "new" else 60))
        u.refresh_from_db()
        device = f"dev-fraud-{i}" if dev == "new" else f"dev-{u.pk}"
        Device.objects.get_or_create(device_id=device, user=u)
        if country != "DJ":
            for _ in range(4):
                LoginEvent.objects.create(email=email, success=False, device_id=device, country=country)
        if "SIM" in reason:
            u.sim_swap_at = now - timedelta(hours=2)
            u.save(update_fields=["sim_swap_at"])

        # 1. L'opération passe par le vrai moteur de risque.
        tx = None
        try:
            out = services.transfer(u, mule.djib_id, Decimal(amount), motif, device, country)
            tx = out.transaction
        except services.WalletError:
            pass
        alert = AnomalyAlert.objects.filter(user=u).order_by("-created_at").first()
        # 2. Si les règles ont laissé passer (ou refusé net), on retient le transfert : c'est le cas d'école.
        if tx is None or tx.status != "held":
            u.refresh_from_db()
            amt = min(Decimal(amount), u.balance)
            tx = Transaction.objects.create(reference=new_reference(), sender=u, receiver=mule, transaction_type="transfer",
                                            amount=amt, description=motif, status="held", device_id=device,
                                            country=country, is_anomaly=True, anomaly_score=0.97, anomaly_reason=reason)
            User.objects.filter(pk=u.pk).update(balance=u.balance - amt, held_balance=u.held_balance + amt)
            u.refresh_from_db()
        if alert is None or alert.transaction_id != tx.pk:
            alert = AnomalyAlert.objects.create(user=u, transaction=tx, reason=reason, score=0.97,
                                                decision="hold", priority=4)
        # 3. Enquête close : fraude confirmée → fonds bloqués, compte gelé.
        services.seize_held(tx)
        alert.status, alert.analyst, alert.resolved_at = "confirmed", admin, now
        alert.notes = f"Enquête close : {reason}. Fonds bloqués, compte gelé."
        alert.save()
        services.freeze_account(u, admin)
        AnomalyAlert.objects.filter(user=u, status="open").update(
            status="confirmed", is_resolved=True, analyst=admin, resolved_at=now, notes=alert.notes)
        Watchlist.objects.get_or_create(user=mule, defaults={"reason": f"Alerte #{alert.pk}", "added_by": admin})
        made.append((email, pwd))
    if stdout:
        for email, pwd in made:
            stdout.write(f"  gelé : {email} / {pwd}")
    return made


class Command(BaseCommand):
    help = "Crée 10 comptes fraudeurs gelés (fraude confirmée, fonds bloqués)."

    def handle(self, *args, **kw):
        made = create_frozen_fraudsters(self.stdout)
        self.stdout.write(self.style.SUCCESS(f"{len(made)} compte(s) fraudeur(s) créé(s) et gelé(s)."))
