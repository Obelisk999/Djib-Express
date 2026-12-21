/// Historique filtrable — `transactions/history.html`.
library;

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../state/session.dart';
import '../../theme.dart';
import '../../widgets/common.dart';

class HistoryScreen extends StatefulWidget {
  const HistoryScreen({super.key});

  @override
  State<HistoryScreen> createState() => _HistoryScreenState();
}

class _HistoryScreenState extends State<HistoryScreen> {
  String? _type;
  static const _filters = {null: 'Tout', 'transfer': 'Transferts', 'deposit': 'Dépôts', 'withdrawal': 'Retraits'};

  @override
  Widget build(BuildContext context) {
    final s = context.watch<Session>();
    return Column(children: [
      Padding(
        padding: const EdgeInsets.fromLTRB(20, 16, 20, 4),
        child: Align(alignment: Alignment.centerLeft, child: Text('Historique', style: Djib.display(26))),
      ),
      SingleChildScrollView(
        scrollDirection: Axis.horizontal,
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
        child: Row(children: [
          for (final e in _filters.entries)
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 4),
              child: ChoiceChip(
                label: Text(e.value),
                selected: _type == e.key,
                onSelected: (_) => setState(() => _type = e.key),
              ),
            ),
        ]),
      ),
      Expanded(
        child: AsyncView<List<dynamic>>(
          reloadKey: '$_type ${s.rulesVersion}',
          load: () => s.api.transactions(type: _type),
          builder: (context, rows, _) => rows.isEmpty
              ? ListView(children: const [EmptyState('Rien ici', 'Aucune opération pour ce filtre.')])
              : ListView.separated(
                  padding: const EdgeInsets.symmetric(horizontal: 20),
                  itemCount: rows.length,
                  separatorBuilder: (_, __) => const Divider(),
                  itemBuilder: (_, i) => TxTile(Map<String, dynamic>.from(rows[i])),
                ),
        ),
      ),
    ]);
  }
}
