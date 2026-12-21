/// Veille IA : `admin_panel/intel.html` du Centre de Contrôle.
///
/// L'agent (dossier `agent/`) lit les flux de cybersécurité, extrait la
/// technique de fraude, propose une règle et la rejoue sur 82 557 transactions
/// (backtest). Ici, l'administrateur voit la proposition, son taux de faux positifs
/// et décide. Une approbation publie une nouvelle version de règles : toutes
/// les apps la reçoivent au prochain sondage de `/rules/version/`.
library;

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../api/api_client.dart';
import '../../format.dart';
import '../../state/session.dart';
import '../../theme.dart';
import '../../widgets/common.dart';

class IntelScreen extends StatefulWidget {
  const IntelScreen({super.key});

  @override
  State<IntelScreen> createState() => _IntelScreenState();
}

class _IntelScreenState extends State<IntelScreen> {
  int _refresh = 0;

  Future<void> _decide(Map<String, dynamic> item, String action) async {
    final s = context.read<Session>();
    try {
      await s.api.intelDecision(item['id'] as int, action);
      if (!mounted) return;
      toast(context, action == 'approve' ? 'Règle publiée. Les apps la reçoivent dans les 30 s.' : 'Proposition rejetée.');
      setState(() => _refresh++);
      await s.checkRules();
    } on ApiException catch (e) {
      if (mounted) toast(context, e.message, error: true);
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = context.watch<Session>();
    return AsyncView<List<dynamic>>(
      reloadKey: _refresh,
      load: s.api.intel,
      builder: (context, items, _) => items.isEmpty
          ? ListView(children: const [
              EmptyState('Pas encore de veille', 'Lancez l’agent : python -m agent run', icon: Icons.radar),
            ])
          : ListView.separated(
              padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
              itemCount: items.length,
              separatorBuilder: (_, __) => const SizedBox(height: 10),
              itemBuilder: (_, i) => _IntelCard(Map<String, dynamic>.from(items[i]), onDecide: _decide),
            ),
    );
  }
}

class _IntelCard extends StatelessWidget {
  const _IntelCard(this.item, {required this.onDecide});
  final Map<String, dynamic> item;
  final Future<void> Function(Map<String, dynamic>, String) onDecide;

  @override
  Widget build(BuildContext context) {
    final t = Theme.of(context).textTheme;
    final rule = item['proposed_rule'] == null ? null : Map<String, dynamic>.from(item['proposed_rule']);
    final bt = item['backtest'] == null ? null : Map<String, dynamic>.from(item['backtest']);
    final safe = bt?['safe'] == true;
    const statusLabels = {
      'proposed': 'Règle proposée',
      'published': 'Publiée',
      'rejected': 'Rejetée',
      'analysed': 'Analysée',
      'new': 'Nouvelle',
    };
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [
            Expanded(child: Text('${item['technique'] ?? item['title']}', style: Djib.display(17))),
            StatusPill(item['status'] as String?, statusLabels[item['status']] ?? '${item['status']}'),
          ]),
          const SizedBox(height: 4),
          Text('${item['source']} · ${shortDate(item['published_at'] as String?)} · analyse ${item['analysis_engine'] ?? ''}',
              style: t.bodySmall),
          const SizedBox(height: 8),
          Text('${item['summary'] ?? ''}', maxLines: 4, overflow: TextOverflow.ellipsis),
          if (rule != null) ...[
            const Divider(height: 22),
            Text('Règle proposée : ${rule['name']}', style: const TextStyle(fontWeight: FontWeight.w700)),
            Text('${rule['description'] ?? ''}', style: t.bodySmall),
            Text('Action : ${rule['action']} · poids ${rule['score']}', style: t.bodySmall),
          ],
          if (bt != null) ...[
            const SizedBox(height: 10),
            Container(
              padding: const EdgeInsets.all(10),
              decoration: BoxDecoration(
                color: (safe ? Djib.success : Djib.danger).withValues(alpha: .12),
                borderRadius: BorderRadius.circular(Djib.rS),
              ),
              child: Text(
                'Backtest sur ${thousands(bt['n'])} opérations : '
                '${(asNum(bt['fp_rate']) * 10000).toStringAsFixed(1)} fausses alertes pour 10 000 clients normaux, '
                '${bt['hits_fraud']} fraudes détectées'
                '${safe ? '.' : '. Garde-fou dépassé : trop de faux positifs.'}',
              ),
            ),
          ],
          if (item['status'] == 'proposed' && rule != null) ...[
            const SizedBox(height: 12),
            Row(children: [
              Expanded(
                child: OutlinedButton(onPressed: () => onDecide(item, 'reject'), child: const Text('Rejeter')),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: safe
                    ? FilledButton(onPressed: () => onDecide(item, 'approve'), child: const Text('Publier'))
                    : OutlinedButton(
                        style: OutlinedButton.styleFrom(foregroundColor: Djib.danger),
                        onPressed: () => onDecide(item, 'approve'),
                        child: const Text('Publier malgré le garde-fou'),
                      ),
              ),
            ]),
          ],
        ]),
      ),
    );
  }
}
