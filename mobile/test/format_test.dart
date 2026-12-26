// Tests des formateurs : mêmes sorties que les filtres Django (`fdj`, `initials`).
import 'package:djib_express/format.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('montants : chaîne ou nombre, séparateur fin', () {
    expect(thousands('185000'), '185\u202F000');
    expect(thousands(184800.0), '184\u202F800');
    expect(thousands(999), '999');
    expect(fdj(1000000), '1\u202F000\u202F000\u00A0Fdj');
  });

  test('initiales', () {
    expect(initials('Abdoulrazak Houssein Mahamoud'), 'AM');
    expect(initials('Équipe'), 'É');
    expect(initials(''), '?');
  });

  test('pourcentages', () {
    expect(pct(0.1162, digits: 1), '11.6\u00A0%');
    expect(asNum(null), 0);
  });

  test('nom lisible du navigateur', () {
    expect(browserName('Mozilla/5.0 (Windows NT 10.0) AppleWebKit/537.36 Chrome/143.0 Safari/537.36'), 'Chrome sur Windows');
    expect(browserName('Mozilla/5.0 (Windows NT 10.0) Chrome/143.0 Safari/537.36 Edg/143.0'), 'Edge sur Windows');
    expect(browserName('Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) Version/18 Safari/604.1'), 'Safari sur iPhone');
    expect(browserName('Mozilla/5.0'), 'Navigateur');
  });
}
