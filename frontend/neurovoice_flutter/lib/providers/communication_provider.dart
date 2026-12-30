import 'package:flutter/foundation.dart';

import '../models/neurovoice_models.dart';
import '../services/api_client.dart';
import '../services/tts_service.dart';

class CommunicationProvider extends ChangeNotifier {
  final ApiClient apiClient;
  final TtsService tts;

  List<CommunicationRecord> _history = const [];
  Map<String, dynamic>? _lastPrediction;
  CommunicationRecord? _lastCommunication;
  Map<String, dynamic>? _lastFeedback;
  Map<String, dynamic>? _dashboard;
  Map<String, Map<String, String>> _translations = const {};
  bool _isBusy = false;
  String? _error;

  CommunicationProvider({required this.apiClient, required this.tts});

  List<CommunicationRecord> get history => _history;
  Map<String, dynamic>? get lastPrediction => _lastPrediction;
  CommunicationRecord? get lastCommunication => _lastCommunication;
  Map<String, dynamic>? get lastFeedback => _lastFeedback;
  Map<String, dynamic>? get dashboard => _dashboard;
  bool get isBusy => _isBusy;
  String? get error => _error;

  String localizedSentence(String intent, String lang) {
    final norm = intent == 'hunger' ? 'food' : intent;
    return _translations[lang]?[norm] ?? _translations['en']?[norm] ?? norm;
  }

  Future<void> loadTranslations() async {
    try {
      final resp = await apiClient.get('/api/communication/translations');
      final raw = resp['data']['sentences'] as Map<String, dynamic>? ?? {};
      _translations = raw.map((lang, val) {
        final inner = (val as Map<String, dynamic>).map((k, v) => MapEntry(k, v.toString()));
        return MapEntry(lang, inner);
      });
      notifyListeners();
    } catch (_) {}
  }

  Future<void> fetchDashboard() async {
    try {
      final resp = await apiClient.get('/api/patient/dashboard');
      _dashboard = resp['data'] as Map<String, dynamic>;
      final recent = (_dashboard?['recent_communications'] as List?) ?? [];
      if (recent.isNotEmpty) {
        _lastCommunication = CommunicationRecord.fromJson(recent.first as Map<String, dynamic>);
      }
      notifyListeners();
    } catch (e) {
      _error = e.toString();
      notifyListeners();
    }
  }

  Future<void> fetchHistory({
    String? search,
    String? intent,
    DateTime? dateFrom,
    DateTime? dateTo,
  }) async {
    try {
      final query = <String, String>{};
      if (search != null && search.trim().isNotEmpty) query['search'] = search.trim();
      if (intent != null && intent.isNotEmpty) query['intent'] = intent;
      if (dateFrom != null) {
        query['date_from'] = DateTime.utc(
          dateFrom.year,
          dateFrom.month,
          dateFrom.day,
        ).toIso8601String();
      }
      if (dateTo != null) {
        query['date_to'] = DateTime.utc(
          dateTo.year,
          dateTo.month,
          dateTo.day,
          23,
          59,
          59,
        ).toIso8601String();
      }
      final resp = await apiClient.get('/api/communication/history', query: query);
      final list = (resp['data']['history'] as List?) ?? [];
      _history = list.map((e) => CommunicationRecord.fromJson(e as Map<String, dynamic>)).toList();
      notifyListeners();
    } catch (e) {
      _error = e.toString();
      notifyListeners();
    }
  }

  Future<Map<String, dynamic>?> predictFromEeg({
    required String language,
    double? confidenceThreshold,
    double? emergencyThreshold,
    String? intentHint,
  }) async {
    _isBusy = true;
    _error = null;
    notifyListeners();
    try {
      final resp = await apiClient.post('/api/predict', body: {
        'lang': language,
        'confidence_threshold': ?confidenceThreshold,
        'emergency_threshold': ?emergencyThreshold,
        'intent_hint': ?intentHint,
      });
      final d = resp['data'] as Map<String, dynamic>;
      _lastPrediction = d;
      _lastCommunication = CommunicationRecord.fromJson(d['communication'] as Map<String, dynamic>);
      _lastFeedback = d['neuroplasticity_feedback'] as Map<String, dynamic>?;
      return d;
    } catch (e) {
      _error = e.toString();
      return null;
    } finally {
      _isBusy = false;
      notifyListeners();
    }
  }

  Future<CommunicationRecord?> generateManualIntent({
    required String intent,
    required String language,
    required bool confirmed,
    required UserSettingsModel settings,
  }) async {
    _isBusy = true;
    _error = null;
    notifyListeners();
    try {
      final resp = await apiClient.post('/api/communication/generate', body: {
        'intent': intent,
        'lang': language,
        'confirmed': confirmed,
        'is_simulated': false,
      });
      final d = resp['data'] as Map<String, dynamic>;
      final rec = CommunicationRecord.fromJson(d['communication'] as Map<String, dynamic>);
      _lastCommunication = rec;
      _lastPrediction = {
        'predicted_intent': rec.intent,
        'top_candidate': rec.intent,
        'confidence': rec.confidence,
        'sentence': rec.sentence,
        'is_uncertain': false,
        'requires_confirmation': rec.status == 'pending_confirmation',
        'caregiver_alerts_sent': d['caregiver_alerts_sent'] ?? 0,
      };
      if (rec.status == 'confirmed') {
        await speak(rec.sentence, language: language, settings: settings);
      }
      return rec;
    } catch (e) {
      _error = e.toString();
      return null;
    } finally {
      _isBusy = false;
      notifyListeners();
    }
  }

  Future<CommunicationRecord?> confirmCommunication({
    required int commId,
    required UserSettingsModel settings,
    String action = 'confirm',
    String? overrideIntent,
  }) async {
    _isBusy = true;
    _error = null;
    notifyListeners();
    try {
      final resp = await apiClient.post('/api/communication/$commId/confirm', body: {
        'action': action,
        'intent': ?overrideIntent,
      });
      final d = resp['data'] as Map<String, dynamic>;
      final rec = CommunicationRecord.fromJson(d['communication'] as Map<String, dynamic>);
      _lastCommunication = rec;
      if (_lastPrediction != null) {
        _lastPrediction = {
          ..._lastPrediction!,
          'predicted_intent': rec.intent,
          'sentence': rec.sentence,
          'caregiver_alerts_sent': d['caregiver_alerts_sent'] ?? 0,
        };
      }
      if (action == 'confirm') {
        await speak(rec.sentence, language: rec.language, settings: settings);
      }
      await fetchHistory();
      return rec;
    } catch (e) {
      _error = e.toString();
      return null;
    } finally {
      _isBusy = false;
      notifyListeners();
    }
  }

  Future<void> speak(
    String text, {
    required String language,
    required UserSettingsModel settings,
  }) async {
    await tts.speak(
      text: text,
      language: language,
      rate: settings.ttsRate,
      pitch: settings.ttsPitch,
      volume: settings.ttsVolume,
      voiceName: settings.ttsVoice,
    );
  }
}
