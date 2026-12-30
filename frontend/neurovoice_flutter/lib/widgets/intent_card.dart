import 'package:material_ui/material_ui.dart';

import '../theme/app_theme.dart';
import '../utils/intent_constants.dart';

/// Large, accessible communication card representing one of the 8 NeuroVoice intents.
class IntentCard extends StatelessWidget {
  final IntentMeta intent;
  final bool isHighlighted;
  final bool isCandidate;
  final double? probability;
  final VoidCallback onTap;

  const IntentCard({
    super.key,
    required this.intent,
    required this.onTap,
    this.isHighlighted = false,
    this.isCandidate = false,
    this.probability,
  });

  @override
  Widget build(BuildContext context) {
    final borderColor = isHighlighted
        ? intent.color
        : isCandidate
            ? AppTheme.warningAmber
            : AppTheme.borderNavy;
    final bgColor = isHighlighted
        ? intent.color.withValues(alpha: 0.22)
        : AppTheme.cardNavy;

    return Semantics(
      button: true,
      label: '${intent.label}. ${intent.fallbackSentenceEn}',
      child: Material(
        color: bgColor,
        borderRadius: BorderRadius.circular(18),
        child: InkWell(
          borderRadius: BorderRadius.circular(18),
          onTap: onTap,
          child: Container(
            padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 16),
            decoration: BoxDecoration(
              borderRadius: BorderRadius.circular(18),
              border: Border.all(
                color: borderColor,
                width: isHighlighted ? 2.4 : 1.1,
              ),
            ),
            child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                Container(
                  padding: const EdgeInsets.all(10),
                  decoration: BoxDecoration(
                    color: intent.color.withValues(alpha: 0.18),
                    shape: BoxShape.circle,
                  ),
                  child: Icon(intent.icon, size: 28, color: intent.color),
                ),
                const SizedBox(height: 10),
                Text(
                  intent.label,
                  textAlign: TextAlign.center,
                  style: TextStyle(
                    fontSize: 15,
                    fontWeight: FontWeight.w700,
                    letterSpacing: 0.6,
                    color: isHighlighted ? AppTheme.softWhite : AppTheme.softWhite.withValues(alpha: 0.94),
                  ),
                ),
                if (probability != null) ...[
                  const SizedBox(height: 6),
                  Text(
                    '${(probability! * 100).toStringAsFixed(0)}%',
                    style: TextStyle(
                      fontSize: 12,
                      fontWeight: FontWeight.w600,
                      color: isHighlighted ? intent.color : AppTheme.mutedSlate,
                    ),
                  ),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }
}
