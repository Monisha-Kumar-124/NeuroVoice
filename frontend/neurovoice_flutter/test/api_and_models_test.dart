import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'package:neurovoice_flutter/config/api_config.dart';
import 'package:neurovoice_flutter/models/neurovoice_models.dart';
import 'package:neurovoice_flutter/services/api_client.dart';
import 'package:neurovoice_flutter/utils/intent_constants.dart';

void main() {
  group('ApiConfig & ApiClient', () {
    test('resolveBaseUrl trims trailing slash and preserves override', () {
      expect(ApiConfig.resolveBaseUrl('http://192.168.1.50:5000/'), 'http://192.168.1.50:5000');
      expect(ApiConfig.resolveBaseUrl(''), ApiConfig.defaultBaseUrl);
    });

    test('ApiClient decodes UTF-8 Tamil/Hindi responses and sends Bearer header', () async {
      String? capturedAuth;
      final mockHttp = MockClient((req) async {
        capturedAuth = req.headers['Authorization'];
        final body = jsonEncode({
          'success': true,
          'data': {
            'sentence': 'எனக்கு தாகமாக உள்ளது. தயவுசெய்து தண்ணீர் கொடுங்கள்.',
          },
        });
        return http.Response.bytes(utf8.encode(body), 200,
            headers: {'content-type': 'application/json; charset=utf-8'});
      });

      final client = ApiClient(baseUrl: 'http://127.0.0.1:5000', client: mockHttp);
      client.setToken('jwt-test-token');
      final res = await client.get('/api/communication/translations');

      expect(capturedAuth, 'Bearer jwt-test-token');
      expect(res['data']['sentence'], contains('தாகமாக'));
    });

    test('ApiClient throws ApiException on 403', () async {
      final mockHttp = MockClient((req) async {
        return http.Response(
          jsonEncode({'success': false, 'error': 'Access denied.'}),
          403,
          headers: {'content-type': 'application/json'},
        );
      });
      final client = ApiClient(baseUrl: 'http://127.0.0.1:5000', client: mockHttp);
      await expectLater(
        () => client.get('/api/caregiver/patients'),
        throwsA(isA<ApiException>().having((e) => e.statusCode, 'statusCode', 403)),
      );
    });
  });

  group('Models & IntentConstants', () {
    test('IntentConstants maps legacy hunger alias to food', () {
      expect(IntentConstants.byKey('hunger').key, 'food');
      expect(IntentConstants.all.length, 8);
    });

    test('CommunicationRecord parses API JSON accurately', () {
      final rec = CommunicationRecord.fromJson({
        'id': 7,
        'patient_id': 2,
        'intent': 'emergency',
        'sentence': 'This is an emergency. Please help me immediately.',
        'language': 'en',
        'confidence': 0.91,
        'source': 'simulated_prediction',
        'is_simulated': true,
        'status': 'pending_confirmation',
        'priority': 'critical',
        'caregiver_notified': false,
      });
      expect(rec.id, 7);
      expect(rec.intent, 'emergency');
      expect(rec.isSimulated, isTrue);
      expect(rec.caregiverNotified, isFalse);
    });
  });
}
