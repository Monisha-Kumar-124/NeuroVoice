import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import '../providers/auth_provider.dart';
import '../theme/app_theme.dart';
import '../widgets/neural_wave_background.dart';
import 'bedside_communication_screen.dart';
import 'caregiver_dashboard_screen.dart';
import 'patient_shell.dart';
import 'welcome_screen.dart';

class SplashScreen extends StatefulWidget {
  final Duration autoNavigateDelay;
  const SplashScreen({
    super.key,
    this.autoNavigateDelay = const Duration(milliseconds: 1400),
  });

  @override
  State<SplashScreen> createState() => _SplashScreenState();
}

class _SplashScreenState extends State<SplashScreen> {
  @override
  void initState() {
    super.initState();
    _boot();
  }

  Future<void> _boot() async {
    final auth = context.read<AuthProvider>();
    await Future.wait([
      auth.initialize(),
      Future.delayed(widget.autoNavigateDelay),
    ]);
    if (!mounted) return;
    Widget target;
    if (auth.isAuthenticated) {
      if (auth.user!.isCaregiver) {
        target = const CaregiverDashboardScreen();
      } else if (auth.isBedsideMode) {
        target = const BedsideCommunicationScreen();
      } else {
        target = const PatientShell();
      }
    } else {
      target = const WelcomeScreen();
    }
    Navigator.of(context).pushReplacement(
      MaterialPageRoute(builder: (_) => target),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: NeuralWaveBackground(
        child: Center(
          child: Padding(
            padding: const EdgeInsets.all(28),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Container(
                  width: 96,
                  height: 96,
                  decoration: BoxDecoration(
                    shape: BoxShape.circle,
                    gradient: const LinearGradient(
                      colors: [AppTheme.electricBlue, AppTheme.cyan],
                    ),
                    boxShadow: [
                      BoxShadow(
                        color: AppTheme.cyan.withValues(alpha: 0.35),
                        blurRadius: 28,
                        spreadRadius: 4,
                      ),
                    ],
                  ),
                  child: const Icon(
                    Icons.graphic_eq_rounded,
                    size: 50,
                    color: AppTheme.softWhite,
                  ),
                ),
                const SizedBox(height: 24),
                const Text(
                  'NeuroVoice',
                  style: TextStyle(
                    fontSize: 36,
                    fontWeight: FontWeight.w800,
                    letterSpacing: 1.2,
                    color: AppTheme.softWhite,
                  ),
                ),
                const SizedBox(height: 8),
                const Text(
                  'Giving Thoughts a Voice.',
                  style: TextStyle(
                    fontSize: 16,
                    color: AppTheme.cyan,
                    fontWeight: FontWeight.w500,
                  ),
                ),
                const SizedBox(height: 36),
                const SizedBox(
                  width: 32,
                  height: 32,
                  child: CircularProgressIndicator(
                    strokeWidth: 3,
                    color: AppTheme.cyan,
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
