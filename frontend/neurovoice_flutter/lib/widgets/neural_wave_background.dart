import 'dart:math' as math;
import 'package:material_ui/material_ui.dart';

import '../theme/app_theme.dart';

/// Animated multi-wave neural background painter for Splash and Welcome screens.
class NeuralWaveBackground extends StatefulWidget {
  final Widget child;
  const NeuralWaveBackground({super.key, required this.child});

  @override
  State<NeuralWaveBackground> createState() => _NeuralWaveBackgroundState();
}

class _NeuralWaveBackgroundState extends State<NeuralWaveBackground>
    with SingleTickerProviderStateMixin {
  late final AnimationController _controller;

  @override
  void initState() {
    super.initState();
    _controller = AnimationController(
      vsync: this,
      duration: const Duration(seconds: 6),
    )..repeat();
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Stack(
      children: [
        Positioned.fill(
          child: DecoratedBox(
            decoration: const BoxDecoration(
              gradient: LinearGradient(
                begin: Alignment.topLeft,
                end: Alignment.bottomRight,
                colors: [
                  AppTheme.deepNavy,
                  Color(0xFF0E203C),
                  AppTheme.deepNavy,
                ],
              ),
            ),
            child: AnimatedBuilder(
              animation: _controller,
              builder: (_, _) => CustomPaint(
                painter: _NeuralWavePainter(phase: _controller.value * 2 * math.pi),
              ),
            ),
          ),
        ),
        Positioned.fill(child: widget.child),
      ],
    );
  }
}

class _NeuralWavePainter extends CustomPainter {
  final double phase;
  const _NeuralWavePainter({required this.phase});

  @override
  void paint(Canvas canvas, Size size) {
    _drawWave(
      canvas,
      size,
      yRatio: 0.25,
      amplitude: 22,
      freq: 2.0,
      speed: 1.0,
      color: AppTheme.cyan.withValues(alpha: 0.14),
    );
    _drawWave(
      canvas,
      size,
      yRatio: 0.55,
      amplitude: 30,
      freq: 1.5,
      speed: -1.0,
      color: AppTheme.electricBlue.withValues(alpha: 0.16),
    );
    _drawWave(
      canvas,
      size,
      yRatio: 0.78,
      amplitude: 18,
      freq: 3.0,
      speed: 2.0,
      color: AppTheme.cyan.withValues(alpha: 0.10),
    );
  }

  void _drawWave(
    Canvas canvas,
    Size size, {
    required double yRatio,
    required double amplitude,
    required double freq,
    required double speed,
    required Color color,
  }) {
    final paint = Paint()
      ..color = color
      ..style = PaintingStyle.stroke
      ..strokeWidth = 2.0;

    final path = Path();
    final baseY = size.height * yRatio;
    for (double x = 0; x <= size.width; x += 6) {
      final norm = x / size.width;
      final y = baseY +
          math.sin(norm * freq * 2 * math.pi + phase * speed) * amplitude +
          math.cos(norm * freq * 4 * math.pi - phase) * (amplitude * 0.25);
      if (x == 0) {
        path.moveTo(x, y);
      } else {
        path.lineTo(x, y);
      }
    }
    canvas.drawPath(path, paint);
  }

  @override
  bool shouldRepaint(covariant _NeuralWavePainter oldDelegate) =>
      oldDelegate.phase != phase;
}
