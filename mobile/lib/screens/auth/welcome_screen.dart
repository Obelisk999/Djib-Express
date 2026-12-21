/// Accueil : équivalent de `landing.html` du site. Le client y découvre le
/// service (envoyer, déposer, retirer) et ce qui le protège, sans jargon technique.
library;

import 'package:flutter/material.dart';

import '../../theme.dart';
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
              ClipRRect(
                borderRadius: BorderRadius.circular(10),
                child: Image.asset('assets/images/logo_mark.png', width: 38, height: 38),
              ),
              const SizedBox(width: 10),
              Text('Djib ', style: Djib.display(22)),
              Text('Express', style: Djib.display(22, color: Djib.primary)),
            ]),
            const SizedBox(height: 22),
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
              decoration: BoxDecoration(
                color: Djib.s2,
                borderRadius: BorderRadius.circular(99),
                border: Border.all(color: Djib.primary.withValues(alpha: .35)),
              ),
              child: Row(mainAxisSize: MainAxisSize.min, children: [
                const CircleAvatar(radius: 4, backgroundColor: Djib.success),
                const SizedBox(width: 8),
                Text('Transferts d’argent à Djibouti', style: t.textTheme.labelMedium?.copyWith(color: Djib.accent)),
              ]),
            ),
            const SizedBox(height: 18),
            Text('Votre argent circule,', style: Djib.display(34)),
            Text('en toute sécurité.', style: Djib.display(34, color: Djib.primary)),
            const SizedBox(height: 14),
            Text(
              'Envoyez, déposez et retirez en francs djiboutiens, où que vous soyez. '
              'Le nom du destinataire s’affiche avant chaque envoi, et votre compte est protégé jour et nuit.',
              style: t.textTheme.bodyLarge?.copyWith(color: Djib.muted, height: 1.5),
            ),
            const SizedBox(height: 22),
            FilledButton(
              onPressed: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const RegisterScreen())),
              child: const Text('Ouvrir un compte'),
            ),
            const SizedBox(height: 10),
            OutlinedButton(
              onPressed: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const LoginScreen())),
              child: const Text('Se connecter'),
            ),
            const SizedBox(height: 24),
            ClipRRect(
              borderRadius: BorderRadius.circular(Djib.rL),
              child: AspectRatio(
                aspectRatio: 16 / 10,
                child: Image.asset('assets/images/hero_banking.jpg', fit: BoxFit.cover,
                    semanticLabel: 'Application Djib Express sur un téléphone'),
              ),
            ),
            const SizedBox(height: 30),
            Text('Déposez et retirez via vos wallets', style: Djib.display(22)),
            const SizedBox(height: 6),
            Text('Waafi, Saba, CAC Bank et D-Money : dépôts et retraits depuis votre wallet habituel.',
                style: t.textTheme.bodyMedium?.copyWith(color: Djib.muted)),
            const SizedBox(height: 12),
            Row(children: [
              for (final w in ['waafi', 'saba', 'cac', 'dmoney'])
                Expanded(
                  child: Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 4),
                    child: ClipRRect(
                      borderRadius: BorderRadius.circular(Djib.rS),
                      child: AspectRatio(aspectRatio: 1, child: Image.asset('assets/images/wallet_$w.webp', fit: BoxFit.cover)),
                    ),
                  ),
                ),
            ]),
            const SizedBox(height: 34),
            Text('Pourquoi Djib Express', style: Djib.display(22)),
            const SizedBox(height: 12),
            const _Point(Icons.bolt_outlined, 'Rapide',
                'Un transfert entre comptes Djib Express arrive en quelques secondes, de jour comme de nuit.'),
            const _Point(Icons.verified_user_outlined, 'Sécurisé',
                'Chaque opération est vérifiée avant le débit. En cas de doute, vos fonds restent à l’abri sur votre compte.'),
            const _Point(Icons.receipt_long_outlined, 'Transparent',
                'Chaque opération a sa référence et son reçu. Votre historique est toujours à portée de main.'),
            const _Point(Icons.support_agent_outlined, 'Proche de vous',
                'Une vraie équipe répond à vos questions, 24 h sur 24.'),
          ],
        ),
      ),
    );
  }
}

class _Point extends StatelessWidget {
  const _Point(this.icon, this.title, this.text);
  final IconData icon;
  final String title, text;

  @override
  Widget build(BuildContext context) {
    final t = Theme.of(context);
    return Padding(
      padding: const EdgeInsets.only(bottom: 14),
      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Container(
          width: 42,
          height: 42,
          decoration: BoxDecoration(color: Djib.s2, borderRadius: BorderRadius.circular(Djib.rS)),
          child: Icon(icon, color: Djib.primary),
        ),
        const SizedBox(width: 12),
        Expanded(
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text(title, style: t.textTheme.titleMedium),
            const SizedBox(height: 2),
            Text(text, style: t.textTheme.bodyMedium?.copyWith(color: Djib.muted, height: 1.4)),
          ]),
        ),
      ]),
    );
  }
}
