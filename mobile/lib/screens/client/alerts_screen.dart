/// Alertes du client — `client/alerts.html` : chaque contrôle déclenché sur
/// son compte, avec les raisons en clair et l'issue de la vérification.
/// En bas, la liste des protections actives (publiques), mise à jour à chaud.
library;

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../format.dart';
import '../../state/session.dart';
import '../../theme.dart';
import '../../widgets/common.dart';

class AlertsScreen extends StatelessWidget {
  const AlertsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final s = context.watch<Session>();
    return AsyncView<List<dynamic>>(
      reloadKey: s.rulesVersion,
      load: s.api.alerts,
      builder: (context, cases, _) => ListView(
        padding: const EdgeInsets.fromLTRB(20, 16, 20, 28),
        children: [
          Text('Alertes', style: Assal.display(26)),
          const SizedBox(height: 4),
          const Text('Les opérations que notre protection a vérifiées sur votre compte.'),
          const SizedBox(height: 14),
          if (cases.isEmpty)
            const EmptyState('Aucune alerte', 'Tout va bien : aucune opération n’a nécessité de contrôle.',
                icon: Icons.verified_user_outlined)
          else
            for (final c in cases) ...[_CaseCard(Map<String, dynamic>.from(c)), const SizedBox(height: 10)],
          SectionTitle('Protections actives (${s.rulesCount})'),
          Text('Version ${s.rulesVersion ?? '—'}. Mises à jour automatiquement quand une nouvelle arnaque est repérée.',
              style: Theme.of(context).textTheme.bodySmall),
          const SizedBox(height: 8),
          Card(
            child: Column(children: [
              for (final r in s.rules)
                ListTile(
                  dense: true,
                  leading: Icon(r['origin'] == 'agent' ? Icons.auto_awesome : Icons.shield_outlined,
                      color: Assal.ghoubbet, size: 20),
                  title: Text('${r['name']}'),
                  subtitle: Text('${r['description'] ?? ''}', maxLines: 2, overflow: TextOverflow.ellipsis),
                ),
            ]),
          ),
        ],
      ),
    );
  }
}

class _CaseCard extends StatelessWidget {
  const _CaseCard(this.c);
  final Map<String, dynamic> c;

  @override
  Widget build(BuildContext context) {
    final risk = Map<String, dynamic>.from(c['risk'] ?? const {});
    final tx = c['transaction'] == null ? null : Map<String, dynamic>.from(c['transaction']);
    final hits = List<dynamic>.from(risk['hits'] ?? const []);
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [
            Expanded(
              child: Text(tx == null ? 'Connexion' : '${tx['type'] == 'withdrawal' ? 'Retrait' : 'Transfert'} de ${fdj(tx['amount'])}',
                  style: const TextStyle(fontWeight: FontWeight.w700)),
            ),
            StatusPill(c['status'] as String?, '${c['status_label']}'),
          ]),
          const SizedBox(height: 2),
          Text(shortDate(c['created_at'] as String?), style: Theme.of(context).textTheme.bodySmall),
          const SizedBox(height: 8),
          for (final h in hits)
            Padding(
              padding: const EdgeInsets.only(bottom: 4),
              child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Icon(Icons.circle, size: 8, color: Assal.decision(risk['decision'] as String?)),
                const SizedBox(width: 8),
                Expanded(child: Text('${h['name']}')),
              ]),
            ),
        ]),
      ),
    );
  }
}
