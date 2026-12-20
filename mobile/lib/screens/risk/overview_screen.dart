/// Vue d'ensemble — `riskcenter/overview.html` : décisions des dernières 24 h,
/// taux d'alerte, latence p50/p95 (surveillance continue, CM du cours),
/// accord champion / challenger en mode shadow.
library;

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../format.dart';
import '../../state/session.dart';
import '../../theme.dart';
import '../../widgets/common.dart';

class OverviewScreen extends StatelessWidget {
  const OverviewScreen({super.key, required this.onCases, required this.onIntel});
  final VoidCallback onCases, onIntel;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<Session>();
    return AsyncView<Map<String, dynamic>>(
      reloadKey: s.rulesVersion,
      load: s.api.riskOverview,
      builder: (context, d, _) {
        final st = Map<String, dynamic>.from(d['stats'] ?? const {});
        final dec = Map<String, dynamic>.from(st['decisions'] ?? const {});
        final n = asNum(st['n']);
        return ListView(
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
          children: [
            GridView.count(
              crossAxisCount: 2,
              shrinkWrap: true,
              physics: const NeverScrollableScrollPhysics(),
              mainAxisSpacing: 10,
              crossAxisSpacing: 10,
              childAspectRatio: 1.6,
              children: [
                _Kpi('Dossiers ouverts', '${d['open_cases']}', onTap: onCases),
                _Kpi('Fonds réservés', fdj(d['held_amount'])),
                _Kpi('Taux d’alerte 24 h', pct(st['alert_rate'], digits: 1)),
                _Kpi('Règles proposées', '${d['proposed_rules']}', onTap: onIntel, accent: Assal.lagon),
              ],
            ),
            const SectionTitle('Décisions des dernières 24 h'),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Column(children: [
                  for (final k in ['allow', 'review', 'hold', 'block'])
                    _Bar(decisionLabels[k]!, asNum(dec[k]), n, Assal.decision(k)),
                  const SizedBox(height: 4),
                  Text('${thousands(n)} opérations évaluées', style: Theme.of(context).textTheme.bodySmall),
                ]),
              ),
            ),
            const SectionTitle('Santé du service'),
            Card(
              child: Column(children: [
                ListTile(
                    title: const Text('Latence p50 / p95'),
                    trailing: Text('${asNum(st['latency_p50']).round()} / ${asNum(st['latency_p95']).round()} ms')),
                ListTile(
                  title: const Text('Précision des alertes'),
                  subtitle: Text('${st['confirmed']} confirmées · ${st['false_positives']} faux positifs'),
                  trailing: Text(st['alert_precision'] == null ? '—' : pct(st['alert_precision'])),
                ),
                ListTile(
                  title: const Text('Challenger en shadow'),
                  subtitle: Text('${st['shadow_n']} comparaisons'),
                  trailing: Text(st['shadow_agreement'] == null ? '—' : '${pct(st['shadow_agreement'])} d’accord'),
                ),
                ListTile(title: const Text('Règles en production'), trailing: Text('${d['rules_version']}')),
              ]),
            ),
          ],
        );
      },
    );
  }
}

class _Kpi extends StatelessWidget {
  const _Kpi(this.label, this.value, {this.onTap, this.accent});
  final String label, value;
  final VoidCallback? onTap;
  final Color? accent;

  @override
  Widget build(BuildContext context) => Card(
        child: InkWell(
          onTap: onTap,
          borderRadius: BorderRadius.circular(Assal.rM),
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, mainAxisAlignment: MainAxisAlignment.spaceBetween, children: [
              Text(label, style: Theme.of(context).textTheme.bodySmall),
              FittedBox(child: Text(value, style: Assal.display(26, color: accent))),
            ]),
          ),
        ),
      );
}

class _Bar extends StatelessWidget {
  const _Bar(this.label, this.value, this.total, this.color);
  final String label;
  final num value, total;
  final Color color;

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.only(bottom: 10),
        child: Row(children: [
          SizedBox(width: 78, child: Text(label)),
          Expanded(
            child: ClipRRect(
              borderRadius: BorderRadius.circular(4),
              child: LinearProgressIndicator(
                value: total == 0 ? 0 : (value / total).toDouble(),
                minHeight: 10,
                color: color,
                backgroundColor: Assal.basalt3,
              ),
            ),
          ),
          SizedBox(width: 52, child: Text(thousands(value), textAlign: TextAlign.right)),
        ]),
      );
}
