/// Petits formateurs partagés (équivalents des filtres Django `fdj`, `pct`, `initials`).
library;

/// L'API renvoie les montants en chaîne ("185000") ou en nombre (185000.0) :
/// on accepte les deux.
num asNum(dynamic v) {
  if (v == null) return 0;
  if (v is num) return v;
  return num.tryParse(v.toString()) ?? 0;
}

/// 185000 → « 185 000 » (espace fine insécable, comme sur le site).
String thousands(dynamic v) {
  final n = asNum(v).round();
  final s = n.abs().toString();
  final b = StringBuffer();
  for (var i = 0; i < s.length; i++) {
    if (i > 0 && (s.length - i) % 3 == 0) b.write('\u202F');
    b.write(s[i]);
  }
  return '${n < 0 ? '−' : ''}$b';
}

String fdj(dynamic v) => '${thousands(v)}\u00A0Fdj';

String pct(dynamic v, {int digits = 0}) => '${(asNum(v) * 100).toStringAsFixed(digits)}\u00A0%';

String initials(String? name) {
  final parts = (name ?? '').trim().split(RegExp(r'\s+')).where((p) => p.isNotEmpty).toList();
  if (parts.isEmpty) return '?';
  if (parts.length == 1) return parts.first[0].toUpperCase();
  return (parts.first[0] + parts.last[0]).toUpperCase();
}

const _months = ['janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin', 'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.'];

/// « 20 déc., 14:05 » — l'heure locale du téléphone.
String shortDate(String? iso) {
  final d = DateTime.tryParse(iso ?? '')?.toLocal();
  if (d == null) return '';
  String two(int x) => x.toString().padLeft(2, '0');
  return '${d.day} ${_months[d.month - 1]}, ${two(d.hour)}:${two(d.minute)}';
}

/// Libellés identiques à ceux de la jauge du site (`static/js/main.js`).
const verdicts = {
  'allow': "Autorisée : rien d'inhabituel",
  'review': 'Autorisée, avec vérification de routine',
  'hold': "Fonds réservés le temps d'un contrôle",
  'block': 'Refusée par la protection anti-fraude',
};

const decisionLabels = {'allow': 'Autorisée', 'review': 'Revue', 'hold': 'Gelée', 'block': 'Refusée'};

/// Le serveur enregistre la signature brute du navigateur : on n'en garde que « Chrome sur Windows ».
String browserName(String ua) {
  String pick(Map<String, String> names, String other) =>
      names.entries.firstWhere((e) => ua.contains(e.key), orElse: () => MapEntry('', other)).value;
  final browser = pick(const {'Edg/': 'Edge', 'Firefox/': 'Firefox', 'Chrome/': 'Chrome', 'Safari/': 'Safari'}, 'Navigateur');
  final os = pick(const {
    'Windows': 'Windows', 'Android': 'Android', 'iPhone': 'iPhone', 'iPad': 'iPad', 'Mac OS': 'Mac', 'Linux': 'Linux',
  }, '');
  return os.isEmpty ? browser : '$browser sur $os';
}
