import 'package:material_ui/material_ui.dart';

/// Shared constants and metadata for the 8 canonical NeuroVoice intents.
class IntentMeta {
  final String key;
  final String label;
  final IconData icon;
  final Color color;
  final String fallbackSentenceEn;

  const IntentMeta({
    required this.key,
    required this.label,
    required this.icon,
    required this.color,
    required this.fallbackSentenceEn,
  });
}

class IntentConstants {
  static const List<IntentMeta> all = [
    IntentMeta(
      key: 'yes',
      label: 'YES',
      icon: Icons.check_circle_outline,
      color: Color(0xFF10B981),
      fallbackSentenceEn: 'Yes.',
    ),
    IntentMeta(
      key: 'no',
      label: 'NO',
      icon: Icons.cancel_outlined,
      color: Color(0xFF64748B),
      fallbackSentenceEn: 'No.',
    ),
    IntentMeta(
      key: 'thirst',
      label: 'THIRST',
      icon: Icons.water_drop_outlined,
      color: Color(0xFF06B6D4),
      fallbackSentenceEn: 'I am thirsty. Please give me some water.',
    ),
    IntentMeta(
      key: 'food',
      label: 'FOOD',
      icon: Icons.restaurant_outlined,
      color: Color(0xFFF59E0B),
      fallbackSentenceEn: 'I am hungry. I need food.',
    ),
    IntentMeta(
      key: 'restroom',
      label: 'RESTROOM',
      icon: Icons.wc_outlined,
      color: Color(0xFF8B5CF6),
      fallbackSentenceEn: 'I need to use the restroom.',
    ),
    IntentMeta(
      key: 'pain',
      label: 'PAIN',
      icon: Icons.healing_outlined,
      color: Color(0xFFF97316),
      fallbackSentenceEn: 'I am experiencing pain. Please help me.',
    ),
    IntentMeta(
      key: 'help',
      label: 'HELP',
      icon: Icons.pan_tool_outlined,
      color: Color(0xFF2563EB),
      fallbackSentenceEn: 'I need assistance.',
    ),
    IntentMeta(
      key: 'emergency',
      label: 'EMERGENCY',
      icon: Icons.warning_amber_rounded,
      color: Color(0xFFEF4444),
      fallbackSentenceEn: 'This is an emergency. Please help me immediately.',
    ),
  ];

  static IntentMeta byKey(String key) {
    final norm = key.trim().toLowerCase() == 'hunger' ? 'food' : key.trim().toLowerCase();
    return all.firstWhere(
      (item) => item.key == norm,
      orElse: () => const IntentMeta(
        key: 'uncertain',
        label: 'UNCERTAIN',
        icon: Icons.help_outline,
        color: Color(0xFF94A3B8),
        fallbackSentenceEn: 'Signal uncertain. Please repeat or confirm your intent.',
      ),
    );
  }

  static const Map<String, String> languageNames = {
    'en': 'English',
    'ta': 'தமிழ் (Tamil)',
    'hi': 'हिन्दी (Hindi)',
  };

  static String ttsLocaleFor(String lang) {
    switch (lang) {
      case 'ta':
        return 'ta-IN';
      case 'hi':
        return 'hi-IN';
      default:
        return 'en-US';
    }
  }
}
