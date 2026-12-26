# Djib Express : application Flutter

C'est l'application jumelle du site Django Djib Express. Elle reprend la même identité (palette
blanc, violet, turquoise et encre bleu nuit ; photos de Djibouti ; polices Fraunces et Plus Jakarta Sans ; logo D traversé d'une flèche lilas), les mêmes images, les mêmes écrans et la
même API REST v1 (`backend/api/`). Le moteur anti-fraude tourne côté serveur : l'espace client ne
parle que de sécurité, le Centre de Contrôle (administrateurs) voit les alertes. Les nouvelles règles
publiées par l'agent IA s'appliquent sans mise à jour du store.

Mouvement (`lib/widgets/motion.dart`) : transitions entre écrans en fondu et glissement, fondu entre
onglets, solde qui défile jusqu'à sa valeur, entrée échelonnée des blocs, boutons qui s'enfoncent au
toucher. Tout est coupé si le téléphone demande moins d'animations.

Lancer et tester sur un PC équipé de Flutter : `scripts/flutter_setup` puis `scripts/flutter_run`
(voir [../scripts/README.md](../scripts/README.md)).

## Écrans

| Espace | Écran | Équivalent site | Points d'API |
|---|---|---|---|
| Public | Accueil (hero, wallets) + démo « jouez le fraudeur » | `landing.html` | (hors ligne) |
| Public | Connexion, inscription | `accounts/login.html`, `register.html` | `auth/login/`, `auth/register/` |
| Client | Tableau de bord (solde, réservé, actions rapides) | `transactions/dashboard.html` | `dashboard/` |
| Client | Envoyer + jauge de risque en direct | `transactions/transfer.html` | `lookup/`, `risk/preview/`, `transfers/` |
| Client | Reçu | `transactions/receipt.html` | — |
| Client | Dépôt en 3 étapes (wallet → numéro Djib → capture obligatoire) | `transactions/deposit.html` | `wallets/`, `deposits/` |
| Client | Retrait (montant réservé, score de risque) | `transactions/withdraw.html` | `withdrawals/` |
| Client | Historique filtrable | `transactions/history.html` | `transactions/?type=` |
| Client | Alertes + protections actives | `transactions/alerts.html` | `alerts/`, `rules/version/` |
| Client | Sécurité (appareils, connexions, mot de passe) | `accounts/profile.html` | `security/`, `security/password/` |
| Admin | Tableau de bord du Centre de Contrôle | `admin_panel/dashboard.html` | `risk/overview/` |
| Admin | Alertes IA : confirmer, faux positif, escalader | `admin_panel/alerts.html`, `alert_detail.html` | `risk/alerts/`, `risk/alerts/<id>/resolve/` |
| Admin | Dépôts et retraits à valider (capture, score) | `admin_panel/deposits.html`, `withdrawals.html` | `admin/deposits/…`, `admin/withdrawals/…` |
| Admin | Utilisateurs : recherche, fiche, blocage, gel et levée du gel | `admin_panel/users.html`, `user_detail.html` | `admin/users/`, `admin/users/<id>/` |
| Admin | Veille IA + publication de règle | `admin_panel/intel.html` | `risk/intel/`, `risk/intel/<id>/decision/` |

Les pages MLOps denses restent volontairement sur le site, faites pour un grand écran : registre de
modèles (promotion, retour arrière), monitoring PSI, YAML des règles et simulateur de scénarios.

Comptes de démonstration (après `python backend/manage.py seed_demo`) :
client `demo@djibexpress.dj` / `Demo-Djib-2026`, administrateur `admin@djibexpress.dj` / `Admin2024!`.

## Sécurité côté mobile

- Le jeton DRF est rangé dans `flutter_secure_storage` (Android Keystore / iOS Keychain).
- Un identifiant d'installation `X-Device-Id` est envoyé à chaque requête. Le moteur s'en sert pour
  les règles « nouvel appareil » et « prise de contrôle de compte ». Le serveur marque alors
  l'opération `channel = app`.
- Aucune règle ni aucun seuil n'est embarqué dans l'app : impossible de les contourner en modifiant le client.

## Compte gelé

Après une fraude confirmée, le client voit « Compte gelé », le motif, le montant immobilisé et le numéro du support ;
envoyer, déposer et retirer sont désactivés. L'administrateur gèle ou lève le gel depuis la fiche client
(`POST admin/users/<id>/`, action `freeze` ou `unblock`).

## Mise à jour à chaud des règles

`Session` interroge `GET /rules/version/` toutes les 30 s. Quand un administrateur approuve une règle proposée
par l'agent de veille, la version change. Un bandeau l'annonce, et les écrans (tableau de bord,
alertes) se rechargent d'eux-mêmes.

## Lancer

Compilée et vérifiée avec Flutter 3.50.4 en version web : `flutter analyze` sans erreur, 8 tests réussis, principaux
écrans client et administrateur ouverts avec l'API du site, gel et levée du gel essayés. Elle n'a pas encore été installée sur un vrai téléphone.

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

## Crédits photo

Photos sous licences Creative Commons, redimensionnées et converties en WebP : vue aérienne de Djibouti-ville
(Skilla1st, CC BY-SA 4.0), marché et place Ménélik (Francisco Anzola, CC BY 2.0).
