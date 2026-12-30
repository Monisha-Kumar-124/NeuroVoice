import 'package:material_ui/material_ui.dart';

import '../theme/app_theme.dart';
import '../widgets/neural_wave_background.dart';
import '../widgets/server_url_dialog.dart';
import 'login_screen.dart';
import 'register_screen.dart';

class WelcomeScreen extends StatelessWidget {
  const WelcomeScreen({super.key});

  void _showAboutDialog(BuildContext context) {
    showDialog<void>(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: AppTheme.surfaceNavy,
        title: const Text('About NeuroVoice'),
        content: const SingleChildScrollView(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(
                'NeuroVoice: A Brainprint-Based Thought-to-Speech and Voice Cloning Communication System for Mute and Paralyzed Patients.',
                style: TextStyle(fontWeight: FontWeight.w600),
              ),
              SizedBox(height: 12),
              Text(
                'How it works:\n'
                '• Acquires non-invasive prefrontal EEG signals (FP1, FP2, A1 ref) or clearly labeled simulated waveforms in dev mode.\n'
                '• Extracts 15 canonical NeuralPrint features (time-domain, Hjorth, bandpowers, entropy, gamma bursts, and multi-channel coherence).\n'
                '• Classifies 8 essential communication intents via personalized calibration + Random Forest.\n'
                '• Converts confirmed intents into multilingual speech (English, Tamil, Hindi) and alerts linked caregivers.',
                style: TextStyle(fontSize: 13, color: AppTheme.softWhite),
              ),
              SizedBox(height: 12),
              Text(
                'Scientific Disclaimer:\n'
                'Ordinary non-invasive EEG cannot decode arbitrary thoughts. NeuroVoice uses personalized, calibration-based intent classification with confidence gating. Simulated mode and the included demo model are NOT clinically validated medical devices.',
                style: TextStyle(fontSize: 12, color: AppTheme.warningAmber),
              ),
            ],
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(),
            child: const Text('Close'),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: NeuralWaveBackground(
        child: SafeArea(
          child: Center(
            child: SingleChildScrollView(
              padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 20),
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 520),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Align(
                      alignment: Alignment.centerRight,
                      child: IconButton(
                        tooltip: 'Configure Backend Server URL',
                        icon: const Icon(Icons.dns_outlined, color: AppTheme.cyan),
                        onPressed: () => showServerUrlDialog(context),
                      ),
                    ),
                    const SizedBox(height: 8),
                    Center(
                      child: Container(
                        width: 78,
                        height: 78,
                        decoration: BoxDecoration(
                          shape: BoxShape.circle,
                          gradient: const LinearGradient(
                            colors: [AppTheme.electricBlue, AppTheme.cyan],
                          ),
                        ),
                        child: const Icon(
                          Icons.graphic_eq_rounded,
                          size: 40,
                          color: AppTheme.softWhite,
                        ),
                      ),
                    ),
                    const SizedBox(height: 20),
                    const Text(
                      'NeuroVoice',
                      textAlign: TextAlign.center,
                      style: TextStyle(fontSize: 32, fontWeight: FontWeight.w800),
                    ),
                    const SizedBox(height: 6),
                    const Text(
                      'Giving Thoughts a Voice.',
                      textAlign: TextAlign.center,
                      style: TextStyle(fontSize: 16, color: AppTheme.cyan),
                    ),
                    const SizedBox(height: 18),
                    Card(
                      child: Padding(
                        padding: const EdgeInsets.all(18),
                        child: Text(
                          'An AI-powered assistive communication platform enabling people with speech or severe motor disabilities to express essential needs through EEG-based intent classification, multilingual voice output, and real-time caregiver coordination.',
                          textAlign: TextAlign.center,
                          style: TextStyle(
                            fontSize: 14,
                            height: 1.5,
                            color: AppTheme.softWhite.withValues(alpha: 0.9),
                          ),
                        ),
                      ),
                    ),
                    const SizedBox(height: 26),
                    ElevatedButton.icon(
                      icon: const Icon(Icons.person_outline),
                      label: const Text('Patient Login'),
                      onPressed: () => Navigator.of(context).push(
                        MaterialPageRoute(
                          builder: (_) => const LoginScreen(initialRole: 'patient'),
                        ),
                      ),
                    ),
                    const SizedBox(height: 12),
                    OutlinedButton.icon(
                      icon: const Icon(Icons.medical_services_outlined),
                      label: const Text('Caregiver Login'),
                      onPressed: () => Navigator.of(context).push(
                        MaterialPageRoute(
                          builder: (_) => const LoginScreen(initialRole: 'caregiver'),
                        ),
                      ),
                    ),
                    const SizedBox(height: 12),
                    TextButton.icon(
                      icon: const Icon(Icons.person_add_outlined),
                      label: const Text('Create New Account'),
                      onPressed: () => Navigator.of(context).push(
                        MaterialPageRoute(builder: (_) => const RegisterScreen()),
                      ),
                    ),
                    const SizedBox(height: 4),
                    TextButton.icon(
                      icon: const Icon(Icons.info_outline, size: 18),
                      label: const Text('About NeuroVoice & Limitations'),
                      style: TextButton.styleFrom(foregroundColor: AppTheme.mutedSlate),
                      onPressed: () => _showAboutDialog(context),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
