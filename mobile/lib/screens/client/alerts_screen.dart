/// Suivi du client — `transactions/alerts.html` : les opérations qui ont eu une
/// vérification supplémentaire et leur issue, sans aucun détail technique.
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
          Text('Suivi des opérations', style: Djib.display(26)),
          const SizedBox(height: 4),
          const Text('Les opérations qui ont fait l’objet d’une vérification supplémentaire.'),
          const SizedBox(height: 14),
          if (cases.isEmpty)
            const EmptyState('Tout est en ordre', 'Aucune de vos opérations n’a eu besoin d’une vérification supplémentaire.',
                icon: Icons.verified_user_outlined)
          else
            for (final c in cases) ...[_CaseCard(Map<String, dynamic>.from(c)), const SizedBox(height: 10)],
          const SizedBox(height: 8),
          const Card(
            child: Column(children: [
              ListTile(dense: true, leading: Icon(Icons.verified_user_outlined, color: Djib.primary),
                  title: Text('Chaque opération est vérifiée avant le débit')),
              ListTile(dense: true, leading: Icon(Icons.person_search_outlined, color: Djib.primary),
                  title: Text('Le nom du destinataire s’affiche avant l’envoi')),
              ListTile(dense: true, leading: Icon(Icons.savings_outlined, color: Djib.primary),
                  title: Text('En cas de doute, vos fonds restent à l’abri sur votre compte')),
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
    final tx = c['transaction'] == null ? null : Map<String, dynamic>.from(c['transaction']);
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [
            Expanded(
              child: Text(tx == null ? 'Connexion' : '${tx['type'] == 'withdrawal' ? 'Retrait' : 'Transfert'} de ${fdj(tx['amount'])}',
                  style: const TextStyle(fontWeight: FontWeight.w700)),
            ),
            StatusPill(c['status'] as String?, _label(c['status'] as String?)),
          ]),
          const SizedBox(height: 2),
          Text(shortDate(c['created_at'] as String?), style: Theme.of(context).textTheme.bodySmall),
          const SizedBox(height: 6),
          Text(c['status'] == 'open'
              ? 'Vérification de routine en cours. Vos fonds sont à l’abri.'
              : 'Pour votre sécurité, cette opération a été vérifiée.'),
        ]),
      ),
    );
  }
}

String _label(String? status) => switch (status) {
      'open' || 'escalated' => 'En cours',
      'confirmed' => 'Annulée, montant rendu',
      'false_positive' => 'Validée',
      _ => 'Traitée',
    };
