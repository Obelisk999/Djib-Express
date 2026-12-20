/// Centre de risque (analystes) — thème sombre « basalte », comme `base_risk.html`.
/// Trois onglets : vue d'ensemble, dossiers à traiter, veille IA.
/// Les pages lourdes (monitoring PSI, registre de modèles, YAML des règles)
/// restent sur le site, plus adapté aux grands écrans.
library;

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../state/session.dart';
import '../client/client_shell.dart' show RulesBanner;
import 'cases_screen.dart';
import 'intel_screen.dart';
import 'overview_screen.dart';

class RiskShell extends StatefulWidget {
  const RiskShell({super.key});

  @override
  State<RiskShell> createState() => _RiskShellState();
}

class _RiskShellState extends State<RiskShell> {
  int _index = 0;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<Session>();
    return Scaffold(
      appBar: AppBar(
        title: const Text('Centre de risque'),
        actions: [
          IconButton(tooltip: 'Se déconnecter', onPressed: s.logout, icon: const Icon(Icons.logout)),
        ],
      ),
      body: Column(children: [
        if (s.rulesNotice != null) RulesBanner(text: s.rulesNotice!, onClose: s.dismissNotice),
        Expanded(
          child: IndexedStack(index: _index, children: [
            OverviewScreen(onCases: () => setState(() => _index = 1), onIntel: () => setState(() => _index = 2)),
            const CasesScreen(),
            const IntelScreen(),
          ]),
        ),
      ]),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _index,
        onDestinationSelected: (i) => setState(() => _index = i),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.grid_view_outlined), label: 'Vue d’ensemble'),
          NavigationDestination(icon: Icon(Icons.folder_open_outlined), label: 'Dossiers'),
          NavigationDestination(icon: Icon(Icons.radar_outlined), label: 'Veille IA'),
        ],
      ),
    );
  }
}
