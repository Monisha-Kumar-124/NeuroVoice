import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import '../providers/auth_provider.dart';
import '../theme/app_theme.dart';
import '../widgets/server_url_dialog.dart';
import 'welcome_screen.dart';

class PatientProfileScreen extends StatefulWidget {
  const PatientProfileScreen({super.key});

  @override
  State<PatientProfileScreen> createState() => _PatientProfileScreenState();
}

class _PatientProfileScreenState extends State<PatientProfileScreen> {
  final _nameCtrl = TextEditingController();
  final _phoneCtrl = TextEditingController();
  final _notesCtrl = TextEditingController();
  final _electrodeCtrl = TextEditingController();
  final _caregiverEmailCtrl = TextEditingController();

  @override
  void initState() {
    super.initState();
    final auth = context.read<AuthProvider>();
    _nameCtrl.text = auth.user?.fullName ?? '';
    _phoneCtrl.text = auth.user?.phone ?? '';
    _notesCtrl.text = auth.patientProfile?.conditionNotes ?? '';
    _electrodeCtrl.text = auth.patientProfile?.electrodeConfig ?? 'FP1,FP2,A1';
  }

  @override
  void dispose() {
    _nameCtrl.dispose();
    _phoneCtrl.dispose();
    _notesCtrl.dispose();
    _electrodeCtrl.dispose();
    _caregiverEmailCtrl.dispose();
    super.dispose();
  }

  Future<void> _saveProfile() async {
    final auth = context.read<AuthProvider>();
    final ok = await auth.updatePatientProfile({
      'full_name': _nameCtrl.text,
      'phone': _phoneCtrl.text,
      'condition_notes': _notesCtrl.text,
      'electrode_config': _electrodeCtrl.text,
    });
    if (mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(ok ? 'Profile updated.' : (auth.error ?? 'Update failed.'))),
      );
    }
  }

  Future<void> _linkCaregiver() async {
    if (_caregiverEmailCtrl.text.trim().isEmpty) return;
    final auth = context.read<AuthProvider>();
    final ok = await auth.linkCaregiver(_caregiverEmailCtrl.text);
    if (mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(ok ? 'Caregiver linked!' : (auth.error ?? 'Linking failed.'))),
      );
      if (ok) _caregiverEmailCtrl.clear();
    }
  }

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthProvider>();
    return Scaffold(
      appBar: AppBar(title: const Text('Patient Profile')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Text('Personal Information', style: Theme.of(context).textTheme.titleMedium),
                  const SizedBox(height: 12),
                  TextField(
                    controller: _nameCtrl,
                    decoration: const InputDecoration(labelText: 'Full Name'),
                  ),
                  const SizedBox(height: 10),
                  TextField(
                    controller: _phoneCtrl,
                    decoration: const InputDecoration(labelText: 'Phone Number'),
                  ),
                  const SizedBox(height: 10),
                  TextField(
                    controller: _electrodeCtrl,
                    decoration: const InputDecoration(labelText: 'Electrode Configuration'),
                  ),
                  const SizedBox(height: 10),
                  TextField(
                    controller: _notesCtrl,
                    maxLines: 3,
                    decoration: const InputDecoration(labelText: 'Communication / Condition Notes'),
                  ),
                  const SizedBox(height: 14),
                  ElevatedButton(onPressed: _saveProfile, child: const Text('Save Profile')),
                ],
              ),
            ),
          ),
          const SizedBox(height: 14),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Text('Link Caregiver', style: Theme.of(context).textTheme.titleMedium),
                  const SizedBox(height: 8),
                  TextField(
                    controller: _caregiverEmailCtrl,
                    decoration: const InputDecoration(
                      labelText: 'Caregiver Email',
                      hintText: 'caregiver@neurovoice.demo',
                    ),
                  ),
                  const SizedBox(height: 10),
                  OutlinedButton.icon(
                    icon: const Icon(Icons.link),
                    label: const Text('Link Caregiver Account'),
                    onPressed: _linkCaregiver,
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 14),
          Card(
            child: ListTile(
              leading: const Icon(Icons.dns_outlined, color: AppTheme.cyan),
              title: const Text('Backend Server URL'),
              subtitle: Text(auth.baseUrl, style: const TextStyle(color: AppTheme.mutedSlate)),
              onTap: () => showServerUrlDialog(context),
            ),
          ),
          const SizedBox(height: 18),
          OutlinedButton.icon(
            icon: const Icon(Icons.logout, color: AppTheme.dangerRed),
            label: const Text('Log Out', style: TextStyle(color: AppTheme.dangerRed)),
            style: OutlinedButton.styleFrom(
              side: const BorderSide(color: AppTheme.dangerRed),
            ),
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
    );
  }
}
