import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import '../providers/auth_provider.dart';
import '../providers/caregiver_provider.dart';
import '../theme/app_theme.dart';
import '../utils/intent_constants.dart';
import 'welcome_screen.dart';

class CaregiverDashboardScreen extends StatefulWidget {
  const CaregiverDashboardScreen({super.key});

  @override
  State<CaregiverDashboardScreen> createState() => _CaregiverDashboardScreenState();
}

class _CaregiverDashboardScreenState extends State<CaregiverDashboardScreen> {
  final _linkEmailCtrl = TextEditingController();

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      context.read<CaregiverProvider>().refreshAll();
    });
  }

  @override
  void dispose() {
    _linkEmailCtrl.dispose();
    super.dispose();
  }

  Future<void> _showLinkDialog() async {
    _linkEmailCtrl.clear();
    await showDialog<void>(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: AppTheme.surfaceNavy,
        title: const Text('Link Patient Account'),
        content: TextField(
          controller: _linkEmailCtrl,
          decoration: const InputDecoration(
            labelText: 'Patient Email Address',
            hintText: 'patient@neurovoice.demo',
          ),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.of(ctx).pop(), child: const Text('Cancel')),
          ElevatedButton(
            onPressed: () async {
              final messenger = ScaffoldMessenger.of(ctx);
              final ok = await context.read<CaregiverProvider>().linkPatientByEmail(_linkEmailCtrl.text);
              if (ctx.mounted) {
                Navigator.of(ctx).pop();
                messenger.showSnackBar(
                  SnackBar(content: Text(ok ? 'Patient linked!' : 'Could not link patient.')),
                );
              }
            },
            child: const Text('Link'),
          ),
        ],
      ),
    );
  }

  Future<void> _showPatientHistory(int patientId, String patientName) async {
    final cg = context.read<CaregiverProvider>();
    await cg.fetchPatientHistory(patientId);
    if (!mounted) return;
    await showModalBottomSheet<void>(
      context: context,
      backgroundColor: AppTheme.surfaceNavy,
      isScrollControlled: true,
      builder: (_) => DraggableScrollableSheet(
        expand: false,
        initialChildSize: 0.65,
        builder: (_, scrollCtrl) => Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text('$patientName — History', style: Theme.of(context).textTheme.titleLarge),
              const SizedBox(height: 12),
              Expanded(
                child: cg.selectedPatientHistory.isEmpty
                    ? const Center(
                        child: Text('No communication records yet.',
                            style: TextStyle(color: AppTheme.mutedSlate)),
                      )
                    : ListView.builder(
                        controller: scrollCtrl,
                        itemCount: cg.selectedPatientHistory.length,
                        itemBuilder: (_, idx) {
                          final rec = cg.selectedPatientHistory[idx];
                          final meta = IntentConstants.byKey(rec.intent);
                          return ListTile(
                            leading: Icon(meta.icon, color: meta.color),
                            title: Text(rec.sentence),
                            subtitle: Text(
                              '${meta.label} • ${(rec.confidence * 100).toStringAsFixed(0)}% • ${rec.status}',
                            ),
                          );
                        },
                      ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Future<void> _showNotificationPrefsDialog() async {
    final cg = context.read<CaregiverProvider>();
    final prefs = Map<String, bool>.from(await cg.fetchNotificationPrefs());
    if (!mounted) return;
    await showDialog<void>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDialogState) => AlertDialog(
          backgroundColor: AppTheme.surfaceNavy,
          title: const Text('Notification Preferences'),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              SwitchListTile(
                contentPadding: EdgeInsets.zero,
                title: const Text('Emergency Alerts'),
                subtitle: const Text('Confirmed critical emergencies'),
                value: prefs['notify_on_emergency'] ?? true,
                onChanged: (v) => setDialogState(() => prefs['notify_on_emergency'] = v),
              ),
              SwitchListTile(
                contentPadding: EdgeInsets.zero,
                title: const Text('Pain Alerts'),
                value: prefs['notify_on_pain'] ?? true,
                onChanged: (v) => setDialogState(() => prefs['notify_on_pain'] = v),
              ),
              SwitchListTile(
                contentPadding: EdgeInsets.zero,
                title: const Text('Help Alerts'),
                value: prefs['notify_on_help'] ?? true,
                onChanged: (v) => setDialogState(() => prefs['notify_on_help'] = v),
              ),
              SwitchListTile(
                contentPadding: EdgeInsets.zero,
                title: const Text('All Confirmed Intents'),
                subtitle: const Text('Include YES, NO, THIRST, FOOD, RESTROOM'),
                value: prefs['notify_on_all_intents'] ?? false,
                onChanged: (v) => setDialogState(() => prefs['notify_on_all_intents'] = v),
              ),
            ],
          ),
          actions: [
            TextButton(onPressed: () => Navigator.of(ctx).pop(), child: const Text('Cancel')),
            ElevatedButton(
              onPressed: () async {
                final messenger = ScaffoldMessenger.of(ctx);
                final ok = await cg.updateNotificationPrefs(prefs);
                if (ctx.mounted) {
                  Navigator.of(ctx).pop();
                  messenger.showSnackBar(
                    SnackBar(
                      content: Text(ok
                          ? 'Notification preferences saved.'
                          : 'Could not save preferences.'),
                    ),
                  );
                }
              },
              child: const Text('Save'),
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthProvider>();
    final cg = context.watch<CaregiverProvider>();

    return Scaffold(
      appBar: AppBar(
        title: const Text('Caregiver Dashboard'),
        actions: [
          IconButton(
            tooltip: 'Notification Preferences',
            icon: const Icon(Icons.tune),
            onPressed: _showNotificationPrefsDialog,
          ),
          IconButton(
            tooltip: 'Link Patient',
            icon: const Icon(Icons.person_add_outlined),
            onPressed: _showLinkDialog,
          ),
          IconButton(
            tooltip: 'Refresh',
            icon: const Icon(Icons.refresh),
            onPressed: cg.refreshAll,
          ),
          IconButton(
            tooltip: 'Log Out',
            icon: const Icon(Icons.logout, color: AppTheme.dangerRed),
            onPressed: () async {
              await auth.logout();
              if (context.mounted) {
                Navigator.of(context).pushAndRemoveUntil(
                  MaterialPageRoute(builder: (_) => const WelcomeScreen()),
                  (_) => false,
                );
              }
            },
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: cg.refreshAll,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            Card(
              child: ListTile(
                leading: const CircleAvatar(
                  backgroundColor: AppTheme.electricBlue,
                  child: Icon(Icons.medical_services_outlined),
                ),
                title: Text(auth.user?.fullName ?? 'Caregiver'),
                subtitle: Text(
                  '${cg.patients.length} connected patient(s) • ${cg.unreadCount} unread alert(s)',
                  style: const TextStyle(color: AppTheme.cyan),
                ),
              ),
            ),
            const SizedBox(height: 16),
            Text('Emergency & Patient Alerts', style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: 8),
            if (cg.notifications.isEmpty)
              const Card(
                child: Padding(
                  padding: EdgeInsets.all(16),
                  child: Text('No alerts yet.', style: TextStyle(color: AppTheme.mutedSlate)),
                ),
              )
            else
              ...cg.notifications.map((n) {
                final isUnread = n.status == 'unread';
                final color = n.severity == 'critical'
                    ? AppTheme.dangerRed
                    : n.severity == 'high'
                        ? AppTheme.warningAmber
                        : AppTheme.cyan;
                return Padding(
                  padding: const EdgeInsets.only(bottom: 8),
                  child: Card(
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(16),
                      side: BorderSide(color: isUnread ? color : AppTheme.borderNavy, width: isUnread ? 1.8 : 1),
                    ),
                    child: ListTile(
                      leading: Icon(
                        n.severity == 'critical' ? Icons.warning_amber_rounded : Icons.notifications,
                        color: color,
                      ),
                      title: Text('${n.patientName ?? 'Patient'}: ${n.message}'),
                      subtitle: Text(
                        '${n.intent.toUpperCase()} • ${n.severity.toUpperCase()} • ${n.status.toUpperCase()}',
                        style: TextStyle(fontSize: 12, color: isUnread ? color : AppTheme.mutedSlate),
                      ),
                      trailing: isUnread
                          ? FilledButton(
                              onPressed: () => cg.acknowledgeNotification(n.id),
                              child: const Text('Acknowledge'),
                            )
                          : const Icon(Icons.check_circle, color: AppTheme.successGreen),
                    ),
                  ),
                );
              }),
            const SizedBox(height: 18),
            Text('Connected Patients', style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: 8),
            if (cg.patients.isEmpty)
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    children: [
                      const Text('No patients linked yet.',
                          style: TextStyle(color: AppTheme.mutedSlate)),
                      const SizedBox(height: 10),
                      OutlinedButton.icon(
                        icon: const Icon(Icons.person_add),
                        label: const Text('Link Patient by Email'),
                        onPressed: _showLinkDialog,
                      ),
                    ],
                  ),
                ),
              )
            else
              ...cg.patients.map((p) {
                final pid = (p['id'] as num).toInt();
                final pname = p['full_name']?.toString() ?? 'Patient';
                final latest = p['latest_communication'] as Map<String, dynamic>?;
                final eegStatus = p['eeg_status'] as Map<String, dynamic>?;
                final eegOnline = eegStatus?['connected'] == true;
                return Padding(
                  padding: const EdgeInsets.only(bottom: 8),
                  child: Card(
                    child: ListTile(
                      onTap: () => _showPatientHistory(pid, pname),
                      leading: CircleAvatar(
                        backgroundColor: eegOnline
                            ? AppTheme.successGreen.withValues(alpha: 0.2)
                            : AppTheme.borderNavy,
                        child: Icon(
                          Icons.person,
                          color: eegOnline ? AppTheme.successGreen : AppTheme.mutedSlate,
                        ),
                      ),
                      title: Text(pname),
                      subtitle: Text(
                        '${eegOnline ? 'EEG Online' : 'EEG Offline'} • '
                        '${latest != null ? latest['sentence'] : 'No recent messages'}',
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(fontSize: 12, color: AppTheme.mutedSlate),
                      ),
                      trailing: const Icon(Icons.chevron_right),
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
