/// Composants partagés : ligne de transaction, pastille de statut, avatar,
/// états vide / erreur, chargement asynchrone avec « tirer pour rafraîchir ».
library;

import 'package:flutter/material.dart';

import '../api/api_client.dart';
import '../format.dart';
import '../theme.dart';

class Avatar extends StatelessWidget {
  const Avatar(this.name, {super.key, this.size = 40});
  final String? name;
  final double size;

  @override
  Widget build(BuildContext context) => CircleAvatar(
        radius: size / 2,
        backgroundColor: Djib.s4,
        foregroundColor: Djib.primary,
        child: Text(initials(name), style: TextStyle(fontWeight: FontWeight.w700, fontSize: size * .36)),
      );
}

/// Pastille de statut (Effectué, En revue, Gelé, Refusé…).
class StatusPill extends StatelessWidget {
  const StatusPill(this.status, this.label, {super.key});
  final String? status;
  final String label;

  @override
  Widget build(BuildContext context) {
    final (bg, fg) = switch (status) {
      'completed' || 'approved' || 'false_positive' || 'published' || 'allow' => (Djib.successSoft, Djib.success),
      'held' || 'pending' || 'open' || 'proposed' || 'escalated' || 'hold' => (Djib.warningSoft, Djib.warning),
      'review' => (Djib.soft(Djib.info), Djib.info),
      'blocked' || 'block' || 'rejected' || 'reversed' || 'failed' || 'confirmed' => (Djib.dangerSoft, Djib.danger),
      _ => (Djib.s3, Djib.muted),
    };
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
      decoration: BoxDecoration(color: bg, borderRadius: BorderRadius.circular(99)),
      child: Text(label, style: TextStyle(color: fg, fontSize: 12, fontWeight: FontWeight.w700)),
    );
  }
}

/// Ligne d'historique — reprend `transactions/_tx_row.html`.
class TxTile extends StatelessWidget {
  const TxTile(this.tx, {super.key});
  final Map<String, dynamic> tx;

  @override
  Widget build(BuildContext context) {
    final out = tx['direction'] == 'out';
    final cp = Map<String, dynamic>.from(tx['counterparty'] ?? const {});
    final desc = (tx['description'] ?? '').toString();
    return ListTile(
      contentPadding: EdgeInsets.zero,
      leading: Avatar(cp['name'] as String?),
      title: Text('${cp['name'] ?? 'Djib Express'}', maxLines: 1, overflow: TextOverflow.ellipsis),
      subtitle: Text(
        [tx['type_label'], if (desc.isNotEmpty) desc, shortDate(tx['created_at'] as String?)].join(' · '),
        maxLines: 1,
        overflow: TextOverflow.ellipsis,
      ),
      trailing: Column(mainAxisAlignment: MainAxisAlignment.center, crossAxisAlignment: CrossAxisAlignment.end, children: [
        Text('${out ? '−' : '+'}${fdj(tx['amount'])}',
            style: TextStyle(fontWeight: FontWeight.w700, color: out ? null : Djib.success)),
        if (tx['status'] != 'completed') ...[
          const SizedBox(height: 2),
          StatusPill(tx['status'] as String?, '${tx['status_label']}'),
        ],
      ]),
    );
  }
}

class EmptyState extends StatelessWidget {
  const EmptyState(this.title, this.body, {super.key, this.icon = Icons.inbox_outlined, this.action});
  final String title, body;
  final IconData icon;
  final Widget? action;

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.symmetric(vertical: 36, horizontal: 12),
        child: Column(children: [
          Icon(icon, size: 40, color: Djib.faint),
          const SizedBox(height: 10),
          Text(title, style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700)),
          const SizedBox(height: 4),
          Text(body, textAlign: TextAlign.center, style: Theme.of(context).textTheme.bodyMedium),
          if (action != null) ...[const SizedBox(height: 14), action!],
        ]),
      );
}

/// Charge une donnée, affiche erreur + « Réessayer », et se recharge au geste
/// « tirer pour rafraîchir » ou quand [reloadKey] change (nouvelle version de règles).
class AsyncView<T> extends StatefulWidget {
  const AsyncView({super.key, required this.load, required this.builder, this.reloadKey});
  final Future<T> Function() load;
  final Widget Function(BuildContext context, T data, Future<void> Function() reload) builder;
  final Object? reloadKey;

  @override
  State<AsyncView<T>> createState() => _AsyncViewState<T>();
}

class _AsyncViewState<T> extends State<AsyncView<T>> {
  T? _data;
  String? _error;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _reload();
  }

  @override
  void didUpdateWidget(covariant AsyncView<T> old) {
    super.didUpdateWidget(old);
    if (old.reloadKey != widget.reloadKey) _reload();
  }

  Future<void> _reload() async {
    setState(() => _loading = _data == null);
    try {
      final d = await widget.load();
      if (!mounted) return;
      setState(() {
        _data = d;
        _error = null;
        _loading = false;
      });
    } on ApiException catch (e) {
      if (!mounted) return;
      setState(() {
        _error = e.message;
        _loading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    if (_loading) return const Center(child: CircularProgressIndicator());
    if (_data == null) {
      return ListView(children: [
        EmptyState('Chargement impossible', _error ?? 'Erreur inconnue.',
            icon: Icons.cloud_off_outlined,
            action: OutlinedButton(onPressed: _reload, child: const Text('Réessayer'))),
      ]);
    }
    return RefreshIndicator(onRefresh: _reload, child: widget.builder(context, _data as T, _reload));
  }
}

/// Bloc de titre de section.
class SectionTitle extends StatelessWidget {
  const SectionTitle(this.text, {super.key, this.trailing});
  final String text;
  final Widget? trailing;

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.only(top: 22, bottom: 8),
        child: Row(children: [
          Expanded(child: Text(text, style: Djib.display(18, color: Theme.of(context).textTheme.bodyLarge?.color))),
          if (trailing != null) trailing!,
        ]),
      );
}

void toast(BuildContext context, String message, {bool error = false}) {
  ScaffoldMessenger.of(context)
    ..hideCurrentSnackBar()
    ..showSnackBar(SnackBar(content: Text(message), backgroundColor: error ? Djib.danger : null));
}
