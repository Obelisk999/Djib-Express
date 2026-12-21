/// Design system Djib Express, identique au site (`backend/static/css/main.css`).
///
/// Système « Bleu & Turquoise » : blanc, bleu (#1747D6) et turquoise (#14C4B0),
/// en aplats, sans dégradés ni halos. Le bleu porte les grandes surfaces (carte
/// de solde, boutons), le turquoise l'accent (montants, états actifs).
/// Trois polices, chacune avec un rôle :
///  * Sora pour les titres et les montants,
///  * Manrope pour l'interface,
///  * Share Tech Mono pour les identifiants Djib et les références (DX…),
///    qu'on recopie caractère par caractère.
library;

import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

import 'widgets/motion.dart';

class Djib {
  // Fond et surfaces (du fond de page aux surfaces les plus marquées).
  static const bg = Color(0xFFF3F6FC);
  static const s1 = Color(0xFFFFFFFF);
  static const s2 = Color(0xFFF3F6FC);
  static const s3 = Color(0xFFE9EFF9);
  static const s4 = Color(0xFFDCE5F5);
  static const s5 = Color(0xFFC7D4EE);
  static const border = Color(0xFFE1E8F4);

  // Bleu (actions, grandes surfaces), turquoise (accent), bleu profond.
  static const primary = Color(0xFF1747D6);
  static const primaryDark = Color(0xFF0F33A8);
  static const primaryLight = Color(0xFF3D6AF0);
  static const onPrimary = Color(0xFFFFFFFF);
  static const accent = Color(0xFF0B9C8C);
  static const accentLight = Color(0xFF14C4B0);
  static const navy = Color(0xFF0B2A86);
  static const navyDeep = Color(0xFF061436);

  // Texte.
  static const ink = Color(0xFF0A1A3F);
  static const body = Color(0xFF2C3B5E);
  static const muted = Color(0xFF5A6A8F);
  static const faint = Color(0xFF8A97B5);

  // États.
  static const success = Color(0xFF15803D);
  static const danger = Color(0xFFDC2626);
  static const warning = Color(0xFFB45309);
  static const info = Color(0xFF0E7490);
  static Color soft(Color c) => c.withValues(alpha: .12);
  static final successSoft = soft(success);
  static final dangerSoft = soft(danger);
  static final warningSoft = soft(warning);

  static const rS = 10.0, rM = 14.0, rL = 22.0;

  /// Fond de la carte de solde : aplat bleu (gardé sous forme de dégradé pour compatibilité).
  static const cardGradient = LinearGradient(colors: [primary, primary]);

  /// Couleur d'une décision du moteur (allow / review / hold / block).
  static Color decision(String? d) => switch (d) {
        'block' => danger,
        'hold' => warning,
        'review' => info,
        _ => success,
      };

  static TextStyle display(double size, {Color? color, FontWeight weight = FontWeight.w700}) =>
      GoogleFonts.sora(fontSize: size, fontWeight: weight, color: color ?? ink, height: 1.15, letterSpacing: -.3);

  static TextStyle mono(double size, {Color? color}) =>
      GoogleFonts.shareTechMono(fontSize: size, color: color ?? primary, letterSpacing: .5);

  static ThemeData get theme {
    const scheme = ColorScheme.light(
      primary: primary,
      onPrimary: onPrimary,
      secondary: accent,
      onSecondary: onPrimary,
      surface: s1,
      onSurface: ink,
      error: danger,
    );
    final textTheme = GoogleFonts.manropeTextTheme(ThemeData.light().textTheme)
        .apply(bodyColor: body, displayColor: ink);

    OutlineInputBorder box(Color c, [double w = 1]) =>
        OutlineInputBorder(borderRadius: BorderRadius.circular(rS), borderSide: BorderSide(color: c, width: w));

    return ThemeData(
      useMaterial3: true,
      brightness: Brightness.light,
      colorScheme: scheme,
      scaffoldBackgroundColor: bg,
      textTheme: textTheme,
      // Transitions entre écrans : fondu + léger glissement (voir widgets/motion.dart).
      pageTransitionsTheme: const PageTransitionsTheme(builders: {
        TargetPlatform.android: DjibPageTransitions(),
        TargetPlatform.iOS: DjibPageTransitions(),
        TargetPlatform.windows: DjibPageTransitions(),
        TargetPlatform.macOS: DjibPageTransitions(),
        TargetPlatform.linux: DjibPageTransitions(),
      }),
      appBarTheme: AppBarTheme(
        backgroundColor: bg,
        foregroundColor: ink,
        elevation: 0,
        scrolledUnderElevation: 0,
        titleTextStyle: display(19),
      ),
      cardTheme: CardThemeData(
        color: s1,
        elevation: 0,
        margin: EdgeInsets.zero,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(rM),
          side: const BorderSide(color: border),
        ),
      ),
      listTileTheme: const ListTileThemeData(iconColor: muted, textColor: body),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: s1,
        labelStyle: const TextStyle(color: muted),
        border: box(border),
        enabledBorder: box(border),
        focusedBorder: box(primary, 2),
        errorBorder: box(danger),
        contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 14),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          backgroundColor: primary,
          foregroundColor: onPrimary,
          disabledBackgroundColor: s4,
          minimumSize: const Size.fromHeight(50),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(rS)),
          textStyle: GoogleFonts.manrope(fontWeight: FontWeight.w700, fontSize: 15),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          foregroundColor: primary,
          side: const BorderSide(color: s5),
          minimumSize: const Size.fromHeight(50),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(rS)),
        ),
      ),
      textButtonTheme: TextButtonThemeData(style: TextButton.styleFrom(foregroundColor: primary)),
      chipTheme: const ChipThemeData(
        backgroundColor: s1,
        selectedColor: s3,
        side: BorderSide(color: border),
        labelStyle: TextStyle(color: body),
        checkmarkColor: primary,
      ),
      navigationBarTheme: NavigationBarThemeData(
        backgroundColor: s1,
        indicatorColor: s3,
        elevation: 0,
        iconTheme: WidgetStateProperty.resolveWith(
            (s) => IconThemeData(color: s.contains(WidgetState.selected) ? primary : faint)),
        labelTextStyle: WidgetStatePropertyAll(textTheme.labelSmall?.copyWith(color: muted)),
      ),
      dividerTheme: const DividerThemeData(color: border, space: 1),
      progressIndicatorTheme: const ProgressIndicatorThemeData(color: primary),
      snackBarTheme: const SnackBarThemeData(
        behavior: SnackBarBehavior.floating,
        backgroundColor: navy,
        contentTextStyle: TextStyle(color: onPrimary),
      ),
    );
  }
}
