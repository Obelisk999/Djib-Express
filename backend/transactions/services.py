"""
Logique métier des opérations — transferts PRÉ-AUTORISÉS par le moteur de risque.

Les contrôles d'origine de transactions/views.py sont conservés (compte bloqué,
destinataire introuvable, envoi à soi-même, solde insuffisant). Ce qui change :

Ancien flux (views.transfer)     Nouveau flux
─────────────────────            ─────────────────────────────────────────
1. débiter / créditer            1. scorer l'opération (avant tout mouvement)
2. scorer                        2. allow/review → exécuter (atomique, verrou)
3. bloquer le compte (trop tard)    hold          → geler les fonds, revue humaine
                                    block         → refuser, rien ne bouge
                                 3. ouvrir une alerte IA (Centre de Contrôle) si besoin

`select_for_update` verrouille les deux soldes pendant la transaction SQL :
impossible de dépenser deux fois le même argent avec deux requêtes simultanées.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from django.db import transaction as db
from django.utils import timezone

from accounts.models import User
from fraud.services import open_case_if_needed, score_operation

from .models import PLATFORM_CHOICES, Transaction, WithdrawalRequest, new_reference


class WalletError(Exception):
    """Erreur métier affichable à l'utilisateur."""


@dataclass
class Outcome:
    transaction: Transaction | None
    decision: str
    score: float
    message: str
    reasons: list


USER_MESSAGES = {
    "allow": "Transfert envoyé.",
    "review": "Transfert envoyé.",
    "hold": "Transfert en cours de traitement : le montant est réservé sur votre compte et sera envoyé "
            "après une vérification de routine (généralement moins de 30 minutes).",
    "block": "Ce transfert n'a pas pu être effectué et aucun montant n'a été débité. "
             "Pour plus d'informations, contactez le service client.",
}


def transfer(sender: User, recipient_id: str, amount: Decimal, description: str = "",
             device_id: str = "", country: str = "DJ", channel: str = "web", at=None) -> Outcome:
    if sender.is_blocked or sender.is_frozen:
        raise WalletError("Votre compte est suspendu par mesure de sécurité. Contactez le service client.")
    if amount <= 0:
        raise WalletError("Le montant doit être positif.")
    try:
        receiver = User.objects.get(djib_id__iexact=recipient_id.strip())
    except User.DoesNotExist:
        raise WalletError(f"Aucun compte trouvé avec l'ID {recipient_id}") from None
    if receiver.pk == sender.pk:
        raise WalletError("Vous ne pouvez pas vous envoyer de l'argent.")
    if receiver.is_blocked or receiver.is_frozen:
        raise WalletError("Le compte destinataire ne peut pas recevoir d'argent.")
    if sender.balance < amount:
        raise WalletError(f"Solde insuffisant. Votre solde : {sender.balance:,.0f} Fdj".replace(",", " "))

    res, ra, _ = score_operation(sender, amount=amount, tx_type="transfer", receiver=receiver,
                                 description=description, device_id=device_id, country=country, at=at)

    status = {"allow": "completed", "review": "completed", "hold": "held", "block": "rejected"}[res.decision]
    with db.atomic():
        s = User.objects.select_for_update().get(pk=sender.pk)
        r = User.objects.select_for_update().get(pk=receiver.pk)
        if status != "rejected" and s.balance < amount:
            raise WalletError("Solde insuffisant.")
        tx = Transaction.objects.create(reference=new_reference(), sender=s, receiver=r, transaction_type="transfer", amount=amount,
                                        description=description[:300], status=status, device_id=device_id,
                                        channel=channel, country=country, created_at=at or timezone.now())
        if status == "completed":
            s.balance -= amount
            r.balance += amount
        elif status == "held":
            s.balance -= amount
            s.held_balance += amount
        s.save(update_fields=["balance", "held_balance"])
        r.save(update_fields=["balance"])
        ra.transaction = tx
        ra.save(update_fields=["transaction"])
        open_case_if_needed(ra)
    sender.refresh_from_db()
    return Outcome(tx, res.decision, res.score, USER_MESSAGES[res.decision], [h["name"] for h in ra.hits])


def request_withdrawal(user: User, amount: Decimal, platform: str, number: str,
                       device_id: str = "", country: str = "DJ", channel: str = "web") -> Outcome:
    if user.is_blocked or user.is_frozen:
        raise WalletError("Votre compte est suspendu par mesure de sécurité. Contactez le service client.")
    if user.balance < amount:
        raise WalletError("Solde insuffisant.")
    res, ra, _ = score_operation(user, amount=amount, tx_type="withdrawal", device_id=device_id, country=country)
    if res.decision == "block":
        open_case_if_needed(ra)
        return Outcome(None, "block", res.score, "Ce retrait n'a pas pu être effectué. Aucun montant n'a été débité.", [h["name"] for h in ra.hits])
    label = dict(PLATFORM_CHOICES).get(platform, platform)
    with db.atomic():
        u = User.objects.select_for_update().get(pk=user.pk)
        if u.balance < amount:
            raise WalletError("Solde insuffisant.")
        tx = Transaction.objects.create(reference=new_reference(), sender=u, transaction_type="withdrawal", amount=amount,
                                        status="pending", device_id=device_id, channel=channel, country=country,
                                        description=f"Retrait via {label} vers {number}")
        u.balance -= amount
        u.held_balance += amount
        u.save(update_fields=["balance", "held_balance"])
        WithdrawalRequest.objects.create(user=u, amount=amount, platform=platform, receiver_number=number, transaction=tx)
        ra.transaction = tx
        ra.save(update_fields=["transaction"])
        open_case_if_needed(ra)
    msg = "Demande de retrait enregistrée. Elle sera traitée sous 24 h."
    if res.decision == "hold":
        msg = "Demande de retrait enregistrée. Une vérification de sécurité est nécessaire avant paiement."
    return Outcome(tx, res.decision, res.score, msg, [h["name"] for h in ra.hits])


# ------------------------------------------------------------------ actions analyste
def release_held(tx: Transaction) -> None:
    """Faux positif : on libère les fonds gelés vers le destinataire."""
    with db.atomic():
        tx = Transaction.objects.select_for_update().get(pk=tx.pk)
        if tx.status != "held":             # idempotent : un double clic ne libère pas deux fois
            return
        s = User.objects.select_for_update().get(pk=tx.sender_id)
        r = User.objects.select_for_update().get(pk=tx.receiver_id)
        s.held_balance -= tx.amount
        r.balance += tx.amount
        s.save(update_fields=["held_balance"])
        r.save(update_fields=["balance"])
        tx.status = "completed"
        tx.save(update_fields=["status"])


def reverse_held(tx: Transaction) -> None:
    """Fraude confirmée : on rend l'argent gelé à son propriétaire."""
    with db.atomic():
        tx = Transaction.objects.select_for_update().get(pk=tx.pk)
        if tx.status != "held":             # idempotent : jamais de double remboursement
            return
        s = User.objects.select_for_update().get(pk=tx.sender_id)
        s.held_balance -= tx.amount
        s.balance += tx.amount
        s.save(update_fields=["held_balance", "balance"])
        tx.status = "reversed"
        tx.save(update_fields=["status"])


FROZEN_REASON = ("Votre compte est gelé par mesure de sécurité : aucune opération n'est possible et votre solde "
                 "est immobilisé. Contactez le service client.")


def seize_held(tx: Transaction) -> None:
    """Fraude confirmée : le montant réservé reste immobilisé (ni rendu à l'émetteur, ni envoyé)."""
    with db.atomic():
        tx = Transaction.objects.select_for_update().get(pk=tx.pk)
        if tx.status != "held":             # idempotent
            return
        tx.status = "frozen"
        tx.save(update_fields=["status"])   # le montant reste dans held_balance de l'émetteur


def freeze_account(user: User, by: User | None = None, reason: str = FROZEN_REASON) -> Decimal:
    """
    Sécurité maximale : bloque le compte et immobilise tout son solde disponible.
    Le compte ne peut plus envoyer, recevoir, retirer ni être crédité. Retourne le montant gelé.
    """
    with db.atomic():
        u = User.objects.select_for_update().get(pk=user.pk)
        amount = u.balance
        u.held_balance += amount
        u.frozen_balance += amount
        u.balance = Decimal(0)
        u.is_blocked = u.is_frozen = True
        u.blocked_by, u.blocked_reason = by, reason
        u.frozen_at = u.frozen_at or timezone.now()
        u.save(update_fields=["balance", "held_balance", "frozen_balance", "is_blocked", "is_frozen",
                              "blocked_by", "blocked_reason", "frozen_at"])
    user.refresh_from_db()
    return amount


def unfreeze_account(user: User) -> Decimal:
    """Levée du gel (décision d'un administrateur) : le solde immobilisé redevient disponible.
    Les transferts frauduleux saisis restent bloqués."""
    with db.atomic():
        u = User.objects.select_for_update().get(pk=user.pk)
        amount = u.frozen_balance
        u.held_balance -= amount
        u.balance += amount
        u.frozen_balance = Decimal(0)
        u.is_blocked = u.is_frozen = False
        u.blocked_reason, u.frozen_at = "", None
        u.save(update_fields=["balance", "held_balance", "frozen_balance", "is_blocked", "is_frozen",
                              "blocked_reason", "frozen_at"])
    user.refresh_from_db()
    return amount


def reject_deposit(dep, note=""):
    dep.status, dep.admin_note, dep.processed_at = "rejected", note, timezone.now()
    dep.save()


def approve_deposit(dep, note=""):
    """Validation d'un dépôt par l'administrateur (idempotente : un double clic ne crédite pas deux fois)."""
    with db.atomic():
        dep = type(dep).objects.select_for_update().get(pk=dep.pk)
        if dep.status != "pending":
            return
        u = User.objects.select_for_update().get(pk=dep.user_id)
        if u.is_frozen:
            raise WalletError("Compte gelé : aucun dépôt ne peut être crédité.")
        u.balance += dep.amount
        u.save(update_fields=["balance"])
        Transaction.objects.create(reference=new_reference(), receiver=u, transaction_type="deposit", amount=dep.amount,
                                   description=f"Dépôt via {dep.get_platform_display()} approuvé", status="completed")
        dep.status, dep.admin_note, dep.processed_at = "approved", note, timezone.now()
        dep.save()


def process_withdrawal(wd, approve: bool, note=""):
    """
    Paiement (ou refus) d'un retrait. Le montant a été réservé dès la demande :
    payer libère la réserve, refuser la rend au client. Idempotent.
    """
    with db.atomic():
        wd = type(wd).objects.select_for_update().get(pk=wd.pk)
        if wd.status != "pending":
            return
        u = User.objects.select_for_update().get(pk=wd.user_id)
        if u.is_frozen:
            raise WalletError("Compte gelé : aucun retrait ne peut être payé ni annulé.")
        u.held_balance -= wd.amount
        if not approve:
            u.balance += wd.amount
        u.save(update_fields=["held_balance", "balance"])
        wd.status = "approved" if approve else "rejected"
        wd.admin_note, wd.processed_at = note, timezone.now()
        wd.save()
        if wd.transaction:
            wd.transaction.status = "completed" if approve else "reversed"
            wd.transaction.save(update_fields=["status"])
