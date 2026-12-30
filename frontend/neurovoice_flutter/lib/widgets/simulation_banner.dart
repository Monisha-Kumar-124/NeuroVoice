import 'package:material_ui/material_ui.dart';

import '../theme/app_theme.dart';

/// Clearly distinguishes simulated EEG data from live hardware measurements.
class SimulationDisclaimerBanner extends StatelessWidget {
  final bool isSimulated;
  final String? customMessage;

  const SimulationDisclaimerBanner({
    super.key,
    required this.isSimulated,
    this.customMessage,
  });

  @override
  Widget build(BuildContext context) {
    final color = isSimulated ? AppTheme.warningAmber : AppTheme.successGreen;
    final icon = isSimulated ? Icons.science_outlined : Icons.sensors;
    final text = customMessage ??
        (isSimulated
            ? 'SIMULATED EEG MODE — Synthetic waveforms for development & testing. Not real brainwave measurements.'
            : 'HARDWARE EEG MODE — Connected to live electrode stream.');

    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.14),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: color.withValues(alpha: 0.55)),
      ),
      child: Row(
        children: [
          Icon(icon, color: color, size: 18),
          const SizedBox(width: 8),
          Expanded(
            child: Text(
              text,
              style: TextStyle(
                color: color,
                fontSize: 12,
                fontWeight: FontWeight.w600,
              ),
            ),
          ),
        ],
      ),
    );
  }
}
