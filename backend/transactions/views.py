from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction as db_transaction
from django.db.models import Q

from accounts.models import User
from .models import Transaction, DepositRequest, WithdrawalRequest, AnomalyAlert
from .forms import TransferForm, DepositForm, WithdrawalForm
from .anomaly import check_and_flag_anomaly


@login_required
def dashboard(request):
    user = request.user
    if user.is_admin or user.is_staff:
        return redirect('admin_dashboard')

    recent_tx = Transaction.objects.filter(
        Q(sender=user) | Q(receiver=user)
    ).order_by('-created_at')[:10]

    pending_deposits = DepositRequest.objects.filter(user=user, status='pending').count()
    pending_withdrawals = WithdrawalRequest.objects.filter(user=user, status='pending').count()
    alerts = AnomalyAlert.objects.filter(user=user, is_resolved=False)

    context = {
        'user': user,
        'recent_tx': recent_tx,
        'pending_deposits': pending_deposits,
        'pending_withdrawals': pending_withdrawals,
        'alerts': alerts,
    }
    return render(request, 'transactions/dashboard.html', context)


@login_required
def transfer(request):
    user = request.user
    if user.is_blocked:
        messages.error(request, 'Votre compte est bloqué. Contactez l\'administrateur.')
        return redirect('user_dashboard')

    if request.method == 'POST':
        form = TransferForm(request.POST)
        if form.is_valid():
            recipient_id = form.cleaned_data['recipient_id'].strip()
            amount = form.cleaned_data['amount']
            description = form.cleaned_data.get('description', '')

            try:
                recipient = User.objects.get(djib_id=recipient_id)
            except User.DoesNotExist:
                messages.error(request, f'Aucun compte trouvé avec l\'ID {recipient_id}')
                return render(request, 'transactions/transfer.html', {'form': form})

            if recipient == user:
                messages.error(request, 'Vous ne pouvez pas vous envoyer de l\'argent.')
                return render(request, 'transactions/transfer.html', {'form': form})

            if recipient.is_blocked:
                messages.error(request, 'Le compte destinataire est bloqué.')
                return render(request, 'transactions/transfer.html', {'form': form})

            if user.balance < amount:
                messages.error(request, f'Solde insuffisant. Votre solde: {user.balance:,.0f} Fdj')
                return render(request, 'transactions/transfer.html', {'form': form})

            with db_transaction.atomic():
                tx = Transaction.objects.create(
                    sender=user,
                    receiver=recipient,
                    transaction_type='transfer',
                    amount=amount,
                    description=description,
                )
                user.balance -= amount
                recipient.balance += amount
                user.save(update_fields=['balance'])
                recipient.save(update_fields=['balance'])

            is_anomaly, score, reasons = check_and_flag_anomaly(user, tx, amount)

            if is_anomaly and score >= 0.75:
                messages.error(request, '⚠️ Activité suspecte détectée. Votre compte a été temporairement bloqué.')
            elif is_anomaly:
                messages.warning(request, '⚠️ Cette transaction a été signalée comme suspecte.')
            else:
                messages.success(request, f'Transfert de {amount:,.0f} Fdj envoyé à {recipient.full_name} ({recipient_id})')

            return redirect('user_dashboard')
    else:
        form = TransferForm()

    return render(request, 'transactions/transfer.html', {'form': form})


@login_required
def deposit(request):
    user = request.user
    if user.is_blocked:
        messages.error(request, 'Votre compte est bloqué.')
        return redirect('user_dashboard')

    if request.method == 'POST':
        form = DepositForm(request.POST, request.FILES)
        if form.is_valid():
            deposit_req = form.save(commit=False)
            deposit_req.user = user
            deposit_req.save()
            messages.success(request, f'Demande de dépôt de {deposit_req.amount:,.0f} Fdj soumise. En attente de validation.')
            return redirect('user_dashboard')
    else:
        form = DepositForm()

    wallet_info = {
        'waafi': {'number': '77 00 00 00', 'name': 'Waafi'},
        'saba': {'number': '66 00 00 00', 'name': 'Saba'},
        'cac': {'number': '88 00 00 00', 'name': 'CAC Bank'},
        'dmoney': {'number': '99 00 00 00', 'name': 'D-Money'},
    }
    return render(request, 'transactions/deposit.html', {'form': form, 'wallet_info': wallet_info})


@login_required
def withdraw(request):
    user = request.user
    if user.is_blocked:
        messages.error(request, 'Votre compte est bloqué.')
        return redirect('user_dashboard')

    if request.method == 'POST':
        form = WithdrawalForm(request.POST)
        if form.is_valid():
            amount = form.cleaned_data['amount']
            if user.balance < amount:
                messages.error(request, f'Solde insuffisant. Votre solde: {user.balance:,.0f} Fdj')
                return render(request, 'transactions/withdraw.html', {'form': form})

            withdraw_req = form.save(commit=False)
            withdraw_req.user = user
            withdraw_req.save()
            messages.success(request, f'Demande de retrait de {amount:,.0f} Fdj soumise. En attente de traitement.')
            return redirect('user_dashboard')
    else:
        form = WithdrawalForm()

    return render(request, 'transactions/withdraw.html', {'form': form})


@login_required
def transaction_history(request):
    user = request.user
    transactions = Transaction.objects.filter(
        Q(sender=user) | Q(receiver=user)
    ).order_by('-created_at')
    return render(request, 'transactions/history.html', {'transactions': transactions, 'user': user})


@login_required
def my_deposits(request):
    deposits = DepositRequest.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'transactions/my_deposits.html', {'deposits': deposits})


@login_required
def my_withdrawals(request):
    withdrawals = WithdrawalRequest.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'transactions/my_withdrawals.html', {'withdrawals': withdrawals})
