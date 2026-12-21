/// Mouvement de l'application : courts, doux, toujours en réponse à un geste.
///
///  * [DjibPageTransitions] : ouverture d'un écran par fondu + léger glissement ;
///  * [FadeIndexedStack] : changement d'onglet sans perdre l'état des onglets ;
///  * [AnimatedAmount] : le solde « défile » jusqu'à sa valeur ;
///  * [FadeSlideIn] : entrée échelonnée des blocs d'un écran ;
///  * [Pressable] : léger enfoncement au toucher.
///
/// Tout est coupé quand le téléphone demande moins d'animations
/// (`MediaQuery.disableAnimations`, réglage d'accessibilité du système).
library;

import 'package:flutter/material.dart';

const _ease = Curves.easeOutCubic;

bool _calm(BuildContext context) => MediaQuery.maybeDisableAnimationsOf(context) ?? false;

/// Fondu + glissement de 6 % vers la gauche ; l'écran du dessous recule un peu.
class DjibPageTransitions extends PageTransitionsBuilder {
  const DjibPageTransitions();

  @override
  Widget buildTransitions<T>(
    PageRoute<T> route,
    BuildContext context,
    Animation<double> animation,
    Animation<double> secondaryAnimation,
    Widget child,
  ) {
    if (_calm(context)) return child;
    final inCurve = CurvedAnimation(parent: animation, curve: _ease, reverseCurve: Curves.easeInCubic);
    final outCurve = CurvedAnimation(parent: secondaryAnimation, curve: _ease);
    return SlideTransition(
      position: Tween(begin: Offset.zero, end: const Offset(-.04, 0)).animate(outCurve),
      child: FadeTransition(
        opacity: inCurve,
        child: SlideTransition(
          position: Tween(begin: const Offset(.06, 0), end: Offset.zero).animate(inCurve),
          child: child,
        ),
      ),
    );
  }
}

/// Comme [IndexedStack] (les onglets gardent leur état), avec un fondu et une
/// petite montée à chaque changement d'onglet.
class FadeIndexedStack extends StatefulWidget {
  const FadeIndexedStack({super.key, required this.index, required this.children});
  final int index;
  final List<Widget> children;

  @override
  State<FadeIndexedStack> createState() => _FadeIndexedStackState();
}

class _FadeIndexedStackState extends State<FadeIndexedStack> with SingleTickerProviderStateMixin {
  late final AnimationController _c =
      AnimationController(vsync: this, duration: const Duration(milliseconds: 320), value: 1);
  late final Animation<double> _a = CurvedAnimation(parent: _c, curve: _ease);

  @override
  void didUpdateWidget(FadeIndexedStack old) {
    super.didUpdateWidget(old);
    if (old.index != widget.index && !_calm(context)) _c.forward(from: 0);
  }

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => FadeTransition(
        opacity: _a,
        child: SlideTransition(
          position: Tween(begin: const Offset(0, .015), end: Offset.zero).animate(_a),
          child: IndexedStack(index: widget.index, children: widget.children),
        ),
      );
}

/// Un montant qui défile de sa valeur précédente à la nouvelle.
class AnimatedAmount extends StatefulWidget {
  const AnimatedAmount(this.value, {super.key, required this.format, this.style});
  final num value;
  final String Function(num) format;
  final TextStyle? style;

  @override
  State<AnimatedAmount> createState() => _AnimatedAmountState();
}

class _AnimatedAmountState extends State<AnimatedAmount> {
  double _from = 0;

  @override
  void didUpdateWidget(AnimatedAmount old) {
    super.didUpdateWidget(old);
    if (old.value != widget.value) _from = old.value.toDouble();
  }

  @override
  Widget build(BuildContext context) {
    final to = widget.value.toDouble();
    if (_calm(context)) return Text(widget.format(to), style: widget.style);
    return TweenAnimationBuilder<double>(
      tween: Tween(begin: _from, end: to),
      duration: const Duration(milliseconds: 900),
      curve: _ease,
      builder: (context, v, child) => Text(widget.format(v.round()), style: widget.style),
    );
  }
}

/// Entrée d'un bloc : fondu + montée de 14 px, décalée selon sa position.
class FadeSlideIn extends StatelessWidget {
  const FadeSlideIn({super.key, required this.index, required this.child});
  final int index;
  final Widget child;

  @override
  Widget build(BuildContext context) {
    if (_calm(context)) return child;
    final int delay = index.clamp(0, 6).toInt() * 60;
    final int total = 420 + delay;
    return TweenAnimationBuilder<double>(
      tween: Tween(begin: 0, end: 1),
      duration: Duration(milliseconds: total),
      curve: Interval(delay / total, 1, curve: _ease),
      child: child,
      builder: (_, t, c) => Opacity(
        opacity: t,
        child: Transform.translate(offset: Offset(0, (1 - t) * 14), child: c),
      ),
    );
  }
}

/// S'enfonce légèrement (97 %) tant que le doigt est posé.
class Pressable extends StatefulWidget {
  const Pressable({super.key, required this.child, this.onTap});
  final Widget child;
  final VoidCallback? onTap;

  @override
  State<Pressable> createState() => _PressableState();
}

class _PressableState extends State<Pressable> {
  bool _down = false;

  void _set(bool v) {
    if (_down != v) setState(() => _down = v);
  }

  @override
  Widget build(BuildContext context) => GestureDetector(
        behavior: HitTestBehavior.opaque,
        onTapDown: (_) => _set(true),
        onTapUp: (_) => _set(false),
        onTapCancel: () => _set(false),
        onTap: widget.onTap,
        child: AnimatedScale(
          scale: _down && !_calm(context) ? .97 : 1,
          duration: const Duration(milliseconds: 140),
          curve: Curves.easeOut,
          child: widget.child,
        ),
      );
}

/// Icône d'état qui apparaît avec un petit rebond (reçu de transfert).
class PopIn extends StatelessWidget {
  const PopIn({super.key, required this.child});
  final Widget child;

  @override
  Widget build(BuildContext context) {
    if (_calm(context)) return child;
    return TweenAnimationBuilder<double>(
      tween: Tween(begin: 0, end: 1),
      duration: const Duration(milliseconds: 650),
      curve: Curves.elasticOut,
      child: child,
      builder: (_, t, c) => Transform.scale(scale: .4 + .6 * t, child: c),
    );
  }
}
