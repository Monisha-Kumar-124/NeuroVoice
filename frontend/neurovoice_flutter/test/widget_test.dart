import 'dart:convert';
import 'package:material_ui/material_ui.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:neurovoice_flutter/app.dart';
import 'package:neurovoice_flutter/screens/bedside_communication_screen.dart';
import 'package:neurovoice_flutter/screens/caregiver_dashboard_screen.dart';
import 'package:neurovoice_flutter/screens/login_screen.dart';
import 'package:neurovoice_flutter/screens/thought_to_speech_screen.dart';
import 'package:neurovoice_flutter/screens/welcome_screen.dart';
import 'package:neurovoice_flutter/services/api_client.dart';
import 'package:neurovoice_flutter/services/tts_service.dart';

class _NoOpTtsService extends TtsService {
  @override
  Future<bool> speak({
    required String text,
    String language = 'en',
    double rate = 0.5,
    double pitch = 1.0,
    double volume = 1.0,
    String voiceName = 'default',
  }) async =>
      true;

  @override
  Future<List<Map<String, String>>> loadVoices() async => const [];
}

void main() {
  setUp(() {
    SharedPreferences.setMockInitialValues({});
  });

  testWidgets('WelcomeScreen highlights Bedside Pairing and navigates to Patient Manual Login',
      (tester) async {
    await tester.pumpWidget(
      NeuroVoiceApp(
        ttsOverride: _NoOpTtsService(),
        homeOverride: const WelcomeScreen(),
      ),
    );
    await tester.pump();

    expect(find.text('NeuroVoice'), findsOneWidget);
    expect(find.text('Giving Thoughts a Voice.'), findsOneWidget);
    expect(find.text('Pair Patient Bedside Device'), findsOneWidget);
    expect(find.text('Caregiver Login'), findsOneWidget);
    expect(find.text('Patient Setup / Manual Login'), findsOneWidget);

    // Open Bedside Pairing dialog
    await tester.tap(find.text('Pair Patient Bedside Device'));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 350));
    expect(find.text('6-Digit Caregiver Pairing Code'), findsOneWidget);
    await tester.tap(find.text('Cancel'));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 350));

    // Navigate to Patient Setup / Manual Login
    final manualLogin = find.text('Patient Setup / Manual Login');
    await tester.ensureVisible(manualLogin);
    await tester.pump();
    await tester.tap(manualLogin);
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 400));

    expect(find.byType(LoginScreen), findsOneWidget);
    expect(find.text('Patient Sign In'), findsOneWidget);
  });

  testWidgets('BedsideCommunicationScreen renders hands-free UI and Caregiver Unlock dialog',
      (tester) async {
    final mockHttp = MockClient((req) async {
      if (req.url.path == '/api/eeg/connect') {
        return http.Response(
          jsonEncode({
            'success': true,
            'data': {
              'connected': true,
              'device_type': 'simulated',
              'display_name': 'Simulated EEG',
              'is_simulated': true,
              'channels': ['FP1', 'FP2'],
              'sampling_rate': 256.0,
            }
          }),
          200,
        );
      }
      return http.Response(jsonEncode({'success': true, 'data': {'sentences': {}}}), 200);
    });

    await tester.binding.setSurfaceSize(const Size(900, 1400));
    addTearDown(() => tester.binding.setSurfaceSize(null));

    await tester.pumpWidget(
      NeuroVoiceApp(
        apiClientOverride: ApiClient(baseUrl: 'http://127.0.0.1:5000', client: mockHttp),
        ttsOverride: _NoOpTtsService(),
        homeOverride: const BedsideCommunicationScreen(autoStartLoop: false),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.textContaining('HANDS-FREE BEDSIDE MODE'), findsOneWidget);
    expect(find.textContaining('SIMULATED EEG MODE'), findsOneWidget);
    for (final label in ['YES', 'NO', 'THIRST', 'FOOD', 'RESTROOM', 'PAIN', 'HELP', 'EMERGENCY']) {
      expect(find.text(label), findsOneWidget);
    }

    await tester.tap(find.byTooltip('Caregiver Unlock'));
    await tester.pumpAndSettle();
    expect(find.text('Caregiver Unlock'), findsOneWidget);
    expect(find.text('Caregiver Exit PIN'), findsOneWidget);
  });

  testWidgets('ThoughtToSpeechScreen renders all 8 intent cards and simulated disclaimer',
      (tester) async {
    final mockHttp = MockClient((req) async {
      if (req.url.path == '/api/communication/translations') {
        return http.Response(
          jsonEncode({
            'success': true,
            'data': {
              'sentences': {
                'en': {'emergency': 'This is an emergency. Please help me immediately.'}
              }
            }
          }),
          200,
        );
      }
      if (req.url.path == '/api/communication/generate') {
        return http.Response(
          jsonEncode({
            'success': true,
            'data': {
              'communication': {
                'id': 1,
                'patient_id': 1,
                'intent': 'emergency',
                'sentence': 'This is an emergency. Please help me immediately.',
                'language': 'en',
                'confidence': 1.0,
                'source': 'manual_assist',
                'is_simulated': false,
                'status': 'pending_confirmation',
                'priority': 'critical',
                'caregiver_notified': false,
              },
              'caregiver_alerts_sent': 0,
            }
          }),
          201,
        );
      }
      return http.Response(jsonEncode({'success': true, 'data': {}}), 200);
    });

    await tester.binding.setSurfaceSize(const Size(900, 1400));
    addTearDown(() => tester.binding.setSurfaceSize(null));

    await tester.pumpWidget(
      NeuroVoiceApp(
        apiClientOverride: ApiClient(baseUrl: 'http://127.0.0.1:5000', client: mockHttp),
        ttsOverride: _NoOpTtsService(),
        homeOverride: const ThoughtToSpeechScreen(),
      ),
    );
    await tester.pumpAndSettle();

    for (final label in ['YES', 'NO', 'THIRST', 'FOOD', 'RESTROOM', 'PAIN', 'HELP', 'EMERGENCY']) {
      expect(find.text(label), findsOneWidget);
    }
    expect(find.textContaining('SIMULATED EEG MODE'), findsOneWidget);

    // Tapping EMERGENCY opens explicit confirmation dialog instead of auto-sending
    await tester.tap(find.text('EMERGENCY'));
    await tester.pumpAndSettle();
    expect(find.text('Confirm EMERGENCY Alert'), findsOneWidget);
    expect(find.text('Confirm & Speak'), findsOneWidget);
  });

  testWidgets('CaregiverDashboardScreen renders alerts and acknowledges notification',
      (tester) async {
    bool acknowledged = false;
    final mockHttp = MockClient((req) async {
      if (req.url.path == '/api/caregiver/patients') {
        return http.Response(
          jsonEncode({
            'success': true,
            'data': {
              'patients': [
                {
                  'id': 1,
                  'full_name': 'Aarav Kumar',
                  'eeg_status': {'connected': true},
                  'latest_communication': {'sentence': 'I am thirsty.'},
                }
              ],
            }
          }),
          200,
        );
      }
      if (req.url.path == '/api/caregiver/notifications') {
        return http.Response(
          jsonEncode({
            'success': true,
            'data': {
              'unread_count': acknowledged ? 0 : 1,
              'notifications': [
                {
                  'id': 42,
                  'communication_id': 9,
                  'patient_id': 1,
                  'patient_name': 'Aarav Kumar',
                  'intent': 'emergency',
                  'severity': 'critical',
                  'message': 'This is an emergency.',
                  'confidence': 0.92,
                  'is_simulated': true,
                  'status': acknowledged ? 'acknowledged' : 'unread',
                }
              ],
            }
          }),
          200,
        );
      }
      if (req.url.path == '/api/caregiver/notifications/42/acknowledge') {
        acknowledged = true;
        return http.Response(jsonEncode({'success': true, 'data': {}}), 200);
      }
      return http.Response(jsonEncode({'success': true, 'data': {}}), 200);
    });

    await tester.pumpWidget(
      NeuroVoiceApp(
        apiClientOverride: ApiClient(baseUrl: 'http://127.0.0.1:5000', client: mockHttp),
        ttsOverride: _NoOpTtsService(),
        homeOverride: const CaregiverDashboardScreen(),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Aarav Kumar'), findsOneWidget);
    expect(find.text('Acknowledge'), findsOneWidget);

    await tester.tap(find.text('Acknowledge'));
    await tester.pumpAndSettle();

    expect(acknowledged, isTrue);
    expect(find.text('Acknowledge'), findsNothing);
  });
}
