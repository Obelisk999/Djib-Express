/// Reçu de transfert — `transactions/receipt.html`. Le statut dit ce que le moteur
/// a décidé AVANT le débit : effectué, en vérification (fonds réservés) ou refusé.
library;

import 'package:flutter/material.dart';

import '../../format.dart';
import '../../theme.dart';
import '../../widgets/risk_meter.dart';

class ReceiptScreen extends StatelessWidget {
  const ReceiptScreen({super.key, required this.result});

  /// Réponse de `POST /transfers/`.
  final Map<String, dynamic> result;

  @override
  Widget build(BuildContext context) {
    final tx = Map<String, dynamic>.from(result['transaction'] ?? const {});
    final decision = result['decision'] as String?;
    final cp = Map<String, dynamic>.from(tx['counterparty'] ?? const {});
    final (icon, title) = switch (tx['status']) {
      'held' => (Icons.pause_circle_outline, 'Transfert en vérification'),
      'rejected' => (Icons.block, 'Transfert refusé'),
      _ => (Icons.check_circle_outline, 'Transfert effectué'),
    };
    final color = Djib.decision(decision);
    final reasons = List<dynamic>.from(result['reasons'] ?? const []);
    return Scaffold(
      appBar: AppBar(title: const Text('Reçu')),
      body: ListView(
        padding: const EdgeInsets.all(20),
        children: [
          Icon(icon, size: 56, color: color),
          const SizedBox(height: 10),
          Text(title, textAlign: TextAlign.center, style: Djib.display(24)),
          const SizedBox(height: 6),
          Text('${result['message'] ?? ''}', textAlign: TextAlign.center),
          const SizedBox(height: 18),
          Card(
            child: Column(children: [
              _row('Montant', fdj(tx['amount'])),
              _row('Destinataire', '${cp['name'] ?? ''} (${cp['djib_id'] ?? ''})'),
              if ((tx['description'] ?? '').toString().isNotEmpty) _row('Motif', '${tx['description']}'),
              _row('Référence', '${tx['reference'] ?? ''}'),
              _row('Date', shortDate(tx['created_at'] as String?)),
              _row('Nouveau solde', fdj(result['balance'])),
            ]),
          ),
          if (reasons.isNotEmpty) ...[
            const SizedBox(height: 14),
            RiskMeter(
              title: 'Pourquoi ce contrôle',
              showSplit: false,
              data: {
                'score': result['score'],
                'decision': decision,
                'hits': [for (final r in reasons) {'name': r is Map ? r['name'] : '$r', 'description': r is Map ? r['description'] : ''}],
              },
              fine: 'Un administrateur vérifie l’opération. Vous serez notifié dans l’onglet Alertes.',
            ),
          ],
          const SizedBox(height: 20),
          FilledButton(onPressed: () => Navigator.pop(context), child: const Text('Terminé')),
        ],
      ),
    );
  }

  Widget _row(String k, String v) => ListTile(
        dense: true,
        title: Text(k),
        trailing: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 210),
          child: Text(v, textAlign: TextAlign.right, style: const TextStyle(fontWeight: FontWeight.w700)),
        ),
      );
}
