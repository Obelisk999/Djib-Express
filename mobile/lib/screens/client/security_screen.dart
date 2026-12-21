/// Sécurité du compte — `accounts/profile.html` (sécurité) : appareils, connexions,
/// changement de mot de passe, conseils anti-arnaque, déconnexion.
library;

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../api/api_client.dart';
import '../../format.dart';
import '../../state/session.dart';
import '../../theme.dart';
import '../../widgets/common.dart';

class SecurityScreen extends StatelessWidget {
  const SecurityScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final s = context.watch<Session>();
    final u = s.user ?? const {};
    return AsyncView<Map<String, dynamic>>(
      load: s.api.security,
      builder: (context, d, _) {
        final devices = List<dynamic>.from(d['devices'] ?? const []);
        final logins = List<dynamic>.from(d['logins'] ?? const []);
        return ListView(
          padding: const EdgeInsets.fromLTRB(20, 16, 20, 28),
          children: [
            Text('Sécurité du compte', style: Djib.display(26)),
            const SizedBox(height: 14),
            Card(
              child: ListTile(
                leading: Avatar(u['full_name'] as String?),
                title: Text('${u['full_name'] ?? ''}'),
                subtitle: Text('${u['djib_id'] ?? ''} · ${u['phone'] ?? ''}'),
              ),
            ),
            const SectionTitle('Appareils connectés'),
            Card(
              child: Column(children: [
                if (devices.isEmpty) const ListTile(title: Text('Aucun appareil enregistré.')),
                for (final dv in devices)
                  ListTile(
                    leading: Icon(dv['device_id'].toString().startsWith('app-') ? Icons.phone_android : Icons.laptop),
                    title: Text(_deviceName(Map<String, dynamic>.from(dv))),
                    subtitle: Text('Vu le ${shortDate(dv['last_seen'] as String?)}'),
                    trailing: dv['trusted'] == true ? const StatusPill('completed', 'De confiance') : const StatusPill('pending', 'Nouveau'),
                  ),
              ]),
            ),
            const SectionTitle('Connexions récentes'),
            Card(
              child: Column(children: [
                for (final l in logins)
                  ListTile(
                    dense: true,
                    title: Text(shortDate(l['created_at'] as String?)),
                    subtitle: Text('${l['channel'] == 'app' ? 'Application' : 'Site web'} · ${l['ip'] ?? '—'}'),
                    trailing: l['success'] == true
                        ? const StatusPill('completed', 'Réussie')
                        : const StatusPill('rejected', 'Échec'),
                  ),
              ]),
            ),
            const SizedBox(height: 16),
            OutlinedButton.icon(
              icon: const Icon(Icons.key),
              label: const Text('Changer de mot de passe'),
              onPressed: () => showModalBottomSheet(
                context: context,
                isScrollControlled: true,
                builder: (_) => const _PasswordSheet(),
              ),
            ),
            const SizedBox(height: 16),
            Container(
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(color: Djib.s4, borderRadius: BorderRadius.circular(Djib.rM)),
              child: const Text(
                'Djib Express ne vous appellera jamais pour demander un code, un mot de passe ou un transfert « de test ». '
                'Un appel urgent d’un proche qui réclame de l’argent ? Rappelez-le sur son numéro habituel.',
                style: TextStyle(color: Djib.primaryDark),
              ),
            ),
            const SizedBox(height: 16),
            TextButton.icon(
              style: TextButton.styleFrom(foregroundColor: Djib.danger),
              icon: const Icon(Icons.logout),
              label: const Text('Se déconnecter'),
              onPressed: s.logout,
            ),
          ],
        );
      },
    );
  }
}

String _deviceName(Map<String, dynamic> d) {
  if (d['current'] == true) return 'Cet appareil';
  final label = (d['label'] ?? '').toString();
  if (label.isNotEmpty) return label;
  final id = d['device_id'].toString();
  return 'Appareil ${id.length > 10 ? '${id.substring(0, 10)}…' : id}';
}

class _PasswordSheet extends StatefulWidget {
  const _PasswordSheet();

  @override
  State<_PasswordSheet> createState() => _PasswordSheetState();
}

class _PasswordSheetState extends State<_PasswordSheet> {
  final _old = TextEditingController(), _new = TextEditingController(), _confirm = TextEditingController();
  Map<String, String> _errors = {};
  bool _busy = false;

  Future<void> _submit() async {
    setState(() {
      _busy = true;
      _errors = {};
    });
    try {
      final msg = await context.read<Session>().api.changePassword(_old.text, _new.text, _confirm.text);
      if (!mounted) return;
      Navigator.pop(context);
      toast(context, msg);
    } on ApiException catch (e) {
      setState(() => _errors = e.fieldErrors.isEmpty ? {'old_password': e.message} : e.fieldErrors);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  void dispose() {
    _old.dispose();
    _new.dispose();
    _confirm.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => Padding(
        padding: EdgeInsets.fromLTRB(20, 20, 20, 20 + MediaQuery.of(context).viewInsets.bottom),
        child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          Text('Nouveau mot de passe', style: Djib.display(22)),
          const SizedBox(height: 14),
          TextField(controller: _old, obscureText: true,
              decoration: InputDecoration(labelText: 'Mot de passe actuel', errorText: _errors['old_password'], errorMaxLines: 3)),
          const SizedBox(height: 10),
          TextField(controller: _new, obscureText: true,
              decoration: InputDecoration(labelText: 'Nouveau mot de passe', errorText: _errors['new_password1'], errorMaxLines: 3)),
          const SizedBox(height: 10),
          TextField(controller: _confirm, obscureText: true,
              decoration: InputDecoration(labelText: 'Confirmation', errorText: _errors['new_password2'], errorMaxLines: 3)),
          const SizedBox(height: 16),
          FilledButton(onPressed: _busy ? null : _submit, child: const Text('Changer le mot de passe')),
        ]),
      );
}
