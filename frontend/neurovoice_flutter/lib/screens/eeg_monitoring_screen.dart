import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import '../providers/eeg_provider.dart';
import '../theme/app_theme.dart';
import '../widgets/eeg_waveform_chart.dart';
import '../widgets/simulation_banner.dart';

class EegMonitoringScreen extends StatefulWidget {
  const EegMonitoringScreen({super.key});

  @override
  State<EegMonitoringScreen> createState() => _EegMonitoringScreenState();
}

class _EegMonitoringScreenState extends State<EegMonitoringScreen> {
  String _selectedDevice = 'simulated';
  final _portCtrl = TextEditingController();

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      context.read<EegProvider>().loadDevicesAndStatus();
    });
  }

  @override
  void dispose() {
    _portCtrl.dispose();
    super.dispose();
  }

  String _fmt(dynamic val) {
    if (val == null) return 'N/A (1ch)';
    if (val is num) return val.toStringAsFixed(3);
    return val.toString();
  }

  @override
  Widget build(BuildContext context) {
    final eeg = context.watch<EegProvider>();
    final devices = eeg.supportedDevices.isNotEmpty
        ? eeg.supportedDevices
        : [
            {'device_type': 'simulated', 'display_name': 'Simulated EEG (FP1/FP2 Dev Mode)'},
            {'device_type': 'bioamp', 'display_name': 'BioAmp EXG Pill (FP1/FP2 + A1)'},
            {'device_type': 'neurosky', 'display_name': 'NeuroSky MindWave (1ch FP1)'},
            {'device_type': 'brainlink', 'display_name': 'BrainLink EEG Headband'},
          ];

    final quality = eeg.signalQuality;
    final features = eeg.features;
    final cohAvail = eeg.featureMeta['coherence_available'] != false;

    return Scaffold(
      appBar: AppBar(title: const Text('EEG Monitoring')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          SimulationDisclaimerBanner(
            isSimulated: !eeg.status.connected || eeg.status.isSimulated,
            customMessage: !eeg.status.connected
                ? 'Disconnected — Select a device below. Use Simulated EEG when hardware is unavailable.'
                : null,
          ),
          const SizedBox(height: 14),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Text('Device Connection', style: Theme.of(context).textTheme.titleMedium),
                  const SizedBox(height: 12),
                  DropdownButtonFormField<String>(
                    initialValue: devices.any((d) => d['device_type'] == _selectedDevice)
                        ? _selectedDevice
                        : devices.first['device_type'].toString(),
                    decoration: const InputDecoration(labelText: 'EEG Adapter'),
                    items: devices
                        .map((d) => DropdownMenuItem<String>(
                              value: d['device_type'].toString(),
                              child: Text(d['display_name'].toString()),
                            ))
                        .toList(),
                    onChanged: eeg.status.connected
                        ? null
                        : (v) {
                            if (v != null) setState(() => _selectedDevice = v);
                          },
                  ),
                  if (_selectedDevice != 'simulated' && !eeg.status.connected) ...[
                    const SizedBox(height: 10),
                    TextField(
                      controller: _portCtrl,
                      decoration: const InputDecoration(
                        labelText: 'Serial / BLE Port (required for hardware)',
                        hintText: 'COM3 or /dev/ttyUSB0',
                      ),
                    ),
                  ],
                  const SizedBox(height: 12),
                  Row(
                    children: [
                      Expanded(
                        child: ElevatedButton.icon(
                          icon: Icon(eeg.status.connected ? Icons.link_off : Icons.link),
                          label: Text(eeg.status.connected ? 'Disconnect' : 'Connect Device'),
                          style: ElevatedButton.styleFrom(
                            backgroundColor: eeg.status.connected
                                ? AppTheme.dangerRed
                                : AppTheme.electricBlue,
                          ),
                          onPressed: eeg.isBusy
                              ? null
                              : () async {
                                  if (eeg.status.connected) {
                                    await eeg.disconnectDevice();
                                  } else {
                                    await eeg.connectDevice(
                                      deviceType: _selectedDevice,
                                      port: _portCtrl.text,
                                    );
                                  }
                                },
                        ),
                      ),
                      const SizedBox(width: 10),
                      Expanded(
                        child: OutlinedButton.icon(
                          icon: Icon(eeg.isMonitoring ? Icons.stop : Icons.play_arrow),
                          label: Text(eeg.isMonitoring ? 'Stop Stream' : 'Start Monitoring'),
                          onPressed: !eeg.status.connected
                              ? null
                              : () {
                                  if (eeg.isMonitoring) {
                                    eeg.stopMonitoring();
                                  } else {
                                    eeg.startMonitoring();
                                  }
                                },
                        ),
                      ),
                    ],
                  ),
                  if (eeg.error != null) ...[
                    const SizedBox(height: 10),
                    Text(
                      eeg.error!,
                      style: const TextStyle(color: AppTheme.dangerRed, fontSize: 13),
                    ),
                  ],
                ],
              ),
            ),
          ),
          const SizedBox(height: 14),
          EegWaveformChart(
            channels: eeg.waveform,
            channelNames: eeg.status.channels.isNotEmpty ? eeg.status.channels : const ['FP1', 'FP2'],
            height: 220,
          ),
          const SizedBox(height: 14),
          Wrap(
            spacing: 10,
            runSpacing: 10,
            children: [
              _MetricCard(
                label: 'Signal Quality',
                value: quality != null
                    ? '${((quality['quality_score'] as num) * 100).toStringAsFixed(0)}% (${quality['status']})'
                    : '--',
                color: quality?['status'] == 'good'
                    ? AppTheme.successGreen
                    : quality?['status'] == 'fair'
                        ? AppTheme.warningAmber
                        : AppTheme.mutedSlate,
              ),
              _MetricCard(
                label: 'Amplitude (µV)',
                value: quality != null ? '${quality['amplitude_uv']} µV' : '--',
              ),
              _MetricCard(
                label: 'Spectral Entropy',
                value: features.isNotEmpty ? _fmt(features['spectral_entropy']) : '--',
              ),
              _MetricCard(
                label: 'Gamma Burst',
                value: features.isNotEmpty ? _fmt(features['gamma_burst_activity']) : '--',
              ),
              _MetricCard(
                label: 'Coherence',
                value: features.isNotEmpty
                    ? (cohAvail ? _fmt(features['inter_channel_coherence']) : 'N/A (1ch)')
                    : '--',
              ),
              _MetricCard(
                label: 'Asymmetry',
                value: features.isNotEmpty
                    ? (cohAvail ? _fmt(features['hemispheric_asymmetry']) : 'N/A (1ch)')
                    : '--',
              ),
            ],
          ),
          const SizedBox(height: 14),
          if (features.isNotEmpty)
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('All Extracted NeuralPrint Features',
                        style: Theme.of(context).textTheme.titleMedium),
                    const SizedBox(height: 10),
                    ...features.entries.map(
                      (e) => Padding(
                        padding: const EdgeInsets.symmetric(vertical: 3),
                        child: Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Text(e.key, style: const TextStyle(color: AppTheme.mutedSlate, fontSize: 13)),
                            Text(_fmt(e.value),
                                style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13)),
                          ],
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
        ],
      ),
    );
  }
}

class _MetricCard extends StatelessWidget {
  final String label;
  final String value;
  final Color color;

  const _MetricCard({
    required this.label,
    required this.value,
    this.color = AppTheme.cyan,
  });

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: 165,
      child: Card(
        child: Padding(
          padding: const EdgeInsets.all(12),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(label, style: const TextStyle(fontSize: 11, color: AppTheme.mutedSlate)),
              const SizedBox(height: 4),
              Text(value, style: TextStyle(fontSize: 15, fontWeight: FontWeight.w700, color: color)),
            ],
          ),
        ),
      ),
    );
  }
}
