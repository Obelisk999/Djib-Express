/// Design system « Assal » — repris à l'identique de `backend/static/css/app.css`.
///
/// Sel du lac Assal (fond client) · Basalte (centre de risque, thème sombre)
/// Ghoubbet (primaire) · Lagon (drapeau) · Acacia (sûr) · Étoile (fraude).
/// Typographie : Bricolage Grotesque (titres) + Atkinson Hyperlegible (texte),
/// choisie pour sa lisibilité des chiffres — on lit des montants toute la journée.
library;

import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

class Assal {
  static const salt = Color(0xFFF5F8F7);
  static const salt2 = Color(0xFFE9EFED);
  static const paper = Color(0xFFFFFFFF);
  static const basalt = Color(0xFF17212B);
  static const basalt2 = Color(0xFF202C38);
  static const basalt3 = Color(0xFF2B3A48);
  static const ink = Color(0xFF17212B);
  static const ink2 = Color(0xFF4A5866);
  static const ink3 = Color(0xFF7B8794);
  static const line = Color(0xFFD9E2DF);
  static const ghoubbet = Color(0xFF0B7A86);
  static const ghoubbet2 = Color(0xFF08606A);
  static const ghoubbetSoft = Color(0xFFDDF0EF);
  static const lagon = Color(0xFF6AB2E7);
  static const acacia = Color(0xFF1F9D5C);
  static const acaciaSoft = Color(0xFFDFF3E8);
  static const amber = Color(0xFFD98A0B);
  static const amberSoft = Color(0xFFFBEFD8);
  static const star = Color(0xFFD7263D);
  static const starSoft = Color(0xFFFBE2E5);

  static const rS = 8.0, rM = 14.0, rL = 22.0;

  /// Couleur associée à une décision du moteur (allow / review / hold / block).
  static Color decision(String? d) => switch (d) {
        'block' => star,
        'hold' => amber,
        'review' => amber,
        _ => acacia,
      };

  static TextStyle display(double size, {Color? color, FontWeight weight = FontWeight.w700}) =>
      GoogleFonts.getFont('Bricolage Grotesque',
          fontSize: size, fontWeight: weight, color: color, height: 1.1, letterSpacing: -0.4);

  static ThemeData _base(Brightness b) {
    final dark = b == Brightness.dark;
    final bg = dark ? basalt : salt;
    final surface = dark ? basalt2 : paper;
    final text = dark ? const Color(0xFFE6EDF2) : ink;
    final scheme = ColorScheme.fromSeed(
      seedColor: ghoubbet,
      brightness: b,
      primary: dark ? const Color(0xFF3FB6C1) : ghoubbet,
      surface: surface,
      error: star,
    );
    final textTheme = GoogleFonts.getTextTheme(
      'Atkinson Hyperlegible',
      (dark ? ThemeData.dark() : ThemeData.light()).textTheme,
    ).apply(bodyColor: text, displayColor: text);

    return ThemeData(
      useMaterial3: true,
      brightness: b,
      colorScheme: scheme,
      scaffoldBackgroundColor: bg,
      textTheme: textTheme,
      appBarTheme: AppBarTheme(
        backgroundColor: bg,
        foregroundColor: text,
        elevation: 0,
        scrolledUnderElevation: 0,
        titleTextStyle: display(20, color: text),
      ),
      cardTheme: CardThemeData(
        color: surface,
        elevation: 0,
        margin: EdgeInsets.zero,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(rM),
          side: BorderSide(color: dark ? basalt3 : line),
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: dark ? basalt3 : paper,
        border: OutlineInputBorder(borderRadius: BorderRadius.circular(rS), borderSide: const BorderSide(color: line)),
        enabledBorder: OutlineInputBorder(
            borderRadius: BorderRadius.circular(rS), borderSide: BorderSide(color: dark ? basalt3 : line)),
        focusedBorder: OutlineInputBorder(
            borderRadius: BorderRadius.circular(rS), borderSide: BorderSide(color: scheme.primary, width: 2)),
        contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 14),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          backgroundColor: scheme.primary,
          foregroundColor: Colors.white,
          minimumSize: const Size.fromHeight(50),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(rS)),
          textStyle: const TextStyle(fontWeight: FontWeight.w700, fontSize: 16),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          minimumSize: const Size.fromHeight(50),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(rS)),
        ),
      ),
      navigationBarTheme: NavigationBarThemeData(
        backgroundColor: surface,
        indicatorColor: dark ? basalt3 : ghoubbetSoft,
        labelTextStyle: WidgetStatePropertyAll(textTheme.labelMedium),
      ),
      dividerTheme: DividerThemeData(color: dark ? basalt3 : line, space: 1),
      snackBarTheme: const SnackBarThemeData(behavior: SnackBarBehavior.floating),
    );
  }

  /// Espace client : clair, « sel ».
  static ThemeData get light => _base(Brightness.light);

  /// Centre de risque : sombre, « basalte » — comme `.risk` sur le site.
  static ThemeData get dark => _base(Brightness.dark);
}
