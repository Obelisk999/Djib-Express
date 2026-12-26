/// Design system Djib Express, identique au site (`backend/static/css/main.css`).
///
/// Système « Violet » : fond blanc, violet profond pour la marque et les grandes
/// surfaces (en-têtes, carte de solde, boutons), encre bleu nuit pour le texte,
/// lilas et turquoise pour les accents. En-têtes sur photo de Djibouti-ville (voir
/// `widgets/brand.dart`). Titres et soldes en Fraunces, le reste en Plus Jakarta Sans ;
/// les identifiants Djib et les références utilisent des chiffres à chasse fixe.
library;

import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

import 'widgets/motion.dart';

class Djib {
  // Fond et surfaces (du fond de page aux surfaces les plus marquées).
  static const bg = Color(0xFFF5F4FB);
  static const s1 = Color(0xFFFFFFFF);
  static const s2 = Color(0xFFF7F6FD);
  static const s3 = Color(0xFFEDEAF8);
  static const s4 = Color(0xFFE2DDF5);
  static const s5 = Color(0xFFCFC6EE);
  static const border = Color(0xFFE8E5F4);

  // Violet (actions, grandes surfaces), lilas (accent), violet profond.
  static const primary = Color(0xFF5B2BE0);
  static const primaryDark = Color(0xFF4419C2);
  static const primaryLight = Color(0xFF7B54F2);
  static const onPrimary = Color(0xFFFFFFFF);
  static const accent = Color(0xFF6D3CF0);
  static const accentLight = Color(0xFFA78BFA);
  static const navy = Color(0xFF3A0FA8);
  static const navyDeep = Color(0xFF15123A);

  // Turquoise du site : action principale sur photo, argent reçu.
  static const teal = Color(0xFF19C3B1);
  static const onTeal = Color(0xFF06201D);
  static const onPhoto = Color(0xCCECE8FF);

  // Texte.
  static const ink = Color(0xFF15123A);
  static const body = Color(0xFF4B4870);
  static const muted = Color(0xFF7E7AA0);
  static const faint = Color(0xFFA9A5C4);

  // États.
  static const success = Color(0xFF0F9D63);
  static const danger = Color(0xFFE5484D);
  static const warning = Color(0xFFC97A06);
  static const info = Color(0xFF2F6FED);
  static Color soft(Color c) => c.withValues(alpha: .12);
  static final successSoft = soft(success);
  static final dangerSoft = soft(danger);
  static final warningSoft = soft(warning);

  static const rS = 14.0, rM = 18.0, rL = 26.0;

  /// Voile posé sur les photos (`--band` du site).
  static const photoVeil = LinearGradient(
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
    colors: [Color(0xF00F0A2B), Color(0xDB24096E), Color(0x9E461CBE)],
    stops: [0, .45, 1],
  );

  /// Fond de la carte de solde (`--ink-card` du site).
  static const cardGradient = LinearGradient(
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
    colors: [Color(0xFF3B21A0), Color(0xFF120A35)],
  );

  /// Couleur d'une décision du moteur (allow / review / hold / block).
  static Color decision(String? d) => switch (d) {
        'block' => danger,
        'hold' => warning,
        'review' => info,
        _ => success,
      };

  static TextStyle display(double size, {Color? color, FontWeight weight = FontWeight.w600}) =>
      GoogleFonts.fraunces(fontSize: size, fontWeight: weight, color: color ?? ink, height: 1.15, letterSpacing: -.4);

  /// Titre de section : Plus Jakarta Sans, comme les h3 du site.
  static TextStyle heading(double size, {Color? color}) =>
      GoogleFonts.plusJakartaSans(fontSize: size, fontWeight: FontWeight.w800, color: color ?? ink, height: 1.2, letterSpacing: -.2);

  static TextStyle mono(double size, {Color? color}) =>
      GoogleFonts.plusJakartaSans(
        fontSize: size,
        fontWeight: FontWeight.w700,
        color: color ?? primary,
        letterSpacing: .3,
        fontFeatures: const [FontFeature.tabularFigures()],
      );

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
    final textTheme = GoogleFonts.plusJakartaSansTextTheme(ThemeData.light().textTheme)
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
          textStyle: GoogleFonts.plusJakartaSans(fontWeight: FontWeight.w700, fontSize: 15),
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
