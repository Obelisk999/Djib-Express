/// Tableau de bord client (`transactions/dashboard.html`) : solde, fonds réservés,
/// actions rapides, transferts en vérification, activité récente.
library;

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../format.dart';
import '../../state/session.dart';
import '../../theme.dart';
import '../../widgets/brand.dart';
import '../../widgets/common.dart';
import '../../widgets/motion.dart';
import 'money_request_screens.dart';

class DashboardScreen extends StatelessWidget {
  const DashboardScreen({super.key, required this.onSend, required this.onHistory});
  final VoidCallback onSend, onHistory;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<Session>();
    return AsyncView<Map<String, dynamic>>(
      reloadKey: s.rulesVersion,
      load: s.loadDashboard,
      builder: (context, d, reload) {
        final u = Map<String, dynamic>.from(d['user']);
        final held = List<dynamic>.from(d['held'] ?? const []);
        final recent = List<dynamic>.from(d['recent'] ?? const []);
        final heldBalance = asNum(u['held_balance']);
        final suspended = accountSuspended(u);
        final frozen = u['is_frozen'] == true;
        return ListView(
          padding: EdgeInsets.zero,
          children: [
            Stack(
              children: [
                // La photo s'arrête derrière la carte de solde, qui la chevauche.
                const Positioned.fill(bottom: 96, child: PhotoBackdrop()),
                Padding(
                  padding: EdgeInsets.fromLTRB(20, MediaQuery.paddingOf(context).top + 18, 20, 0),
                  child: Column(
                    children: [
                      Row(
                        children: [
                          Avatar(u['full_name'] as String?),
                          const SizedBox(width: 12),
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  'Bonjour ${(u['full_name'] as String? ?? '').split(' ').first}',
                                  style: Djib.display(24, color: Djib.onPrimary),
                                ),
                                Text(
                                  'Identifiant ${u['djib_id']}',
                                  style: const TextStyle(color: Djib.onPhoto, fontSize: 13),
                                ),
                              ],
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 22),
                      // Carte de solde : reprend la carte virtuelle du site (violet nuit).
                      FadeSlideIn(
                        index: 0,
                        child: Container(
                          padding: const EdgeInsets.all(20),
                          width: double.infinity,
                            decoration: BoxDecoration(
                            gradient: Djib.cardGradient,
                            borderRadius: BorderRadius.circular(Djib.rL),
                            boxShadow: [
                              BoxShadow(
                                color: Djib.primary.withValues(alpha: .28),
                                blurRadius: 28,
                                offset: const Offset(0, 14),
                              ),
                            ],
                          ),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              const Text('Solde disponible', style: TextStyle(color: Color(0xCCFFFFFF))),
                              const SizedBox(height: 4),
                              AnimatedAmount(
                                asNum(u['balance']),
                                format: fdj,
                                style: Djib.display(36, color: Djib.onPrimary),
                              ),
                              if (heldBalance > 0) ...[
                                const SizedBox(height: 6),
                                Text(
                                  frozen
                                      ? '${fdj(heldBalance)} immobilisés : compte gelé'
                                      : '${fdj(heldBalance)} réservés, en cours de traitement',
                                  style: const TextStyle(color: Color(0xFFDDD6FE)),
                                ),
                              ],
                              const SizedBox(height: 16),
                              if (!suspended)
                                Row(
                                  children: [
                                    _Quick(Icons.send, 'Envoyer', onSend),
                                    _Quick(
                                      Icons.south_west,
                                      'Déposer',
                                      () => Navigator.push(
                                        context,
                                        MaterialPageRoute(builder: (_) => const DepositScreen()),
                                      ).then((_) => reload()),
                                    ),
                                    _Quick(
                                      Icons.north_east,
                                      'Retirer',
                                      () => Navigator.push(
                                        context,
                                        MaterialPageRoute(builder: (_) => const WithdrawScreen()),
                                      ).then((_) => reload()),
                                    ),
                                  ],
                                ),
                            ],
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              ],
            ),
            Padding(
              padding: const EdgeInsets.fromLTRB(20, 14, 20, 28),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  if (suspended) ...[SuspendedNotice(u, support: s.support), const SizedBox(height: 14)],
                  FadeSlideIn(
                    index: 1,
                    child: Row(
                      children: [
                        Expanded(child: _Stat('Envoyé ce mois', fdj(d['sent_month']))),
                        const SizedBox(width: 10),
                        Expanded(child: _Stat('Reçu ce mois', fdj(d['received_month']))),
                      ],
                    ),
                  ),
                  if (asNum(d['pending_deposits']) + asNum(d['pending_withdrawals']) > 0) ...[
                    const SizedBox(height: 10),
                    Card(
                      child: ListTile(
                        leading: const Icon(Icons.hourglass_top),
                        title: Text(
                          '${d['pending_deposits']} dépôt(s) et ${d['pending_withdrawals']} retrait(s) en attente',
                        ),
                        subtitle: const Text('Validés par l’équipe sous 30 min en journée.'),
                      ),
                    ),
                  ],
                  if (held.isNotEmpty) ...[
                    const SectionTitle('En vérification'),
                    Card(
                      child: Padding(
                        padding: const EdgeInsets.symmetric(horizontal: 14),
                        child: Column(children: [for (final t in held) TxTile(Map<String, dynamic>.from(t))]),
                      ),
                    ),
                    const Padding(
                      padding: EdgeInsets.only(top: 6),
                      child: Text(
                        'Rien n’est perdu : si tout est normal, le transfert part automatiquement après contrôle.',
                      ),
                    ),
                  ],
                  SectionTitle(
                    'Activité récente',
                    trailing: TextButton(onPressed: onHistory, child: const Text('Tout voir')),
                  ),
                  if (recent.isEmpty)
                    const EmptyState('Aucune opération', 'Votre premier transfert apparaîtra ici.')
                  else
                    FadeSlideIn(
                      index: 2,
                      child: Card(
                        child: Padding(
                          padding: const EdgeInsets.symmetric(horizontal: 14),
                          child: Column(children: [for (final t in recent) TxTile(Map<String, dynamic>.from(t))]),
                        ),
                      ),
                    ),
                  const SizedBox(height: 16),
                  Text(
                    'Protection active · règles ${d['rules_version']}',
                    textAlign: TextAlign.center,
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                ],
              ),
            ),
          ],
        );
      },
    );
  }
}

class _Quick extends StatelessWidget {
  const _Quick(this.icon, this.label, this.onTap);
  final IconData icon;
  final String label;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) => Expanded(
    child: Pressable(
      onTap: onTap,
      child: Padding(
        padding: const EdgeInsets.symmetric(vertical: 8),
        child: Column(
          children: [
            CircleAvatar(
              backgroundColor: Djib.onPrimary,
              child: Icon(icon, color: Djib.primary, size: 20),
            ),
            const SizedBox(height: 6),
            Text(
              label,
              style: const TextStyle(color: Djib.onPrimary, fontWeight: FontWeight.w700),
            ),
          ],
        ),
      ),
    ),
  );
}

class _Stat extends StatelessWidget {
  const _Stat(this.label, this.value);
  final String label, value;

  @override
  Widget build(BuildContext context) => Card(
    child: Padding(
      padding: const EdgeInsets.all(14),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(label, style: Theme.of(context).textTheme.bodySmall),
          const SizedBox(height: 4),
          Text(value, style: Djib.display(18)),
        ],
      ),
    ),
  );
}
