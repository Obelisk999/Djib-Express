/// Djib Express — application mobile.
///
/// Architecture (volontairement simple, lisible pour un projet académique) :
///
///   lib/
///   ├── api/api_client.dart   ← unique point d'accès réseau (API REST v1)
///   ├── state/session.dart    ← utilisateur + version des règles (ChangeNotifier)
///   ├── theme.dart            ← design system « Assal » (identique au site)
///   ├── format.dart           ← montants, dates, libellés
///   ├── widgets/              ← jauge de risque, lignes de transaction…
///   └── screens/
///       ├── auth/             ← accueil, connexion, inscription
///       ├── client/           ← espace client (thème clair)
///       └── risk/             ← centre de risque analyste (thème sombre)
///
/// Le routage suit le rôle renvoyé par l'API : un analyste arrive dans le
/// centre de risque, un client dans son portefeuille — comme sur le site.
library;

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'api/api_client.dart';
import 'screens/auth/welcome_screen.dart';
import 'screens/client/client_shell.dart';
import 'screens/risk/risk_shell.dart';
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
    final analyst = s.loggedIn && s.isAnalyst;
    return MaterialApp(
      title: 'Djib Express',
      debugShowCheckedModeBanner: false,
      theme: analyst ? Assal.dark : Assal.light,
      home: !s.ready
          ? const _Splash()
          : !s.loggedIn
              ? const WelcomeScreen()
              : analyst
                  ? const RiskShell()
                  : const ClientShell(),
    );
  }
}

class _Splash extends StatelessWidget {
  const _Splash();

  @override
  Widget build(BuildContext context) => Scaffold(
        backgroundColor: Assal.ghoubbet,
        body: Center(child: Text('Djib Express', style: Assal.display(34, color: Colors.white))),
      );
}
