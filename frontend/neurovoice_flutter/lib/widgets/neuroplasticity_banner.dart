import 'package:material_ui/material_ui.dart';

import '../theme/app_theme.dart';

/// Displays contingent feedback delivery details and session progress.
class NeuroplasticityBanner extends StatelessWidget {
  final Map<String, dynamic>? feedback;
  final double overallProgress;

  const NeuroplasticityBanner({
    super.key,
    required this.feedback,
    required this.overallProgress,
  });

  @override
  Widget build(BuildContext context) {
    final triggered = feedback?['triggered'] == true;
    final msg = feedback?['message']?.toString() ??
        'Complete a high-confidence communication attempt to receive training feedback.';
    final toneHz = feedback?['tone_frequency_hz'];
    final pulses = feedback?['planned_vibration_pulses'];

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(
                  triggered ? Icons.psychology : Icons.psychology_outlined,
                  color: triggered ? AppTheme.successGreen : AppTheme.cyan,
                ),
                const SizedBox(width: 8),
                const Expanded(
                  child: Text(
                    'Training Feedback (Neuroplasticity Module)',
                    style: TextStyle(fontWeight: FontWeight.w600, fontSize: 14),
                  ),
                ),
                Text(
                  '${overallProgress.toStringAsFixed(0)}%',
                  style: const TextStyle(
                    color: AppTheme.cyan,
                    fontWeight: FontWeight.w700,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),
            ClipRRect(
              borderRadius: BorderRadius.circular(8),
              child: LinearProgressIndicator(
                value: (overallProgress / 100.0).clamp(0.0, 1.0),
                minHeight: 8,
                backgroundColor: AppTheme.borderNavy,
                valueColor: AlwaysStoppedAnimation<Color>(
                  triggered ? AppTheme.successGreen : AppTheme.cyan,
                ),
              ),
            ),
            const SizedBox(height: 8),
            Text(
              msg,
              style: const TextStyle(fontSize: 13, color: AppTheme.softWhite),
            ),
            if (triggered && (toneHz != null || pulses != null)) ...[
              const SizedBox(height: 6),
              Text(
                'Pattern: ${pulses ?? 0} pulses • ${toneHz != null ? '$toneHz Hz tone' : 'Audio muted'}',
                style: const TextStyle(fontSize: 12, color: AppTheme.cyan),
              ),
            ],
            const SizedBox(height: 4),
            const Text(
              'Note: Feedback tracks session engagement only; not clinically validated for recovery.',
              style: TextStyle(fontSize: 11, color: AppTheme.mutedSlate),
            ),
          ],
        ),
      ),
    );
  }
}
