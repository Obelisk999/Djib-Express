/// Identité visuelle partagée avec le site : photo de Djibouti-ville sous un
/// voile violet nuit, en-têtes d'écran, message « compte gelé ».
library;

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../format.dart';
import '../theme.dart';

/// Photo de Djibouti-ville recouverte du voile violet du site (`--band`).
class PhotoBackdrop extends StatelessWidget {
  const PhotoBackdrop({super.key, this.image = 'dj_aerial.webp'});
  final String image;

  @override
  Widget build(BuildContext context) => Stack(fit: StackFit.expand, children: [
        Image.asset('assets/images/$image', fit: BoxFit.cover, excludeFromSemantics: true),
        const DecoratedBox(decoration: BoxDecoration(gradient: Djib.photoVeil)),
      ]);
}

/// Barre du haut avec la photo. Avec [subtitle], le titre passe en grand sous la barre.
class PhotoAppBar extends StatelessWidget implements PreferredSizeWidget {
  const PhotoAppBar(this.title, {super.key, this.subtitle, this.actions});
  final String title;
  final String? subtitle;
  final List<Widget>? actions;

  static const _tall = 104.0;

  @override
  Size get preferredSize => Size.fromHeight(kToolbarHeight + (subtitle == null ? 0 : _tall));

  @override
  Widget build(BuildContext context) => AppBar(
        backgroundColor: Djib.navyDeep,
        foregroundColor: Djib.onPrimary,
        systemOverlayStyle: SystemUiOverlayStyle.light,
        titleTextStyle: Djib.display(21, color: Djib.onPrimary),
        title: subtitle == null ? Text(title) : null,
        actions: actions,
        flexibleSpace: const PhotoBackdrop(),
        bottom: subtitle == null
            ? null
            : PreferredSize(
                preferredSize: const Size.fromHeight(_tall),
                child: Container(
                  height: _tall,
                  alignment: Alignment.bottomLeft,
                  padding: const EdgeInsets.fromLTRB(20, 0, 20, 18),
                  child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.start, children: [
                    Text(title, style: Djib.display(30, color: Djib.onPrimary)),
                    const SizedBox(height: 4),
                    Text(subtitle!, maxLines: 2, style: const TextStyle(color: Djib.onPhoto)),
                  ]),
                ),
              ),
      );
}

/// Le compte connecté est-il bloqué ou gelé ? Aucune opération n'est alors possible.
bool accountSuspended(Map<String, dynamic>? user) => user?['is_frozen'] == true || user?['is_blocked'] == true;

/// Message affiché au client dont le compte est gelé (fraude confirmée) ou bloqué,
/// identique à celui du site. Ne s'affiche pas si le compte est normal.
class SuspendedNotice extends StatelessWidget {
  const SuspendedNotice(this.user, {super.key, this.support});
  final Map<String, dynamic>? user;
  final String? support;

  @override
  Widget build(BuildContext context) {
    if (!accountSuspended(user)) return const SizedBox.shrink();
    final frozen = user!['is_frozen'] == true;
    final reason = '${user!['blocked_reason'] ?? ''}';
    return Card(
      child: ListTile(
        contentPadding: const EdgeInsets.fromLTRB(16, 8, 16, 12),
        leading: Icon(frozen ? Icons.ac_unit : Icons.lock_outline, color: Djib.danger),
        title: Text(frozen ? 'Compte gelé' : 'Compte bloqué',
            style: const TextStyle(color: Djib.danger, fontWeight: FontWeight.w800)),
        subtitle: Text([
          if (reason.isNotEmpty) reason else 'Par mesure de sécurité, l’accès à vos opérations est suspendu.',
          if (frozen) 'Montant immobilisé : ${fdj(user!['held_balance'])}.',
          if (support != null) 'Support : $support',
        ].join('\n')),
      ),
    );
  }
}
