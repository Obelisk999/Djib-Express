# Djib Express — application Flutter

Application jumelle du site Django : même design system « Assal », mêmes écrans, même API REST v1
(`backend/api/`). Le moteur anti-fraude tourne côté serveur. L'app affiche donc **en direct**
ce qu'il déciderait (jauge de risque), et elle reçoit les nouvelles règles publiées par l'agent IA
sans mise à jour du store.

## Écrans

| Espace | Écran | Équivalent site | Points d'API |
|---|---|---|---|
| Public | Accueil + démo « jouez le fraudeur » | `landing.html` | (hors ligne) |
| Public | Connexion, inscription | `auth/*.html` | `auth/login/`, `auth/register/` |
| Client | Tableau de bord | `client/dashboard.html` | `dashboard/` |
| Client | Envoyer + jauge de risque en direct | `client/transfer.html` | `lookup/`, `risk/preview/`, `transfers/` |
| Client | Reçu | `client/receipt.html` | — |
| Client | Dépôt (avec justificatif), retrait | `client/deposit.html`, `withdraw.html` | `deposits/`, `withdrawals/` |
| Client | Historique filtrable | `client/history.html` | `transactions/?type=` |
| Client | Alertes + protections actives | `client/alerts.html` | `alerts/`, `rules/version/` |
| Client | Sécurité (appareils, connexions, mot de passe) | `client/security.html` | `security/`, `security/password/` |
| Analyste | Vue d'ensemble (24 h, latence, shadow) | `riskcenter/overview.html` | `risk/overview/` |
| Analyste | Dossiers + décision (confirmer / libérer) | `riskcenter/cases.html`, `case_detail.html` | `risk/cases/`, `risk/cases/<id>/resolve/` |
| Analyste | Veille IA + publication de règle | `riskcenter/intel.html` | `risk/intel/`, `risk/intel/<id>/decision/` |

Le monitoring PSI, le registre de modèles et l'éditeur YAML des règles restent volontairement sur le site
(écrans d'analyse denses, faits pour un grand écran).

## Sécurité côté mobile

- Le jeton DRF est rangé dans `flutter_secure_storage` (Android Keystore / iOS Keychain).
- Un identifiant d'installation `X-Device-Id` est envoyé à chaque requête. Le moteur s'en sert pour
  les règles « nouvel appareil » et « prise de contrôle de compte ». Le serveur marque alors
  l'opération `channel = app`.
- Aucune règle ni aucun seuil n'est embarqué dans l'app : impossible de les contourner en modifiant le client.

## Mise à jour à chaud des règles

`Session` interroge `GET /rules/version/` toutes les 30 s. Quand un analyste approuve une règle proposée
par l'agent de veille, la version change. Un bandeau l'annonce, et les écrans (tableau de bord,
alertes, dossiers) se rechargent d'eux-mêmes.

## Lancer

Flutter n'était pas installé sur la machine de développement. Le code n'a donc **pas encore été
compilé** : lancez `flutter analyze` en premier.

```bash
cd mobile
flutter create . --project-name djib_express --platforms android,ios,web   # génère android/ ios/ web/
flutter pub get
flutter analyze && flutter test

# Backend local (dans un autre terminal) : python backend/manage.py runserver 0.0.0.0:8000
flutter run --dart-define=API_BASE=http://10.0.2.2:8000/api/v1      # émulateur Android
flutter run -d chrome --dart-define=API_BASE=http://localhost:8000/api/v1
```

En développement, le backend est servi en HTTP. Sur Android, ajoutez alors
`android:usesCleartextTraffic="true"` dans la balise `<application>` de
`android/app/src/main/AndroidManifest.xml`. Ne l'ajoutez jamais en production (HTTPS obligatoire).
Pour Flutter web, ajoutez l'origine du serveur de dev à `CORS_ALLOWED_ORIGINS` dans `.env`.

Comptes de démonstration (créés par `python manage.py seed_demo`) : touchez-les dans l'écran de connexion.

## Structure

```
lib/
├── main.dart               routage selon le rôle (client → portefeuille, analyste → centre de risque)
├── theme.dart              design system « Assal » (clair client / sombre analyste)
├── format.dart             montants en Fdj, dates, libellés des décisions
├── api/api_client.dart     tous les appels réseau, erreurs traduites en messages clairs
├── state/session.dart      utilisateur connecté + sondage de la version des règles
├── widgets/                jauge de risque, lignes de transaction, états vides / erreurs
└── screens/{auth,client,risk}/
```
