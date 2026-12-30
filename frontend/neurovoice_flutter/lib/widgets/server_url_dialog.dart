import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import '../config/api_config.dart';
import '../providers/auth_provider.dart';
import '../theme/app_theme.dart';

/// Dialog allowing users on Android emulator, physical phone, or desktop to configure the Flask URL.
Future<void> showServerUrlDialog(BuildContext context) async {
  final auth = context.read<AuthProvider>();
  final controller = TextEditingController(text: auth.baseUrl);
  String? statusText;
  bool checking = false;

  await showDialog<void>(
    context: context,
    builder: (ctx) => StatefulBuilder(
      builder: (ctx, setState) => AlertDialog(
        backgroundColor: AppTheme.surfaceNavy,
        title: const Text('Backend Server URL'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Default:\n• Android Emulator: http://10.0.2.2:5000\n• Windows / Linux / Web: http://127.0.0.1:5000\n• Physical Phone: http://<PC-LAN-IP>:5000',
              style: TextStyle(fontSize: 12, color: AppTheme.mutedSlate),
            ),
            const SizedBox(height: 12),
            TextField(
              controller: controller,
              decoration: const InputDecoration(
                labelText: 'Flask API URL',
                hintText: 'http://192.168.1.10:5000',
              ),
            ),
            if (statusText != null) ...[
              const SizedBox(height: 10),
              Text(
                statusText!,
                style: TextStyle(
                  fontSize: 12,
                  color: statusText!.startsWith('Connected')
                      ? AppTheme.successGreen
                      : AppTheme.dangerRed,
                ),
              ),
            ],
          ],
        ),
        actions: [
          TextButton(
            onPressed: () {
              controller.text = ApiConfig.defaultBaseUrl;
            },
            child: const Text('Reset Default'),
          ),
          TextButton(
            onPressed: checking
                ? null
                : () async {
                    setState(() {
                      checking = true;
                      statusText = null;
                    });
                    await auth.updateBaseUrl(controller.text);
                    final healthy = await auth.checkServerHealth();
                    setState(() {
                      checking = false;
                      statusText = healthy
                          ? 'Connected to NeuroVoice API!'
                          : 'Could not reach server. Ensure Flask is running.';
                    });
                  },
            child: Text(checking ? 'Checking...' : 'Test'),
          ),
          ElevatedButton(
            onPressed: () async {
              await auth.updateBaseUrl(controller.text);
              if (ctx.mounted) Navigator.of(ctx).pop();
            },
            child: const Text('Save'),
          ),
        ],
      ),
    ),
  );
  controller.dispose();
}
