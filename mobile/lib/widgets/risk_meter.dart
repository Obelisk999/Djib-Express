/// La jauge de risque — l'élément signature, identique à la jauge `#risk-meter` du site.
///
/// Un demi-cercle se remplit du score (0–100) et prend la couleur de la
/// décision. En dessous : le verdict en clair, les règles déclenchées avec leur
/// explication, et la part « règles » / « modèle comportemental ».
library;

import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../format.dart';
import '../theme.dart';

class RiskMeter extends StatelessWidget {
  const RiskMeter({
    super.key,
    required this.data,
    this.title = 'Contrôle anti-fraude en direct',
    this.idle = 'Saisissez un montant',
    this.fine = "Simulation : aucun argent ne bouge tant que vous n'avez pas confirmé.",
    this.loading = false,
    this.showSplit = true,
  });

  /// Réponse de `/risk/preview/` (ou équivalent) ; null = état d'attente.
  final Map<String, dynamic>? data;
  final String title, idle, fine;
  final bool loading, showSplit;

  @override
  Widget build(BuildContext context) {
    final t = Theme.of(context);
    final score = asNum(data?['score']).toDouble().clamp(0.0, 1.0);
    final decision = data?['decision'] as String?;
    final color = Djib.decision(decision);
    final hits = List<dynamic>.from(data?['hits'] ?? const []);
    final version = data?['rules_version'];

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(children: [
              Expanded(child: Text(title, style: t.textTheme.titleSmall?.copyWith(fontWeight: FontWeight.w700))),
              if (loading) const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2)),
            ]),
            const SizedBox(height: 10),
            Center(
              child: TweenAnimationBuilder<double>(
                tween: Tween(end: data == null ? 0 : score),
                duration: const Duration(milliseconds: 550),
                curve: Curves.easeOutCubic,
                builder: (context, v, _) => SizedBox(
                  width: 210,
                  height: 118,
                  child: CustomPaint(
                    painter: _GaugePainter(v, color, t.dividerTheme.color ?? Djib.border),
                    child: Align(
                      alignment: const Alignment(0, 0.75),
                      child: Text('${(v * 100).round()}', style: Djib.display(40, color: color)),
                    ),
                  ),
                ),
              ),
            ),
            const SizedBox(height: 6),
            Center(
              child: AnimatedSwitcher(
                duration: const Duration(milliseconds: 250),
                child: Text(
                  data == null ? idle : (verdicts[decision] ?? ''),
                  key: ValueKey(decision),
                  textAlign: TextAlign.center,
                  style: t.textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700, color: data == null ? null : color),
                ),
              ),
            ),
            if (hits.isNotEmpty) ...[
              const SizedBox(height: 12),
              for (final h in hits)
                Padding(
                  padding: const EdgeInsets.only(bottom: 8),
                  child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                    Container(
                      margin: const EdgeInsets.only(top: 6, right: 10),
                      width: 8,
                      height: 8,
                      decoration: BoxDecoration(color: color, shape: BoxShape.circle),
                    ),
                    Expanded(
                      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                        Text('${h['name']}', style: const TextStyle(fontWeight: FontWeight.w700)),
                        if ((h['description'] ?? '').toString().isNotEmpty)
                          Text('${h['description']}', style: t.textTheme.bodySmall),
                      ]),
                    ),
                  ]),
                ),
            ],
            if (showSplit && data != null) ...[
              const Divider(height: 22),
              Row(children: [
                Expanded(child: _Split('Règles', asNum(data!['rule_score']))),
                Expanded(child: _Split('Modèle comportemental', asNum(data!['ml_score']))),
              ]),
            ],
            const SizedBox(height: 10),
            Text(version != null ? 'Règles $version · $fine' : fine, style: t.textTheme.bodySmall),
          ],
        ),
      ),
    );
  }
}

class _Split extends StatelessWidget {
  const _Split(this.label, this.value);
  final String label;
  final num value;

  @override
  Widget build(BuildContext context) => Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Text(label, style: Theme.of(context).textTheme.bodySmall),
        Text('${(value * 100).round()}', style: Djib.display(22)),
      ]);
}

class _GaugePainter extends CustomPainter {
  _GaugePainter(this.value, this.color, this.track);
  final double value;
  final Color color, track;

  @override
  void paint(Canvas canvas, Size size) {
    const stroke = 16.0;
    final r = math.min(size.width / 2, size.height) - stroke / 2 - 2;
    final rect = Rect.fromCircle(center: Offset(size.width / 2, size.height - stroke / 2 - 2), radius: r);
    final base = Paint()
      ..color = track
      ..style = PaintingStyle.stroke
      ..strokeWidth = stroke
      ..strokeCap = StrokeCap.round;
    canvas.drawArc(rect, math.pi, math.pi, false, base);
    if (value > 0.001) {
      canvas.drawArc(rect, math.pi, math.pi * value, false, base..color = color);
    }
  }

  @override
  bool shouldRepaint(_GaugePainter old) => old.value != value || old.color != color || old.track != track;
}
