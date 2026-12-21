/// Design system Djib Express, identique au site (`backend/static/css/main.css`).
///
/// L'identité d'origine du projet est gardée : fond noir chaud, or beige,
/// bruns. Trois polices, chacune avec un rôle :
///  * Playfair Display pour les titres (le ton « banque »),
///  * Montserrat pour l'interface,
///  * Share Tech Mono pour les identifiants Djib et les références (DX…),
///    qu'on recopie caractère par caractère.
library;

import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

class Djib {
  // Surfaces (du plus sombre au plus clair) : mêmes valeurs que --black, --s1…--s5.
  static const black = Color(0xFF0F0A05);
  static const s1 = Color(0xFF1A1410);
  static const s2 = Color(0xFF23190D);
  static const s3 = Color(0xFF2D2215);
  static const s4 = Color(0xFF39291A);
  static const s5 = Color(0xFF4A3520);
  static const border = Color(0xFF3A2A1F);

  // Or beige et bruns.
  static const gold = Color(0xFFD4A76A);
  static const goldLight = Color(0xFFE5C89F);
  static const goldDark = Color(0xFFB8894A);
  static const brown1 = Color(0xFF8B5E3C);
  static const brown2 = Color(0xFF6B4226);

  // Texte.
  static const white = Color(0xFFFFF9F5);
  static const cream = Color(0xFFF5E6D5);
  static const gray1 = Color(0xFFC9A680);
  static const gray2 = Color(0xFFA0805E);

  // États.
  static const success = Color(0xFF6BCB3B);
  static const danger = Color(0xFFEE6A5C);
  static const warning = Color(0xFFE8A03F);
  static const info = Color(0xFF7FA9CF);
  static Color soft(Color c) => c.withValues(alpha: .14);
  static final successSoft = soft(success);
  static final dangerSoft = soft(danger);
  static final warningSoft = soft(warning);

  static const rS = 9.0, rM = 14.0, rL = 22.0;

  /// Couleur d'une décision du moteur (allow / review / hold / block).
  static Color decision(String? d) => switch (d) {
        'block' => danger,
        'hold' => warning,
        'review' => info,
        _ => success,
      };

  static TextStyle display(double size, {Color? color, FontWeight weight = FontWeight.w700}) =>
      GoogleFonts.playfairDisplay(fontSize: size, fontWeight: weight, color: color ?? white, height: 1.15);

  static TextStyle mono(double size, {Color? color}) =>
      GoogleFonts.shareTechMono(fontSize: size, color: color ?? gold, letterSpacing: .5);

  static ThemeData get theme {
    final scheme = const ColorScheme.dark(
      primary: gold,
      onPrimary: black,
      secondary: brown1,
      surface: s1,
      onSurface: white,
      error: danger,
    );
    final textTheme = GoogleFonts.montserratTextTheme(ThemeData.dark().textTheme)
        .apply(bodyColor: cream, displayColor: white);

    OutlineInputBorder box(Color c, [double w = 1]) =>
        OutlineInputBorder(borderRadius: BorderRadius.circular(rS), borderSide: BorderSide(color: c, width: w));

    return ThemeData(
      useMaterial3: true,
      brightness: Brightness.dark,
      colorScheme: scheme,
      scaffoldBackgroundColor: black,
      textTheme: textTheme,
      appBarTheme: AppBarTheme(
        backgroundColor: black,
        foregroundColor: white,
        elevation: 0,
        scrolledUnderElevation: 0,
        titleTextStyle: display(20),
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
      listTileTheme: const ListTileThemeData(iconColor: gray1, textColor: cream),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: s2,
        labelStyle: const TextStyle(color: gray1),
        border: box(border),
        enabledBorder: box(border),
        focusedBorder: box(gold, 2),
        errorBorder: box(danger),
        contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 14),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          backgroundColor: gold,
          foregroundColor: black,
          disabledBackgroundColor: s4,
          minimumSize: const Size.fromHeight(50),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(rS)),
          textStyle: GoogleFonts.montserrat(fontWeight: FontWeight.w700, fontSize: 15),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          foregroundColor: gold,
          side: const BorderSide(color: gold),
          minimumSize: const Size.fromHeight(50),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(rS)),
        ),
      ),
      textButtonTheme: TextButtonThemeData(style: TextButton.styleFrom(foregroundColor: gold)),
      chipTheme: ChipThemeData(
        backgroundColor: s2,
        selectedColor: s4,
        side: const BorderSide(color: border),
        labelStyle: const TextStyle(color: cream),
        checkmarkColor: gold,
      ),
      navigationBarTheme: NavigationBarThemeData(
        backgroundColor: s1,
        indicatorColor: s4,
        iconTheme: WidgetStateProperty.resolveWith(
            (s) => IconThemeData(color: s.contains(WidgetState.selected) ? gold : gray2)),
        labelTextStyle: WidgetStatePropertyAll(textTheme.labelSmall?.copyWith(color: gray1)),
      ),
      dividerTheme: const DividerThemeData(color: border, space: 1),
      progressIndicatorTheme: const ProgressIndicatorThemeData(color: gold),
      snackBarTheme: const SnackBarThemeData(
        behavior: SnackBarBehavior.floating,
        backgroundColor: s4,
        contentTextStyle: TextStyle(color: white),
      ),
    );
  }
}
