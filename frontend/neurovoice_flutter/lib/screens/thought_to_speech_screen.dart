import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import '../models/neurovoice_models.dart';
import '../providers/auth_provider.dart';
import '../providers/communication_provider.dart';
import '../providers/eeg_provider.dart';
import '../theme/app_theme.dart';
import '../utils/intent_constants.dart';
import '../widgets/intent_card.dart';
import '../widgets/neuroplasticity_banner.dart';
import '../widgets/simulation_banner.dart';

class ThoughtToSpeechScreen extends StatefulWidget {
  const ThoughtToSpeechScreen({super.key});

  @override
  State<ThoughtToSpeechScreen> createState() => _ThoughtToSpeechScreenState();
}

class _ThoughtToSpeechScreenState extends State<ThoughtToSpeechScreen> {
  double _threshold = 0.65;
  String? _simHint;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final auth = context.read<AuthProvider>();
      setState(() => _threshold = auth.settings.confidenceThreshold);
      context.read<CommunicationProvider>().loadTranslations();
    });
  }

  Future<void> _confirmDialog(CommunicationRecord rec, UserSettingsModel settings) async {
    final comm = context.read<CommunicationProvider>();
    final meta = IntentConstants.byKey(
      rec.intent == 'uncertain' ? (rec.topCandidateIntent ?? 'help') : rec.intent,
    );
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: AppTheme.surfaceNavy,
        title: Row(
          children: [
            Icon(meta.icon, color: meta.color),
            const SizedBox(width: 8),
            Text(rec.intent == 'emergency' ? 'Confirm EMERGENCY Alert' : 'Confirm Communication'),
          ],
        ),
        content: Text(
          'Predicted: ${meta.label} (${(rec.confidence * 100).toStringAsFixed(1)}%)\n\n'
          '"${comm.localizedSentence(meta.key, settings.language)}"\n\n'
          'Confirming will speak this message aloud and notify linked caregivers if enabled.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(false),
            child: const Text('Cancel'),
          ),
          ElevatedButton(
            style: ElevatedButton.styleFrom(
              backgroundColor:
                  meta.key == 'emergency' ? AppTheme.dangerRed : AppTheme.electricBlue,
            ),
            onPressed: () => Navigator.of(ctx).pop(true),
            child: const Text('Confirm & Speak'),
          ),
        ],
      ),
    );
    if (confirmed == true) {
      final updated = await comm.confirmCommunication(
        commId: rec.id,
        settings: settings,
        action: 'confirm',
        overrideIntent: rec.intent == 'uncertain' ? meta.key : null,
      );
      if (mounted && updated != null) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(
              updated.caregiverNotified
                  ? 'Confirmed, spoken, and caregiver notified.'
                  : 'Confirmed and spoken.',
            ),
          ),
        );
      }
    } else if (confirmed == false) {
      await comm.confirmCommunication(
        commId: rec.id,
        settings: settings,
        action: 'cancel',
      );
    }
  }

  Future<void> _onIntentTapped(IntentMeta meta) async {
    final auth = context.read<AuthProvider>();
    final comm = context.read<CommunicationProvider>();
    final settings = auth.settings;

    if (meta.key == 'emergency' || settings.requireConfirmation) {
      final rec = await comm.generateManualIntent(
        intent: meta.key,
        language: settings.language,
        confirmed: false,
        settings: settings,
      );
      if (rec != null && mounted) {
        await _confirmDialog(rec, settings);
      }
    } else {
      await comm.generateManualIntent(
        intent: meta.key,
        language: settings.language,
        confirmed: true,
        settings: settings,
      );
    }
  }

  Future<void> _runPrediction() async {
    final auth = context.read<AuthProvider>();
    final eeg = context.read<EegProvider>();
    final comm = context.read<CommunicationProvider>();
    if (!eeg.status.connected) {
      await eeg.connectDevice(deviceType: 'simulated');
    }
    final res = await comm.predictFromEeg(
      language: auth.settings.language,
      confidenceThreshold: _threshold,
      emergencyThreshold: auth.settings.emergencyThreshold,
      intentHint: eeg.status.isSimulated ? _simHint : null,
    );
    if (!mounted || res == null) return;
    final rec = comm.lastCommunication;
    if (rec != null && rec.status == 'confirmed') {
      await comm.speak(rec.sentence, language: rec.language, settings: auth.settings);
    }
  }

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthProvider>();
    final eeg = context.watch<EegProvider>();
    final comm = context.watch<CommunicationProvider>();

    final lastPred = comm.lastPrediction;
    final lastComm = comm.lastCommunication;
    final probs = (lastPred?['probabilities'] as Map?)?.cast<String, dynamic>() ?? {};
    final predictedKey = lastPred?['predicted_intent']?.toString();
    final candidateKey = lastPred?['top_candidate']?.toString();
    final isUncertain = lastPred?['is_uncertain'] == true;
    final confidence = (lastPred?['confidence'] as num?)?.toDouble();

    return Scaffold(
      appBar: AppBar(
        title: const Text('Thought-to-Speech'),
        actions: [
          Padding(
            padding: const EdgeInsets.only(right: 12),
            child: Chip(
              label: Text(
                IntentConstants.languageNames[auth.settings.language] ?? 'English',
                style: const TextStyle(fontSize: 12),
              ),
            ),
          ),
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          SimulationDisclaimerBanner(
            isSimulated: !eeg.status.connected || eeg.status.isSimulated,
          ),
          const SizedBox(height: 12),
          // Prominent Output Banner
          Card(
            color: AppTheme.surfaceNavy,
            child: Padding(
              padding: const EdgeInsets.all(18),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Icon(
                        isUncertain ? Icons.help_outline : Icons.record_voice_over,
                        color: isUncertain ? AppTheme.warningAmber : AppTheme.cyan,
                      ),
                      const SizedBox(width: 8),
                      Expanded(
                        child: Text(
                          lastComm != null
                              ? '${IntentConstants.byKey(lastComm.intent).label}'
                                  '${confidence != null ? ' • ${(confidence * 100).toStringAsFixed(1)}%' : ''}'
                              : 'Ready to Communicate',
                          style: TextStyle(
                            fontWeight: FontWeight.w700,
                            color: isUncertain ? AppTheme.warningAmber : AppTheme.cyan,
                          ),
                        ),
                      ),
                      if (lastComm != null)
                        IconButton(
                          tooltip: 'Speak Again',
                          icon: const Icon(Icons.volume_up, color: AppTheme.cyan),
                          onPressed: () => comm.speak(
                            lastComm.sentence,
                            language: lastComm.language,
                            settings: auth.settings,
                          ),
                        ),
                    ],
                  ),
                  const SizedBox(height: 10),
                  Text(
                    lastComm?.sentence ??
                        'Tap "Predict from EEG" or select any intent card below to generate speech.',
                    style: const TextStyle(fontSize: 21, fontWeight: FontWeight.w600, height: 1.35),
                  ),
                  if (lastComm != null &&
                      (lastComm.status == 'pending_confirmation' ||
                          lastComm.status == 'uncertain')) ...[
                    const SizedBox(height: 12),
                    ElevatedButton.icon(
                      icon: const Icon(Icons.verified_user_outlined),
                      label: Text(
                        lastComm.intent == 'emergency'
                            ? 'Confirm Emergency & Alert Caregiver'
                            : 'Confirm & Speak Message',
                      ),
                      style: ElevatedButton.styleFrom(
                        backgroundColor: lastComm.intent == 'emergency'
                            ? AppTheme.dangerRed
                            : AppTheme.successGreen,
                      ),
                      onPressed: () => _confirmDialog(lastComm, auth.settings),
                    ),
                  ],
                ],
              ),
            ),
          ),
          const SizedBox(height: 12),
          // EEG Inference Controls
          Card(
            child: Padding(
              padding: const EdgeInsets.all(14),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Row(
                    children: [
                      const Text('Confidence Threshold:', style: TextStyle(fontSize: 13)),
                      Expanded(
                        child: Slider(
                          value: _threshold.clamp(0.30, 0.95),
                          min: 0.30,
                          max: 0.95,
                          divisions: 13,
                          label: '${(_threshold * 100).toStringAsFixed(0)}%',
                          onChanged: (v) => setState(() => _threshold = v),
                        ),
                      ),
                      Text('${(_threshold * 100).toStringAsFixed(0)}%',
                          style: const TextStyle(fontWeight: FontWeight.w700, color: AppTheme.cyan)),
                    ],
                  ),
                  if (!eeg.status.connected || eeg.status.isSimulated) ...[
                    const SizedBox(height: 4),
                    DropdownButtonFormField<String?>(
                      initialValue: _simHint,
                      decoration: const InputDecoration(
                        labelText: 'Simulated Test Signal (Dev Mode Only)',
                        isDense: true,
                      ),
                      items: [
                        const DropdownMenuItem<String?>(
                          value: null,
                          child: Text('Neutral / Random Simulated Signal'),
                        ),
                        ...IntentConstants.all.map(
                          (m) => DropdownMenuItem<String?>(
                            value: m.key,
                            child: Text('Simulate ${m.label} wave pattern'),
                          ),
                        ),
                      ],
                      onChanged: (v) => setState(() => _simHint = v),
                    ),
                  ],
                  const SizedBox(height: 12),
                  ElevatedButton.icon(
                    icon: const Icon(Icons.bolt),
                    label: Text(comm.isBusy ? 'Analyzing EEG...' : 'Capture & Predict from EEG'),
                    onPressed: comm.isBusy ? null : _runPrediction,
                  ),
                  if (comm.error != null) ...[
                    const SizedBox(height: 8),
                    Text(comm.error!, style: const TextStyle(color: AppTheme.dangerRed, fontSize: 13)),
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
                    onTap: () => _onIntentTapped(meta),
                  );
                },
              );
            },
          ),
          const SizedBox(height: 14),
          NeuroplasticityBanner(
            feedback: comm.lastFeedback,
            overallProgress: auth.patientProfile?.neuroplasticityProgress ?? 0.0,
          ),
        ],
      ),
    );
  }
}
