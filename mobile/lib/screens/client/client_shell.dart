/// Espace client : navigation basse identique à la `mobile-nav` du site
/// (Accueil · Envoyer · Historique · Suivi · Sécurité).
library;

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../state/session.dart';
import '../../theme.dart';
import '../../widgets/brand.dart';
import '../../widgets/motion.dart';
import 'alerts_screen.dart';
import 'dashboard_screen.dart';
import 'history_screen.dart';
import 'security_screen.dart';
import 'transfer_screen.dart';

class ClientShell extends StatefulWidget {
  const ClientShell({super.key});

  @override
  State<ClientShell> createState() => _ClientShellState();
}

class _ClientShellState extends State<ClientShell> {
  int _index = 0;
  static const _titles = ['', 'Envoyer de l’argent', 'Historique', 'Suivi des opérations', 'Sécurité'];

  void go(int i) => setState(() => _index = i);

  @override
  Widget build(BuildContext context) {
    context.watch<Session>(); // reconstruit les onglets quand la session change
    final pages = [
      DashboardScreen(onSend: () => go(1), onHistory: () => go(2)),
      TransferScreen(onDone: () => go(0)),
      const HistoryScreen(),
      const AlertsScreen(),
      const SecurityScreen(),
    ];
    return Scaffold(
      // L'accueil dessine lui-même son en-tête, que la carte de solde chevauche.
      appBar: _index == 0 ? null : PhotoAppBar(_titles[_index]),
      body: FadeIndexedStack(index: _index, children: pages),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _index,
        onDestinationSelected: go,
        destinations: const [
          NavigationDestination(icon: Icon(Icons.home_outlined), selectedIcon: Icon(Icons.home), label: 'Accueil'),
          NavigationDestination(icon: Icon(Icons.send_outlined), selectedIcon: Icon(Icons.send), label: 'Envoyer'),
          NavigationDestination(icon: Icon(Icons.schedule_outlined), selectedIcon: Icon(Icons.schedule), label: 'Historique'),
          NavigationDestination(
              icon: Icon(Icons.notifications_outlined), selectedIcon: Icon(Icons.notifications), label: 'Suivi'),
          NavigationDestination(icon: Icon(Icons.lock_outline), selectedIcon: Icon(Icons.lock), label: 'Sécurité'),
        ],
      ),
    );
  }
}

class RulesBanner extends StatelessWidget {
  const RulesBanner({super.key, required this.text, required this.onClose});
  final String text;
  final VoidCallback onClose;

  @override
  Widget build(BuildContext context) => Material(
        color: Djib.primary,
        child: Padding(
          padding: const EdgeInsets.fromLTRB(16, 6, 4, 6),
          child: Row(children: [
            const Icon(Icons.shield_outlined, color: Djib.onPrimary, size: 18),
            const SizedBox(width: 10),
            Expanded(child: Text(text, style: const TextStyle(color: Djib.onPrimary, fontWeight: FontWeight.w600))),
            IconButton(
              tooltip: 'Fermer',
              onPressed: onClose,
              icon: const Icon(Icons.close, color: Djib.onPrimary, size: 18),
            ),
          ]),
        ),
      );
}
