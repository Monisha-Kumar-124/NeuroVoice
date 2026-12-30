import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import 'providers/auth_provider.dart';
import 'providers/caregiver_provider.dart';
import 'providers/communication_provider.dart';
import 'providers/eeg_provider.dart';
import 'screens/splash_screen.dart';
import 'services/api_client.dart';
import 'services/storage_service.dart';
import 'services/tts_service.dart';
import 'theme/app_theme.dart';

class NeuroVoiceApp extends StatelessWidget {
  final ApiClient? apiClientOverride;
  final StorageService? storageOverride;
  final TtsService? ttsOverride;
  final Widget? homeOverride;

  const NeuroVoiceApp({
    super.key,
    this.apiClientOverride,
    this.storageOverride,
    this.ttsOverride,
    this.homeOverride,
  });

  @override
  Widget build(BuildContext context) {
    final apiClient = apiClientOverride ?? ApiClient();
    final storage = storageOverride ?? StorageService();
    final tts = ttsOverride ?? TtsService();

    return MultiProvider(
      providers: [
        ChangeNotifierProvider(
          create: (_) => AuthProvider(apiClient: apiClient, storage: storage),
        ),
        ChangeNotifierProvider(
          create: (_) => EegProvider(apiClient: apiClient),
        ),
        ChangeNotifierProvider(
          create: (_) => CommunicationProvider(apiClient: apiClient, tts: tts),
        ),
        ChangeNotifierProvider(
          create: (_) => CaregiverProvider(apiClient: apiClient),
        ),
      ],
      child: MaterialApp(
        title: 'NeuroVoice',
        debugShowCheckedModeBanner: false,
        theme: AppTheme.darkTheme,
        home: homeOverride ?? const SplashScreen(),
      ),
    );
  }
}
