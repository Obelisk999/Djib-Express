"""
Espace client : tableau de bord, transfert, dépôt, retrait, historique.

Mêmes pages et mêmes URLs qu'à l'origine. Différence principale : le transfert
passe par `services.transfer`, qui score l'opération AVANT de bouger l'argent
(l'ancien code débitait d'abord, puis bloquait le compte trop tard).
"""
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from . import services
from .forms import DepositForm, TransferForm, WithdrawalForm
from .models import AnomalyAlert, DepositRequest, Transaction, WithdrawalRequest

DECISION_LEVEL = {"allow": "success", "review": "success", "hold": "warning", "block": "error"}
PLATFORMS = [("waafi", "Waafi", "images/wallet_waafi.webp"), ("saba", "Saba", "images/wallet_saba.webp"),
             ("cac", "CAC Bank", "images/wallet_cac.webp"), ("dmoney", "D-Money", "images/wallet_dmoney.webp")]


def _client_only(view):
    """Les administrateurs ont leur propre espace (Centre de Contrôle)."""
    def wrapper(request, *args, **kwargs):
        if request.user.is_controller:
            return redirect("admin_dashboard")
        return view(request, *args, **kwargs)
    wrapper.__name__, wrapper.__doc__ = view.__name__, view.__doc__
    return login_required(wrapper)


@_client_only
def dashboard(request):
    user = request.user
    recent_tx = (Transaction.objects.filter(Q(sender=user) | Q(receiver=user))
                 .exclude(status="rejected").select_related("sender", "receiver").order_by("-created_at")[:10])
    context = {
        "user": user,
        "recent_tx": recent_tx,
        "pending_deposits": DepositRequest.objects.filter(user=user, status="pending").count(),
        "pending_withdrawals": WithdrawalRequest.objects.filter(user=user, status="pending").count(),
        "held_tx": Transaction.objects.filter(sender=user, status="held"),
        "alerts": AnomalyAlert.objects.filter(user=user, status="open"),
    }
    return render(request, "transactions/dashboard.html", context)


@_client_only
def transfer(request):
    user = request.user
    if user.is_blocked:
        messages.error(request, "Votre compte est bloqué. Contactez l'administrateur.")
        return redirect("user_dashboard")

    form = TransferForm(request.POST or None, initial={"recipient_id": request.GET.get("to", "")})
    if request.method == "POST" and form.is_valid():
        try:
            out = services.transfer(user, form.cleaned_data["recipient_id"], form.cleaned_data["amount"],
                                    form.cleaned_data.get("description", ""), request.device_id,
                                    request.country, request.channel)
        except services.WalletError as e:
            messages.error(request, str(e))
        else:
            getattr(messages, DECISION_LEVEL[out.decision])(request, out.message)
            return redirect("receipt", ref=out.transaction.reference)
    return render(request, "transactions/transfer.html", {"form": form})


@_client_only
def receipt(request, ref):
    """Reçu d'un transfert, avec la décision du moteur et ses raisons."""
    tx = get_object_or_404(Transaction.objects.select_related("receiver", "sender"), reference=ref, sender=request.user)
    risk = getattr(tx, "risk", None)
    return render(request, "transactions/receipt.html", {"tx": tx, "risk": risk})


@_client_only
def deposit(request):
    user = request.user
    if user.is_blocked:
        messages.error(request, "Votre compte est bloqué.")
        return redirect("user_dashboard")
    form = DepositForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        deposit_req = form.save(commit=False)
        deposit_req.user = user
        deposit_req.save()
        messages.success(request, f"Demande de dépôt de {deposit_req.amount:,.0f} Fdj soumise. "
                                  "En attente de validation.".replace(",", " "))
        return redirect("my_deposits")
    return render(request, "transactions/deposit.html", {"form": form, "wallet_info": settings.DEPOSIT_WALLETS,
                                                         "platforms": PLATFORMS})


@_client_only
def withdraw(request):
    user = request.user
    if user.is_blocked:
        messages.error(request, "Votre compte est bloqué.")
        return redirect("user_dashboard")
    form = WithdrawalForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        try:
            out = services.request_withdrawal(user, d["amount"], d["platform"], d["receiver_number"],
                                              request.device_id, request.country, request.channel)
        except services.WalletError as e:
            messages.error(request, str(e))
        else:
            getattr(messages, DECISION_LEVEL[out.decision])(request, out.message)
            return redirect("my_withdrawals")
    return render(request, "transactions/withdraw.html", {"form": form, "platforms": PLATFORMS})


@_client_only
def transaction_history(request):
    user = request.user
    transactions = (Transaction.objects.filter(Q(sender=user) | Q(receiver=user))
                    .select_related("sender", "receiver").order_by("-created_at"))
    kind = request.GET.get("type", "")
    if kind in ("transfer", "deposit", "withdrawal"):
        transactions = transactions.filter(transaction_type=kind)
    return render(request, "transactions/history.html", {"transactions": transactions[:300], "user": user,
                                                         "kind": kind})


@_client_only
def my_deposits(request):
    deposits = DepositRequest.objects.filter(user=request.user).order_by("-created_at")
    return render(request, "transactions/my_deposits.html", {"deposits": deposits})


@_client_only
def my_withdrawals(request):
    withdrawals = WithdrawalRequest.objects.filter(user=request.user).order_by("-created_at")
    return render(request, "transactions/my_withdrawals.html", {"withdrawals": withdrawals})


@_client_only
def my_alerts(request):
    """Alertes de sécurité du client, avec les raisons en clair."""
    alerts = AnomalyAlert.objects.filter(user=request.user).select_related("transaction")[:50]
    return render(request, "transactions/alerts.html", {"alerts": alerts})
