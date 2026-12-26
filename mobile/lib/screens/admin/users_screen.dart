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
import '../../widgets/brand.dart';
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
                        if (u['is_frozen'] == true)
                          const StatusPill('frozen', 'Gelé')
                        else if (u['is_blocked'] == true)
                          const StatusPill('blocked', 'Bloqué'),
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

  /// Demande confirmation ; renvoie le motif saisi, ou null si l'administrateur annule.
  Future<String?> _confirm(String title, String action, {String? text}) async {
    final ctrl = TextEditingController();
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text(title),
        content: text != null
            ? Text(text)
            : TextField(controller: ctrl, decoration: const InputDecoration(labelText: 'Motif (vu par le client)')),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Annuler')),
          TextButton(onPressed: () => Navigator.pop(ctx, true), child: Text(action)),
        ],
      ),
    );
    return ok == true ? ctrl.text : null;
  }

  Future<void> _apply(String action, String done, {String reason = ''}) async {
    try {
      await context.read<Session>().api.setUserStatus(widget.userId, action, reason: reason);
      if (!mounted) return;
      toast(context, done);
      setState(() => _refresh++);
    } on ApiException catch (e) {
      if (mounted) toast(context, e.message, error: true);
    }
  }

  Future<void> _block() async {
    final reason = await _confirm('Bloquer ce compte ?', 'Bloquer');
    if (reason != null && mounted) await _apply('block', 'Compte bloqué.', reason: reason);
  }

  Future<void> _freeze(Map<String, dynamic> u) async {
    final ok = await _confirm('Geler ce compte ?', 'Geler',
        text: 'À réserver à une fraude. Le client ne pourra plus rien envoyer, recevoir ni retirer, '
            'et son solde de ${fdj(u['balance'])} sera immobilisé.');
    if (ok != null && mounted) await _apply('freeze', 'Compte gelé, solde immobilisé.');
  }

  Future<void> _unblock(Map<String, dynamic> u) async {
    if (u['is_frozen'] == true) {
      final ok = await _confirm('Lever le gel ?', 'Lever le gel',
          text: '${fdj(u['frozen_balance'])} redeviennent disponibles pour le client. '
              'Les transferts frauduleux déjà saisis restent bloqués.');
      if (ok != null && mounted) await _apply('unblock', 'Gel levé, solde rendu.');
    } else {
      await _apply('unblock', 'Compte débloqué.');
    }
  }

  @override
  Widget build(BuildContext context) {
    final api = context.read<Session>().api;
    return Scaffold(
      appBar: const PhotoAppBar('Fiche client'),
      body: AsyncView<Map<String, dynamic>>(
        reloadKey: _refresh,
        load: () => api.adminUser(widget.userId),
        builder: (context, d, _) {
          final u = Map<String, dynamic>.from(d['user']);
          final txs = List<dynamic>.from(d['transactions'] ?? const []);
          final alerts = List<dynamic>.from(d['alerts'] ?? const []);
          final blocked = u['is_blocked'] == true, frozen = u['is_frozen'] == true;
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
                      title: Text(frozen ? 'Gelé le ${shortDate(u['frozen_at'] as String?)}' : 'Bloqué'),
                      subtitle: Text(frozen
                          ? '${fdj(u['frozen_balance'])} immobilisés. Aucun envoi, aucune réception, aucun retrait.'
                          : '${u['blocked_reason'] ?? ''}'),
                      trailing: StatusPill(frozen ? 'frozen' : 'blocked', frozen ? 'Gelé' : 'Bloqué')),
              ]),
            ),
            const SizedBox(height: 14),
            blocked
                ? FilledButton.icon(
                    onPressed: () => _unblock(u),
                    icon: const Icon(Icons.lock_open),
                    label: Text(frozen ? 'Lever le gel et rendre le solde' : 'Débloquer'))
                : OutlinedButton.icon(
                    style: OutlinedButton.styleFrom(foregroundColor: Djib.danger, side: const BorderSide(color: Djib.danger)),
                    onPressed: _block,
                    icon: const Icon(Icons.block),
                    label: const Text('Bloquer le compte')),
            if (!frozen) ...[
              const SizedBox(height: 10),
              FilledButton.icon(
                  style: FilledButton.styleFrom(backgroundColor: Djib.danger),
                  onPressed: () => _freeze(u),
                  icon: const Icon(Icons.ac_unit),
                  label: const Text('Geler le compte (fraude)')),
            ],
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
