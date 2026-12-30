import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import '../providers/eeg_provider.dart';
import '../theme/app_theme.dart';
import '../utils/intent_constants.dart';
import '../widgets/simulation_banner.dart';

class BrainCalibrationScreen extends StatefulWidget {
  const BrainCalibrationScreen({super.key});

  @override
  State<BrainCalibrationScreen> createState() => _BrainCalibrationScreenState();
}

class _BrainCalibrationScreenState extends State<BrainCalibrationScreen> {
  final Set<String> _selectedIntents = {'yes', 'no', 'thirst', 'food', 'pain', 'emergency'};
  int _samplesTarget = 4;
  Map<String, dynamic>? _lastResult;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      context.read<EegProvider>().fetchCalibrationStatus();
    });
  }

  @override
  Widget build(BuildContext context) {
    final eeg = context.watch<EegProvider>();
    final session = eeg.calibrationSession;
    final inProgress = session?['status'] == 'in_progress';
    final counts = (session?['intent_sample_counts'] as Map?)?.cast<String, dynamic>() ?? {};
    final totalSamples = (session?['total_samples'] as num?)?.toInt() ?? 0;
    final activeModel = eeg.activeModel;
    final demoEval = eeg.demoEvaluation;

    return Scaffold(
      appBar: AppBar(title: const Text('Brain Calibration')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          SimulationDisclaimerBanner(
            isSimulated: !eeg.status.connected || eeg.status.isSimulated,
            customMessage: !eeg.status.connected
                ? 'Connect an EEG source (or Simulated EEG) before recording calibration trials.'
                : null,
          ),
          const SizedBox(height: 14),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text('Step 1: Select Intents & Start Session',
                      style: Theme.of(context).textTheme.titleMedium),
                  const SizedBox(height: 10),
                  Wrap(
                    spacing: 8,
                    runSpacing: 8,
                    children: IntentConstants.all.map((meta) {
                      final selected = _selectedIntents.contains(meta.key);
                      return FilterChip(
                        label: Text(meta.label),
                        selected: selected,
                        onSelected: inProgress
                            ? null
                            : (val) {
                                setState(() {
                                  if (val) {
                                    _selectedIntents.add(meta.key);
                                  } else if (_selectedIntents.length > 2) {
                                    _selectedIntents.remove(meta.key);
                                  }
                                });
                              },
                      );
                    }).toList(),
                  ),
                  const SizedBox(height: 12),
                  Row(
                    children: [
                      const Text('Target samples/intent: '),
                      DropdownButton<int>(
                        value: _samplesTarget,
                        items: [3, 4, 5, 8, 10]
                            .map((n) => DropdownMenuItem(value: n, child: Text('$n')))
                            .toList(),
                        onChanged: inProgress
                            ? null
                            : (v) {
                                if (v != null) setState(() => _samplesTarget = v);
                              },
                      ),
                    ],
                  ),
                  const SizedBox(height: 10),
                  Row(
                    children: [
                      Expanded(
                        child: ElevatedButton.icon(
                          icon: const Icon(Icons.play_circle_outline),
                          label: Text(inProgress ? 'Restart Calibration' : 'Start Calibration'),
                          onPressed: eeg.isBusy
                              ? null
                              : () async {
                                  if (!eeg.status.connected) {
                                    await eeg.connectDevice(deviceType: 'simulated');
                                  }
                                  await eeg.startCalibration(
                                    targetIntents: _selectedIntents.toList(),
                                    samplesPerIntent: _samplesTarget,
                                  );
                                  setState(() => _lastResult = null);
                                },
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ),
          if (inProgress && session != null) ...[
            const SizedBox(height: 14),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Text(
                      'Step 2: Record EEG Samples ($totalSamples collected)',
                      style: Theme.of(context).textTheme.titleMedium,
                    ),
                    const SizedBox(height: 10),
                    ...((session['target_intents'] as List?) ?? []).map((raw) {
                      final key = raw.toString();
                      final meta = IntentConstants.byKey(key);
                      final count = (counts[key] as num?)?.toInt() ?? 0;
                      final target = (session['samples_per_intent_target'] as num?)?.toInt() ?? 5;
                      final progress = (count / target).clamp(0.0, 1.0);
                      return Padding(
                        padding: const EdgeInsets.only(bottom: 10),
                        child: Column(
                          children: [
                            Row(
                              children: [
                                Icon(meta.icon, color: meta.color, size: 20),
                                const SizedBox(width: 8),
                                Expanded(
                                  child: Text('${meta.label} ($count / $target)',
                                      style: const TextStyle(fontWeight: FontWeight.w600)),
                                ),
                                FilledButton.tonal(
                                  onPressed: eeg.isBusy
                                      ? null
                                      : () => eeg.recordCalibrationSample(
                                            key,
                                            trialGroup: '${key}_t${count ~/ 2}',
                                          ),
                                  child: const Text('Capture Sample'),
                                ),
                              ],
                            ),
                            const SizedBox(height: 4),
                            LinearProgressIndicator(
                              value: progress,
                              color: meta.color,
                              backgroundColor: AppTheme.borderNavy,
                            ),
                          ],
                        ),
                      );
                    }),
                    const SizedBox(height: 12),
                    ElevatedButton.icon(
                      icon: const Icon(Icons.model_training),
                      label: const Text('Train Personalized Model'),
                      style: ElevatedButton.styleFrom(backgroundColor: AppTheme.successGreen),
                      onPressed: eeg.isBusy || totalSamples < 6
                          ? null
                          : () async {
                              final messenger = ScaffoldMessenger.of(context);
                              final res = await eeg.completeCalibration();
                              if (res != null && mounted) {
                                setState(() => _lastResult = res);
                                messenger.showSnackBar(
                                  const SnackBar(
                                    content: Text('Personalized model trained and saved!'),
                                  ),
                                );
                              }
                            },
                    ),
                    if (totalSamples < 6)
                      const Padding(
                        padding: EdgeInsets.only(top: 6),
                        child: Text(
                          'Collect at least 6 valid samples across 2+ intents to train.',
                          style: TextStyle(fontSize: 12, color: AppTheme.warningAmber),
                        ),
                      ),
                  ],
                ),
              ),
            ),
          ],
          if (eeg.error != null) ...[
            const SizedBox(height: 12),
            Text(eeg.error!, style: const TextStyle(color: AppTheme.dangerRed)),
          ],
          if (_lastResult != null) ...[
            const SizedBox(height: 14),
            _EvalCard(
              title: 'New Personalized Model Evaluation',
              eval: _lastResult!['evaluation'] as Map<String, dynamic>?,
            ),
          ],
          const SizedBox(height: 14),
          if (activeModel != null)
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('Active Model Status', style: Theme.of(context).textTheme.titleMedium),
                    const SizedBox(height: 6),
                    Text('Model: ${activeModel['model_name'] ?? 'None'}'),
                    Text('Personalized: ${activeModel['is_personalized'] == true ? 'Yes' : 'No (Shared Demo)'}'),
                    Text('Clinically Validated: ${activeModel['is_clinically_validated'] == true ? 'Yes' : 'No'}',
                        style: const TextStyle(color: AppTheme.warningAmber)),
                  ],
                ),
              ),
            ),
          if (demoEval != null) ...[
            const SizedBox(height: 14),
            _EvalCard(
              title: 'Shared Demo Model Report (Simulated Data)',
              eval: demoEval,
            ),
          ],
        ],
      ),
    );
  }
}

class _EvalCard extends StatelessWidget {
  final String title;
  final Map<String, dynamic>? eval;
  const _EvalCard({required this.title, required this.eval});

  @override
  Widget build(BuildContext context) {
    if (eval == null) return const SizedBox.shrink();
    final acc = ((eval!['accuracy'] as num?)?.toDouble() ?? 0.0) * 100;
    final f1 = ((eval!['macro_f1'] as num?)?.toDouble() ?? 0.0) * 100;
    final prec = ((eval!['macro_precision'] as num?)?.toDouble() ?? 0.0) * 100;
    final rec = ((eval!['macro_recall'] as num?)?.toDouble() ?? 0.0) * 100;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(title, style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: 8),
            Text('Split: ${eval!['split_strategy']} • Test Samples: ${eval!['test_samples']}',
                style: const TextStyle(fontSize: 12, color: AppTheme.mutedSlate)),
            const SizedBox(height: 10),
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceAround,
              children: [
                _Stat('Accuracy', '${acc.toStringAsFixed(1)}%'),
                _Stat('Precision', '${prec.toStringAsFixed(1)}%'),
                _Stat('Recall', '${rec.toStringAsFixed(1)}%'),
                _Stat('Macro F1', '${f1.toStringAsFixed(1)}%'),
              ],
            ),
            const SizedBox(height: 8),
            Text(
              eval!['disclaimer']?.toString() ?? 'Not clinically validated.',
              style: const TextStyle(fontSize: 11, color: AppTheme.warningAmber),
            ),
          ],
        ),
      ),
    );
  }
}

class _Stat extends StatelessWidget {
  final String label;
  final String val;
  const _Stat(this.label, this.val);

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        Text(val, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w700, color: AppTheme.cyan)),
        Text(label, style: const TextStyle(fontSize: 11, color: AppTheme.mutedSlate)),
      ],
    );
  }
}
