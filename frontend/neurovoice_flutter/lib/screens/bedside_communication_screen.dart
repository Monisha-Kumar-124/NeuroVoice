import 'dart:async';
import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import '../models/neurovoice_models.dart';
import '../providers/auth_provider.dart';
import '../providers/communication_provider.dart';
import '../providers/eeg_provider.dart';
import '../theme/app_theme.dart';
import '../utils/intent_constants.dart';
import '../widgets/intent_card.dart';
import '../widgets/simulation_banner.dart';
import 'patient_shell.dart';
import 'welcome_screen.dart';

/// Full-screen, zero-typing, hands-free communication screen for paralyzed patients.
///
/// Activated once by a caregiver via a 6-digit pairing code or one-tap launch.
/// Automatically connects EEG (Simulated fallback in dev/demo mode), polls EEG
/// windows continuously, speaks confirmed prompts/sentences aloud, and protects
/// exit/settings behind a Caregiver Exit PIN.
class BedsideCommunicationScreen extends StatefulWidget {
  final bool autoStartLoop;
  const BedsideCommunicationScreen({super.key, this.autoStartLoop = true});

  @override
  State<BedsideCommunicationScreen> createState() => _BedsideCommunicationScreenState();
}

class _BedsideCommunicationScreenState extends State<BedsideCommunicationScreen> {
  Timer? _pollTimer;
  bool _autoListening = true;
  bool _cycleRunning = false;
  DateTime? _lastPollAt;

  @override
  void initState() {
    super.initState();
    _autoListening = widget.autoStartLoop;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      _initializeHandsFree();
    });
  }

  @override
  void dispose() {
    _pollTimer?.cancel();
    super.dispose();
  }

  Future<void> _initializeHandsFree() async {
    final comm = context.read<CommunicationProvider>();
    final eeg = context.read<EegProvider>();
    await comm.loadTranslations();
    if (!mounted) return;
    if (!eeg.status.connected) {
      await eeg.connectDevice(deviceType: 'simulated');
    }
    if (!mounted) return;
    if (_autoListening) {
      _startLoop();
    }
  }

  void _startLoop() {
    _pollTimer?.cancel();
    _pollTimer = Timer.periodic(const Duration(seconds: 5), (_) {
      if (_autoListening && mounted) {
        _runPredictionCycle();
      }
    });
  }

  void _toggleListening() {
    setState(() => _autoListening = !_autoListening);
    if (_autoListening) {
      _startLoop();
      _runPredictionCycle();
    } else {
      _pollTimer?.cancel();
    }
  }

  Future<void> _runPredictionCycle() async {
    if (_cycleRunning || !mounted) return;
    final comm = context.read<CommunicationProvider>();
    final pending = comm.lastCommunication;
    // Pause auto-overwrite while waiting on an explicit confirmation
    if (pending != null &&
        (pending.status == 'pending_confirmation' || pending.status == 'uncertain')) {
      return;
    }

    _cycleRunning = true;
    try {
      final auth = context.read<AuthProvider>();
      final eeg = context.read<EegProvider>();
      if (!eeg.status.connected) {
        await eeg.connectDevice(deviceType: 'simulated');
      }
      final res = await comm.predictFromEeg(
        language: auth.settings.language,
        confidenceThreshold: auth.settings.confidenceThreshold,
        emergencyThreshold: auth.settings.emergencyThreshold,
      );
      if (!mounted) return;
      setState(() => _lastPollAt = DateTime.now());
      if (res != null) {
        final rec = comm.lastCommunication;
        if (rec != null && rec.status == 'confirmed') {
          await comm.speak(rec.sentence, language: rec.language, settings: auth.settings);
        } else if (rec != null && rec.intent == 'emergency') {
          await comm.speak(
            'Emergency detected. Please confirm to alert your caregiver.',
            language: 'en',
            settings: auth.settings,
          );
        }
      }
    } finally {
      _cycleRunning = false;
    }
  }

  Future<void> _confirmAction(CommunicationRecord rec, String action) async {
    final auth = context.read<AuthProvider>();
    final comm = context.read<CommunicationProvider>();
    final override =
        action == 'confirm' && rec.intent == 'uncertain' ? (rec.topCandidateIntent ?? 'help') : null;
    final updated = await comm.confirmCommunication(
      commId: rec.id,
      settings: auth.settings,
      action: action,
      overrideIntent: override,
    );
    if (!mounted || updated == null) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(
          action == 'cancel'
              ? 'Prediction cancelled.'
              : updated.caregiverNotified
                  ? 'Spoken aloud and caregiver alerted!'
                  : 'Confirmed and spoken aloud.',
        ),
      ),
    );
  }

  Future<void> _showCaregiverUnlockDialog() async {
    final pinCtrl = TextEditingController();
    String? errorMsg;
    bool checking = false;

    final choice = await showDialog<String>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDialogState) => AlertDialog(
          backgroundColor: AppTheme.surfaceNavy,
          title: const Row(
            children: [
              Icon(Icons.lock_outline, color: AppTheme.cyan),
              SizedBox(width: 8),
              Text('Caregiver Unlock'),
            ],
          ),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'Enter the caregiver exit PIN to open settings, calibration, or unpair this bedside device.',
                style: TextStyle(fontSize: 13, color: AppTheme.mutedSlate),
              ),
              const SizedBox(height: 12),
              TextField(
                controller: pinCtrl,
                obscureText: true,
                keyboardType: TextInputType.number,
                decoration: const InputDecoration(
                  labelText: 'Caregiver Exit PIN',
                  prefixIcon: Icon(Icons.pin_outlined),
                ),
              ),
              if (errorMsg != null) ...[
                const SizedBox(height: 8),
                Text(errorMsg!, style: const TextStyle(color: AppTheme.dangerRed, fontSize: 12)),
              ],
            ],
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(ctx).pop(),
              child: const Text('Stay in Bedside Mode'),
            ),
            OutlinedButton(
              onPressed: checking
                  ? null
                  : () async {
                      setDialogState(() {
                        checking = true;
                        errorMsg = null;
                      });
                      final ok = await context.read<AuthProvider>().verifyBedsidePin(pinCtrl.text);
                      if (!ctx.mounted) return;
                      if (ok) {
                        Navigator.of(ctx).pop('dashboard');
                      } else {
                        setDialogState(() {
                          checking = false;
                          errorMsg = 'Invalid caregiver PIN.';
                        });
                      }
                    },
              child: const Text('Full Controls'),
            ),
            ElevatedButton(
              style: ElevatedButton.styleFrom(backgroundColor: AppTheme.dangerRed),
              onPressed: checking
                  ? null
                  : () async {
                      setDialogState(() {
                        checking = true;
                        errorMsg = null;
                      });
                      final ok = await context.read<AuthProvider>().verifyBedsidePin(pinCtrl.text);
                      if (!ctx.mounted) return;
                      if (ok) {
                        Navigator.of(ctx).pop('unpair');
                      } else {
                        setDialogState(() {
                          checking = false;
                          errorMsg = 'Invalid caregiver PIN.';
                        });
                      }
                    },
              child: const Text('Unpair Device'),
            ),
          ],
        ),
      ),
    );
    pinCtrl.dispose();

    if (!mounted || choice == null) return;
    _pollTimer?.cancel();
    final auth = context.read<AuthProvider>();
    if (choice == 'dashboard') {
      await auth.clearBedsideFlag();
      if (!mounted) return;
      Navigator.of(context).pushReplacement(
        MaterialPageRoute(builder: (_) => const PatientShell()),
      );
    } else if (choice == 'unpair') {
      await auth.logout();
      if (!mounted) return;
      Navigator.of(context).pushAndRemoveUntil(
        MaterialPageRoute(builder: (_) => const WelcomeScreen()),
        (_) => false,
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthProvider>();
    final eeg = context.watch<EegProvider>();
    final comm = context.watch<CommunicationProvider>();

    final patientName = auth.user?.fullName ?? 'Patient';
    final deviceLabel = auth.bedsideDeviceLabel ?? 'Bedside Mode';
    final lastPred = comm.lastPrediction;
    final lastComm = comm.lastCommunication;
    final probs = (lastPred?['probabilities'] as Map?)?.cast<String, dynamic>() ?? {};
    final predictedKey = lastPred?['predicted_intent']?.toString();
    final candidateKey = lastPred?['top_candidate']?.toString();
    final isUncertain = lastPred?['is_uncertain'] == true;
    final confidence = (lastPred?['confidence'] as num?)?.toDouble();
    final awaitingConfirm = lastComm != null &&
        (lastComm.status == 'pending_confirmation' || lastComm.status == 'uncertain');

    return Scaffold(
      appBar: AppBar(
        automaticallyImplyLeading: false,
        title: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(patientName, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w700)),
            Text(
              'HANDS-FREE BEDSIDE MODE • $deviceLabel',
              style: const TextStyle(fontSize: 11, color: AppTheme.cyan, fontWeight: FontWeight.w600),
            ),
          ],
        ),
        actions: [
          IconButton(
            tooltip: _autoListening ? 'Pause Auto EEG Listening' : 'Resume Auto EEG Listening',
            icon: Icon(
              _autoListening ? Icons.pause_circle_outline : Icons.play_circle_outline,
              color: _autoListening ? AppTheme.successGreen : AppTheme.warningAmber,
            ),
            onPressed: _toggleListening,
          ),
          IconButton(
            tooltip: 'Caregiver Unlock',
            icon: const Icon(Icons.lock_outline, color: AppTheme.cyan),
            onPressed: _showCaregiverUnlockDialog,
          ),
        ],
      ),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            SimulationDisclaimerBanner(
              isSimulated: !eeg.status.connected || eeg.status.isSimulated,
            ),
            const SizedBox(height: 12),
            // Live Hands-Free Status Pill
            Card(
              color: AppTheme.surfaceNavy,
              child: Padding(
                padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
                child: Row(
                  children: [
                    Icon(
                      _autoListening ? Icons.graphic_eq_rounded : Icons.pause,
                      color: _autoListening ? AppTheme.successGreen : AppTheme.warningAmber,
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Text(
                        awaitingConfirm
                            ? 'Awaiting confirmation — auto-scan paused'
                            : _autoListening
                                ? 'Listening automatically via EEG (no login or typing required)'
                                : 'Auto-listening paused',
                        style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600),
                      ),
                    ),
                    if (_lastPollAt != null)
                      Text(
                        'Active',
                        style: TextStyle(fontSize: 12, color: AppTheme.successGreen),
                      ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 12),
            // Oversized Spoken Output Banner
            Card(
              color: awaitingConfirm && lastComm.intent == 'emergency'
                  ? AppTheme.dangerRed.withValues(alpha: 0.16)
                  : AppTheme.surfaceNavy,
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(18),
                side: BorderSide(
                  color: awaitingConfirm ? AppTheme.warningAmber : AppTheme.borderNavy,
                  width: awaitingConfirm ? 2 : 1,
                ),
              ),
              child: Padding(
                padding: const EdgeInsets.all(20),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Icon(
                          isUncertain ? Icons.help_outline : Icons.record_voice_over,
                          color: isUncertain ? AppTheme.warningAmber : AppTheme.cyan,
                          size: 28,
                        ),
                        const SizedBox(width: 10),
                        Expanded(
                          child: Text(
                            lastComm != null
                                ? '${IntentConstants.byKey(lastComm.intent).label}'
                                    '${confidence != null ? ' • ${(confidence * 100).toStringAsFixed(1)}%' : ''}'
                                : 'Ready to Speak Your Needs',
                            style: TextStyle(
                              fontSize: 15,
                              fontWeight: FontWeight.w700,
                              color: isUncertain ? AppTheme.warningAmber : AppTheme.cyan,
                            ),
                          ),
                        ),
                        if (lastComm != null)
                          IconButton(
                            tooltip: 'Speak Again',
                            icon: const Icon(Icons.volume_up, color: AppTheme.cyan, size: 28),
                            onPressed: () => comm.speak(
                              lastComm.sentence,
                              language: lastComm.language,
                              settings: auth.settings,
                            ),
                          ),
                      ],
                    ),
                    const SizedBox(height: 12),
                    Text(
                      lastComm?.sentence ??
                          'Focus on an intent below. NeuroVoice listens continuously and speaks confirmed needs automatically.',
                      style: const TextStyle(fontSize: 24, fontWeight: FontWeight.w700, height: 1.35),
                    ),
                    if (awaitingConfirm) ...[
                      const SizedBox(height: 16),
                      Row(
                        children: [
                          Expanded(
                            child: ElevatedButton.icon(
                              icon: const Icon(Icons.check_circle_outline),
                              label: Text(
                                lastComm.intent == 'emergency' ? 'CONFIRM EMERGENCY' : 'CONFIRM & SPEAK',
                              ),
                              style: ElevatedButton.styleFrom(
                                minimumSize: const Size(0, 60),
                                backgroundColor: lastComm.intent == 'emergency'
                                    ? AppTheme.dangerRed
                                    : AppTheme.successGreen,
                              ),
                              onPressed: () => _confirmAction(lastComm, 'confirm'),
                            ),
                          ),
                          const SizedBox(width: 12),
                          Expanded(
                            child: OutlinedButton.icon(
                              icon: const Icon(Icons.close),
                              label: const Text('CANCEL'),
                              style: OutlinedButton.styleFrom(
                                minimumSize: const Size(0, 60),
                              ),
                              onPressed: () => _confirmAction(lastComm, 'cancel'),
                            ),
                          ),
                        ],
                      ),
                    ],
                  ],
                ),
              ),
            ),
            const SizedBox(height: 14),
            LayoutBuilder(
              builder: (context, constraints) {
                final cols = constraints.maxWidth >= 700 ? 4 : 2;
                return GridView.builder(
                  shrinkWrap: true,
                  physics: const NeverScrollableScrollPhysics(),
                  itemCount: IntentConstants.all.length,
                  gridDelegate: SliverGridDelegateWithFixedCrossAxisCount(
                    crossAxisCount: cols,
                    crossAxisSpacing: 12,
                    mainAxisSpacing: 12,
                    childAspectRatio: 1.15,
                  ),
                  itemBuilder: (context, idx) {
                    final meta = IntentConstants.all[idx];
                    final prob = (probs[meta.key] as num?)?.toDouble();
                    return IntentCard(
                      intent: meta,
                      probability: prob,
                      isHighlighted: predictedKey == meta.key,
                      isCandidate: isUncertain && candidateKey == meta.key,
                      onTap: () async {
                        final rec = await comm.generateManualIntent(
                          intent: meta.key,
                          language: auth.settings.language,
                          confirmed: meta.key != 'emergency',
                          settings: auth.settings,
                        );
                        if (rec != null && meta.key == 'emergency' && mounted) {
                          setState(() {});
                        }
                      },
                    );
                  },
                );
              },
            ),
          ],
        ),
      ),
    );
  }
}
