/// Client de l'API REST v1 de Djib Express (`backend/api/views.py`).
///
/// * Authentification par jeton DRF : `Authorization: Token <clé>`.
/// * Le jeton est rangé dans le stockage sécurisé du système
///   (Android Keystore / iOS Keychain), jamais dans les préférences en clair.
/// * Chaque requête porte `X-Device-Id` : un identifiant d'installation stable.
///   Le moteur anti-fraude s'en sert (règles « nouvel appareil », prise de
///   contrôle de compte) et le serveur marque l'opération `channel = app`.
library;

import 'dart:async';
import 'dart:convert';
import 'dart:math';

import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:http/http.dart' as http;

class ApiException implements Exception {
  ApiException(this.status, this.message, [this.fieldErrors = const {}]);

  /// 0 = serveur injoignable.
  final int status;
  final String message;
  final Map<String, String> fieldErrors;

  @override
  String toString() => message;
}

class ApiClient {
  ApiClient({http.Client? client, FlutterSecureStorage? storage})
      : _http = client ?? http.Client(),
        _storage = storage ?? const FlutterSecureStorage();

  /// À surcharger au lancement : `flutter run --dart-define=API_BASE=https://…/api/v1`.
  /// 10.0.2.2 = la machine hôte vue depuis l'émulateur Android.
  static const base = String.fromEnvironment('API_BASE', defaultValue: 'http://10.0.2.2:8000/api/v1');

  final http.Client _http;
  final FlutterSecureStorage _storage;
  String? token;
  late String deviceId;

  Future<void> init() async {
    token = await _storage.read(key: 'token');
    final saved = await _storage.read(key: 'device_id');
    if (saved != null) {
      deviceId = saved;
    } else {
      final r = Random.secure();
      deviceId = 'app-${List.generate(16, (_) => r.nextInt(16).toRadixString(16)).join()}';
      await _storage.write(key: 'device_id', value: deviceId);
    }
  }

  Future<void> saveToken(String? t) async {
    token = t;
    if (t == null) {
      await _storage.delete(key: 'token');
    } else {
      await _storage.write(key: 'token', value: t);
    }
  }

  Map<String, String> get _headers => {
        'Accept': 'application/json',
        'Content-Type': 'application/json',
        'X-Device-Id': deviceId,
        if (token != null) 'Authorization': 'Token $token',
      };

  Uri _uri(String path, [Map<String, String>? query]) => Uri.parse('$base/$path').replace(queryParameters: query);

  Future<dynamic> get(String path, {Map<String, String>? query}) =>
      _send(() => _http.get(_uri(path, query), headers: _headers));

  Future<dynamic> post(String path, [Map<String, dynamic>? body]) =>
      _send(() => _http.post(_uri(path), headers: _headers, body: jsonEncode(body ?? {})));

  Future<dynamic> _send(Future<http.Response> Function() call) async {
    final http.Response r;
    try {
      r = await call().timeout(const Duration(seconds: 25));
    } on TimeoutException {
      throw ApiException(0, 'Le serveur met trop de temps à répondre. Réessayez.');
    } on http.ClientException {
      throw ApiException(0, 'Serveur injoignable. Vérifiez votre connexion.');
    }
    return _decode(r);
  }

  dynamic _decode(http.Response r) {
    if (r.statusCode == 204 || r.bodyBytes.isEmpty) {
      if (r.statusCode >= 400) throw ApiException(r.statusCode, 'Erreur ${r.statusCode}.');
      return null;
    }
    dynamic data;
    try {
      data = jsonDecode(utf8.decode(r.bodyBytes));
    } on FormatException {
      throw ApiException(r.statusCode, 'Réponse inattendue du serveur (${r.statusCode}).');
    }
    if (r.statusCode >= 400) {
      final fields = <String, String>{};
      String msg = 'Erreur ${r.statusCode}.';
      if (data is Map) {
        if (data['detail'] != null) msg = data['detail'].toString();
        // Formulaire Django (`errors`) ou sérialiseur DRF (champs à la racine).
        final errs = data['errors'] is Map ? data['errors'] as Map : data;
        errs.forEach((k, v) {
          if (k == 'detail') return;
          final text = v is List ? v.join(' ') : v.toString();
          fields[k.toString()] = text;
        });
        if (data['detail'] == null && fields.isNotEmpty) msg = fields.values.first;
      }
      if (r.statusCode == 401 || r.statusCode == 403) {
        if (data is! Map || data['detail'] == null) msg = 'Accès refusé.';
      }
      throw ApiException(r.statusCode, msg, fields);
    }
    return data;
  }

  // ------------------------------------------------------------------ auth
  Future<Map<String, dynamic>> login(String email, String password) async =>
      Map<String, dynamic>.from(await post('auth/login/', {'email': email, 'password': password}));

  Future<Map<String, dynamic>> register(Map<String, String> form) async =>
      Map<String, dynamic>.from(await post('auth/register/', form));

  Future<void> logout() => post('auth/logout/');

  Future<Map<String, dynamic>> me() async => Map<String, dynamic>.from(await get('me/'));

  /// Appareils connus + connexions récentes.
  Future<Map<String, dynamic>> security() async => Map<String, dynamic>.from(await get('security/'));

  Future<String> changePassword(String oldPassword, String newPassword, String confirm) async {
    final r = await post('security/password/',
        {'old_password': oldPassword, 'new_password1': newPassword, 'new_password2': confirm});
    return r['detail'] as String;
  }

  // ------------------------------------------------------------------ portefeuille
  Future<Map<String, dynamic>> dashboard() async => Map<String, dynamic>.from(await get('dashboard/'));

  Future<List<dynamic>> transactions({String? type}) async =>
      List<dynamic>.from(await get('transactions/', query: type == null ? null : {'type': type}));

  /// Renvoie le nom masqué (« Fatouma A. ») ou null si l'identifiant est inconnu.
  Future<String?> lookup(String djibId) async {
    try {
      final d = await get('lookup/', query: {'id': djibId});
      return d['name'] as String?;
    } on ApiException catch (e) {
      if (e.status == 404) return null;
      rethrow;
    }
  }

  /// Aperçu du risque pendant la saisie : aucun argent ne bouge.
  Future<Map<String, dynamic>> riskPreview({required num amount, String recipientId = '', String description = ''}) async =>
      Map<String, dynamic>.from(await post('risk/preview/',
          {'amount': amount, 'recipient_id': recipientId, 'description': description}));

  Future<Map<String, dynamic>> transfer({required num amount, required String recipientId, String description = ''}) async =>
      Map<String, dynamic>.from(
          await post('transfers/', {'amount': amount, 'recipient_id': recipientId, 'description': description}));

  Future<List<dynamic>> deposits() async => List<dynamic>.from(await get('deposits/'));

  /// Numéros Djib Express de chaque wallet (étape 1 du dépôt, comme sur le site).
  Future<Map<String, dynamic>> wallets() async => Map<String, dynamic>.from(await get('wallets/'));

  /// Dépôt : la capture du paiement est obligatoire (champ `screenshot`, même règle que le site).
  Future<Map<String, dynamic>> deposit({
    required num amount,
    required String platform,
    required String senderNumber,
    required List<int> screenshot,
    String fileName = 'capture.jpg',
  }) async {
    final req = http.MultipartRequest('POST', _uri('deposits/'))
      ..headers.addAll(Map.of(_headers)..remove('Content-Type'))
      ..fields.addAll({'amount': '$amount', 'platform': platform, 'sender_number': senderNumber})
      ..files.add(http.MultipartFile.fromBytes('screenshot', screenshot, filename: fileName));
    return Map<String, dynamic>.from(
        await _send(() async => http.Response.fromStream(await _http.send(req))));
  }

  Future<List<dynamic>> withdrawals() async => List<dynamic>.from(await get('withdrawals/'));

  Future<Map<String, dynamic>> withdraw({required num amount, required String platform, required String receiverNumber}) async =>
      Map<String, dynamic>.from(await post('withdrawals/',
          {'amount': amount, 'platform': platform, 'receiver_number': receiverNumber}));

  Future<List<dynamic>> alerts() async => List<dynamic>.from(await get('alerts/'));

  /// Point public : les apps le sondent pour savoir si les règles ont changé.
  Future<Map<String, dynamic>> rulesVersion() async => Map<String, dynamic>.from(await get('rules/version/'));

  // ------------------------------------------------------------------ Centre de Contrôle (administrateurs)
  Future<Map<String, dynamic>> riskOverview() async => Map<String, dynamic>.from(await get('risk/overview/'));

  /// Alertes IA (dossiers). status ∈ {open, confirmed, false_positive, escalated, all}
  Future<List<dynamic>> alertsAdmin({String status = 'open'}) async =>
      List<dynamic>.from(await get('risk/alerts/', query: {'status': status}));

  /// action ∈ {confirm, false_positive, escalate}
  Future<Map<String, dynamic>> resolveAlert(int id, String action, {String notes = ''}) async =>
      Map<String, dynamic>.from(await post('risk/alerts/$id/resolve/', {'action': action, 'notes': notes}));

  Future<List<dynamic>> adminDeposits({String status = 'pending'}) async =>
      List<dynamic>.from(await get('admin/deposits/', query: status == 'all' ? null : {'status': status}));

  /// action ∈ {approve, reject}
  Future<dynamic> processDeposit(int id, String action, {String note = ''}) =>
      post('admin/deposits/$id/process/', {'action': action, 'admin_note': note});

  Future<List<dynamic>> adminWithdrawals({String status = 'pending'}) async =>
      List<dynamic>.from(await get('admin/withdrawals/', query: status == 'all' ? null : {'status': status}));

  Future<dynamic> processWithdrawal(int id, String action, {String note = ''}) =>
      post('admin/withdrawals/$id/process/', {'action': action, 'admin_note': note});

  Future<List<dynamic>> adminUsers({String search = ''}) async =>
      List<dynamic>.from(await get('admin/users/', query: search.isEmpty ? null : {'search': search}));

  Future<Map<String, dynamic>> adminUser(int id) async => Map<String, dynamic>.from(await get('admin/users/$id/'));

  /// action ∈ {block, freeze, unblock}. `unblock` lève aussi le gel et rend le solde immobilisé.
  Future<Map<String, dynamic>> setUserStatus(int id, String action, {String reason = ''}) async =>
      Map<String, dynamic>.from(await post('admin/users/$id/', {'action': action, 'reason': reason}));

  Future<List<dynamic>> adminTransactions({bool anomaliesOnly = false}) async =>
      List<dynamic>.from(await get('admin/transactions/', query: anomaliesOnly ? {'anomaly': '1'} : null));

  Future<List<dynamic>> intel() async => List<dynamic>.from(await get('risk/intel/'));

  /// action ∈ {approve, reject}
  Future<dynamic> intelDecision(int id, String action) => post('risk/intel/$id/decision/', {'action': action});
}
