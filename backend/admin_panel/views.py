from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum, Count, Q
from django.utils import timezone
from datetime import timedelta
import json

from accounts.models import User
from transactions.models import Transaction, DepositRequest, WithdrawalRequest, AnomalyAlert


def admin_required(view_func):
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        if not (request.user.is_admin or request.user.is_staff):
            messages.error(request, 'Accès réservé aux administrateurs.')
            return redirect('user_dashboard')
        return view_func(request, *args, **kwargs)
    wrapper.__name__ = view_func.__name__
    return wrapper


@admin_required
def admin_dashboard(request):
    now = timezone.now()
    today = now.date()
    week_ago = now - timedelta(days=7)
    month_ago = now - timedelta(days=30)

    total_users = User.objects.filter(is_admin=False, is_staff=False).count()
    active_users = User.objects.filter(is_admin=False, is_staff=False, is_blocked=False).count()
    blocked_users = User.objects.filter(is_blocked=True).count()

    pending_deposits = DepositRequest.objects.filter(status='pending').count()
    pending_withdrawals = WithdrawalRequest.objects.filter(status='pending').count()
    unresolved_alerts = AnomalyAlert.objects.filter(is_resolved=False).count()

    total_transactions = Transaction.objects.count()
    total_volume = Transaction.objects.aggregate(total=Sum('amount'))['total'] or 0
    anomaly_count = Transaction.objects.filter(is_anomaly=True).count()

    # Chart data: transactions par jour (7 derniers jours)
    tx_by_day = []
    labels = []
    for i in range(6, -1, -1):
        day = now - timedelta(days=i)
        count = Transaction.objects.filter(
            created_at__date=day.date()
        ).count()
        tx_by_day.append(count)
        labels.append(day.strftime('%d/%m'))

    # Volume par type de transaction
    transfer_vol = Transaction.objects.filter(transaction_type='transfer').aggregate(s=Sum('amount'))['s'] or 0
    deposit_vol = Transaction.objects.filter(transaction_type='deposit').aggregate(s=Sum('amount'))['s'] or 0
    withdraw_vol = Transaction.objects.filter(transaction_type='withdrawal').aggregate(s=Sum('amount'))['s'] or 0

    recent_alerts = AnomalyAlert.objects.filter(is_resolved=False).select_related('user', 'transaction').order_by('-created_at')[:5]
    recent_deposits = DepositRequest.objects.filter(status='pending').select_related('user').order_by('-created_at')[:5]
    recent_withdrawals = WithdrawalRequest.objects.filter(status='pending').select_related('user').order_by('-created_at')[:5]

    context = {
        'total_users': total_users,
        'active_users': active_users,
        'blocked_users': blocked_users,
        'pending_deposits': pending_deposits,
        'pending_withdrawals': pending_withdrawals,
        'unresolved_alerts': unresolved_alerts,
        'total_transactions': total_transactions,
        'total_volume': total_volume,
        'anomaly_count': anomaly_count,
        'tx_labels': json.dumps(labels),
        'tx_data': json.dumps(tx_by_day),
        'vol_data': json.dumps([float(transfer_vol), float(deposit_vol), float(withdraw_vol)]),
        'recent_alerts': recent_alerts,
        'recent_deposits': recent_deposits,
        'recent_withdrawals': recent_withdrawals,
    }
    return render(request, 'admin_panel/dashboard.html', context)


@admin_required
def manage_deposits(request):
    deposits = DepositRequest.objects.select_related('user').order_by('-created_at')
    status_filter = request.GET.get('status', '')
    if status_filter:
        deposits = deposits.filter(status=status_filter)
    return render(request, 'admin_panel/deposits.html', {'deposits': deposits, 'status_filter': status_filter})


@admin_required
def process_deposit(request, pk):
    deposit = get_object_or_404(DepositRequest, pk=pk)
    if request.method == 'POST':
        action = request.POST.get('action')
        note = request.POST.get('admin_note', '')
        deposit.admin_note = note
        deposit.processed_at = timezone.now()

        if action == 'approve':
            deposit.status = 'approved'
            deposit.save()
            user = deposit.user
            user.balance += deposit.amount
            user.save(update_fields=['balance'])
            Transaction.objects.create(
                sender=None,
                receiver=user,
                transaction_type='deposit',
                amount=deposit.amount,
                description=f'Dépôt via {deposit.get_platform_display()} approuvé',
            )
            messages.success(request, f'Dépôt de {deposit.amount:,.0f} Fdj approuvé pour {user.djib_id}')
        elif action == 'reject':
            deposit.status = 'rejected'
            deposit.save()
            messages.warning(request, f'Dépôt refusé pour {deposit.user.djib_id}')

        return redirect('manage_deposits')

    return render(request, 'admin_panel/process_deposit.html', {'deposit': deposit})


@admin_required
def manage_withdrawals(request):
    withdrawals = WithdrawalRequest.objects.select_related('user').order_by('-created_at')
    status_filter = request.GET.get('status', '')
    if status_filter:
        withdrawals = withdrawals.filter(status=status_filter)
    return render(request, 'admin_panel/withdrawals.html', {'withdrawals': withdrawals, 'status_filter': status_filter})


@admin_required
def process_withdrawal(request, pk):
    withdrawal = get_object_or_404(WithdrawalRequest, pk=pk)
    if request.method == 'POST':
        action = request.POST.get('action')
        note = request.POST.get('admin_note', '')
        withdrawal.admin_note = note
        withdrawal.processed_at = timezone.now()

        if action == 'approve':
            user = withdrawal.user
            if user.balance < withdrawal.amount:
                messages.error(request, 'Solde insuffisant pour ce retrait.')
                return redirect('manage_withdrawals')
            withdrawal.status = 'approved'
            withdrawal.save()
            user.balance -= withdrawal.amount
            user.save(update_fields=['balance'])
            Transaction.objects.create(
                sender=user,
                receiver=None,
                transaction_type='withdrawal',
                amount=withdrawal.amount,
                description=f'Retrait via {withdrawal.get_platform_display()} vers {withdrawal.receiver_number}',
            )
            messages.success(request, f'Retrait de {withdrawal.amount:,.0f} Fdj approuvé pour {user.djib_id}')
        elif action == 'reject':
            withdrawal.status = 'rejected'
            withdrawal.save()
            messages.warning(request, f'Retrait refusé pour {withdrawal.user.djib_id}')

        return redirect('manage_withdrawals')

    return render(request, 'admin_panel/process_withdrawal.html', {'withdrawal': withdrawal})


@admin_required
def manage_users(request):
    users = User.objects.filter(is_admin=False, is_staff=False).order_by('-created_at')
    search = request.GET.get('search', '')
    if search:
        users = users.filter(Q(full_name__icontains=search) | Q(djib_id__icontains=search) | Q(email__icontains=search))
    return render(request, 'admin_panel/users.html', {'users': users, 'search': search})


@admin_required
def user_detail(request, pk):
    user = get_object_or_404(User, pk=pk)
    transactions = Transaction.objects.filter(
        Q(sender=user) | Q(receiver=user)
    ).order_by('-created_at')[:20]
    alerts = AnomalyAlert.objects.filter(user=user).order_by('-created_at')
    deposits = DepositRequest.objects.filter(user=user).order_by('-created_at')
    withdrawals = WithdrawalRequest.objects.filter(user=user).order_by('-created_at')

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'block':
            user.is_blocked = True
            user.blocked_reason = request.POST.get('reason', 'Bloqué par administrateur')
            user.save(update_fields=['is_blocked', 'blocked_reason'])
            messages.warning(request, f'Compte {user.djib_id} bloqué.')
        elif action == 'unblock':
            user.is_blocked = False
            user.blocked_reason = ''
            user.save(update_fields=['is_blocked', 'blocked_reason'])
            messages.success(request, f'Compte {user.djib_id} débloqué.')
        return redirect('user_detail', pk=pk)

    context = {
        'target_user': user,
        'transactions': transactions,
        'alerts': alerts,
        'deposits': deposits,
        'withdrawals': withdrawals,
    }
    return render(request, 'admin_panel/user_detail.html', context)


@admin_required
def manage_alerts(request):
    alerts = AnomalyAlert.objects.select_related('user', 'transaction').order_by('-created_at')
    if request.method == 'POST':
        alert_id = request.POST.get('alert_id')
        alert = get_object_or_404(AnomalyAlert, pk=alert_id)
        alert.is_resolved = True
        alert.save(update_fields=['is_resolved'])
        messages.success(request, 'Alerte résolue.')
        return redirect('manage_alerts')
    return render(request, 'admin_panel/alerts.html', {'alerts': alerts})


@admin_required
def all_transactions(request):
    transactions = Transaction.objects.select_related('sender', 'receiver').order_by('-created_at')
    anomaly_only = request.GET.get('anomaly', '')
    if anomaly_only:
        transactions = transactions.filter(is_anomaly=True)
    return render(request, 'admin_panel/transactions.html', {'transactions': transactions, 'anomaly_only': anomaly_only})
