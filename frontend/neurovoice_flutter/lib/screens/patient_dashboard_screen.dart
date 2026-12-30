import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import '../providers/auth_provider.dart';
import '../providers/communication_provider.dart';
import '../providers/eeg_provider.dart';
import '../theme/app_theme.dart';
import '../utils/intent_constants.dart';
import '../widgets/simulation_banner.dart';

class PatientDashboardScreen extends StatelessWidget {
  final ValueChanged<int> onNavigate;
  const PatientDashboardScreen({super.key, required this.onNavigate});

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthProvider>();
    final eeg = context.watch<EegProvider>();
    final comm = context.watch<CommunicationProvider>();

    final name = auth.user?.fullName ?? 'Patient';
    final profile = auth.patientProfile;
    final caregivers = (comm.dashboard?['linked_caregivers'] as List?) ?? const [];
    final recent = (comm.dashboard?['recent_communications'] as List?) ?? const [];
    final lastIntent = profile?.lastIntent ?? comm.lastCommunication?.intent;

    return Scaffold(
      appBar: AppBar(
        title: const Text('NeuroVoice'),
        actions: [
          IconButton(
            tooltip: 'Voice & Settings',
            icon: const Icon(Icons.settings_voice_outlined),
            onPressed: () => onNavigate(5),
          ),
          IconButton(
            tooltip: 'Patient Profile',
            icon: const Icon(Icons.person_outline),
            onPressed: () => onNavigate(6),
          ),
          IconButton(
            tooltip: 'Refresh Dashboard',
            icon: const Icon(Icons.refresh),
            onPressed: () {
              comm.fetchDashboard();
              eeg.loadDevicesAndStatus();
            },
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: () async {
          await comm.fetchDashboard();
          await eeg.loadDevicesAndStatus();
        },
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            Card(
              child: Padding(
                padding: const EdgeInsets.all(18),
                child: Row(
                  children: [
                    CircleAvatar(
                      radius: 28,
                      backgroundColor: AppTheme.electricBlue,
                      child: Text(
                        name.isNotEmpty ? name[0].toUpperCase() : 'P',
                        style: const TextStyle(fontSize: 24, fontWeight: FontWeight.w700),
                      ),
                    ),
                    const SizedBox(width: 14),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(name, style: Theme.of(context).textTheme.titleLarge),
                          const SizedBox(height: 4),
                          Text(
                            profile?.isCalibrated == true
                                ? 'Personalized model ready'
                                : 'Using shared demo model (calibration recommended)',
                            style: const TextStyle(fontSize: 12, color: AppTheme.cyan),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 12),
            SimulationDisclaimerBanner(
              isSimulated: !eeg.status.connected || eeg.status.isSimulated,
              customMessage: !eeg.status.connected
                  ? 'EEG device disconnected. Connect a device in EEG Monitoring (Simulated mode available).'
                  : null,
            ),
            const SizedBox(height: 14),
            Wrap(
              spacing: 12,
              runSpacing: 12,
              children: [
                _StatusTile(
                  label: 'EEG Headset',
                  value: eeg.status.connected
                      ? (eeg.status.isSimulated ? 'Simulated' : 'Connected')
                      : 'Offline',
                  color: eeg.status.connected
                      ? (eeg.status.isSimulated ? AppTheme.warningAmber : AppTheme.successGreen)
                      : AppTheme.mutedSlate,
                  icon: Icons.sensors,
                ),
                _StatusTile(
                  label: 'Last Intent',
                  value: lastIntent != null ? IntentConstants.byKey(lastIntent).label : 'None yet',
                  color: lastIntent != null
                      ? IntentConstants.byKey(lastIntent).color
                      : AppTheme.mutedSlate,
                  icon: Icons.record_voice_over,
                ),
                _StatusTile(
                  label: 'Caregivers',
                  value: caregivers.isNotEmpty ? '${caregivers.length} Linked' : 'Not Linked',
                  color: caregivers.isNotEmpty ? AppTheme.successGreen : AppTheme.warningAmber,
                  icon: Icons.medical_services_outlined,
                ),
              ],
            ),
            const SizedBox(height: 18),
            Text('Quick Controls', style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: 10),
            Row(
              children: [
                Expanded(
                  child: ElevatedButton.icon(
                    icon: const Icon(Icons.record_voice_over),
                    label: const Text('Thought-to-Speech'),
                    onPressed: () => onNavigate(1),
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: OutlinedButton.icon(
                    icon: const Icon(Icons.monitor_heart_outlined),
                    label: const Text('Monitor EEG'),
                    onPressed: () => onNavigate(2),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 10),
            Row(
              children: [
                Expanded(
                  child: OutlinedButton.icon(
                    icon: const Icon(Icons.tune),
                    label: const Text('Brain Calibration'),
                    onPressed: () => onNavigate(3),
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: OutlinedButton.icon(
                    icon: const Icon(Icons.settings_voice_outlined),
                    label: const Text('Voice Settings'),
                    onPressed: () => onNavigate(5),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 20),
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text('Recent Communications', style: Theme.of(context).textTheme.titleMedium),
                TextButton(
                  onPressed: () => onNavigate(4),
                  child: const Text('View All'),
                ),
              ],
            ),
            if (recent.isEmpty)
              const Card(
                child: Padding(
                  padding: EdgeInsets.all(20),
                  child: Text(
                    'No communications recorded yet. Open Thought-to-Speech to begin.',
                    style: TextStyle(color: AppTheme.mutedSlate),
                  ),
                ),
              )
            else
              ...recent.take(4).map((raw) {
                final m = raw as Map<String, dynamic>;
                final meta = IntentConstants.byKey(m['intent']?.toString() ?? '');
                final conf = ((m['confidence'] as num?)?.toDouble() ?? 0.0) * 100;
                return Padding(
                  padding: const EdgeInsets.only(bottom: 8),
                  child: Card(
                    child: ListTile(
                      leading: CircleAvatar(
                        backgroundColor: meta.color.withValues(alpha: 0.2),
                        child: Icon(meta.icon, color: meta.color),
                      ),
                      title: Text(m['sentence']?.toString() ?? ''),
                      subtitle: Text(
                        '${meta.label} • ${conf.toStringAsFixed(0)}% • ${m['status']}',
                        style: const TextStyle(fontSize: 12, color: AppTheme.mutedSlate),
                      ),
                    ),
                  ),
                );
              }),
          ],
        ),
      ),
    );
  }
}

class _StatusTile extends StatelessWidget {
  final String label;
  final String value;
  final Color color;
  final IconData icon;

  const _StatusTile({
    required this.label,
    required this.value,
    required this.color,
    required this.icon,
  });

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: 168,
      child: Card(
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Icon(icon, color: color, size: 22),
              const SizedBox(height: 8),
              Text(label, style: const TextStyle(fontSize: 12, color: AppTheme.mutedSlate)),
              const SizedBox(height: 2),
              Text(
                value,
                style: TextStyle(fontSize: 15, fontWeight: FontWeight.w700, color: color),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
