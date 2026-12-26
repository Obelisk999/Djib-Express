// Compte gelé ou bloqué : le client voit pourquoi, et un compte normal ne voit rien.
import 'package:djib_express/widgets/brand.dart';
import 'package:djib_express/widgets/common.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

Future<void> show(WidgetTester t, Widget w) => t.pumpWidget(MaterialApp(home: Scaffold(body: w)));

void main() {
  testWidgets('compte gelé : motif, montant immobilisé et support', (t) async {
    final u = {'is_frozen': true, 'is_blocked': true, 'blocked_reason': 'Votre compte est gelé.', 'held_balance': '320000'};
    expect(accountSuspended(u), isTrue);
    await show(t, SuspendedNotice(u, support: '77280597'));
    expect(find.text('Compte gelé'), findsOneWidget);
    expect(find.textContaining('320\u202F000\u00A0Fdj'), findsOneWidget);
    expect(find.textContaining('77280597'), findsOneWidget);
  });

  testWidgets('compte bloqué sans motif : texte par défaut', (t) async {
    await show(t, const SuspendedNotice({'is_frozen': false, 'is_blocked': true, 'blocked_reason': ''}));
    expect(find.text('Compte bloqué'), findsOneWidget);
    expect(find.textContaining('suspendu'), findsOneWidget);
  });

  testWidgets('compte normal : aucun message', (t) async {
    expect(accountSuspended(const {'is_frozen': false, 'is_blocked': false}), isFalse);
    expect(accountSuspended(null), isFalse);
    await show(t, const SuspendedNotice({'is_frozen': false, 'is_blocked': false}));
    expect(find.byType(Card), findsNothing);
  });

  testWidgets('pastille d’un transfert aux fonds bloqués', (t) async {
    await show(t, const StatusPill('frozen', 'Fonds bloqués'));
    expect(find.text('Fonds bloqués'), findsOneWidget);
  });
}
