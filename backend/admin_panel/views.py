"""
Centre de Contrôle — l'espace des administrateurs (humain dans la boucle).

Pages d'origine, conservées : tableau de bord, dépôts, retraits, utilisateurs,
fiche utilisateur, alertes IA, transactions.

Pages ajoutées (cours MLOps) :
  * alerte/<id>     : enquête sur une alerte : signaux calculés, règles déclenchées,
                      versions, décision (fraude confirmée / faux positif / escalade) ;
  * règles          : 21 règles versionnées, activation, retour arrière ;
  * modèles         : registre (production / staging / archivé), promotion, rollback ;
  * monitoring      : dérive des données (PSI), latence, précision des alertes, shadow ;
  * veille IA       : propositions de l'agent, avec leur backtest, à valider ;
  * simulation      : rejoue une vraie attaque à travers le vrai flux de paiement.

Pilotage MLOps (cours, séances 2 à 6) :
  * temps réel      : présence des utilisateurs, flux des opérations et décisions, rafraîchi toutes les 3 s ;
  * gouvernance     : journal des décisions (modèles, règles, alertes, veille), rôles, politique de promotion ;
  * reproductibilité: données, code, graines, environnement, étapes DVC, contrôle d'intégrité des artefacts ;
  * modèles et métriques : modèles comparés, versions du registre, définition de chaque métrique.
"""
import json
from datetime import timedelta
from functools import wraps

import yaml
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q, Sum
from django.db.models.functions import TruncHour
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.models import LoginEvent, User
from fraud import monitoring, rulesets
from fraud.models import RiskAssessment, RuleSetVersion, Watchlist
from fraud.services import active_rules, reset_cache
from fraud.simulator import SCENARIOS
from fraudml import registry
from intel.models import AgentRun, ThreatIntel
from transactions import services
from transactions.models import AnomalyAlert, DepositRequest, Transaction, WithdrawalRequest

from . import insights


def admin_required(view_func):
    @wraps(view_func)
    @login_required
    def wrapper(request, *args, **kwargs):
        if not request.user.is_controller:
            messages.error(request, "Accès réservé aux administrateurs.")
            return redirect("user_dashboard")
        return view_func(request, *args, **kwargs)
    return wrapper


def _clients():
    return User.objects.filter(is_admin=False, is_staff=False)


# ====================================================================== pages d'origine
@admin_required
def admin_dashboard(request):
    now = timezone.now()
    day = now - timedelta(hours=24)

    tx_by_day, labels = [], []
    for i in range(6, -1, -1):
        d = timezone.localdate() - timedelta(days=i)
        tx_by_day.append(Transaction.objects.filter(created_at__date=d).count())
        labels.append(d.strftime("%d/%m"))
    vol = {t: Transaction.objects.filter(transaction_type=t, status="completed").aggregate(s=Sum("amount"))["s"] or 0
           for t in ("transfer", "deposit", "withdrawal")}

    ra = RiskAssessment.objects.filter(created_at__gte=day, is_preview=False)
    hourly = (ra.annotate(h=TruncHour("created_at")).values("h")
              .annotate(n=Count("id"), alerts=Count("id", filter=~Q(decision="allow"))).order_by("h"))
    top_rules = {}
    for hits in ra.exclude(decision="allow").values_list("hits", flat=True)[:2000]:
        for h in hits:
            top_rules[h["name"]] = top_rules.get(h["name"], 0) + 1

    context = {
        "total_users": _clients().count(),
        "active_users": _clients().filter(is_blocked=False).count(),
        "blocked_users": _clients().filter(is_blocked=True).count(),
        "pending_deposits": DepositRequest.objects.filter(status="pending").count(),
        "pending_withdrawals": WithdrawalRequest.objects.filter(status="pending").count(),
        "unresolved_alerts": AnomalyAlert.objects.filter(status="open").count(),
        "total_transactions": Transaction.objects.count(),
        "total_volume": Transaction.objects.filter(status="completed").aggregate(total=Sum("amount"))["total"] or 0,
        "anomaly_count": Transaction.objects.filter(is_anomaly=True).count(),
        "held_amount": Transaction.objects.filter(status="held").aggregate(s=Sum("amount"))["s"] or 0,
        "tx_labels": json.dumps(labels),
        "tx_data": json.dumps(tx_by_day),
        "vol_data": json.dumps([float(vol["transfer"]), float(vol["deposit"]), float(vol["withdrawal"])]),
        "hourly": json.dumps({"labels": [timezone.localtime(r["h"]).strftime("%Hh") for r in hourly],
                              "n": [r["n"] for r in hourly], "alerts": [r["alerts"] for r in hourly]}),
        "stats": monitoring.production_stats(1),
        "top_rules": sorted(top_rules.items(), key=lambda x: -x[1])[:6],
        "rules": active_rules(),
        "model": registry.describe("djib-behavior"),
        "recent_alerts": AnomalyAlert.objects.filter(status="open").select_related("user", "transaction")[:6],
        "recent_deposits": DepositRequest.objects.filter(status="pending").select_related("user")[:5],
        "recent_withdrawals": WithdrawalRequest.objects.filter(status="pending").select_related("user")[:5],
        "intel": ThreatIntel.objects.filter(status="proposed")[:3],
        "scenarios": SCENARIOS,
    }
    return render(request, "admin_panel/dashboard.html", context)


@admin_required
def manage_deposits(request):
    deposits = DepositRequest.objects.select_related("user").order_by("-created_at")
    status_filter = request.GET.get("status", "")
    if status_filter:
        deposits = deposits.filter(status=status_filter)
    return render(request, "admin_panel/deposits.html", {"deposits": deposits, "status_filter": status_filter})


@admin_required
def process_deposit(request, pk):
    deposit = get_object_or_404(DepositRequest.objects.select_related("user"), pk=pk)
    if request.method == "POST":
        action, note = request.POST.get("action"), request.POST.get("admin_note", "")
        if deposit.status != "pending":
            messages.info(request, "Ce dépôt a déjà été traité.")
        elif action == "approve" and deposit.user.is_frozen:
            messages.error(request, f"Compte {deposit.user.djib_id} gelé : le dépôt ne peut pas être crédité.")
        elif action == "approve":
            services.approve_deposit(deposit, note)
            messages.success(request, f"Dépôt de {deposit.amount:,.0f} Fdj approuvé pour {deposit.user.djib_id}"
                             .replace(",", " "))
        elif action == "reject":
            services.reject_deposit(deposit, note)
            messages.warning(request, f"Dépôt refusé pour {deposit.user.djib_id}")
        return redirect("manage_deposits")
    others = DepositRequest.objects.filter(user=deposit.user).exclude(pk=deposit.pk)[:5]
    return render(request, "admin_panel/process_deposit.html", {"deposit": deposit, "others": others})


@admin_required
def manage_withdrawals(request):
    withdrawals = WithdrawalRequest.objects.select_related("user", "transaction__risk").order_by("-created_at")
    status_filter = request.GET.get("status", "")
    if status_filter:
        withdrawals = withdrawals.filter(status=status_filter)
    return render(request, "admin_panel/withdrawals.html", {"withdrawals": withdrawals, "status_filter": status_filter})


@admin_required
def process_withdrawal(request, pk):
    withdrawal = get_object_or_404(WithdrawalRequest.objects.select_related("user", "transaction__risk"), pk=pk)
    if request.method == "POST":
        action, note = request.POST.get("action"), request.POST.get("admin_note", "")
        if withdrawal.status != "pending":
            messages.info(request, "Ce retrait a déjà été traité.")
        elif action in ("approve", "reject") and withdrawal.user.is_frozen:
            messages.error(request, f"Compte {withdrawal.user.djib_id} gelé : le montant reste immobilisé.")
        elif action in ("approve", "reject"):
            services.process_withdrawal(withdrawal, action == "approve", note)
            if action == "approve":
                messages.success(request, f"Retrait de {withdrawal.amount:,.0f} Fdj approuvé pour "
                                          f"{withdrawal.user.djib_id}".replace(",", " "))
            else:
                messages.warning(request, f"Retrait refusé pour {withdrawal.user.djib_id} : le montant lui est rendu.")
        return redirect("manage_withdrawals")
    risk = withdrawal.transaction.risk if withdrawal.transaction and hasattr(withdrawal.transaction, "risk") else None
    return render(request, "admin_panel/process_withdrawal.html", {"withdrawal": withdrawal, "risk": risk})


@admin_required
def manage_users(request):
    users = _clients().annotate(n_alerts=Count("anomaly_alerts")).order_by("-created_at")
    search = request.GET.get("search", "").strip()
    if search:
        users = users.filter(Q(full_name__icontains=search) | Q(djib_id__icontains=search) |
                             Q(email__icontains=search) | Q(phone__icontains=search))
    return render(request, "admin_panel/users.html", {"users": users[:300], "search": search})


@admin_required
def user_detail(request, pk):
    user = get_object_or_404(User, pk=pk)
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "block":
            user.is_blocked, user.blocked_by = True, request.user
            user.blocked_reason = request.POST.get("reason") or "Bloqué par administrateur"
            messages.warning(request, f"Compte {user.djib_id} bloqué.")
        elif action == "freeze":
            amount = services.freeze_account(user, request.user)
            messages.warning(request, f"Compte {user.djib_id} gelé : {amount:,.0f} Fdj immobilisés.".replace(",", " "))
            return redirect("user_detail", pk=pk)
        elif action == "unblock" and user.is_frozen:
            amount = services.unfreeze_account(user)
            messages.success(request, f"Gel levé sur {user.djib_id} : {amount:,.0f} Fdj de nouveau disponibles."
                             .replace(",", " "))
            return redirect("user_detail", pk=pk)
        elif action == "unblock":
            user.is_blocked, user.blocked_reason = False, ""
            messages.success(request, f"Compte {user.djib_id} débloqué.")
        elif action == "sim_swap":
            user.sim_swap_at = timezone.now()
            messages.info(request, "Signal opérateur « SIM-swap » enregistré : les gros transferts de ce compte "
                                   "seront vérifiés pendant 72 h (règle R15).")
        user.save()
        return redirect("user_detail", pk=pk)
    context = {
        "target_user": user,
        "transactions": Transaction.objects.filter(Q(sender=user) | Q(receiver=user))
                                           .select_related("sender", "receiver").order_by("-created_at")[:20],
        "alerts": AnomalyAlert.objects.filter(user=user).order_by("-created_at")[:20],
        "deposits": DepositRequest.objects.filter(user=user).order_by("-created_at")[:10],
        "withdrawals": WithdrawalRequest.objects.filter(user=user).order_by("-created_at")[:10],
        "devices": user.devices.order_by("-last_seen"),
        "logins": LoginEvent.objects.filter(email=user.email)[:10],
        "on_watchlist": Watchlist.objects.filter(user=user).first(),
    }
    return render(request, "admin_panel/user_detail.html", context)


@admin_required
def manage_alerts(request):
    status = request.GET.get("status", "open")
    alerts = AnomalyAlert.objects.select_related("user", "transaction", "transaction__receiver", "assessment")
    if status != "all":
        alerts = alerts.filter(status=status)
    counts = dict(AnomalyAlert.objects.values_list("status").annotate(n=Count("id")))
    return render(request, "admin_panel/alerts.html", {"alerts": alerts.order_by("-priority", "-created_at")[:200],
                                                       "status": status, "counts": counts})


@admin_required
def all_transactions(request):
    transactions = Transaction.objects.select_related("sender", "receiver").order_by("-created_at")
    anomaly_only = request.GET.get("anomaly", "")
    if anomaly_only:
        transactions = transactions.filter(is_anomaly=True)
    status = request.GET.get("status", "")
    if status:
        transactions = transactions.filter(status=status)
    return render(request, "admin_panel/transactions.html", {"transactions": transactions[:300],
                                                             "anomaly_only": anomaly_only, "status": status})


# ====================================================================== enquête sur une alerte
KEY_FEATURES = ("amount", "amount_robust_z", "amount_to_balance", "out_count_10m", "out_count_1h",
                "distinct_recipients_1h", "new_recipient", "recipient_fanin_1h", "pass_through_ratio", "new_device",
                "device_accounts", "failed_logins_1h", "sim_swap_recent", "account_age_days", "keyword_hits")


@admin_required
def alert_detail(request, pk):
    alert = get_object_or_404(AnomalyAlert.objects.select_related("user", "transaction", "transaction__receiver",
                                                                  "assessment"), pk=pk)
    ra = alert.assessment
    feats = ra.features if ra else {}
    tx = alert.transaction
    return render(request, "admin_panel/alert_detail.html", {
        "alert": alert, "ra": ra, "tx": tx,
        "key_feats": [(k, feats.get(k)) for k in KEY_FEATURES if k in feats],
        "history": Transaction.objects.filter(Q(sender=alert.user) | Q(receiver=alert.user))
                                      .select_related("sender", "receiver")[:12],
        "logins": LoginEvent.objects.filter(email=alert.user.email)[:8],
        "on_watchlist": bool(tx and tx.receiver and Watchlist.objects.filter(user=tx.receiver).exists()),
    })


@admin_required
@require_POST
def alert_decision(request, pk):
    """
    Décision de l'administrateur. Elle déplace l'argent si besoin (fonds réservés
    rendus ou libérés) et devient l'étiquette d'entraînement du prochain modèle.
    """
    alert = get_object_or_404(AnomalyAlert, pk=pk)
    action, note = request.POST.get("action"), request.POST.get("notes", "").strip()
    tx = alert.transaction
    if action == "confirm":
        # Sécurité maximale : l'argent saisi reste bloqué et le compte fraudeur est gelé.
        alert.status = "confirmed"
        if tx and tx.status == "held":
            services.seize_held(tx)
        if tx and tx.receiver:
            Watchlist.objects.get_or_create(user=tx.receiver, defaults={"reason": f"Alerte #{alert.pk} : {note[:200]}",
                                                                         "added_by": request.user})
        frozen = services.freeze_account(alert.user, request.user)
        messages.success(request, f"Fraude confirmée. Le transfert reste bloqué, le compte {alert.user.djib_id} est gelé "
                                  f"({frozen:,.0f} Fdj immobilisés) et le destinataire est placé sous surveillance."
                                  .replace(",", " "))
    elif action == "false_positive":
        alert.status = "false_positive"
        if tx and tx.status == "held":
            services.release_held(tx)
        messages.success(request, "Faux positif enregistré. Les fonds réservés ont été envoyés au destinataire.")
    elif action == "escalate":
        alert.status = "escalated"
        messages.info(request, "Alerte transmise au responsable conformité.")
    else:
        return redirect("alert_detail", pk=pk)
    alert.analyst, alert.notes, alert.resolved_at = request.user, note, timezone.now()
    alert.save()
    nxt = AnomalyAlert.objects.filter(status="open").exclude(pk=alert.pk).order_by("-priority", "-created_at").first()
    if nxt and request.POST.get("next"):
        return redirect("alert_detail", pk=nxt.pk)
    return redirect("manage_alerts")


# ====================================================================== pages MLOps
@admin_required
def rules(request):
    if request.method == "POST":
        if "toggle" in request.POST:
            rid, enabled = request.POST["toggle"], request.POST.get("enabled") == "1"
            rs = rulesets.toggle_rule(rid, enabled, request.user)
            messages.success(request, f"Règle {rid} {'activée' if enabled else 'désactivée'} : "
                                      f"nouvelle version {rs.version}.")
        elif "activate" in request.POST:
            rs = rulesets.activate(request.POST["activate"])
            messages.success(request, f"Version {rs.version} réactivée (retour arrière).")
        return redirect("rules")
    engine = active_rules()
    last7 = RiskAssessment.objects.filter(created_at__gte=timezone.now() - timedelta(days=7), is_preview=False)
    fired = {}
    for hits in last7.values_list("hits", flat=True)[:5000]:
        for h in hits:
            fired[h["id"]] = fired.get(h["id"], 0) + 1
    rows = [{"r": r, "fired": fired.get(r.id, 0)} for r in engine.rules]
    return render(request, "admin_panel/rules.html", {"engine": engine, "rows": rows,
                                                      "versions": RuleSetVersion.objects.all()[:15]})


@admin_required
def ruleset_yaml(request, version):
    rs = get_object_or_404(RuleSetVersion, version=version)
    return render(request, "admin_panel/ruleset_yaml.html", {"rs": rs,
                                                             "n": len(yaml.safe_load(rs.yaml_text)["rules"])})


@admin_required
def models_view(request):
    if request.method == "POST":
        name = request.POST["name"]
        approver = request.user.get_full_name() or request.user.get_username()
        note = request.POST.get("note", "").strip()
        try:
            if request.POST.get("action") == "rollback":
                v = registry.rollback(name, approver=approver, note=note)
                messages.success(request, f"Retour arrière : {name} {v} est de nouveau en production.")
            elif request.POST.get("action") == "promote":
                # Politique de promotion (séance 4) : approbation documentée obligatoire
                registry.promote(name, request.POST["version"], approver, note)
                messages.success(request, f"{name} {request.POST['version']} promu en production "
                                          f"(approuvé par {approver}).")
        except (ValueError, RuntimeError) as exc:
            messages.error(request, str(exc))
        reset_cache()
        return redirect("models")
    models = {name: {**entry, "delivery": registry.delivery_metrics(name)}
              for name, entry in registry.load_index()["models"].items()}
    return render(request, "admin_panel/models.html", {"models": models,
                                                       "stats": monitoring.production_stats(7)})


@admin_required
def monitoring_view(request):
    return render(request, "admin_panel/monitoring.html", {
        "stats": monitoring.production_stats(7), "drift": monitoring.data_drift(7),
        "checks": monitoring.incident_checks(7),
        "hist": json.dumps(monitoring.score_histogram(7))})


@admin_required
def intel(request):
    if request.method == "POST":
        item = get_object_or_404(ThreatIntel, pk=request.POST["pk"])
        if request.POST["action"] == "approve" and item.proposed_rule:
            rule = {**item.proposed_rule, "origin": "agent"}
            kw = rule.pop("_keywords", None)
            rs = rulesets.add_rule(rule, "agent", f"Veille : {item.title[:120]}", request.user, kw)
            item.status = "published"
            messages.success(request, f"Règle {rule['id']} publiée (version {rs.version}). Le site et l'application "
                                      "mobile l'appliquent immédiatement.")
        else:
            item.status = "rejected"
            messages.info(request, "Proposition rejetée.")
        item.reviewed_by = request.user
        item.save()
        return redirect("intel")
    status = request.GET.get("status", "")
    qs = ThreatIntel.objects.exclude(status="irrelevant")
    if status:
        qs = qs.filter(status=status)
    return render(request, "admin_panel/intel.html", {"items": qs[:100], "runs": AgentRun.objects.all()[:5],
                                                      "status": status})


@admin_required
@require_POST
def simulate(request):
    """Rejoue une attaque réelle à travers le vrai flux de paiement (démonstration de soutenance)."""
    from fraud.simulator import run_scenario
    messages.info(request, run_scenario(request.POST.get("scenario", "ato_drain")))
    return redirect("manage_alerts")


# ====================================================================== pilotage MLOps
@admin_required
def live(request):
    return render(request, "admin_panel/live.html", {"snap": insights.live_snapshot()})


@admin_required
def live_feed(request):
    """Même instantané en JSON : la page le relit toutes les 3 secondes."""
    return JsonResponse(insights.live_snapshot())


@admin_required
def governance(request):
    return render(request, "admin_panel/governance.html", {"g": insights.governance()})


@admin_required
def reproducibility(request):
    check = request.method == "POST"
    data = insights.reproducibility(check_integrity=check)
    if check:
        messages.success(request, "Empreintes SHA-256 des artefacts recalculées à l'instant.")
    return render(request, "admin_panel/reproducibility.html", {"r": data})


@admin_required
def models_metrics(request):
    return render(request, "admin_panel/models_metrics.html", {"m": insights.models_and_metrics()})
