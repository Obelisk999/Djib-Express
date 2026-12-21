/// Espace client : navigation basse identique à la `mobile-nav` du site
/// (Accueil · Envoyer · Historique · Alertes · Sécurité).
/// Affiche aussi l'annonce de mise à jour des règles publiée par l'agent IA.
library;

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../state/session.dart';
import '../../theme.dart';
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

  void go(int i) => setState(() => _index = i);

  @override
  Widget build(BuildContext context) {
    final s = context.watch<Session>();
    final pages = [
      DashboardScreen(onSend: () => go(1), onHistory: () => go(2)),
      TransferScreen(onDone: () => go(0)),
      const HistoryScreen(),
      const AlertsScreen(),
      const SecurityScreen(),
    ];
    return Scaffold(
      body: SafeArea(
        child: Column(children: [
          if (s.rulesNotice != null) RulesBanner(text: s.rulesNotice!, onClose: s.dismissNotice),
          Expanded(child: IndexedStack(index: _index, children: pages)),
        ]),
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _index,
        onDestinationSelected: go,
        destinations: const [
          NavigationDestination(icon: Icon(Icons.home_outlined), selectedIcon: Icon(Icons.home), label: 'Accueil'),
          NavigationDestination(icon: Icon(Icons.send_outlined), selectedIcon: Icon(Icons.send), label: 'Envoyer'),
          NavigationDestination(icon: Icon(Icons.schedule_outlined), selectedIcon: Icon(Icons.schedule), label: 'Historique'),
          NavigationDestination(
              icon: Icon(Icons.notifications_outlined), selectedIcon: Icon(Icons.notifications), label: 'Alertes'),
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
        color: Djib.gold,
        child: Padding(
          padding: const EdgeInsets.fromLTRB(16, 6, 4, 6),
          child: Row(children: [
            const Icon(Icons.shield_outlined, color: Djib.black, size: 18),
            const SizedBox(width: 10),
            Expanded(child: Text(text, style: const TextStyle(color: Djib.black, fontWeight: FontWeight.w600))),
            IconButton(
              tooltip: 'Fermer',
              onPressed: onClose,
              icon: const Icon(Icons.close, color: Djib.black, size: 18),
            ),
          ]),
        ),
      );
}
