"""
Centre de risque — l'interface des analystes (humain dans la boucle).

Écrans : vue d'ensemble · file de revue · dossier · clients · dépôts/retraits ·
règles (versions, activation, rollback) · modèles (registre, shadow, rollback) ·
monitoring (drift) · veille IA (propositions de l'agent) · simulateur d'attaques.
"""
import json
from datetime import timedelta
from functools import wraps

import yaml
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q, Sum
from django.db.models.functions import TruncHour
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.models import LoginEvent, User
from fraud import monitoring, rulesets
from fraud.models import FraudCase, RiskAssessment, RuleSetVersion, Watchlist
from fraud.services import active_rules, reset_cache
from fraudml import registry
from intel.models import AgentRun, ThreatIntel
from wallet import services as wallet
from wallet.models import DepositRequest, Transaction, WithdrawalRequest


def analyst_required(view):
    @wraps(view)
    @login_required
    def wrapper(request, *a, **kw):
        if not (request.user.is_analyst or request.user.is_staff):
            messages.error(request, "Accès réservé à l'équipe risque.")
            return redirect("wallet:dashboard")
        return view(request, *a, **kw)
    return wrapper


@analyst_required
def overview(request):
    now = timezone.now()
    day = now - timedelta(hours=24)
    ra = RiskAssessment.objects.filter(created_at__gte=day, is_preview=False)
    hourly = (ra.annotate(h=TruncHour("created_at")).values("h")
              .annotate(n=Count("id"), alerts=Count("id", filter=~Q(decision="allow"))).order_by("h"))
    top_rules = {}
    for hits in ra.exclude(decision="allow").values_list("hits", flat=True)[:2000]:
        for h in hits:
            top_rules[h["name"]] = top_rules.get(h["name"], 0) + 1
    ctx = {
        "stats": monitoring.production_stats(1),
        "volume_24h": Transaction.objects.filter(created_at__gte=day, status="completed").aggregate(s=Sum("amount"))["s"] or 0,
        "held_amount": Transaction.objects.filter(status="held").aggregate(s=Sum("amount"))["s"] or 0,
        "open_cases": FraudCase.objects.filter(status="open").select_related("user", "assessment")[:8],
        "users": User.objects.filter(is_analyst=False, is_staff=False).count(),
        "blocked": User.objects.filter(is_blocked=True).count(),
        "pending_deposits": DepositRequest.objects.filter(status="pending").count(),
        "pending_withdrawals": WithdrawalRequest.objects.filter(status="pending").count(),
        "chart": json.dumps({"labels": [timezone.localtime(r["h"]).strftime("%Hh") for r in hourly],
                             "n": [r["n"] for r in hourly], "alerts": [r["alerts"] for r in hourly]}),
        "top_rules": sorted(top_rules.items(), key=lambda x: -x[1])[:6],
        "rules": active_rules(), "model": registry.describe("djib-behavior"),
        "intel": ThreatIntel.objects.exclude(status="irrelevant")[:4],
    }
    return render(request, "riskcenter/overview.html", ctx)


@analyst_required
def cases(request):
    status = request.GET.get("status", "open")
    qs = FraudCase.objects.select_related("user", "assessment", "assessment__transaction", "assessment__transaction__receiver")
    if status != "all":
        qs = qs.filter(status=status)
    counts = dict(FraudCase.objects.values_list("status").annotate(n=Count("id")))
    return render(request, "riskcenter/cases.html", {"cases": qs[:200], "status": status, "counts": counts})


@analyst_required
def case_detail(request, pk):
    case = get_object_or_404(FraudCase.objects.select_related("user", "assessment", "assessment__transaction"), pk=pk)
    ra = case.assessment
    tx = ra.transaction
    feats = ra.features
    key_feats = [(k, feats.get(k)) for k in ("amount", "amount_robust_z", "amount_to_balance", "out_count_10m",
                                              "out_count_1h", "distinct_recipients_1h", "new_recipient",
                                              "recipient_fanin_1h", "pass_through_ratio", "new_device",
                                              "device_accounts", "failed_logins_1h", "sim_swap_recent",
                                              "account_age_days", "keyword_hits") if k in feats]
    history = (Transaction.objects.filter(Q(sender=case.user) | Q(receiver=case.user))
               .select_related("sender", "receiver")[:15])
    return render(request, "riskcenter/case_detail.html", {
        "case": case, "ra": ra, "tx": tx, "key_feats": key_feats, "history": history,
        "logins": LoginEvent.objects.filter(email=case.user.email)[:8],
        "on_watchlist": tx and tx.receiver and Watchlist.objects.filter(user=tx.receiver).exists()})


@analyst_required
@require_POST
def case_resolve(request, pk):
    case = get_object_or_404(FraudCase, pk=pk)
    action = request.POST.get("action")
    tx = case.assessment.transaction
    note = request.POST.get("notes", "").strip()
    if action == "confirm":
        case.status = "confirmed"
        if tx and tx.status == "held":
            wallet.reverse_held(tx)
        if tx and tx.receiver:
            Watchlist.objects.get_or_create(user=tx.receiver, defaults={"reason": f"Dossier #{case.pk}: {note[:200]}",
                                                                         "added_by": request.user})
        if request.POST.get("block_sender"):
            case.user.is_blocked, case.user.blocked_by = True, request.user
            case.user.blocked_reason = f"Décision analyste, dossier #{case.pk}"
            case.user.save(update_fields=["is_blocked", "blocked_reason", "blocked_by"])
        messages.success(request, "Fraude confirmée. Fonds restitués et destinataire placé sous surveillance.")
    elif action == "false_positive":
        case.status = "false_positive"
        if tx and tx.status == "held":
            wallet.release_held(tx)
        messages.success(request, "Faux positif enregistré. Les fonds ont été libérés.")
    elif action == "escalate":
        case.status = "escalated"
        messages.info(request, "Dossier escaladé au responsable conformité.")
    case.analyst, case.notes, case.resolved_at = request.user, note, timezone.now()
    case.save()
    nxt = FraudCase.objects.filter(status="open").exclude(pk=case.pk).first()
    return redirect("risk:case", pk=nxt.pk) if nxt and request.POST.get("next") else redirect("risk:cases")


@analyst_required
def users(request):
    q = request.GET.get("q", "").strip()
    qs = User.objects.filter(is_analyst=False, is_staff=False).annotate(n_cases=Count("fraud_cases"))
    if q:
        qs = qs.filter(Q(djib_id__icontains=q) | Q(full_name__icontains=q) | Q(email__icontains=q) | Q(phone__icontains=q))
    return render(request, "riskcenter/users.html", {"users": qs.order_by("-n_cases", "-created_at")[:200], "q": q})


@analyst_required
def user_detail(request, pk):
    u = get_object_or_404(User, pk=pk)
    if request.method == "POST":
        act = request.POST.get("action")
        if act == "block":
            u.is_blocked, u.blocked_by, u.blocked_reason = True, request.user, request.POST.get("reason", "Décision analyste")
        elif act == "unblock":
            u.is_blocked, u.blocked_reason = False, ""
        elif act == "sim_swap":
            u.sim_swap_at = timezone.now()
            messages.info(request, "Signal opérateur « SIM-swap » enregistré (démonstration de la règle R15).")
        u.save()
        return redirect("risk:user", pk=pk)
    return render(request, "riskcenter/user_detail.html", {
        "u": u, "txs": Transaction.objects.filter(Q(sender=u) | Q(receiver=u)).select_related("sender", "receiver")[:25],
        "cases": FraudCase.objects.filter(user=u).select_related("assessment")[:10],
        "devices": u.devices.all(), "logins": LoginEvent.objects.filter(email=u.email)[:10]})


@analyst_required
def payments(request):
    if request.method == "POST":
        kind, pk, ok = request.POST["kind"], request.POST["pk"], request.POST["action"] == "approve"
        note = request.POST.get("note", "")
        if kind == "deposit":
            dep = get_object_or_404(DepositRequest, pk=pk, status="pending")
            if ok:
                wallet.approve_deposit(dep, note)
            else:
                dep.status, dep.admin_note, dep.processed_at = "rejected", note, timezone.now()
                dep.save()
        else:
            wallet.process_withdrawal(get_object_or_404(WithdrawalRequest, pk=pk, status="pending"), ok, note)
        messages.success(request, "Demande traitée.")
        return redirect("risk:payments")
    return render(request, "riskcenter/payments.html", {
        "deposits": DepositRequest.objects.filter(status="pending").select_related("user"),
        "withdrawals": WithdrawalRequest.objects.filter(status="pending").select_related("user", "transaction__risk"),
        "done": list(DepositRequest.objects.exclude(status="pending").select_related("user")[:8])})


@analyst_required
def rules(request):
    if request.method == "POST":
        if "toggle" in request.POST:
            rid, en = request.POST["toggle"], request.POST.get("enabled") == "1"
            rs = rulesets.toggle_rule(rid, en, request.user)
            messages.success(request, f"Règle {rid} {'activée' if en else 'désactivée'} — nouvelle version {rs.version}.")
        elif "activate" in request.POST:
            rs = rulesets.activate(request.POST["activate"])
            messages.success(request, f"Version {rs.version} réactivée (rollback).")
        return redirect("risk:rules")
    engine = active_rules()
    last7 = RiskAssessment.objects.filter(created_at__gte=timezone.now() - timedelta(days=7), is_preview=False)
    fired = {}
    for hits in last7.values_list("hits", flat=True)[:5000]:
        for h in hits:
            fired[h["id"]] = fired.get(h["id"], 0) + 1
    rows = [{"r": r, "fired": fired.get(r.id, 0)} for r in engine.rules]
    return render(request, "riskcenter/rules.html", {"engine": engine, "rows": rows,
                                                     "versions": RuleSetVersion.objects.all()[:15]})


@analyst_required
def models_view(request):
    if request.method == "POST":
        name = request.POST["name"]
        if request.POST.get("action") == "rollback":
            v = registry.rollback(name)
            messages.success(request, f"Rollback effectué : {name} {v} est de nouveau en production.")
        elif request.POST.get("action") == "promote":
            registry.set_stage(name, request.POST["version"], "production")
            messages.success(request, f"{name} {request.POST['version']} promu en production.")
        reset_cache()
        return redirect("risk:models")
    idx = registry.load_index()
    return render(request, "riskcenter/models.html", {"models": idx["models"], "stats": monitoring.production_stats(7)})


@analyst_required
def monitor(request):
    drift = monitoring.data_drift(7)
    return render(request, "riskcenter/monitoring.html", {
        "stats": monitoring.production_stats(7), "drift": drift,
        "hist": json.dumps(monitoring.score_histogram(7))})


@analyst_required
def intel(request):
    if request.method == "POST":
        item = get_object_or_404(ThreatIntel, pk=request.POST["pk"])
        if request.POST["action"] == "approve" and item.proposed_rule:
            rule = {**item.proposed_rule, "origin": "agent"}
            kw = item.proposed_rule.get("_keywords")
            rule.pop("_keywords", None)
            rs = rulesets.add_rule(rule, "agent", f"Veille : {item.title[:120]}", request.user, kw)
            item.status = "published"
            messages.success(request, f"Règle {rule['id']} publiée — version {rs.version}. "
                                      "Le site et l'application mobile l'appliquent immédiatement.")
        else:
            item.status = "rejected"
            messages.info(request, "Proposition rejetée.")
        item.reviewed_by = request.user
        item.save()
        return redirect("risk:intel")
    status = request.GET.get("status", "")
    qs = ThreatIntel.objects.all()
    if status:
        qs = qs.filter(status=status)
    return render(request, "riskcenter/intel.html", {"items": qs[:100], "runs": AgentRun.objects.all()[:5],
                                                     "status": status})


@analyst_required
def ruleset_yaml(request, version):
    rs = get_object_or_404(RuleSetVersion, version=version)
    return render(request, "riskcenter/ruleset_yaml.html", {"rs": rs, "n": len(yaml.safe_load(rs.yaml_text)["rules"])})


@analyst_required
@require_POST
def simulate(request):
    """Rejoue un scénario d'attaque en direct (démonstration soutenance)."""
    from fraud.simulator import run_scenario
    name = request.POST.get("scenario", "ato_drain")
    report = run_scenario(name)
    messages.info(request, report)
    return redirect("risk:cases")
