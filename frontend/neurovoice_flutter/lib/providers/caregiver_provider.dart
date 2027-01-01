import 'package:flutter/foundation.dart';

import '../models/neurovoice_models.dart';
import '../services/api_client.dart';

class CaregiverProvider extends ChangeNotifier {
  final ApiClient apiClient;

  List<Map<String, dynamic>> _patients = const [];
  List<CaregiverNotificationItem> _notifications = const [];
  List<CommunicationRecord> _selectedPatientHistory = const [];
  int _unreadCount = 0;
  bool _isBusy = false;
  String? _error;

  CaregiverProvider({required this.apiClient});

  List<Map<String, dynamic>> get patients => _patients;
  List<CaregiverNotificationItem> get notifications => _notifications;
  List<CommunicationRecord> get selectedPatientHistory => _selectedPatientHistory;
  int get unreadCount => _unreadCount;
  bool get isBusy => _isBusy;
  String? get error => _error;

  Future<void> refreshAll() async {
    _isBusy = true;
    _error = null;
    notifyListeners();
    try {
      final pResp = await apiClient.get('/api/caregiver/patients');
      _patients = ((pResp['data']['patients'] as List?) ?? []).cast<Map<String, dynamic>>();

      final nResp = await apiClient.get('/api/caregiver/notifications');
      final nData = nResp['data'] as Map<String, dynamic>;
      _unreadCount = (nData['unread_count'] as num?)?.toInt() ?? 0;
      _notifications = ((nData['notifications'] as List?) ?? [])
          .map((e) => CaregiverNotificationItem.fromJson(e as Map<String, dynamic>))
          .toList();
    } catch (e) {
      _error = e.toString();
    } finally {
      _isBusy = false;
      notifyListeners();
    }
  }

  Future<bool> linkPatientByEmail(String email) async {
    _error = null;
    try {
      await apiClient.post('/api/caregiver/patients/link', body: {
        'patient_email': email.trim(),
      });
      await refreshAll();
      return true;
    } catch (e) {
      _error = e.toString();
      notifyListeners();
      return false;
    }
  }

  Future<void> acknowledgeNotification(int notifId) async {
    try {
      await apiClient.put('/api/caregiver/notifications/$notifId/acknowledge');
      await refreshAll();
    } catch (e) {
      _error = e.toString();
      notifyListeners();
    }
  }

  Future<void> fetchPatientHistory(int patientId) async {
    try {
      final resp = await apiClient.get('/api/caregiver/patients/$patientId/history');
      final list = (resp['data']['history'] as List?) ?? [];
      _selectedPatientHistory = list
          .map((e) => CommunicationRecord.fromJson(e as Map<String, dynamic>))
          .toList();
      notifyListeners();
    } catch (e) {
      _error = e.toString();
      notifyListeners();
    }
  }

  Future<Map<String, bool>> fetchNotificationPrefs() async {
    final defaults = <String, bool>{
      'notify_on_emergency': true,
      'notify_on_pain': true,
      'notify_on_help': true,
      'notify_on_all_intents': false,
    };
    try {
      final resp = await apiClient.get('/api/settings');
      final raw = resp['data']?['caregiver_notifications'];
      if (raw is Map<String, dynamic>) {
        return {
          'notify_on_emergency': raw['notify_on_emergency'] != false,
          'notify_on_pain': raw['notify_on_pain'] != false,
          'notify_on_help': raw['notify_on_help'] != false,
          'notify_on_all_intents': raw['notify_on_all_intents'] == true,
        };
      }
    } catch (e) {
      _error = e.toString();
      notifyListeners();
    }
    return defaults;
  }

  Future<bool> updateNotificationPrefs(Map<String, bool> prefs) async {
    _error = null;
    try {
      await apiClient.put('/api/settings', body: {
        'caregiver_notifications': prefs,
      });
      return true;
    } catch (e) {
      _error = e.toString();
      notifyListeners();
      return false;
    }
  }

  Future<Map<String, dynamic>?> generatePairingCode(
    int patientId, {
    String exitPin = '1234',
    String? deviceLabel,
  }) async {
    _error = null;
    try {
      final resp = await apiClient.post(
        '/api/caregiver/patients/$patientId/pairing-code',
        body: {
          'exit_pin': exitPin.trim(),
          if (deviceLabel != null && deviceLabel.trim().isNotEmpty)
            'device_label': deviceLabel.trim(),
        },
      );
      return resp['data'] as Map<String, dynamic>?;
    } catch (e) {
      _error = e.toString();
      notifyListeners();
      return null;
    }
  }
}
