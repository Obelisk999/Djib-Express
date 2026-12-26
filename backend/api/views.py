"""
API REST v1 — consommée par l'application Flutter et par la jauge de risque
en direct du site. Authentification par jeton (`Authorization: Token <clé>`).

L'agent de veille utilise des points d'entrée dédiés protégés par un jeton de
service (`X-Agent-Token`), sans compte utilisateur.
"""
from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.contrib.auth import authenticate
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, authentication_classes, parser_classes, permission_classes
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny, BasePermission
from rest_framework.response import Response

from accounts.forms import RegisterForm
from accounts.models import LoginEvent, User
from accounts.security import record_login
from fraud import monitoring
from fraud.services import active_rules, score_operation
from intel.models import AgentRun, ThreatIntel
from transactions import services
from transactions.models import AnomalyAlert, DepositRequest, Transaction, WithdrawalRequest

from .serializers import (
    AlertSerializer,
    DepositSerializer,
    IntelSerializer,
    RiskSerializer,
    TransactionSerializer,
    UserSerializer,
    WithdrawalSerializer,
)


class IsAdmin(BasePermission):
    """Administrateur du Centre de Contrôle (is_admin d'origine, ou staff)."""

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_controller)


class IsAgent(BasePermission):
    def has_permission(self, request, view):
        return request.headers.get("X-Agent-Token") == settings.FRAUD["AGENT_TOKEN"]


def _amount(v):
    try:
        a = Decimal(str(v)).quantize(Decimal(1))
    except (InvalidOperation, TypeError):
        return None
    return a if a > 0 else None


# ------------------------------------------------------------------ authentification
@api_view(["POST"])
@permission_classes([AllowAny])
def login_view(request):
    email = (request.data.get("email") or "").lower()
    user = authenticate(request, email=email, password=request.data.get("password", ""))
    record_login(request, email, user, user is not None)
    if user is None:
        return Response({"detail": "E-mail ou mot de passe incorrect."}, status=401)
    token, _ = Token.objects.get_or_create(user=user)
    return Response({"token": token.key, "user": UserSerializer(user).data})


@api_view(["POST"])
@permission_classes([AllowAny])
def register_view(request):
    form = RegisterForm(request.data)
    if not form.is_valid():
        return Response({"errors": form.errors}, status=400)
    user = form.save()
    record_login(request, user.email, user, True)
    token = Token.objects.create(user=user)
    return Response({"token": token.key, "user": UserSerializer(user).data}, status=201)


@api_view(["POST"])
def logout_view(request):
    Token.objects.filter(user=request.user).delete()
    return Response(status=204)


@api_view(["GET"])
def me(request):
    return Response(UserSerializer(request.user).data)


@api_view(["GET"])
def security(request):
    """Appareils connus et dernières connexions : le client repère lui-même un accès suspect."""
    devices = [{"device_id": d.device_id, "label": d.label, "trusted": d.trusted, "first_seen": d.first_seen,
                "last_seen": d.last_seen, "current": d.device_id == request.device_id}
               for d in request.user.devices.order_by("-last_seen")[:20]]
    logins = [{"created_at": e.created_at, "success": e.success, "ip": e.ip, "channel": e.channel,
               "device_id": e.device_id}
              for e in LoginEvent.objects.filter(email=request.user.email)[:12]]
    return Response({"devices": devices, "logins": logins})


@api_view(["POST"])
def change_password(request):
    """
    Changement de mot de passe depuis l'app. `User.set_password` horodate le
    changement : pendant 24 h, les gros transferts vers de nouveaux
    destinataires sont vérifiés (règle anti prise de contrôle de compte).
    """
    from django.contrib.auth.forms import PasswordChangeForm
    form = PasswordChangeForm(request.user, request.data)
    if not form.is_valid():
        return Response({"errors": {k: [str(m) for m in v] for k, v in form.errors.items()}}, status=400)
    form.save()
    return Response({"detail": "Mot de passe modifié. Par sécurité, les gros transferts vers de nouveaux "
                               "destinataires seront vérifiés pendant 24 h."})


# ------------------------------------------------------------------ portefeuille
@api_view(["GET"])
def dashboard(request):
    u = request.user
    month = timezone.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    txs = Transaction.objects.filter(Q(sender=u) | Q(receiver=u)).select_related("sender", "receiver")[:8]
    return Response({
        "user": UserSerializer(u).data,
        "sent_month": Transaction.objects.filter(sender=u, transaction_type="transfer", status="completed",
                                                 created_at__gte=month).aggregate(s=Sum("amount"))["s"] or 0,
        "received_month": Transaction.objects.filter(receiver=u, status="completed",
                                                     created_at__gte=month).aggregate(s=Sum("amount"))["s"] or 0,
        "pending_deposits": DepositRequest.objects.filter(user=u, status="pending").count(),
        "pending_withdrawals": WithdrawalRequest.objects.filter(user=u, status="pending").count(),
        "held": TransactionSerializer(Transaction.objects.filter(sender=u, status="held"), many=True,
                                      context={"request": request}).data,
        "recent": TransactionSerializer(txs, many=True, context={"request": request}).data,
        "rules_version": active_rules().version,
        "support_number": settings.SUPPORT_NUMBER,
    })


@api_view(["GET"])
def transactions(request):
    u = request.user
    qs = Transaction.objects.filter(Q(sender=u) | Q(receiver=u)).select_related("sender", "receiver")
    if request.GET.get("type") in ("transfer", "deposit", "withdrawal"):
        qs = qs.filter(transaction_type=request.GET["type"])
    return Response(TransactionSerializer(qs[:200], many=True, context={"request": request}).data)


@api_view(["GET"])
def lookup(request):
    """Confirme le nom du destinataire avant l'envoi (anti-erreur et anti-usurpation)."""
    u = User.objects.filter(djib_id__iexact=request.GET.get("id", "")).first()
    if not u or u.pk == request.user.pk:
        return Response({"found": False}, status=404)
    parts = u.full_name.split()
    masked = parts[0] + (" " + parts[-1][0] + "." if len(parts) > 1 else "")
    return Response({"found": True, "djib_id": u.djib_id, "name": masked})


@api_view(["POST"])
def risk_preview(request):
    """
    Aperçu du risque EN DIRECT pendant la saisie (aucun argent ne bouge).
    Sert la jauge animée du site et de l'app : l'utilisateur voit pourquoi une
    opération serait vérifiée AVANT de la confirmer (transparence).
    """
    amount = _amount(request.data.get("amount"))
    if amount is None:
        return Response({"detail": "Montant invalide."}, status=400)
    receiver = User.objects.filter(djib_id__iexact=request.data.get("recipient_id", "")).first()
    res, ra, _ = score_operation(request.user, amount=amount, tx_type="transfer", receiver=receiver,
                                 description=request.data.get("description", ""), device_id=request.device_id,
                                 country=request.country, preview=True)
    return Response({**RiskSerializer(ra).data, "receiver_found": receiver is not None,
                     "explanation": res.explanation})


@api_view(["POST"])
def transfer(request):
    amount = _amount(request.data.get("amount"))
    if amount is None:
        return Response({"detail": "Montant invalide."}, status=400)
    try:
        out = services.transfer(request.user, request.data.get("recipient_id", ""), amount,
                                request.data.get("description", ""), request.device_id, request.country,
                                request.channel)
    except services.WalletError as e:
        return Response({"detail": str(e)}, status=400)
    request.user.refresh_from_db()
    return Response({"decision": out.decision, "score": out.score, "message": out.message, "reasons": out.reasons,
                     "transaction": TransactionSerializer(out.transaction, context={"request": request}).data,
                     "balance": request.user.balance}, status=201)


@api_view(["GET", "POST"])
@parser_classes([MultiPartParser, FormParser, JSONParser])
def deposits(request):
    if request.method == "POST":
        if request.user.is_blocked:
            return Response({"detail": request.user.blocked_reason or
                             "Votre compte est bloqué. Contactez l'administrateur."}, status=403)
        s = DepositSerializer(data=request.data, context={"request": request})
        s.is_valid(raise_exception=True)
        s.save(user=request.user)
        return Response(s.data, status=201)
    return Response(DepositSerializer(DepositRequest.objects.filter(user=request.user).select_related("user")[:50],
                                      many=True, context={"request": request}).data)


@api_view(["GET", "POST"])
def withdrawals(request):
    if request.method == "POST":
        amount = _amount(request.data.get("amount"))
        if amount is None:
            return Response({"detail": "Montant invalide."}, status=400)
        try:
            out = services.request_withdrawal(request.user, amount, request.data.get("platform", "waafi"),
                                              request.data.get("receiver_number", ""), request.device_id,
                                              request.country, request.channel)
        except services.WalletError as e:
            return Response({"detail": str(e)}, status=400)
        return Response({"decision": out.decision, "message": out.message}, status=201)
    return Response(WithdrawalSerializer(WithdrawalRequest.objects.filter(user=request.user)
                                         .select_related("user", "transaction__risk")[:50], many=True).data)


@api_view(["GET"])
def my_alerts(request):
    qs = AnomalyAlert.objects.filter(user=request.user).select_related("assessment", "transaction", "user")
    return Response(AlertSerializer(qs[:50], many=True).data)


@api_view(["GET"])
@permission_classes([AllowAny])
def wallets(request):
    """Numéros de réception des dépôts (Waafi, Saba, CAC, D-Money) : affichés à l'étape 1 du dépôt."""
    return Response(settings.DEPOSIT_WALLETS)


@api_view(["GET"])
@permission_classes([AllowAny])
def rules_version(request):
    """Les apps interrogent ce point pour savoir si les règles ont changé (mise à jour à chaud)."""
    e = active_rules()
    return Response({"version": e.version, "n_rules": len([r for r in e.rules if r.enabled]),
                     "categories": sorted({r.category for r in e.rules}),
                     "rules": [{"id": r.id, "name": r.name, "category": r.category, "origin": r.origin,
                                "description": r.description} for r in e.rules if r.enabled]})


# ------------------------------------------------------------------ analystes
@api_view(["GET"])
@permission_classes([IsAdmin])
def risk_overview(request):
    return Response({"stats": monitoring.production_stats(1),
                     "open_alerts": AnomalyAlert.objects.filter(status="open").count(),
                     "pending_deposits": DepositRequest.objects.filter(status="pending").count(),
                     "pending_withdrawals": WithdrawalRequest.objects.filter(status="pending").count(),
                     "users": User.objects.filter(is_admin=False, is_staff=False).count(),
                     "held_amount": Transaction.objects.filter(status="held").aggregate(s=Sum("amount"))["s"] or 0,
                     "proposed_rules": ThreatIntel.objects.filter(status="proposed").count(),
                     "rules_version": active_rules().version})


@api_view(["GET"])
@permission_classes([IsAdmin])
def alerts(request):
    st = request.GET.get("status", "open")
    qs = AnomalyAlert.objects.select_related("assessment", "transaction", "transaction__receiver", "user")
    if st != "all":
        qs = qs.filter(status=st)
    return Response(AlertSerializer(qs.order_by("-priority", "-created_at")[:100], many=True).data)


@api_view(["POST"])
@permission_classes([IsAdmin])
def alert_resolve(request, pk):
    """Même décision que la page web : déplace l'argent réservé et étiquette l'exemple pour le réentraînement."""
    from fraud.models import Watchlist
    alert = get_object_or_404(AnomalyAlert, pk=pk, status="open")
    action = request.data.get("action")
    tx = alert.transaction
    if action == "confirm":
        alert.status = "confirmed"
        if tx and tx.status == "held":
            services.seize_held(tx)
        services.freeze_account(alert.user, request.user)
        if tx and tx.receiver:
            Watchlist.objects.get_or_create(user=tx.receiver, defaults={"reason": f"Alerte #{alert.pk}",
                                                                         "added_by": request.user})
    elif action == "false_positive":
        alert.status = "false_positive"
        if tx and tx.status == "held":
            services.release_held(tx)
    elif action == "escalate":
        alert.status = "escalated"
    else:
        return Response({"detail": "action ∈ {confirm, false_positive, escalate}"}, status=400)
    alert.analyst, alert.notes, alert.resolved_at = request.user, request.data.get("notes", ""), timezone.now()
    alert.save()
    return Response(AlertSerializer(alert).data)


# ---- dépôts, retraits, utilisateurs : mêmes actions que le Centre de Contrôle web
@api_view(["GET"])
@permission_classes([IsAdmin])
def admin_deposits(request):
    qs = DepositRequest.objects.select_related("user")
    if request.GET.get("status"):
        qs = qs.filter(status=request.GET["status"])
    return Response(DepositSerializer(qs[:100], many=True, context={"request": request}).data)


@api_view(["POST"])
@permission_classes([IsAdmin])
def admin_deposit_process(request, pk):
    dep = get_object_or_404(DepositRequest, pk=pk)
    if dep.status != "pending":
        return Response({"detail": "Ce dépôt a déjà été traité."}, status=409)
    if request.data.get("action") == "approve" and dep.user.is_frozen:
        return Response({"detail": "Compte gelé : le dépôt ne peut pas être crédité."}, status=409)
    if request.data.get("action") == "approve":
        services.approve_deposit(dep, request.data.get("admin_note", ""))
    elif request.data.get("action") == "reject":
        services.reject_deposit(dep, request.data.get("admin_note", ""))
    else:
        return Response({"detail": "action ∈ {approve, reject}"}, status=400)
    dep.refresh_from_db()
    return Response(DepositSerializer(dep, context={"request": request}).data)


@api_view(["GET"])
@permission_classes([IsAdmin])
def admin_withdrawals(request):
    qs = WithdrawalRequest.objects.select_related("user", "transaction__risk")
    if request.GET.get("status"):
        qs = qs.filter(status=request.GET["status"])
    return Response(WithdrawalSerializer(qs[:100], many=True).data)


@api_view(["POST"])
@permission_classes([IsAdmin])
def admin_withdrawal_process(request, pk):
    wd = get_object_or_404(WithdrawalRequest, pk=pk)
    if wd.status != "pending":
        return Response({"detail": "Ce retrait a déjà été traité."}, status=409)
    action = request.data.get("action")
    if action not in ("approve", "reject"):
        return Response({"detail": "action ∈ {approve, reject}"}, status=400)
    if wd.user.is_frozen:
        return Response({"detail": "Compte gelé : le montant reste immobilisé."}, status=409)
    services.process_withdrawal(wd, action == "approve", request.data.get("admin_note", ""))
    wd.refresh_from_db()
    return Response(WithdrawalSerializer(wd).data)


@api_view(["GET"])
@permission_classes([IsAdmin])
def admin_users(request):
    qs = User.objects.filter(is_admin=False, is_staff=False).order_by("-created_at")
    q = request.GET.get("search", "").strip()
    if q:
        qs = qs.filter(Q(full_name__icontains=q) | Q(djib_id__icontains=q) | Q(email__icontains=q) |
                       Q(phone__icontains=q))
    return Response(UserSerializer(qs[:200], many=True).data)


@api_view(["GET", "POST"])
@permission_classes([IsAdmin])
def admin_user(request, pk):
    u = get_object_or_404(User, pk=pk)
    if request.method == "POST":
        action = request.data.get("action")
        if action == "block":
            u.is_blocked, u.blocked_by = True, request.user
            u.blocked_reason = request.data.get("reason") or "Bloqué par administrateur"
            u.save()
        elif action == "freeze":
            services.freeze_account(u, request.user)
        elif action == "unblock" and u.is_frozen:     # levée du gel : le solde immobilisé est rendu
            services.unfreeze_account(u)
        elif action == "unblock":
            u.is_blocked, u.blocked_reason = False, ""
            u.save()
        else:
            return Response({"detail": "action ∈ {block, freeze, unblock}"}, status=400)
    txs = Transaction.objects.filter(Q(sender=u) | Q(receiver=u)).select_related("sender", "receiver")[:20]
    return Response({"user": UserSerializer(u).data,
                     "transactions": TransactionSerializer(txs, many=True, context={"request": request}).data,
                     "alerts": AlertSerializer(AnomalyAlert.objects.filter(user=u)[:20], many=True).data})


@api_view(["GET"])
@permission_classes([IsAdmin])
def admin_transactions(request):
    qs = Transaction.objects.select_related("sender", "receiver")
    if request.GET.get("anomaly"):
        qs = qs.filter(is_anomaly=True)
    return Response(TransactionSerializer(qs[:200], many=True, context={"request": request}).data)


@api_view(["GET"])
@permission_classes([IsAdmin])
def intel_feed(request):
    return Response(IntelSerializer(ThreatIntel.objects.exclude(status="irrelevant")[:50], many=True).data)


@api_view(["POST"])
@permission_classes([IsAdmin])
def intel_decision(request, pk):
    from fraud import rulesets
    item = get_object_or_404(ThreatIntel, pk=pk)
    if request.data.get("action") == "approve" and item.proposed_rule:
        rule = {**item.proposed_rule, "origin": "agent"}
        kw = rule.pop("_keywords", None)
        rs = rulesets.add_rule(rule, "agent", f"Veille : {item.title[:120]}", request.user, kw)
        item.status = "published"
        item.save()
        return Response({"status": "published", "rules_version": rs.version})
    item.status = "rejected"
    item.save()
    return Response({"status": "rejected"})


# ------------------------------------------------------------------ agent de veille
@api_view(["GET", "POST"])
@authentication_classes([])
@permission_classes([IsAgent])
def agent_intel(request):
    """
    GET  → empreintes déjà connues (déduplication) + règles actives (contexte de l'agent)
    POST → l'agent pousse une menace analysée (et éventuellement une règle + son backtest).
           Si `auto_publish` est vrai ET que le backtest est sûr, la règle est publiée
           directement en mode « review » (jamais en « hold/block » sans humain).
    """
    if request.method == "GET":
        e = active_rules()
        return Response({"fingerprints": list(ThreatIntel.objects.values_list("fingerprint", flat=True)),
                         "rules": e.config, "rules_version": e.version})
    d = request.data
    item, created = ThreatIntel.objects.update_or_create(
        fingerprint=d["fingerprint"],
        defaults={k: d.get(k) for k in ("title", "url", "source", "published_at", "summary", "technique", "category",
                                         "severity", "relevance", "indicators", "proposed_rule", "backtest",
                                         "analysis_engine") if k in d} | {"status": d.get("status", "analysed")})
    published = None
    if d.get("auto_publish") and item.proposed_rule and (item.backtest or {}).get("safe"):
        from fraud import rulesets
        rule = {**item.proposed_rule, "origin": "agent", "action": "review"}
        kw = rule.pop("_keywords", None)
        published = rulesets.add_rule(rule, "agent", f"Auto-publication (mode revue) : {item.title[:100]}",
                                      None, kw).version
        item.status = "published"
        item.save(update_fields=["status"])
    return Response({"id": item.pk, "created": created, "published_version": published},
                    status=201 if created else 200)


@api_view(["POST"])
@authentication_classes([])
@permission_classes([IsAgent])
def agent_run(request):
    d = request.data
    AgentRun.objects.create(finished_at=timezone.now(), **{k: d.get(k, 0) for k in ("fetched", "new_items", "proposals", "published")},
                            engine=d.get("engine", ""), log=d.get("log", "")[:20000])
    return Response(status=status.HTTP_201_CREATED)
