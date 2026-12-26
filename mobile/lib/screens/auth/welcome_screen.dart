/// Accueil : équivalent de `landing.html` du site. Le client y découvre le
/// service (envoyer, déposer, retirer) et ce qui le protège, sans jargon technique.
library;

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../../theme.dart';
import '../../widgets/brand.dart';
import 'login_screen.dart';
import 'register_screen.dart';

class WelcomeScreen extends StatelessWidget {
  const WelcomeScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final t = Theme.of(context);
    return Scaffold(
      body: AnnotatedRegion<SystemUiOverlayStyle>(
        value: SystemUiOverlayStyle.light,
        child: ListView(padding: EdgeInsets.zero, children: [
          Stack(children: [
            const Positioned.fill(child: PhotoBackdrop()),
            Padding(
              padding: EdgeInsets.fromLTRB(22, MediaQuery.paddingOf(context).top + 22, 22, 34),
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Row(children: [
                  ClipRRect(
                    borderRadius: BorderRadius.circular(10),
                    child: Image.asset('assets/images/logo_mark.png', width: 38, height: 38),
                  ),
                  const SizedBox(width: 10),
                  Text('Djib ', style: Djib.display(22, color: Djib.onPrimary)),
                  Text('Express', style: Djib.display(22, color: Djib.teal)),
                ]),
                const SizedBox(height: 64),
                const Row(children: [
                  CircleAvatar(radius: 4, backgroundColor: Djib.teal),
                  SizedBox(width: 8),
                  Text('La banque mobile de Djibouti', style: TextStyle(color: Djib.onPhoto, fontWeight: FontWeight.w600)),
                ]),
                const SizedBox(height: 14),
                Text('Envoyez de l’argent à vos proches,', style: Djib.display(38, color: Djib.onPrimary)),
                Text('en toute confiance.', style: Djib.display(38, color: Djib.teal)),
                const SizedBox(height: 16),
                Text(
                  'Transferts, dépôts et retraits en francs djiboutiens, depuis votre téléphone. '
                  'Le nom du destinataire s’affiche avant chaque envoi, et votre compte est protégé jour et nuit.',
                  style: t.textTheme.bodyLarge?.copyWith(color: Djib.onPhoto, height: 1.5),
                ),
                const SizedBox(height: 26),
                FilledButton(
                  style: FilledButton.styleFrom(backgroundColor: Djib.teal, foregroundColor: Djib.onTeal),
                  onPressed: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const RegisterScreen())),
                  child: const Text('Ouvrir un compte gratuit'),
                ),
                const SizedBox(height: 10),
                OutlinedButton(
                  style: OutlinedButton.styleFrom(
                      foregroundColor: Djib.onPrimary, side: const BorderSide(color: Color(0x66FFFFFF))),
                  onPressed: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const LoginScreen())),
                  child: const Text('J’ai déjà un compte'),
                ),
              ]),
            ),
          ]),
          Padding(
            padding: const EdgeInsets.fromLTRB(20, 30, 20, 28),
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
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
            const SizedBox(height: 30),
            const _Photo('dj_market.webp', 'Marché à Djibouti-ville'),
            const SizedBox(height: 30),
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
            const SizedBox(height: 12),
            const _Photo('dj_menelik.webp', 'Place Ménélik, à Djibouti-ville'),
            const SizedBox(height: 14),
            Text(
              'Photos Wikimedia Commons et Flickr, redimensionnées : vue aérienne (Skilla1st, CC BY-SA 4.0), '
              'marché et place Ménélik (Francisco Anzola, CC BY 2.0).',
              style: t.textTheme.bodySmall?.copyWith(color: Djib.muted),
            ),
            ]),
          ),
        ]),
      ),
    );
  }
}

class _Photo extends StatelessWidget {
  const _Photo(this.file, this.label);
  final String file, label;

  @override
  Widget build(BuildContext context) => ClipRRect(
        borderRadius: BorderRadius.circular(Djib.rL),
        child: AspectRatio(
          aspectRatio: 16 / 10,
          child: Image.asset('assets/images/$file', fit: BoxFit.cover, semanticLabel: label),
        ),
      );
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
