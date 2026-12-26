/// Transfert — `transactions/transfer.html` + `static/js/main.js`.
///
/// L'identifiant du destinataire est résolu en nom masqué (« Fatouma A. ») pour
/// éviter les erreurs. Un récapitulatif (montant, frais, solde après envoi)
/// s'affiche avant la confirmation ; la vérification de sécurité se fait côté
/// serveur, sans rien montrer de technique au client.
library;

import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';

import '../../api/api_client.dart';
import '../../format.dart';
import '../../state/session.dart';
import '../../theme.dart';
import '../../widgets/brand.dart';
import '../../widgets/common.dart';
import 'receipt_screen.dart';

class TransferScreen extends StatefulWidget {
  const TransferScreen({super.key, required this.onDone});
  final VoidCallback onDone;

  @override
  State<TransferScreen> createState() => _TransferScreenState();
}

class _TransferScreenState extends State<TransferScreen> {
  final _recipient = TextEditingController();
  final _amount = TextEditingController();
  final _desc = TextEditingController();
  Timer? _lookupDebounce;
  String? _recipientName;
  bool _recipientUnknown = false, _sending = false;

  ApiClient get _api => context.read<Session>().api;

  num? get _amountValue => num.tryParse(_amount.text.replaceAll(RegExp(r'\s'), ''));

  void _onRecipient(String v) {
    _lookupDebounce?.cancel();
    setState(() {
      _recipientName = null;
      _recipientUnknown = false;
    });
    if (v.trim().length >= 5) {
      _lookupDebounce = Timer(const Duration(milliseconds: 400), () async {
        try {
          final name = await _api.lookup(v.trim());
          if (!mounted || _recipient.text.trim() != v.trim()) return;
          setState(() {
            _recipientName = name;
            _recipientUnknown = name == null;
          });
        } on ApiException {
          // Silencieux : la recherche n'est qu'une aide.
        }
      });
    }
  }

  Future<void> _send() async {
    final amount = _amountValue;
    if (amount == null || amount <= 0 || _recipient.text.trim().isEmpty) {
      toast(context, 'Indiquez un destinataire et un montant.', error: true);
      return;
    }
    final ok = await showDialog<bool>(
      context: context,
      builder: (c) => AlertDialog(
        title: const Text('Confirmer le transfert'),
        content: Text('${fdj(amount)} à ${_recipientName ?? _recipient.text.trim()}'
            '${_desc.text.isEmpty ? '' : '\n« ${_desc.text} »'}'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(c, false), child: const Text('Modifier')),
          FilledButton(
            style: FilledButton.styleFrom(minimumSize: const Size(0, 44)),
            onPressed: () => Navigator.pop(c, true),
            child: const Text('Envoyer'),
          ),
        ],
      ),
    );
    if (ok != true || !mounted) return;
    setState(() => _sending = true);
    try {
      final r = await _api.transfer(amount: amount, recipientId: _recipient.text.trim(), description: _desc.text);
      if (!mounted) return;
      final session = context.read<Session>();
      unawaited(session.refreshUser());
      await Navigator.push(context, MaterialPageRoute(builder: (_) => ReceiptScreen(result: r)));
      _recipient.clear();
      _amount.clear();
      _desc.clear();
      setState(() => _recipientName = null);
      widget.onDone();
    } on ApiException catch (e) {
      if (mounted) toast(context, e.message, error: true);
    } finally {
      if (mounted) setState(() => _sending = false);
    }
  }

  @override
  void dispose() {
    _lookupDebounce?.cancel();
    _recipient.dispose();
    _amount.dispose();
    _desc.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final session = context.watch<Session>();
    final user = session.user;
    final suspended = accountSuspended(user);
    final t = Theme.of(context);
    final balance = asNum(user?['balance']);
    final amount = _amountValue ?? 0;
    final tooMuch = amount > balance;
    return ListView(
      padding: const EdgeInsets.fromLTRB(20, 16, 20, 28),
      children: [
        if (suspended) ...[SuspendedNotice(user, support: session.support), const SizedBox(height: 14)],
        Text('Solde disponible : ${fdj(user?['balance'])}'),
        const SizedBox(height: 14),
        TextField(
          controller: _recipient,
          textCapitalization: TextCapitalization.words,
          decoration: InputDecoration(
            labelText: 'Identifiant Djib du destinataire',
            hintText: 'ex. Djib12345',
            helperText: _recipientName != null ? 'Destinataire : $_recipientName' : null,
            helperStyle: const TextStyle(color: Djib.success, fontWeight: FontWeight.w700),
            errorText: _recipientUnknown ? 'Identifiant inconnu : vérifiez auprès du destinataire.' : null,
          ),
          onChanged: _onRecipient,
        ),
        const SizedBox(height: 12),
        TextField(
          controller: _amount,
          keyboardType: TextInputType.number,
          inputFormatters: [FilteringTextInputFormatter.digitsOnly],
          decoration: InputDecoration(
            labelText: 'Montant',
            suffixText: 'Fdj',
            errorText: tooMuch ? 'Solde insuffisant pour ce montant.' : null,
          ),
          onChanged: (_) => setState(() {}),
        ),
        const SizedBox(height: 12),
        TextField(
          controller: _desc,
          decoration: const InputDecoration(labelText: 'Motif (facultatif)'),
        ),
        const SizedBox(height: 16),
        Card(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text('Récapitulatif', style: t.textTheme.titleMedium),
              const SizedBox(height: 10),
              _Line('Destinataire', _recipientName ?? (_recipient.text.trim().isEmpty ? '—' : _recipient.text.trim())),
              _Line('Montant', fdj(amount)),
              const _Line('Frais', 'Gratuit'),
              _Line('Solde après envoi', fdj(balance - amount)),
              const SizedBox(height: 10),
              Row(children: [
                const Icon(Icons.verified_user_outlined, color: Djib.primary, size: 20),
                const SizedBox(width: 8),
                Expanded(
                  child: Text('Transfert sécurisé : rien n’est débité avant votre confirmation.',
                      style: t.textTheme.bodySmall),
                ),
              ]),
            ]),
          ),
        ),
        const SizedBox(height: 16),
        FilledButton(
          onPressed: _sending || tooMuch || suspended ? null : _send,
          child: _sending
              ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2, color: Djib.onPrimary))
              : const Text('Envoyer'),
        ),
        const SizedBox(height: 10),
        Text(
          'Djib Express ne vous demandera jamais un code reçu par SMS. Si quelqu’un vous presse au téléphone, raccrochez.',
          style: t.textTheme.bodySmall,
        ),
      ],
    );
  }
}

class _Line extends StatelessWidget {
  const _Line(this.label, this.value);
  final String label, value;

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.symmetric(vertical: 3),
        child: Row(children: [
          Expanded(child: Text(label, style: const TextStyle(color: Djib.muted))),
          Text(value, style: const TextStyle(fontWeight: FontWeight.w700)),
        ]),
      );
}
