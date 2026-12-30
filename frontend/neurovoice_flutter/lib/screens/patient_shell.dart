import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import '../providers/communication_provider.dart';
import '../providers/eeg_provider.dart';
import 'brain_calibration_screen.dart';
import 'communication_history_screen.dart';
import 'eeg_monitoring_screen.dart';
import 'patient_dashboard_screen.dart';
import 'patient_profile_screen.dart';
import 'thought_to_speech_screen.dart';
import 'voice_settings_screen.dart';

/// Responsive shell for patient users using NavigationRail on wide screens
/// and NavigationBar on narrow mobile displays.
class PatientShell extends StatefulWidget {
  const PatientShell({super.key});

  @override
  State<PatientShell> createState() => _PatientShellState();
}

class _PatientShellState extends State<PatientShell> {
  int _selectedIndex = 0;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      context.read<CommunicationProvider>().loadTranslations();
      context.read<CommunicationProvider>().fetchDashboard();
      context.read<EegProvider>().loadDevicesAndStatus();
    });
  }

  void _navigateTo(int index) {
    setState(() => _selectedIndex = index);
  }

  @override
  Widget build(BuildContext context) {
    final pages = [
      PatientDashboardScreen(onNavigate: _navigateTo),
      const ThoughtToSpeechScreen(),
      const EegMonitoringScreen(),
      const BrainCalibrationScreen(),
      const CommunicationHistoryScreen(),
      const VoiceSettingsScreen(),
      const PatientProfileScreen(),
    ];

    const destinations = [
      (icon: Icons.dashboard_outlined, active: Icons.dashboard, label: 'Home'),
      (icon: Icons.record_voice_over_outlined, active: Icons.record_voice_over, label: 'Speak'),
      (icon: Icons.monitor_heart_outlined, active: Icons.monitor_heart, label: 'EEG'),
      (icon: Icons.tune_outlined, active: Icons.tune, label: 'Calibrate'),
      (icon: Icons.history_outlined, active: Icons.history, label: 'History'),
      (icon: Icons.settings_voice_outlined, active: Icons.settings_voice, label: 'Voice'),
      (icon: Icons.person_outline, active: Icons.person, label: 'Profile'),
    ];

    return LayoutBuilder(
      builder: (context, constraints) {
        final isWide = constraints.maxWidth >= 820;
        if (isWide) {
          return Scaffold(
            body: Row(
              children: [
                NavigationRail(
                  selectedIndex: _selectedIndex,
                  onDestinationSelected: _navigateTo,
                  labelType: NavigationRailLabelType.all,
                  destinations: destinations
                      .map((d) => NavigationRailDestination(
                            icon: Icon(d.icon),
                            selectedIcon: Icon(d.active),
                            label: Text(d.label),
                          ))
                      .toList(),
                ),
                const VerticalDivider(width: 1),
                Expanded(child: pages[_selectedIndex]),
              ],
            ),
          );
        }

        // Mobile shows primary 5 tabs in bar; Voice & Profile reachable from AppBar actions
        final mobileIndex = _selectedIndex < 5 ? _selectedIndex : 0;
        return Scaffold(
          appBar: _selectedIndex >= 5
              ? AppBar(
                  title: Text(_selectedIndex == 5 ? 'Voice & Feedback' : 'Patient Profile'),
                  leading: IconButton(
                    icon: const Icon(Icons.arrow_back),
                    onPressed: () => _navigateTo(0),
                  ),
                )
              : null,
          body: pages[_selectedIndex],
          bottomNavigationBar: NavigationBar(
            selectedIndex: mobileIndex,
            onDestinationSelected: _navigateTo,
            destinations: destinations
                .take(5)
                .map((d) => NavigationDestination(
                      icon: Icon(d.icon),
                      selectedIcon: Icon(d.active),
                      label: d.label,
                    ))
                .toList(),
          ),
        );
      },
    );
  }
}
