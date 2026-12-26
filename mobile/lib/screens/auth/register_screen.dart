/// Inscription — mêmes champs et mêmes validations que `RegisterForm` côté Django.
/// Les erreurs du serveur s'affichent sous le champ concerné.
library;

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../api/api_client.dart';
import '../../state/session.dart';
import '../../theme.dart';
import '../../widgets/brand.dart';

class RegisterScreen extends StatefulWidget {
  const RegisterScreen({super.key});

  @override
  State<RegisterScreen> createState() => _RegisterScreenState();
}

class _RegisterScreenState extends State<RegisterScreen> {
  final _c = {for (final k in ['full_name', 'email', 'phone', 'password', 'password2']) k: TextEditingController()};
  Map<String, String> _errors = {};
  String? _error;
  bool _busy = false;

  Future<void> _submit() async {
    setState(() {
      _busy = true;
      _errors = {};
      _error = null;
    });
    try {
      await context.read<Session>().register({for (final e in _c.entries) e.key: e.value.text.trim()});
      if (mounted) Navigator.of(context).popUntil((r) => r.isFirst);
    } on ApiException catch (e) {
      setState(() {
        _errors = e.fieldErrors;
        _error = e.fieldErrors.isEmpty ? e.message : null;
      });
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Widget _field(String key, String label, {bool secret = false, TextInputType? type, String? help}) => Padding(
        padding: const EdgeInsets.only(bottom: 12),
        child: TextField(
          controller: _c[key],
          obscureText: secret,
          keyboardType: type,
          decoration: InputDecoration(labelText: label, errorText: _errors[key], helperText: help, errorMaxLines: 3),
        ),
      );

  @override
  void dispose() {
    for (final c in _c.values) {
      c.dispose();
    }
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: const PhotoAppBar('Ouvrir un compte', subtitle: 'Gratuit, en quelques secondes.'),
      body: ListView(
        padding: const EdgeInsets.all(20),
        children: [
          const Text('Votre identifiant Djib est créé tout de suite. Partagez-le pour recevoir de l’argent.'),
          const SizedBox(height: 22),
          if (_error != null) ...[
            Text(_error!, style: const TextStyle(color: Djib.danger)),
            const SizedBox(height: 12),
          ],
          _field('full_name', 'Nom complet'),
          _field('email', 'E-mail', type: TextInputType.emailAddress),
          _field('phone', 'Téléphone', type: TextInputType.phone, help: 'Numéro djiboutien, ex. 77 12 34 56'),
          _field('password', 'Mot de passe', secret: true, help: 'Au moins 8 caractères, pas uniquement des chiffres.'),
          _field('password2', 'Confirmez le mot de passe', secret: true),
          const SizedBox(height: 8),
          FilledButton(
            onPressed: _busy ? null : _submit,
            child: _busy
                ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2, color: Djib.onPrimary))
                : const Text('Créer mon compte'),
          ),
        ],
      ),
    );
  }
}
