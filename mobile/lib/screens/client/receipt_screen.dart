/// Reçu de transfert — `transactions/receipt.html` : effectué, en cours de
/// traitement (montant réservé) ou non effectué. Aucun détail technique du contrôle.
library;

import 'package:flutter/material.dart';

import '../../format.dart';
import '../../theme.dart';
import '../../widgets/brand.dart';
import '../../widgets/motion.dart';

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
      'held' => (Icons.pause_circle_outline, 'Transfert en cours de traitement'),
      'rejected' => (Icons.block, 'Transfert non effectué'),
      _ => (Icons.check_circle_outline, 'Transfert effectué'),
    };
    final color = Djib.decision(decision);
    return Scaffold(
      appBar: const PhotoAppBar('Reçu'),
      body: ListView(
        padding: const EdgeInsets.all(20),
        children: [
          PopIn(child: Icon(icon, size: 64, color: color)),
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
          if (tx['status'] == 'held') ...[
            const SizedBox(height: 14),
            const Card(
              child: ListTile(
                leading: Icon(Icons.verified_user_outlined, color: Djib.primary),
                title: Text('Votre argent est à l’abri'),
                subtitle: Text('Pour votre sécurité, ce transfert fait l’objet d’une vérification de routine. '
                    'Il part dès qu’elle est terminée, généralement en moins de 30 minutes.'),
              ),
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
