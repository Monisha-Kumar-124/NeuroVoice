import 'package:material_ui/material_ui.dart';

/// NeuroVoice premium healthcare-tech palette and Material 3 theme.
class AppTheme {
  static const Color deepNavy = Color(0xFF0A1628);
  static const Color surfaceNavy = Color(0xFF112240);
  static const Color cardNavy = Color(0xFF162C50);
  static const Color electricBlue = Color(0xFF2563EB);
  static const Color cyan = Color(0xFF06B6D4);
  static const Color softWhite = Color(0xFFF8FAFC);
  static const Color mutedSlate = Color(0xFF94A3B8);
  static const Color borderNavy = Color(0xFF1E3A5F);

  static const Color successGreen = Color(0xFF10B981);
  static const Color warningAmber = Color(0xFFF59E0B);
  static const Color dangerRed = Color(0xFFEF4444);

  static ThemeData get darkTheme {
    final scheme = ColorScheme.fromSeed(
      seedColor: electricBlue,
      brightness: Brightness.dark,
      primary: electricBlue,
      secondary: cyan,
      surface: surfaceNavy,
      error: dangerRed,
      onPrimary: softWhite,
      onSecondary: deepNavy,
      onSurface: softWhite,
    );

    return ThemeData(
      useMaterial3: true,
      colorScheme: scheme,
      scaffoldBackgroundColor: deepNavy,
      cardTheme: CardThemeData(
        color: cardNavy,
        elevation: 0,
        margin: EdgeInsets.zero,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(18),
          side: const BorderSide(color: borderNavy, width: 1),
        ),
      ),
      appBarTheme: const AppBarTheme(
        backgroundColor: deepNavy,
        foregroundColor: softWhite,
        elevation: 0,
        centerTitle: false,
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: surfaceNavy,
        hintStyle: const TextStyle(color: mutedSlate),
        labelStyle: const TextStyle(color: mutedSlate),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(14),
          borderSide: const BorderSide(color: borderNavy),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(14),
          borderSide: const BorderSide(color: borderNavy),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(14),
          borderSide: const BorderSide(color: cyan, width: 1.5),
        ),
      ),
      elevatedButtonTheme: ElevatedButtonThemeData(
        style: ElevatedButton.styleFrom(
          backgroundColor: electricBlue,
          foregroundColor: softWhite,
          minimumSize: const Size(0, 52),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
          textStyle: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          foregroundColor: cyan,
          minimumSize: const Size(0, 52),
          side: const BorderSide(color: cyan, width: 1.2),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
          textStyle: const TextStyle(fontSize: 15, fontWeight: FontWeight.w600),
        ),
      ),
      navigationBarTheme: NavigationBarThemeData(
        backgroundColor: surfaceNavy,
        indicatorColor: electricBlue.withValues(alpha: 0.25),
        labelTextStyle: WidgetStateProperty.resolveWith((states) {
          final selected = states.contains(WidgetState.selected);
          return TextStyle(
            fontSize: 12,
            fontWeight: selected ? FontWeight.w600 : FontWeight.w400,
            color: selected ? cyan : mutedSlate,
          );
        }),
      ),
      navigationRailTheme: NavigationRailThemeData(
        backgroundColor: surfaceNavy,
        indicatorColor: electricBlue.withValues(alpha: 0.25),
        selectedIconTheme: const IconThemeData(color: cyan),
        unselectedIconTheme: const IconThemeData(color: mutedSlate),
        selectedLabelTextStyle: const TextStyle(color: cyan, fontWeight: FontWeight.w600),
        unselectedLabelTextStyle: const TextStyle(color: mutedSlate),
      ),
      textTheme: const TextTheme(
        headlineLarge: TextStyle(fontSize: 30, fontWeight: FontWeight.w700, color: softWhite),
        headlineMedium: TextStyle(fontSize: 24, fontWeight: FontWeight.w700, color: softWhite),
        titleLarge: TextStyle(fontSize: 20, fontWeight: FontWeight.w600, color: softWhite),
        titleMedium: TextStyle(fontSize: 16, fontWeight: FontWeight.w600, color: softWhite),
        bodyLarge: TextStyle(fontSize: 16, color: softWhite),
        bodyMedium: TextStyle(fontSize: 14, color: softWhite),
        bodySmall: TextStyle(fontSize: 12, color: mutedSlate),
      ),
    );
  }
}
