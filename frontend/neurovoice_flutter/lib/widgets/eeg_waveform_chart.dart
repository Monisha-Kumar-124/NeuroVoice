import 'dart:math' as math;
import 'package:material_ui/material_ui.dart';

import '../theme/app_theme.dart';

/// Multi-channel EEG waveform visualization card (FP1 / FP2).
class EegWaveformChart extends StatelessWidget {
  final List<List<double>> channels;
  final List<String> channelNames;
  final double height;

  const EegWaveformChart({
    super.key,
    required this.channels,
    this.channelNames = const ['FP1', 'FP2'],
    this.height = 200,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      height: height,
      width: double.infinity,
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: AppTheme.deepNavy,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: AppTheme.borderNavy),
      ),
      child: channels.isEmpty || channels.every((c) => c.isEmpty)
          ? const Center(
              child: Text(
                'Waiting for EEG signal stream...\nConnect a device and tap Start Monitoring.',
                textAlign: TextAlign.center,
                style: TextStyle(color: AppTheme.mutedSlate, fontSize: 14),
              ),
            )
          : CustomPaint(
              painter: _WaveformPainter(
                channels: channels,
                channelNames: channelNames,
              ),
            ),
    );
  }
}

class _WaveformPainter extends CustomPainter {
  final List<List<double>> channels;
  final List<String> channelNames;

  static const List<Color> _palette = [
    AppTheme.cyan,
    Color(0xFF60A5FA),
    Color(0xFF34D399),
    Color(0xFFFBBF24),
  ];

  const _WaveformPainter({required this.channels, required this.channelNames});

  @override
  void paint(Canvas canvas, Size size) {
    final gridPaint = Paint()
      ..color = AppTheme.borderNavy.withValues(alpha: 0.45)
      ..strokeWidth = 0.8;

    for (int i = 1; i < 4; i++) {
      final y = size.height * i / 4;
      canvas.drawLine(Offset(0, y), Offset(size.width, y), gridPaint);
    }
    for (int i = 1; i < 6; i++) {
      final x = size.width * i / 6;
      canvas.drawLine(Offset(x, 0), Offset(x, size.height), gridPaint);
    }

    final count = channels.length;
    final laneHeight = size.height / math.max(count, 1);

    for (int ch = 0; ch < count; ch++) {
      final samples = channels[ch];
      if (samples.length < 2) continue;

      double maxAbs = 10.0;
      for (final v in samples) {
        if (v.abs() > maxAbs) maxAbs = v.abs();
      }
      final midY = laneHeight * (ch + 0.5);
      final scaleY = (laneHeight * 0.40) / maxAbs;

      final path = Path();
      for (int i = 0; i < samples.length; i++) {
        final x = (i / (samples.length - 1)) * size.width;
        final y = midY - samples[i] * scaleY;
        if (i == 0) {
          path.moveTo(x, y);
        } else {
          path.lineTo(x, y);
        }
      }

      final color = _palette[ch % _palette.length];
      final linePaint = Paint()
        ..color = color
        ..style = PaintingStyle.stroke
        ..strokeWidth = 2.0
        ..strokeCap = StrokeCap.round;
      canvas.drawPath(path, linePaint);

      final label = ch < channelNames.length ? channelNames[ch] : 'CH${ch + 1}';
      final tp = TextPainter(
        text: TextSpan(
          text: label,
          style: TextStyle(color: color, fontSize: 11, fontWeight: FontWeight.w700),
        ),
        textDirection: TextDirection.ltr,
      )..layout();
      tp.paint(canvas, Offset(4, laneHeight * ch + 4));
    }
  }

  @override
  bool shouldRepaint(covariant _WaveformPainter oldDelegate) =>
      oldDelegate.channels != channels;
}
