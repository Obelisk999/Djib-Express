/// Alertes IA du Centre de Contrôle : `admin_panel/alerts.html` + `alert_detail.html`.
///
/// Humain dans la boucle (IA à haut risque, cours MLOps) : le moteur réserve
/// les fonds, l'administrateur tranche.
///  * « Fraude confirmée » rembourse l'émetteur et place le destinataire en liste de surveillance.
///  * « Faux positif » libère le transfert.
///  * « Escalader » garde les fonds réservés pour une enquête plus longue.
/// Chaque décision devient une étiquette pour le prochain ré-entraînement (Continuous Training).
library;

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../api/api_client.dart';
import '../../format.dart';
import '../../state/session.dart';
import '../../theme.dart';
import '../../widgets/brand.dart';
import '../../widgets/common.dart';
import '../../widgets/risk_meter.dart';

class AlertsAdminScreen extends StatefulWidget {
  const AlertsAdminScreen({super.key});

  @override
  State<AlertsAdminScreen> createState() => _AlertsAdminScreenState();
}

class _AlertsAdminScreenState extends State<AlertsAdminScreen> {
  String _status = 'open';
  int _refresh = 0;
  static const _tabs = {'open': 'À traiter', 'escalated': 'Escaladées', 'confirmed': 'Fraudes', 'false_positive': 'Faux positifs', 'all': 'Toutes'};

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
          load: () => s.api.alertsAdmin(status: _status),
          builder: (context, rows, reload) => rows.isEmpty
              ? ListView(children: const [
                  EmptyState('Rien à traiter', 'Aucune alerte dans cette catégorie.', icon: Icons.task_alt),
                ])
              : ListView.separated(
                  padding: const EdgeInsets.fromLTRB(16, 4, 16, 24),
                  itemCount: rows.length,
                  separatorBuilder: (_, __) => const SizedBox(height: 8),
                  itemBuilder: (_, i) {
                    final c = Map<String, dynamic>.from(rows[i]);
                    return _AlertTile(c, onTap: () async {
                      final changed = await Navigator.push<bool>(
                          context, MaterialPageRoute(builder: (_) => AlertDetailScreen(alert: c)));
                      if (changed == true) setState(() => _refresh++);
                    });
                  },
                ),
        ),
      ),
    ]);
  }
}

class _AlertTile extends StatelessWidget {
  const _AlertTile(this.c, {required this.onTap});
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
          backgroundColor: Djib.decision(risk['decision'] as String?).withValues(alpha: .18),
          child: Text('${(score * 100).round()}',
              style: TextStyle(color: Djib.decision(risk['decision'] as String?), fontWeight: FontWeight.w700)),
        ),
        title: Text('Alerte #${c['id']} · ${client['name']}', maxLines: 1, overflow: TextOverflow.ellipsis),
        subtitle: Text(
          [if (tx != null) fdj(tx['amount']), if ('${c['reason'] ?? ''}'.isNotEmpty) c['reason'] else if (hits.isNotEmpty) hits.first['name'], shortDate(c['created_at'] as String?)]
              .join(' · '),
          maxLines: 2,
        ),
        trailing: const Icon(Icons.chevron_right),
      ),
    );
  }
}

class AlertDetailScreen extends StatefulWidget {
  const AlertDetailScreen({super.key, required this.alert});
  final Map<String, dynamic> alert;

  @override
  State<AlertDetailScreen> createState() => _AlertDetailScreenState();
}

class _AlertDetailScreenState extends State<AlertDetailScreen> {
  final _notes = TextEditingController();
  bool _busy = false;

  Future<void> _resolve(String action) async {
    setState(() => _busy = true);
    try {
      await context.read<Session>().api.resolveAlert(widget.alert['id'] as int, action, notes: _notes.text);
      if (!mounted) return;
      toast(context, switch (action) {
        'confirm' => 'Fraude confirmée : fonds bloqués, compte gelé, destinataire surveillé.',
        'escalate' => 'Alerte escaladée : les fonds restent réservés.',
        _ => 'Faux positif : transfert libéré.',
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
    _notes.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final c = widget.alert;
    final risk = Map<String, dynamic>.from(c['risk'] ?? const {});
    final client = Map<String, dynamic>.from(c['client'] ?? const {});
    final tx = c['transaction'] == null ? null : Map<String, dynamic>.from(c['transaction']);
    final open = c['status'] == 'open' || c['status'] == 'escalated';
    return Scaffold(
      appBar: PhotoAppBar('Alerte #${c['id']}'),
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
              ListTile(dense: true, title: const Text('Référence'), trailing: Text('${tx['reference']}', style: Djib.mono(14))),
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
            style: FilledButton.styleFrom(backgroundColor: Djib.danger),
            onPressed: _busy ? null : () => _resolve('confirm'),
            icon: const Icon(Icons.gpp_bad_outlined),
            label: const Text('Fraude : geler le compte'),
          ),
          const SizedBox(height: 10),
          OutlinedButton.icon(
            onPressed: _busy ? null : () => _resolve('false_positive'),
            icon: const Icon(Icons.check),
            label: const Text('Faux positif : libérer'),
          ),
          if (c['status'] == 'open') ...[
            const SizedBox(height: 10),
            TextButton.icon(
              onPressed: _busy ? null : () => _resolve('escalate'),
              icon: const Icon(Icons.trending_up),
              label: const Text('Escalader (enquête plus longue)'),
            ),
          ],
        ] else if ('${c['notes'] ?? ''}'.isNotEmpty) ...[
          const SectionTitle('Notes'),
          Text('${c['notes']}'),
        ],
      ]),
    );
  }
}
