/// Centre de Contrôle (administrateurs), comme `admin_panel/` sur le site.
/// Cinq onglets : tableau de bord, alertes IA, dépôts et retraits,
/// utilisateurs, veille IA. Les pages MLOps lourdes (registre de modèles,
/// monitoring PSI, YAML des règles, simulateur) restent sur le site, plus
/// adapté aux grands écrans.
library;

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../state/session.dart';
import '../../widgets/brand.dart';
import '../../widgets/motion.dart';
import '../client/client_shell.dart' show RulesBanner;
import 'alerts_admin_screen.dart';
import 'intel_screen.dart';
import 'operations_screen.dart';
import 'overview_screen.dart';
import 'users_screen.dart';

class AdminShell extends StatefulWidget {
  const AdminShell({super.key});

  @override
  State<AdminShell> createState() => _AdminShellState();
}

class _AdminShellState extends State<AdminShell> {
  int _index = 0;
  static const _titles = ['Centre de Contrôle', 'Alertes IA', 'Dépôts et retraits', 'Utilisateurs', 'Veille IA'];

  @override
  Widget build(BuildContext context) {
    final s = context.watch<Session>();
    void go(int i) => setState(() => _index = i);
    return Scaffold(
      appBar: PhotoAppBar(
        _titles[_index],
        actions: [IconButton(tooltip: 'Se déconnecter', onPressed: s.logout, icon: const Icon(Icons.logout))],
      ),
      body: Column(children: [
        if (s.rulesNotice != null) RulesBanner(text: s.rulesNotice!, onClose: s.dismissNotice),
        Expanded(
          child: FadeIndexedStack(index: _index, children: [
            OverviewScreen(onAlerts: () => go(1), onOperations: () => go(2), onUsers: () => go(3), onIntel: () => go(4)),
            const AlertsAdminScreen(),
            const OperationsScreen(),
            const UsersScreen(),
            const IntelScreen(),
          ]),
        ),
      ]),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _index,
        onDestinationSelected: go,
        destinations: const [
          NavigationDestination(icon: Icon(Icons.dashboard_outlined), label: 'Tableau'),
          NavigationDestination(icon: Icon(Icons.gpp_maybe_outlined), label: 'Alertes'),
          NavigationDestination(icon: Icon(Icons.swap_vert), label: 'Caisse'),
          NavigationDestination(icon: Icon(Icons.people_outline), label: 'Clients'),
          NavigationDestination(icon: Icon(Icons.radar_outlined), label: 'Veille'),
        ],
      ),
    );
  }
}
