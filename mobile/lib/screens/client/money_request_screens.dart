/// Dépôt et retrait via les opérateurs locaux (Waafi, Saba, CAC Pay, D-Money)
/// — `client/deposit.html` et `client/withdraw.html`.
///
/// Le retrait passe lui aussi par le moteur anti-fraude (la sortie d'argent est
/// le moment où une fraude devient irréversible).
library;

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:image_picker/image_picker.dart';
import 'package:provider/provider.dart';

import '../../api/api_client.dart';
import '../../format.dart';
import '../../state/session.dart';
import '../../theme.dart';
import '../../widgets/common.dart';

class _PlatformPicker extends StatelessWidget {
  const _PlatformPicker({required this.value, required this.onChanged});
  final String value;
  final ValueChanged<String> onChanged;

  @override
  Widget build(BuildContext context) => Wrap(spacing: 8, runSpacing: 8, children: [
        for (final e in platforms.entries)
          ChoiceChip(label: Text(e.value), selected: value == e.key, onSelected: (_) => onChanged(e.key)),
      ]);
}

class _RequestList extends StatefulWidget {
  const _RequestList(this.load, this.numberKey, {super.key});
  final Future<List<dynamic>> Function() load;
  final String numberKey;

  @override
  State<_RequestList> createState() => _RequestListState();
}

class _RequestListState extends State<_RequestList> {
  late final Future<List<dynamic>> _future = widget.load();

  @override
  Widget build(BuildContext context) => FutureBuilder<List<dynamic>>(
        future: _future,
        builder: (context, snap) {
          final rows = snap.data ?? const [];
          if (rows.isEmpty) return const SizedBox.shrink();
          const labels = {'pending': 'En attente', 'approved': 'Validé', 'rejected': 'Refusé'};
          return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            const SectionTitle('Demandes récentes'),
            Card(
              child: Column(children: [
                for (final r in rows.take(10))
                  ListTile(
                    dense: true,
                    title: Text('${fdj(r['amount'])} · ${platforms[r['platform']] ?? r['platform']}'),
                    subtitle: Text('${r[widget.numberKey]} · ${shortDate(r['created_at'] as String?)}'),
                    trailing: StatusPill(r['status'] as String?, labels[r['status']] ?? '${r['status']}'),
                  ),
              ]),
            ),
          ]);
        },
      );
}

class DepositScreen extends StatefulWidget {
  const DepositScreen({super.key});

  @override
  State<DepositScreen> createState() => _DepositScreenState();
}

class _DepositScreenState extends State<DepositScreen> {
  final _amount = TextEditingController(), _number = TextEditingController();
  String _platform = 'waafi';
  XFile? _proof;
  bool _busy = false;
  int _refresh = 0;

  Future<void> _pick() async {
    final f = await ImagePicker().pickImage(source: ImageSource.gallery, maxWidth: 1600, imageQuality: 80);
    if (f != null) setState(() => _proof = f);
  }

  Future<void> _submit() async {
    final amount = num.tryParse(_amount.text);
    if (amount == null || amount <= 0 || _number.text.trim().isEmpty) {
      toast(context, 'Indiquez le montant et le numéro utilisé pour payer.', error: true);
      return;
    }
    setState(() => _busy = true);
    try {
      await context.read<Session>().api.deposit(
            amount: amount,
            platform: _platform,
            senderNumber: _number.text.trim(),
            proofBytes: _proof == null ? null : await _proof!.readAsBytes(),
            proofName: _proof?.name ?? 'justificatif.jpg',
          );
      if (!mounted) return;
      toast(context, 'Demande envoyée. Votre solde sera crédité après vérification du paiement.');
      _amount.clear();
      _number.clear();
      setState(() {
        _proof = null;
        _refresh++;
      });
    } on ApiException catch (e) {
      if (mounted) toast(context, e.message, error: true);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  void dispose() {
    _amount.dispose();
    _number.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final api = context.read<Session>().api;
    return Scaffold(
      appBar: AppBar(title: const Text('Déposer')),
      body: ListView(padding: const EdgeInsets.all(20), children: [
        const Text('1. Payez depuis votre opérateur vers le numéro Djib Express 77 00 00 00.\n'
            '2. Indiquez ici le montant et le numéro utilisé.\n3. Joignez la capture du reçu pour aller plus vite.'),
        const SizedBox(height: 16),
        _PlatformPicker(value: _platform, onChanged: (v) => setState(() => _platform = v)),
        const SizedBox(height: 14),
        TextField(
          controller: _amount,
          keyboardType: TextInputType.number,
          inputFormatters: [FilteringTextInputFormatter.digitsOnly],
          decoration: const InputDecoration(labelText: 'Montant payé', suffixText: 'Fdj'),
        ),
        const SizedBox(height: 12),
        TextField(
          controller: _number,
          keyboardType: TextInputType.phone,
          decoration: const InputDecoration(labelText: 'Numéro qui a payé'),
        ),
        const SizedBox(height: 12),
        OutlinedButton.icon(
          onPressed: _pick,
          icon: Icon(_proof == null ? Icons.attach_file : Icons.check, color: _proof == null ? null : Assal.acacia),
          label: Text(_proof == null ? 'Joindre le reçu (facultatif)' : _proof!.name, overflow: TextOverflow.ellipsis),
        ),
        const SizedBox(height: 16),
        FilledButton(onPressed: _busy ? null : _submit, child: const Text('Envoyer la demande')),
        _RequestList(api.deposits, 'sender_number', key: ValueKey(_refresh)),
      ]),
    );
  }
}

class WithdrawScreen extends StatefulWidget {
  const WithdrawScreen({super.key});

  @override
  State<WithdrawScreen> createState() => _WithdrawScreenState();
}

class _WithdrawScreenState extends State<WithdrawScreen> {
  final _amount = TextEditingController(), _number = TextEditingController();
  String _platform = 'waafi';
  bool _busy = false;
  int _refresh = 0;

  Future<void> _submit() async {
    final amount = num.tryParse(_amount.text);
    if (amount == null || amount <= 0 || _number.text.trim().isEmpty) {
      toast(context, 'Indiquez le montant et le numéro qui recevra l’argent.', error: true);
      return;
    }
    setState(() => _busy = true);
    try {
      final session = context.read<Session>();
      final r = await session.api.withdraw(amount: amount, platform: _platform, receiverNumber: _number.text.trim());
      await session.refreshUser();
      if (!mounted) return;
      toast(context, '${r['message']}', error: r['decision'] == 'block');
      _amount.clear();
      setState(() => _refresh++);
    } on ApiException catch (e) {
      if (mounted) toast(context, e.message, error: true);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  void dispose() {
    _amount.dispose();
    _number.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final s = context.watch<Session>();
    return Scaffold(
      appBar: AppBar(title: const Text('Retirer')),
      body: ListView(padding: const EdgeInsets.all(20), children: [
        Text('Solde disponible : ${fdj(s.user?['balance'])}'),
        const SizedBox(height: 16),
        _PlatformPicker(value: _platform, onChanged: (v) => setState(() => _platform = v)),
        const SizedBox(height: 14),
        TextField(
          controller: _amount,
          keyboardType: TextInputType.number,
          inputFormatters: [FilteringTextInputFormatter.digitsOnly],
          decoration: const InputDecoration(labelText: 'Montant à retirer', suffixText: 'Fdj'),
        ),
        const SizedBox(height: 12),
        TextField(
          controller: _number,
          keyboardType: TextInputType.phone,
          decoration: const InputDecoration(labelText: 'Numéro qui recevra l’argent'),
        ),
        const SizedBox(height: 16),
        FilledButton(onPressed: _busy ? null : _submit, child: const Text('Demander le retrait')),
        const SizedBox(height: 8),
        Text('Le montant est réservé dès la demande, puis versé par l’équipe sous 30 min en journée.',
            style: Theme.of(context).textTheme.bodySmall),
        _RequestList(s.api.withdrawals, 'receiver_number', key: ValueKey(_refresh)),
      ]),
    );
  }
}
