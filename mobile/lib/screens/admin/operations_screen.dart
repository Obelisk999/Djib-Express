/// Dépôts et retraits à traiter : `admin_panel/deposits.html` et `withdrawals.html`.
///
/// Dépôt : l'administrateur compare la capture du paiement au montant déclaré,
/// puis valide (le solde est crédité une seule fois) ou refuse.
/// Retrait : le montant est déjà réservé depuis la demande. Valider confirme le
/// versement sur le wallet, refuser rembourse le client. Le score de risque du
/// retrait est affiché pour guider la décision.
library;

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../api/api_client.dart';
import '../../format.dart';
import '../../state/session.dart';
import '../../theme.dart';
import '../../widgets/brand.dart';
import '../../widgets/common.dart';
import '../../widgets/wallets.dart';

class OperationsScreen extends StatefulWidget {
  const OperationsScreen({super.key});

  @override
  State<OperationsScreen> createState() => _OperationsScreenState();
}

class _OperationsScreenState extends State<OperationsScreen> {
  bool _deposits = true;
  String _status = 'pending';
  int _refresh = 0;
  static const _tabs = {'pending': 'En attente', 'approved': 'Validés', 'rejected': 'Refusés', 'all': 'Tous'};

  @override
  Widget build(BuildContext context) {
    final api = context.read<Session>().api;
    return Column(children: [
      Padding(
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 0),
        child: SegmentedButton<bool>(
          segments: const [
            ButtonSegment(value: true, label: Text('Dépôts'), icon: Icon(Icons.south_west)),
            ButtonSegment(value: false, label: Text('Retraits'), icon: Icon(Icons.north_east)),
          ],
          selected: {_deposits},
          onSelectionChanged: (v) => setState(() => _deposits = v.first),
        ),
      ),
      SingleChildScrollView(
        scrollDirection: Axis.horizontal,
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
        child: Row(children: [
          for (final e in _tabs.entries)
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 4),
              child: ChoiceChip(
                  label: Text(e.value), selected: _status == e.key, onSelected: (_) => setState(() => _status = e.key)),
            ),
        ]),
      ),
      Expanded(
        child: AsyncView<List<dynamic>>(
          reloadKey: '$_deposits $_status $_refresh',
          load: () => _deposits ? api.adminDeposits(status: _status) : api.adminWithdrawals(status: _status),
          builder: (context, rows, _) => rows.isEmpty
              ? ListView(children: const [EmptyState('Rien ici', 'Aucune demande dans cette catégorie.', icon: Icons.task_alt)])
              : ListView.separated(
                  padding: const EdgeInsets.fromLTRB(16, 4, 16, 24),
                  itemCount: rows.length,
                  separatorBuilder: (_, __) => const SizedBox(height: 8),
                  itemBuilder: (_, i) {
                    final r = Map<String, dynamic>.from(rows[i]);
                    final user = Map<String, dynamic>.from(r['user'] ?? const {});
                    final risk = r['risk'] == null ? null : Map<String, dynamic>.from(r['risk']);
                    return Card(
                      child: ListTile(
                        onTap: () async {
                          final changed = await Navigator.push<bool>(context,
                              MaterialPageRoute(builder: (_) => RequestDetailScreen(request: r, isDeposit: _deposits)));
                          if (changed == true) setState(() => _refresh++);
                        },
                        leading: risk == null
                            ? Avatar(user['name'] as String?)
                            : CircleAvatar(
                                backgroundColor: Djib.soft(Djib.decision(risk['decision'] as String?)),
                                child: Text('${(asNum(risk['score']) * 100).round()}',
                                    style: TextStyle(
                                        color: Djib.decision(risk['decision'] as String?), fontWeight: FontWeight.w700)),
                              ),
                        title: Text('${fdj(r['amount'])} · ${walletNames[r['platform']] ?? r['platform']}'),
                        subtitle: Text('${user['name']} · ${shortDate(r['created_at'] as String?)}',
                            maxLines: 1, overflow: TextOverflow.ellipsis),
                        trailing: StatusPill(r['status'] as String?, _tabs[r['status']] ?? '${r['status']}'),
                      ),
                    );
                  },
                ),
        ),
      ),
    ]);
  }
}

class RequestDetailScreen extends StatefulWidget {
  const RequestDetailScreen({super.key, required this.request, required this.isDeposit});
  final Map<String, dynamic> request;
  final bool isDeposit;

  @override
  State<RequestDetailScreen> createState() => _RequestDetailScreenState();
}

class _RequestDetailScreenState extends State<RequestDetailScreen> {
  final _note = TextEditingController();
  bool _busy = false;

  Future<void> _process(String action) async {
    setState(() => _busy = true);
    final api = context.read<Session>().api;
    final id = widget.request['id'] as int;
    try {
      widget.isDeposit
          ? await api.processDeposit(id, action, note: _note.text)
          : await api.processWithdrawal(id, action, note: _note.text);
      if (!mounted) return;
      toast(
          context,
          switch ((widget.isDeposit, action)) {
            (true, 'approve') => 'Dépôt validé : le solde du client est crédité.',
            (true, _) => 'Dépôt refusé.',
            (false, 'approve') => 'Retrait validé : versement confirmé.',
            _ => 'Retrait refusé : le client est remboursé.',
          });
      Navigator.pop(context, true);
    } on ApiException catch (e) {
      if (mounted) toast(context, e.message, error: true);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  void dispose() {
    _note.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final r = widget.request;
    final user = Map<String, dynamic>.from(r['user'] ?? const {});
    final risk = r['risk'] == null ? null : Map<String, dynamic>.from(r['risk']);
    final pending = r['status'] == 'pending';
    final shot = r['screenshot'] as String?;
    return Scaffold(
      appBar: PhotoAppBar(widget.isDeposit ? 'Dépôt #${r['id']}' : 'Retrait #${r['id']}'),
      body: ListView(padding: const EdgeInsets.all(16), children: [
        Card(
          child: Column(children: [
            ListTile(
                title: Text('${user['name']}'),
                subtitle: Text('${user['djib_id']}', style: Djib.mono(13))),
            ListTile(dense: true, title: const Text('Montant'), trailing: Text(fdj(r['amount']))),
            ListTile(dense: true, title: const Text('Wallet'), trailing: Text('${walletNames[r['platform']]}')),
            ListTile(
                dense: true,
                title: Text(widget.isDeposit ? 'Numéro qui a payé' : 'Numéro à créditer'),
                trailing: Text('${r[widget.isDeposit ? 'sender_number' : 'receiver_number']}', style: Djib.mono(14))),
            ListTile(dense: true, title: const Text('Reçu le'), trailing: Text(shortDate(r['created_at'] as String?))),
            if (risk != null)
              ListTile(
                dense: true,
                title: const Text('Score de risque'),
                trailing: Text('${(asNum(risk['score']) * 100).round()} · ${decisionLabels[risk['decision']]}',
                    style: TextStyle(color: Djib.decision(risk['decision'] as String?), fontWeight: FontWeight.w700)),
              ),
          ]),
        ),
        if (shot != null && shot.isNotEmpty) ...[
          const SectionTitle('Capture du paiement'),
          ClipRRect(
            borderRadius: BorderRadius.circular(Djib.rM),
            child: Image.network(shot,
                headers: {'Authorization': 'Token ${context.read<Session>().api.token}'},
                errorBuilder: (_, __, ___) => const EmptyState('Image indisponible', 'Ouvrez le dépôt sur le site.')),
          ),
        ],
        if (pending) ...[
          const SizedBox(height: 16),
          TextField(controller: _note, decoration: const InputDecoration(labelText: 'Note pour le client (facultatif)')),
          const SizedBox(height: 14),
          FilledButton.icon(
            onPressed: _busy ? null : () => _process('approve'),
            icon: const Icon(Icons.check),
            label: Text(widget.isDeposit ? 'Valider et créditer' : 'Valider le versement'),
          ),
          const SizedBox(height: 10),
          OutlinedButton.icon(
            style: OutlinedButton.styleFrom(foregroundColor: Djib.danger, side: const BorderSide(color: Djib.danger)),
            onPressed: _busy ? null : () => _process('reject'),
            icon: const Icon(Icons.close),
            label: Text(widget.isDeposit ? 'Refuser' : 'Refuser et rembourser'),
          ),
        ] else if ('${r['admin_note'] ?? ''}'.isNotEmpty) ...[
          const SectionTitle('Note'),
          Text('${r['admin_note']}'),
        ],
      ]),
    );
  }
}
