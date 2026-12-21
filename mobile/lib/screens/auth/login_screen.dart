/// Connexion. Chaque tentative (réussie ou non) est journalisée côté serveur
/// avec l'identifiant d'appareil : c'est ce qui alimente les règles
/// « bourrage d'identifiants » et « prise de contrôle de compte ».
library;

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../api/api_client.dart';
import '../../state/session.dart';
import '../../theme.dart';
import '../../widgets/common.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key});

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _email = TextEditingController();
  final _password = TextEditingController();
  bool _busy = false;
  String? _error;

  Future<void> _submit() async {
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await context.read<Session>().login(_email.text, _password.text);
      if (mounted) Navigator.of(context).popUntil((r) => r.isFirst);
    } on ApiException catch (e) {
      setState(() => _error = e.message);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  void _fill(String email, String pwd) {
    _email.text = email;
    _password.text = pwd;
  }

  @override
  void dispose() {
    _email.dispose();
    _password.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(),
      body: AutofillGroup(
        child: ListView(
          padding: const EdgeInsets.all(20),
          children: [
            Text('Bon retour', style: Djib.display(30)),
            const SizedBox(height: 6),
            const Text('Connectez-vous pour envoyer et recevoir.'),
            const SizedBox(height: 22),
            if (_error != null) ...[
              Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(color: Djib.dangerSoft, borderRadius: BorderRadius.circular(Djib.rS)),
                child: Text(_error!, style: const TextStyle(color: Djib.danger)),
              ),
              const SizedBox(height: 14),
            ],
            TextField(
              controller: _email,
              keyboardType: TextInputType.emailAddress,
              autofillHints: const [AutofillHints.email],
              decoration: const InputDecoration(labelText: 'E-mail'),
            ),
            const SizedBox(height: 12),
            TextField(
              controller: _password,
              obscureText: true,
              autofillHints: const [AutofillHints.password],
              decoration: const InputDecoration(labelText: 'Mot de passe'),
              onSubmitted: (_) => _submit(),
            ),
            const SizedBox(height: 20),
            FilledButton(
              onPressed: _busy ? null : _submit,
              child: _busy
                  ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2, color: Djib.onPrimary))
                  : const Text('Se connecter'),
            ),
            const SizedBox(height: 24),
            ExpansionTile(
              tilePadding: EdgeInsets.zero,
              title: const Text('Comptes de démonstration'),
              children: [
                ListTile(
                  contentPadding: EdgeInsets.zero,
                  leading: const Avatar('Abdoulrazack Houssein'),
                  title: const Text('Client'),
                  subtitle: const Text('demo@djibexpress.dj'),
                  onTap: () => _fill('demo@djibexpress.dj', 'Demo-Djib-2026'),
                ),
                ListTile(
                  contentPadding: EdgeInsets.zero,
                  leading: const Avatar('Administrateur Djib'),
                  title: const Text('Administrateur (Centre de Contrôle)'),
                  subtitle: const Text('admin@djibexpress.dj'),
                  onTap: () => _fill('admin@djibexpress.dj', 'Admin2024!'),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}
