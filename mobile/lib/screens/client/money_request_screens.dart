/// Dépôt et retrait via les wallets locaux (Waafi, Saba, CAC Bank, D-Money),
/// comme `transactions/deposit.html` et `transactions/withdraw.html` du site.
///
/// Dépôt en 3 étapes : choisir le wallet, payer le numéro Djib Express affiché,
/// puis envoyer le formulaire avec la capture du paiement (obligatoire).
/// L'administrateur vérifie la capture et crédite le solde.
///
/// Le retrait est lui aussi vérifié côté serveur avant tout paiement.
library;

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:image_picker/image_picker.dart';
import 'package:provider/provider.dart';

import '../../api/api_client.dart';
import '../../format.dart';
import '../../state/session.dart';
import '../../theme.dart';
import '../../widgets/brand.dart';
import '../../widgets/common.dart';
import '../../widgets/wallets.dart';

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
                    title: Text('${fdj(r['amount'])} · ${walletNames[r['platform']] ?? r['platform']}'),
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
  Map<String, dynamic> _wallets = const {};

  @override
  void initState() {
    super.initState();
    context.read<Session>().api.wallets().then((w) {
      if (mounted) setState(() => _wallets = w);
    }).catchError((_) {});
  }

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
    if (_proof == null) {
      toast(context, 'Joignez la capture du paiement : elle est obligatoire.', error: true);
      return;
    }
    setState(() => _busy = true);
    try {
      await context.read<Session>().api.deposit(
            amount: amount,
            platform: _platform,
            senderNumber: _number.text.trim(),
            screenshot: await _proof!.readAsBytes(),
            fileName: _proof!.name,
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
    final s = context.watch<Session>();
    final suspended = accountSuspended(s.user);
    return Scaffold(
      appBar: const PhotoAppBar('Déposer'),
      body: ListView(padding: const EdgeInsets.all(20), children: [
        SuspendedNotice(s.user, support: s.support),
        const _Step(1, 'Choisissez votre wallet'),
        WalletPicker(value: _platform, onChanged: (v) => setState(() => _platform = v)),
        const _Step(2, 'Envoyez l’argent à ce numéro Djib Express'),
        Card(
          child: ListTile(
            leading: const Icon(Icons.phone_iphone),
            title: Text('${(_wallets[_platform] as Map?)?['number'] ?? '…'}', style: Djib.mono(20)),
            subtitle: Text('${walletNames[_platform]} · bénéficiaire Djib Express'),
            trailing: IconButton(
              tooltip: 'Copier le numéro',
              icon: const Icon(Icons.copy, size: 18),
              onPressed: () {
                Clipboard.setData(ClipboardData(text: '${(_wallets[_platform] as Map?)?['number'] ?? ''}'));
                toast(context, 'Numéro copié.');
              },
            ),
          ),
        ),
        const _Step(3, 'Déclarez le paiement'),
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
          icon: Icon(_proof == null ? Icons.attach_file : Icons.check, color: _proof == null ? null : Djib.success),
          label: Text(_proof == null ? 'Joindre la capture du paiement' : _proof!.name, overflow: TextOverflow.ellipsis),
        ),
        const SizedBox(height: 16),
        FilledButton(onPressed: _busy || suspended ? null : _submit, child: const Text('Envoyer la demande')),
        _RequestList(s.api.deposits, 'sender_number', key: ValueKey(_refresh)),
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
    final suspended = accountSuspended(s.user);
    return Scaffold(
      appBar: const PhotoAppBar('Retirer'),
      body: ListView(padding: const EdgeInsets.all(20), children: [
        if (suspended) ...[SuspendedNotice(s.user, support: s.support), const SizedBox(height: 14)],
        Text('Solde disponible : ${fdj(s.user?['balance'])}'),
        const SizedBox(height: 16),
        const _Step(1, 'Wallet qui recevra l’argent'),
        WalletPicker(value: _platform, onChanged: (v) => setState(() => _platform = v)),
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
        FilledButton(onPressed: _busy || suspended ? null : _submit, child: const Text('Demander le retrait')),
        const SizedBox(height: 8),
        Text('Le montant est réservé dès la demande, puis versé par l’équipe sous 30 min en journée.',
            style: Theme.of(context).textTheme.bodySmall),
        _RequestList(s.api.withdrawals, 'receiver_number', key: ValueKey(_refresh)),
      ]),
    );
  }
}

class _Step extends StatelessWidget {
  const _Step(this.n, this.text);
  final int n;
  final String text;

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.only(top: 18, bottom: 10),
        child: Row(children: [
          CircleAvatar(
            radius: 13,
            backgroundColor: Djib.primary,
            child: Text('$n', style: const TextStyle(color: Djib.onPrimary, fontWeight: FontWeight.w800, fontSize: 13)),
          ),
          const SizedBox(width: 10),
          Expanded(child: Text(text, style: Theme.of(context).textTheme.titleSmall?.copyWith(fontWeight: FontWeight.w700))),
        ]),
      );
}
