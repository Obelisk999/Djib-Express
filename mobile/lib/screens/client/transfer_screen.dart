/// Transfert avec jauge de risque EN DIRECT — `transactions/transfer.html` + `static/js/main.js`.
///
/// Pendant la saisie, l'app appelle `/risk/preview/` (anti-rebond 350 ms) :
/// le client voit avant de confirmer si l'opération passera, sera vérifiée ou
/// réservée, et pourquoi. L'identifiant du destinataire est résolu en nom
/// masqué (« Fatouma A. ») pour éviter les erreurs et l'usurpation.
library;

import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';

import '../../api/api_client.dart';
import '../../format.dart';
import '../../state/session.dart';
import '../../theme.dart';
import '../../widgets/common.dart';
import '../../widgets/risk_meter.dart';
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
  Timer? _previewDebounce, _lookupDebounce;
  Map<String, dynamic>? _risk;
  String? _recipientName;
  bool _recipientUnknown = false, _previewing = false, _sending = false;
  int _previewSeq = 0;

  ApiClient get _api => context.read<Session>().api;

  num? get _amountValue => num.tryParse(_amount.text.replaceAll(RegExp(r'\s'), ''));

  void _onChanged() {
    _previewDebounce?.cancel();
    _previewDebounce = Timer(const Duration(milliseconds: 350), _preview);
  }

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
    _onChanged();
  }

  Future<void> _preview() async {
    final amount = _amountValue;
    if (amount == null || amount <= 0) {
      setState(() => _risk = null);
      return;
    }
    final seq = ++_previewSeq;
    setState(() => _previewing = true);
    try {
      final r = await _api.riskPreview(amount: amount, recipientId: _recipient.text.trim(), description: _desc.text);
      if (mounted && seq == _previewSeq) setState(() => _risk = r);
    } on ApiException {
      // La jauge garde la dernière valeur ; l'envoi refera le contrôle.
    } finally {
      if (mounted && seq == _previewSeq) setState(() => _previewing = false);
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
      setState(() {
        _risk = null;
        _recipientName = null;
      });
      widget.onDone();
    } on ApiException catch (e) {
      if (mounted) toast(context, e.message, error: true);
    } finally {
      if (mounted) setState(() => _sending = false);
    }
  }

  @override
  void dispose() {
    _previewDebounce?.cancel();
    _lookupDebounce?.cancel();
    _recipient.dispose();
    _amount.dispose();
    _desc.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final user = context.watch<Session>().user;
    return ListView(
      padding: const EdgeInsets.fromLTRB(20, 16, 20, 28),
      children: [
        Text('Envoyer de l’argent', style: Djib.display(26)),
        const SizedBox(height: 4),
        Text('Solde : ${fdj(user?['balance'])}'),
        const SizedBox(height: 18),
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
          decoration: const InputDecoration(labelText: 'Montant', suffixText: 'Fdj'),
          onChanged: (_) => _onChanged(),
        ),
        const SizedBox(height: 12),
        TextField(
          controller: _desc,
          decoration: const InputDecoration(labelText: 'Motif (facultatif)'),
          onChanged: (_) => _onChanged(),
        ),
        const SizedBox(height: 16),
        RiskMeter(data: _risk, loading: _previewing),
        const SizedBox(height: 16),
        FilledButton(
          style: _risk?['decision'] == 'block' ? FilledButton.styleFrom(backgroundColor: Djib.danger) : null,
          onPressed: _sending ? null : _send,
          child: _sending
              ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2, color: Djib.black))
              : Text(_risk?['decision'] == 'block' ? 'Envoyer quand même' : 'Vérifier et envoyer'),
        ),
        const SizedBox(height: 10),
        Text(
          'Djib Express ne vous demandera jamais un code reçu par SMS. Si quelqu’un vous presse au téléphone, raccrochez.',
          style: Theme.of(context).textTheme.bodySmall,
        ),
      ],
    );
  }
}
