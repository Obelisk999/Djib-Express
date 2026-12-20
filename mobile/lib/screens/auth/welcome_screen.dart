/// Accueil — équivalent de `landing.html`, y compris la démo « jouez le fraudeur » :
/// on coche les signaux d'une fraude et on voit le moteur réagir. Cette démo
/// tourne hors ligne avec 5 règles simplifiées (mêmes poids que sur le site) ;
/// le vrai moteur côté serveur combine 21 règles et un modèle comportemental.
library;

import 'package:flutter/material.dart';

import '../../format.dart';
import '../../theme.dart';
import '../../widgets/risk_meter.dart';
import 'login_screen.dart';
import 'register_screen.dart';

class WelcomeScreen extends StatelessWidget {
  const WelcomeScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final t = Theme.of(context);
    return Scaffold(
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.fromLTRB(20, 28, 20, 28),
          children: [
            Row(children: [
              Container(
                width: 34,
                height: 34,
                decoration: BoxDecoration(color: Assal.ghoubbet, borderRadius: BorderRadius.circular(9)),
                child: const Icon(Icons.shield_outlined, color: Colors.white, size: 20),
              ),
              const SizedBox(width: 10),
              Text('Djib Express', style: Assal.display(20)),
            ]),
            const SizedBox(height: 34),
            Text("Envoyez de l'argent.\nOn surveille la fraude avant qu'il parte.", style: Assal.display(32)),
            const SizedBox(height: 14),
            Text(
              "Chaque transfert est contrôlé avant le débit. Si quelque chose cloche, "
              "les fonds sont réservés le temps d'une vérification, au lieu de disparaître.",
              style: t.textTheme.bodyLarge?.copyWith(color: Assal.ink2),
            ),
            const SizedBox(height: 24),
            FilledButton(
              onPressed: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const RegisterScreen())),
              child: const Text('Ouvrir un compte'),
            ),
            const SizedBox(height: 10),
            OutlinedButton(
              onPressed: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const LoginScreen())),
              child: const Text('Se connecter'),
            ),
            const SizedBox(height: 34),
            Text('Jouez le fraudeur', style: Assal.display(22)),
            const SizedBox(height: 6),
            Text('Cochez ce qu’un escroc ferait. La jauge montre la décision du moteur.', style: t.textTheme.bodyMedium),
            const SizedBox(height: 14),
            const _FraudDemo(),
          ],
        ),
      ),
    );
  }
}

class _Rule {
  const _Rule(this.name, this.description, this.score, this.when);
  final String name, description;
  final double score;
  final bool Function(_DemoState x) when;
}

class _DemoState {
  double amount = 20000;
  final double balance = 120000;
  String desc = '';
  bool newRecipient = false, newDevice = false, pwd = false, sim = false, night = false;
}

final _scamWords = RegExp(r'invest|gagnant|douane|crypto|urgent|code', caseSensitive: false);

final _rules = <_Rule>[
  _Rule('Vidage du compte', 'Plus de 90 % du solde vers un destinataire jamais payé.', .45,
      (x) => x.amount / x.balance > .9 && x.newRecipient),
  _Rule('Prise de contrôle de compte', 'Nouvel appareil, identifiants changés, nouveau destinataire.', .75,
      (x) => x.newDevice && x.pwd && x.newRecipient),
  _Rule('SIM-swap récent', 'La carte SIM a changé il y a moins de 72 h.', .8, (x) => x.sim),
  _Rule('Arnaque au virement', 'Motif typique d’arnaque vers un nouveau destinataire.', .5,
      (x) => _scamWords.hasMatch(x.desc) && x.newRecipient),
  _Rule('Nuit inhabituelle', 'Opération entre 0 h et 5 h, jamais vue chez ce client.', .35,
      (x) => x.night && x.newDevice),
];

class _FraudDemo extends StatefulWidget {
  const _FraudDemo();

  @override
  State<_FraudDemo> createState() => _FraudDemoState();
}

class _FraudDemoState extends State<_FraudDemo> {
  final x = _DemoState();

  Map<String, dynamic> get _result {
    final hits = _rules.where((r) => r.when(x)).toList();
    // « OU bruité » : chaque règle est une preuve indépendante ; le score
    // monte vite quand plusieurs signaux faibles se cumulent.
    final score = 1 - hits.fold<double>(1, (p, h) => p * (1 - h.score));
    final decision = score >= .9 ? 'block' : score >= .7 ? 'hold' : score >= .5 ? 'review' : 'allow';
    return {
      'score': score,
      'decision': decision,
      'hits': [for (final h in hits) {'name': h.name, 'description': h.description}],
    };
  }

  Widget _check(String label, bool value, void Function(bool) set) => CheckboxListTile(
        dense: true,
        contentPadding: EdgeInsets.zero,
        controlAffinity: ListTileControlAffinity.leading,
        title: Text(label),
        value: value,
        onChanged: (v) => setState(() => set(v ?? false)),
      );

  @override
  Widget build(BuildContext context) {
    return Column(children: [
      Card(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(16, 14, 16, 8),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text('Montant envoyé : ${fdj(x.amount)} (solde ${fdj(x.balance)})'),
            Slider(
              value: x.amount,
              min: 1000,
              max: 120000,
              divisions: 119,
              onChanged: (v) => setState(() => x.amount = v),
            ),
            TextField(
              decoration: const InputDecoration(labelText: 'Motif du transfert', hintText: 'ex. « frais de douane urgent »'),
              onChanged: (v) => setState(() => x.desc = v),
            ),
            const SizedBox(height: 6),
            _check('Destinataire jamais payé', x.newRecipient, (v) => x.newRecipient = v),
            _check('Nouveau téléphone', x.newDevice, (v) => x.newDevice = v),
            _check('Mot de passe changé il y a 10 min', x.pwd, (v) => x.pwd = v),
            _check('Carte SIM changée hier', x.sim, (v) => x.sim = v),
            _check('Il est 3 h du matin', x.night, (v) => x.night = v),
          ]),
        ),
      ),
      const SizedBox(height: 12),
      RiskMeter(
        data: _result,
        title: 'Décision du moteur',
        showSplit: false,
        fine: 'Démo simplifiée (5 règles). Le vrai moteur combine 21 règles et un modèle comportemental.',
      ),
    ]);
  }
}
