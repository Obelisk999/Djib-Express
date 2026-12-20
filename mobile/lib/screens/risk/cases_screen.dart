/// File de revue — `riskcenter/cases.html` + `case_detail.html`.
///
/// Humain dans la boucle (IA à haut risque, cours MLOps) : le moteur réserve
/// les fonds, l'analyste tranche. « Fraude confirmée » rembourse l'émetteur et
/// place le destinataire en liste de surveillance ; « Faux positif » libère le
/// transfert. Chaque décision devient une étiquette pour le prochain
/// ré-entraînement (Continuous Training).
library;

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../api/api_client.dart';
import '../../format.dart';
import '../../state/session.dart';
import '../../theme.dart';
import '../../widgets/common.dart';
import '../../widgets/risk_meter.dart';

class CasesScreen extends StatefulWidget {
  const CasesScreen({super.key});

  @override
  State<CasesScreen> createState() => _CasesScreenState();
}

class _CasesScreenState extends State<CasesScreen> {
  String _status = 'open';
  int _refresh = 0;
  static const _tabs = {'open': 'À traiter', 'confirmed': 'Confirmés', 'false_positive': 'Faux positifs', 'all': 'Tous'};

  @override
  Widget build(BuildContext context) {
    final s = context.watch<Session>();
    return Column(children: [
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
          reloadKey: '$_status $_refresh ${s.rulesVersion}',
          load: () => s.api.cases(status: _status),
          builder: (context, rows, reload) => rows.isEmpty
              ? ListView(children: const [
                  EmptyState('File vide', 'Aucun dossier dans cette catégorie.', icon: Icons.task_alt),
                ])
              : ListView.separated(
                  padding: const EdgeInsets.fromLTRB(16, 4, 16, 24),
                  itemCount: rows.length,
                  separatorBuilder: (_, __) => const SizedBox(height: 8),
                  itemBuilder: (_, i) {
                    final c = Map<String, dynamic>.from(rows[i]);
                    return _CaseTile(c, onTap: () async {
                      final changed = await Navigator.push<bool>(
                          context, MaterialPageRoute(builder: (_) => CaseDetailScreen(caseData: c)));
                      if (changed == true) setState(() => _refresh++);
                    });
                  },
                ),
        ),
      ),
    ]);
  }
}

class _CaseTile extends StatelessWidget {
  const _CaseTile(this.c, {required this.onTap});
  final Map<String, dynamic> c;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final risk = Map<String, dynamic>.from(c['risk'] ?? const {});
    final client = Map<String, dynamic>.from(c['client'] ?? const {});
    final tx = c['transaction'] == null ? null : Map<String, dynamic>.from(c['transaction']);
    final score = asNum(risk['score']);
    final hits = List<dynamic>.from(risk['hits'] ?? const []);
    return Card(
      child: ListTile(
        onTap: onTap,
        leading: CircleAvatar(
          backgroundColor: Assal.decision(risk['decision'] as String?).withValues(alpha: .18),
          child: Text('${(score * 100).round()}',
              style: TextStyle(color: Assal.decision(risk['decision'] as String?), fontWeight: FontWeight.w700)),
        ),
        title: Text('#${c['id']} · ${client['name']}', maxLines: 1, overflow: TextOverflow.ellipsis),
        subtitle: Text(
          [if (tx != null) fdj(tx['amount']), if (hits.isNotEmpty) hits.first['name'], shortDate(c['created_at'] as String?)]
              .join(' · '),
          maxLines: 2,
        ),
        trailing: const Icon(Icons.chevron_right),
      ),
    );
  }
}

class CaseDetailScreen extends StatefulWidget {
  const CaseDetailScreen({super.key, required this.caseData});
  final Map<String, dynamic> caseData;

  @override
  State<CaseDetailScreen> createState() => _CaseDetailScreenState();
}

class _CaseDetailScreenState extends State<CaseDetailScreen> {
  final _notes = TextEditingController();
  bool _busy = false;

  Future<void> _resolve(String action) async {
    setState(() => _busy = true);
    try {
      await context.read<Session>().api.resolveCase(widget.caseData['id'] as int, action, notes: _notes.text);
      if (!mounted) return;
      toast(context, action == 'confirm' ? 'Fraude confirmée : émetteur remboursé.' : 'Faux positif : transfert libéré.');
      Navigator.pop(context, true);
    } on ApiException catch (e) {
      if (mounted) toast(context, e.message, error: true);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  void dispose() {
    _notes.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final c = widget.caseData;
    final risk = Map<String, dynamic>.from(c['risk'] ?? const {});
    final client = Map<String, dynamic>.from(c['client'] ?? const {});
    final tx = c['transaction'] == null ? null : Map<String, dynamic>.from(c['transaction']);
    final open = c['status'] == 'open';
    return Scaffold(
      appBar: AppBar(title: Text('Dossier #${c['id']}')),
      body: ListView(padding: const EdgeInsets.all(16), children: [
        Card(
          child: Column(children: [
            ListTile(
              title: Text('${client['name']}'),
              subtitle: Text('${client['djib_id']}'),
              trailing: StatusPill(c['status'] as String?, '${c['status_label']}'),
            ),
            if (tx != null) ...[
              ListTile(dense: true, title: const Text('Montant'), trailing: Text(fdj(tx['amount']))),
              ListTile(dense: true, title: const Text('Destinataire'), trailing: Text('${tx['receiver'] ?? '—'}')),
              if ('${tx['description'] ?? ''}'.isNotEmpty)
                ListTile(dense: true, title: const Text('Motif'), trailing: Text('${tx['description']}')),
              ListTile(dense: true, title: const Text('Référence'), trailing: Text('${tx['reference']}')),
            ],
          ]),
        ),
        const SizedBox(height: 12),
        RiskMeter(
          data: risk,
          title: 'Décision du moteur',
          fine: 'Modèle ${risk['model_version'] ?? '—'} · ${asNum(risk['latency_ms']).round()} ms',
        ),
        if (open) ...[
          const SizedBox(height: 14),
          TextField(
            controller: _notes,
            maxLines: 3,
            decoration: const InputDecoration(labelText: 'Notes d’enquête (facultatif)'),
          ),
          const SizedBox(height: 14),
          FilledButton.icon(
            style: FilledButton.styleFrom(backgroundColor: Assal.star),
            onPressed: _busy ? null : () => _resolve('confirm'),
            icon: const Icon(Icons.gpp_bad_outlined),
            label: const Text('Fraude confirmée : rembourser'),
          ),
          const SizedBox(height: 10),
          OutlinedButton.icon(
            onPressed: _busy ? null : () => _resolve('false_positive'),
            icon: const Icon(Icons.check),
            label: const Text('Faux positif : libérer'),
          ),
        ] else if ('${c['notes'] ?? ''}'.isNotEmpty) ...[
          const SectionTitle('Notes'),
          Text('${c['notes']}'),
        ],
      ]),
    );
  }
}
