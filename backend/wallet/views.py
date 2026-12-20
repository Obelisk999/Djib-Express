from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from fraud.models import FraudCase

from . import services
from .forms import DepositForm, TransferForm, WithdrawForm
from .models import DepositRequest, Transaction, WithdrawalRequest

WALLET_NUMBERS = {"waafi": "77 00 10 10", "saba": "77 00 20 20", "cac": "77 00 30 30", "dmoney": "77 00 40 40"}


def _client_only(view):
    @login_required
    def wrapper(request, *a, **kw):
        if request.user.is_analyst or request.user.is_staff:
            return redirect("risk:overview")
        return view(request, *a, **kw)
    wrapper.__name__ = view.__name__
    return wrapper


@_client_only
def dashboard(request):
    u = request.user
    txs = Transaction.objects.filter(Q(sender=u) | Q(receiver=u)).select_related("sender", "receiver")[:8]
    month = timezone.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    sent = Transaction.objects.filter(sender=u, tx_type="transfer", status="completed", created_at__gte=month).aggregate(s=Sum("amount"))["s"] or 0
    received = Transaction.objects.filter(receiver=u, status="completed", created_at__gte=month).aggregate(s=Sum("amount"))["s"] or 0
    held = Transaction.objects.filter(sender=u, status="held")
    return render(request, "client/dashboard.html", {
        "txs": txs, "sent_month": sent, "received_month": received, "held": held,
        "pending_deposits": DepositRequest.objects.filter(user=u, status="pending").count(),
        "pending_withdrawals": WithdrawalRequest.objects.filter(user=u, status="pending").count(),
    })


@_client_only
def transfer(request):
    form = TransferForm(request.POST or None, initial={"recipient_id": request.GET.get("to", "")})
    if request.method == "POST" and form.is_valid():
        try:
            out = services.transfer(request.user, form.cleaned_data["recipient_id"], form.cleaned_data["amount"],
                                    form.cleaned_data["description"], request.device_id, request.country, request.channel)
        except services.WalletError as e:
            form.add_error(None, str(e))
        else:
            level = {"allow": messages.SUCCESS, "review": messages.SUCCESS, "hold": messages.WARNING,
                     "block": messages.ERROR}[out.decision]
            messages.add_message(request, level, out.message)
            return redirect("wallet:receipt", ref=out.transaction.reference)
    recent = (Transaction.objects.filter(sender=request.user, tx_type="transfer", status="completed")
              .select_related("receiver").order_by("-created_at"))
    contacts, seen = [], set()
    for t in recent[:40]:
        if t.receiver and t.receiver_id not in seen:
            seen.add(t.receiver_id)
            contacts.append(t.receiver)
        if len(contacts) == 5:
            break
    return render(request, "client/transfer.html", {"form": form, "contacts": contacts})


@_client_only
def receipt(request, ref):
    tx = get_object_or_404(Transaction, Q(sender=request.user) | Q(receiver=request.user), reference=ref)
    return render(request, "client/receipt.html", {"tx": tx, "risk": getattr(tx, "risk", None)})


@_client_only
def deposit(request):
    form = DepositForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        dep = form.save(commit=False)
        dep.user = request.user
        dep.save()
        messages.success(request, f"Dépôt de {dep.amount:,.0f} Fdj enregistré. Il sera crédité après vérification "
                                  "du reçu.".replace(",", " "))
        return redirect("wallet:dashboard")
    return render(request, "client/deposit.html", {"form": form, "numbers": WALLET_NUMBERS,
                                                   "deposits": DepositRequest.objects.filter(user=request.user)[:5]})


@_client_only
def withdraw(request):
    form = WithdrawForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            out = services.request_withdrawal(request.user, form.cleaned_data["amount"], form.cleaned_data["platform"],
                                              form.cleaned_data["number"], request.device_id, request.country,
                                              request.channel)
        except services.WalletError as e:
            form.add_error(None, str(e))
        else:
            messages.add_message(request, messages.ERROR if out.decision == "block" else messages.SUCCESS, out.message)
            return redirect("wallet:dashboard")
    return render(request, "client/withdraw.html", {"form": form,
                                                    "withdrawals": WithdrawalRequest.objects.filter(user=request.user)[:5]})


@_client_only
def history(request):
    u = request.user
    qs = Transaction.objects.filter(Q(sender=u) | Q(receiver=u)).select_related("sender", "receiver")
    kind = request.GET.get("type")
    if kind in ("transfer", "deposit", "withdrawal"):
        qs = qs.filter(tx_type=kind)
    return render(request, "client/history.html", {"txs": qs[:200], "kind": kind})


@_client_only
def alerts(request):
    cases = FraudCase.objects.filter(user=request.user).select_related("assessment", "assessment__transaction")[:30]
    return render(request, "client/alerts.html", {"cases": cases})
