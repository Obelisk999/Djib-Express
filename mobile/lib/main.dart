/// Djib Express : application mobile jumelle du site Django.
///
/// Architecture (volontairement simple, lisible pour un projet académique) :
///
///   lib/
///   ├── api/api_client.dart   ← unique point d'accès réseau (API REST v1)
///   ├── state/session.dart    ← utilisateur + version des règles (ChangeNotifier)
///   ├── theme.dart            ← design system du site : noir chaud, or beige, bruns
///   ├── format.dart           ← montants, dates, libellés
///   ├── widgets/              ← jauge de risque, lignes de transaction, wallets…
///   └── screens/
///       ├── auth/             ← accueil, connexion, inscription
///       ├── client/           ← espace client (tableau de bord, envoi, dépôt, retrait…)
///       └── admin/            ← Centre de Contrôle (alertes IA, dépôts, retraits, utilisateurs, veille)
///
/// Le routage suit le rôle renvoyé par l'API (`admin` ou `client`), comme la
/// redirection après connexion du site.
library;

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'api/api_client.dart';
import 'screens/admin/admin_shell.dart';
import 'screens/auth/welcome_screen.dart';
import 'screens/client/client_shell.dart';
import 'state/session.dart';
import 'theme.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  final session = Session(ApiClient())..start();
  runApp(ChangeNotifierProvider.value(value: session, child: const DjibApp()));
}

class DjibApp extends StatelessWidget {
  const DjibApp({super.key});

  @override
  Widget build(BuildContext context) {
    final s = context.watch<Session>();
    return MaterialApp(
      title: 'Djib Express',
      debugShowCheckedModeBanner: false,
      theme: Djib.theme,
      home: !s.ready
          ? const _Splash()
          : !s.loggedIn
              ? const WelcomeScreen()
              : s.isAdmin
                  ? const AdminShell()
                  : const ClientShell(),
    );
  }
}

class _Splash extends StatelessWidget {
  const _Splash();

  @override
  Widget build(BuildContext context) => Scaffold(
        backgroundColor: Djib.black,
        body: Center(
          child: Column(mainAxisSize: MainAxisSize.min, children: [
            Text('DJIB', style: Djib.display(42, color: Djib.gold)),
            const SizedBox(height: 4),
            Text('EXPRESS', style: Djib.mono(14, color: Djib.gray1)),
          ]),
        ),
      );
}
