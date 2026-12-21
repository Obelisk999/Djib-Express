/// Utilisateurs : `admin_panel/users.html` et `user_detail.html`.
/// Recherche (nom, identifiant Djib, e-mail, téléphone), fiche client avec ses
/// dernières opérations et alertes, blocage et déblocage du compte.
library;

import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../api/api_client.dart';
import '../../format.dart';
import '../../state/session.dart';
import '../../theme.dart';
import '../../widgets/common.dart';

class UsersScreen extends StatefulWidget {
  const UsersScreen({super.key});

  @override
  State<UsersScreen> createState() => _UsersScreenState();
}

class _UsersScreenState extends State<UsersScreen> {
  String _q = '';
  int _refresh = 0;
  Timer? _debounce;

  @override
  void dispose() {
    _debounce?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final api = context.read<Session>().api;
    return Column(children: [
      Padding(
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 6),
        child: TextField(
          decoration: const InputDecoration(prefixIcon: Icon(Icons.search), hintText: 'Nom, DJIB…, e-mail, téléphone'),
          onChanged: (v) {
            _debounce?.cancel();
            _debounce = Timer(const Duration(milliseconds: 350), () => setState(() => _q = v.trim()));
          },
        ),
      ),
      Expanded(
        child: AsyncView<List<dynamic>>(
          reloadKey: '$_q $_refresh',
          load: () => api.adminUsers(search: _q),
          builder: (context, rows, _) => rows.isEmpty
              ? ListView(children: const [EmptyState('Aucun client', 'Modifiez la recherche.', icon: Icons.person_search)])
              : ListView.separated(
                  padding: const EdgeInsets.fromLTRB(16, 4, 16, 24),
                  itemCount: rows.length,
                  separatorBuilder: (_, __) => const Divider(),
                  itemBuilder: (_, i) {
                    final u = Map<String, dynamic>.from(rows[i]);
                    return ListTile(
                      contentPadding: EdgeInsets.zero,
                      onTap: () async {
                        await Navigator.push(
                            context, MaterialPageRoute(builder: (_) => UserDetailScreen(userId: u['id'] as int)));
                        setState(() => _refresh++);
                      },
                      leading: Avatar(u['full_name'] as String?),
                      title: Text('${u['full_name']}', maxLines: 1, overflow: TextOverflow.ellipsis),
                      subtitle: Text('${u['djib_id']}', style: Djib.mono(13)),
                      trailing: Column(mainAxisAlignment: MainAxisAlignment.center, crossAxisAlignment: CrossAxisAlignment.end, children: [
                        Text(fdj(u['balance']), style: const TextStyle(fontWeight: FontWeight.w700)),
                        if (u['is_blocked'] == true) const StatusPill('blocked', 'Bloqué'),
                      ]),
                    );
                  },
                ),
        ),
      ),
    ]);
  }
}

class UserDetailScreen extends StatefulWidget {
  const UserDetailScreen({super.key, required this.userId});
  final int userId;

  @override
  State<UserDetailScreen> createState() => _UserDetailScreenState();
}

class _UserDetailScreenState extends State<UserDetailScreen> {
  int _refresh = 0;

  Future<void> _toggle(Map<String, dynamic> u) async {
    final block = u['is_blocked'] != true;
    String reason = '';
    if (block) {
      final ctrl = TextEditingController();
      final ok = await showDialog<bool>(
        context: context,
        builder: (ctx) => AlertDialog(
          title: const Text('Bloquer ce compte ?'),
          content: TextField(controller: ctrl, decoration: const InputDecoration(labelText: 'Motif (vu par le client)')),
          actions: [
            TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Annuler')),
            TextButton(onPressed: () => Navigator.pop(ctx, true), child: const Text('Bloquer')),
          ],
        ),
      );
      reason = ctrl.text;
      ctrl.dispose();
      if (ok != true) return;
    }
    if (!mounted) return;
    try {
      await context.read<Session>().api.setUserBlocked(widget.userId, block, reason: reason);
      if (!mounted) return;
      toast(context, block ? 'Compte bloqué.' : 'Compte débloqué.');
      setState(() => _refresh++);
    } on ApiException catch (e) {
      if (mounted) toast(context, e.message, error: true);
    }
  }

  @override
  Widget build(BuildContext context) {
    final api = context.read<Session>().api;
    return Scaffold(
      appBar: AppBar(title: const Text('Fiche client')),
      body: AsyncView<Map<String, dynamic>>(
        reloadKey: _refresh,
        load: () => api.adminUser(widget.userId),
        builder: (context, d, _) {
          final u = Map<String, dynamic>.from(d['user']);
          final txs = List<dynamic>.from(d['transactions'] ?? const []);
          final alerts = List<dynamic>.from(d['alerts'] ?? const []);
          final blocked = u['is_blocked'] == true;
          return ListView(padding: const EdgeInsets.all(16), children: [
            Card(
              child: Column(children: [
                ListTile(
                  leading: Avatar(u['full_name'] as String?, size: 46),
                  title: Text('${u['full_name']}', style: Djib.display(18)),
                  subtitle: Text('${u['djib_id']}', style: Djib.mono(14)),
                ),
                ListTile(dense: true, title: const Text('Solde'), trailing: Text(fdj(u['balance']))),
                ListTile(dense: true, title: const Text('Réservé (contrôle)'), trailing: Text(fdj(u['held_balance']))),
                ListTile(dense: true, title: const Text('E-mail'), trailing: Text('${u['email']}')),
                ListTile(dense: true, title: const Text('Téléphone'), trailing: Text('${u['phone'] ?? '—'}')),
                if (blocked)
                  ListTile(
                      dense: true,
                      title: const Text('Bloqué'),
                      subtitle: Text('${u['blocked_reason'] ?? ''}'),
                      trailing: const StatusPill('blocked', 'Bloqué')),
              ]),
            ),
            const SizedBox(height: 14),
            blocked
                ? FilledButton.icon(onPressed: () => _toggle(u), icon: const Icon(Icons.lock_open), label: const Text('Débloquer'))
                : OutlinedButton.icon(
                    style: OutlinedButton.styleFrom(foregroundColor: Djib.danger, side: const BorderSide(color: Djib.danger)),
                    onPressed: () => _toggle(u),
                    icon: const Icon(Icons.block),
                    label: const Text('Bloquer le compte')),
            if (alerts.isNotEmpty) ...[
              const SectionTitle('Alertes IA'),
              Card(
                child: Column(children: [
                  for (final a in alerts.take(8))
                    ListTile(
                      dense: true,
                      title: Text('${a['reason']}', maxLines: 2, overflow: TextOverflow.ellipsis),
                      subtitle: Text(shortDate(a['created_at'] as String?)),
                      trailing: StatusPill(a['status'] as String?, '${a['status_label']}'),
                    ),
                ]),
              ),
            ],
            const SectionTitle('Dernières opérations'),
            if (txs.isEmpty)
              const EmptyState('Aucune opération', 'Ce client n’a encore rien envoyé ni reçu.')
            else
              for (final t in txs) TxTile(Map<String, dynamic>.from(t)),
          ]);
        },
      ),
    );
  }
}
