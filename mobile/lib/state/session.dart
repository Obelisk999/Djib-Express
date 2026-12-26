/// État global de l'app : utilisateur connecté + version des règles anti-fraude.
///
/// Mise à jour « à chaud » : toutes les 30 s l'app interroge
/// `GET /rules/version/`. Quand l'agent IA de veille fait publier une nouvelle
/// règle (après validation humaine), la version change : l'app l'annonce et
/// les écrans rechargent leurs données. Aucune mise à jour du store n'est
/// nécessaire, car le moteur tourne côté serveur — l'app affiche simplement ce
/// qu'il décide, avec ses raisons.
library;

import 'dart:async';

import 'package:flutter/foundation.dart';

import '../api/api_client.dart';

class Session extends ChangeNotifier {
  Session(this.api);

  final ApiClient api;

  bool ready = false;
  Map<String, dynamic>? user;

  /// Numéro du service client, donné par le serveur.
  String? support;

  String? rulesVersion;
  int rulesCount = 0;
  List<dynamic> rules = const [];

  /// Renseigné quand la version des règles change pendant que l'app est ouverte.
  String? rulesNotice;

  Timer? _poll;

  bool get loggedIn => user != null;
  bool get isAdmin => user?['role'] == 'admin';

  Future<void> start() async {
    await api.init();
    if (api.token != null) {
      try {
        user = await api.me();
      } on ApiException catch (e) {
        if (e.status == 401 || e.status == 403) await api.saveToken(null);
      }
    }
    ready = true;
    notifyListeners();
    unawaited(checkRules(silent: true));
    _poll = Timer.periodic(const Duration(seconds: 30), (_) => checkRules());
  }

  Future<void> login(String email, String password) async {
    final r = await api.login(email.trim().toLowerCase(), password);
    await api.saveToken(r['token'] as String);
    user = Map<String, dynamic>.from(r['user']);
    notifyListeners();
  }

  Future<void> register(Map<String, String> form) async {
    final r = await api.register(form);
    await api.saveToken(r['token'] as String);
    user = Map<String, dynamic>.from(r['user']);
    notifyListeners();
  }

  Future<void> logout() async {
    try {
      await api.logout();
    } on ApiException {
      // Le jeton est supprimé localement quoi qu'il arrive.
    }
    await api.saveToken(null);
    user = null;
    notifyListeners();
  }

  /// Tableau de bord ; met aussi à jour l'utilisateur, pour que tous les onglets
  /// sachent tout de suite si le compte vient d'être bloqué ou gelé.
  Future<Map<String, dynamic>> loadDashboard() async {
    final d = await api.dashboard();
    user = Map<String, dynamic>.from(d['user']);
    support = d['support_number'] as String?;
    notifyListeners();
    return d;
  }

  Future<void> refreshUser() async {
    if (!loggedIn) return;
    try {
      user = await api.me();
      notifyListeners();
    } on ApiException {
      // Garder l'état affiché ; la prochaine action réessaiera.
    }
  }

  Future<void> checkRules({bool silent = false}) async {
    try {
      final r = await api.rulesVersion();
      final v = r['version'] as String?;
      final changed = rulesVersion != null && v != rulesVersion;
      rulesVersion = v;
      rulesCount = (r['n_rules'] as num?)?.toInt() ?? 0;
      rules = List<dynamic>.from(r['rules'] ?? const []);
      if (changed && !silent) rulesNotice = 'Protection mise à jour : règles $v ($rulesCount actives).';
      notifyListeners();
    } on ApiException {
      // Hors ligne : on garde la dernière version connue.
    }
  }

  void dismissNotice() {
    rulesNotice = null;
    notifyListeners();
  }

  @override
  void dispose() {
    _poll?.cancel();
    super.dispose();
  }
}
