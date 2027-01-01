import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import '../providers/auth_provider.dart';
import '../theme/app_theme.dart';
import '../widgets/neural_wave_background.dart';
import '../widgets/server_url_dialog.dart';
import 'bedside_communication_screen.dart';
import 'login_screen.dart';
import 'register_screen.dart';

class WelcomeScreen extends StatelessWidget {
  const WelcomeScreen({super.key});

  Future<void> _showPairBedsideDialog(BuildContext context) async {
    final codeCtrl = TextEditingController();
    final labelCtrl = TextEditingController(text: 'Patient Bedside Tablet');
    String? errorMsg;
    bool busy = false;

    final paired = await showDialog<bool>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDialogState) => AlertDialog(
          backgroundColor: AppTheme.surfaceNavy,
          title: const Row(
            children: [
              Icon(Icons.bed_outlined, color: AppTheme.cyan),
              SizedBox(width: 8),
              Flexible(child: Text('Pair Patient Bedside Device')),
            ],
          ),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'Paralyzed patients should never have to log in.\n\n'
                'A caregiver signs in once on their own device, generates a 6-digit pairing code, '
                'and enters it here. Afterwards, this device opens directly into hands-free Thought-to-Speech.',
                style: TextStyle(fontSize: 13, color: AppTheme.mutedSlate, height: 1.4),
              ),
              const SizedBox(height: 14),
              TextField(
                controller: codeCtrl,
                keyboardType: TextInputType.number,
                maxLength: 6,
                decoration: const InputDecoration(
                  labelText: '6-Digit Caregiver Pairing Code',
                  hintText: 'e.g. 482910',
                  prefixIcon: Icon(Icons.pin_outlined),
                ),
              ),
              const SizedBox(height: 8),
              TextField(
                controller: labelCtrl,
                decoration: const InputDecoration(
                  labelText: 'Device Name (optional)',
                  prefixIcon: Icon(Icons.tablet_android_outlined),
                ),
              ),
              if (errorMsg != null) ...[
                const SizedBox(height: 10),
                Text(errorMsg!, style: const TextStyle(color: AppTheme.dangerRed, fontSize: 12)),
              ],
            ],
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(ctx).pop(false),
              child: const Text('Cancel'),
            ),
            ElevatedButton(
              onPressed: busy
                  ? null
                  : () async {
                      final code = codeCtrl.text.trim();
                      if (!RegExp(r'^\d{6}$').hasMatch(code)) {
                        setDialogState(() => errorMsg = 'Enter a valid 6-digit pairing code.');
                        return;
                      }
                      setDialogState(() {
                        busy = true;
                        errorMsg = null;
                      });
                      final auth = context.read<AuthProvider>();
                      final ok = await auth.pairBedsideDevice(
                        code,
                        deviceLabel: labelCtrl.text,
                      );
                      if (!ctx.mounted) return;
                      if (ok) {
                        Navigator.of(ctx).pop(true);
                      } else {
                        setDialogState(() {
                          busy = false;
                          errorMsg = auth.error ?? 'Pairing failed. Check the code.';
                        });
                      }
                    },
              child: Text(busy ? 'Pairing...' : 'Activate Bedside Mode'),
            ),
          ],
        ),
      ),
    );
    codeCtrl.dispose();
    labelCtrl.dispose();

    if (paired == true && context.mounted) {
      Navigator.of(context).pushAndRemoveUntil(
        MaterialPageRoute(builder: (_) => const BedsideCommunicationScreen()),
        (_) => false,
      );
    }
  }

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
                'Accessibility-First Sign-In:\n'
                '• Paralyzed or locked-in patients never type passwords. A caregiver pairs the patient’s bedside tablet once using a 6-digit code, and the app boots straight into hands-free Thought-to-Speech.\n'
                '• Exit and settings are protected behind a caregiver PIN so communication is never interrupted.\n\n'
                'How the BCI Pipeline Works:\n'
                '• Acquires non-invasive prefrontal EEG signals (FP1, FP2, A1 ref) or clearly labeled simulated waveforms in dev mode.\n'
                '• Extracts 15 canonical NeuralPrint features.\n'
                '• Classifies 8 essential intents via personalized calibration + Random Forest.\n'
                '• Speaks confirmed intents aloud in English, Tamil, or Hindi and alerts linked caregivers.',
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
                          'Designed for paralyzed and speech-impaired patients: caregivers pair this device once so patients never have to type or log in — NeuroVoice boots straight into hands-free Thought-to-Speech.',
                          textAlign: TextAlign.center,
                          style: TextStyle(
                            fontSize: 14,
                            height: 1.5,
                            color: AppTheme.softWhite.withValues(alpha: 0.9),
                          ),
                        ),
                      ),
                    ),
                    const SizedBox(height: 24),
                    ElevatedButton.icon(
                      icon: const Icon(Icons.bed_outlined),
                      label: const Text('Pair Patient Bedside Device'),
                      onPressed: () => _showPairBedsideDialog(context),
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
                    const SizedBox(height: 10),
                    TextButton.icon(
                      icon: const Icon(Icons.person_outline, size: 18),
                      label: const Text('Patient Setup / Manual Login'),
                      onPressed: () => Navigator.of(context).push(
                        MaterialPageRoute(
                          builder: (_) => const LoginScreen(initialRole: 'patient'),
                        ),
                      ),
                    ),
                    TextButton.icon(
                      icon: const Icon(Icons.person_add_outlined, size: 18),
                      label: const Text('Create New Account'),
                      onPressed: () => Navigator.of(context).push(
                        MaterialPageRoute(builder: (_) => const RegisterScreen()),
                      ),
                    ),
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
