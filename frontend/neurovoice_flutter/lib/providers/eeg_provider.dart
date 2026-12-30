import 'dart:async';
import 'package:flutter/foundation.dart';

import '../models/neurovoice_models.dart';
import '../services/api_client.dart';

class EegProvider extends ChangeNotifier {
  final ApiClient apiClient;

  EegStatus _status = const EegStatus();
  List<Map<String, dynamic>> _supportedDevices = const [];
  List<List<double>> _waveform = const [];
  Map<String, dynamic> _features = const {};
  Map<String, dynamic> _featureMeta = const {};
  Map<String, dynamic>? _signalQuality;
  bool _isMonitoring = false;
  bool _isBusy = false;
  String? _error;
  Timer? _streamTimer;

  // Calibration state
  Map<String, dynamic>? _calibrationSession;
  Map<String, dynamic>? _activeModel;
  Map<String, dynamic>? _demoEvaluation;

  EegProvider({required this.apiClient});

  EegStatus get status => _status;
  List<Map<String, dynamic>> get supportedDevices => _supportedDevices;
  List<List<double>> get waveform => _waveform;
  Map<String, dynamic> get features => _features;
  Map<String, dynamic> get featureMeta => _featureMeta;
  Map<String, dynamic>? get signalQuality => _signalQuality;
  bool get isMonitoring => _isMonitoring;
  bool get isBusy => _isBusy;
  String? get error => _error;
  Map<String, dynamic>? get calibrationSession => _calibrationSession;
  Map<String, dynamic>? get activeModel => _activeModel;
  Map<String, dynamic>? get demoEvaluation => _demoEvaluation;

  Future<void> loadDevicesAndStatus() async {
    try {
      final devResp = await apiClient.get('/api/eeg/devices');
      final list = (devResp['data']['devices'] as List?) ?? [];
      _supportedDevices = list.cast<Map<String, dynamic>>();
      final stResp = await apiClient.get('/api/eeg/status');
      _status = EegStatus.fromJson(stResp['data'] as Map<String, dynamic>);
      notifyListeners();
    } catch (e) {
      _error = e.toString();
      notifyListeners();
    }
  }

  Future<bool> connectDevice({
    String deviceType = 'simulated',
    String? port,
    double? samplingRate,
  }) async {
    _isBusy = true;
    _error = null;
    notifyListeners();
    try {
      final resp = await apiClient.post('/api/eeg/connect', body: {
        'device_type': deviceType,
        if (port != null && port.trim().isNotEmpty) 'port': port.trim(),
        'sampling_rate': ?samplingRate,
      });
      _status = EegStatus.fromJson(resp['data'] as Map<String, dynamic>);
      return true;
    } catch (e) {
      _error = e.toString();
      return false;
    } finally {
      _isBusy = false;
      notifyListeners();
    }
  }

  Future<void> disconnectDevice() async {
    stopMonitoring();
    _isBusy = true;
    _error = null;
    notifyListeners();
    try {
      final resp = await apiClient.post('/api/eeg/disconnect');
      _status = EegStatus.fromJson(resp['data'] as Map<String, dynamic>);
      _waveform = const [];
    } catch (e) {
      _error = e.toString();
    } finally {
      _isBusy = false;
      notifyListeners();
    }
  }

  Future<bool> fetchSingleWindow({String? intentHint}) async {
    try {
      final resp = await apiClient.post('/api/eeg/stream', body: {
        'duration_sec': 1.0,
        'intent_hint': ?intentHint,
      });
      final d = resp['data'] as Map<String, dynamic>;
      final rawWave = (d['waveform'] as List?) ?? [];
      _waveform = rawWave
          .map((ch) => (ch as List).map((v) => (v as num).toDouble()).toList())
          .toList();
      _features = (d['features'] as Map<String, dynamic>?) ?? const {};
      _featureMeta = (d['feature_metadata'] as Map<String, dynamic>?) ?? const {};
      _signalQuality = d['signal_quality'] as Map<String, dynamic>?;
      _error = null;
      notifyListeners();
      return true;
    } catch (e) {
      _error = e.toString();
      notifyListeners();
      return false;
    }
  }

  void startMonitoring() {
    if (_isMonitoring) return;
    _isMonitoring = true;
    notifyListeners();
    fetchSingleWindow();
    _streamTimer = Timer.periodic(const Duration(milliseconds: 1400), (_) {
      if (_isMonitoring && _status.connected) {
        fetchSingleWindow();
      }
    });
  }

  void stopMonitoring() {
    _streamTimer?.cancel();
    _streamTimer = null;
    if (_isMonitoring) {
      _isMonitoring = false;
      notifyListeners();
    }
  }

  Future<void> fetchCalibrationStatus() async {
    try {
      final resp = await apiClient.get('/api/calibration/status');
      final d = resp['data'] as Map<String, dynamic>;
      _calibrationSession = d['latest_session'] as Map<String, dynamic>?;
      _activeModel = d['active_model'] as Map<String, dynamic>?;
      _demoEvaluation = d['demo_evaluation'] as Map<String, dynamic>?;
      notifyListeners();
    } catch (e) {
      _error = e.toString();
      notifyListeners();
    }
  }

  Future<bool> startCalibration({
    required List<String> targetIntents,
    int samplesPerIntent = 5,
  }) async {
    _isBusy = true;
    _error = null;
    notifyListeners();
    try {
      final resp = await apiClient.post('/api/calibration/start', body: {
        'target_intents': targetIntents,
        'samples_per_intent_target': samplesPerIntent,
      });
      _calibrationSession = resp['data'] as Map<String, dynamic>;
      return true;
    } catch (e) {
      _error = e.toString();
      return false;
    } finally {
      _isBusy = false;
      notifyListeners();
    }
  }

  Future<bool> recordCalibrationSample(String intent, {String? trialGroup}) async {
    _isBusy = true;
    _error = null;
    notifyListeners();
    try {
      final resp = await apiClient.post('/api/calibration/sample', body: {
        'intent': intent,
        if (_calibrationSession != null) 'calibration_session_id': _calibrationSession!['id'],
        'trial_group': ?trialGroup,
        'duration_sec': 1.0,
      });
      final d = resp['data'] as Map<String, dynamic>;
      _calibrationSession = d['session'] as Map<String, dynamic>;
      return true;
    } catch (e) {
      _error = e.toString();
      return false;
    } finally {
      _isBusy = false;
      notifyListeners();
    }
  }

  Future<Map<String, dynamic>?> completeCalibration() async {
    _isBusy = true;
    _error = null;
    notifyListeners();
    try {
      final resp = await apiClient.post('/api/calibration/complete', body: {
        if (_calibrationSession != null) 'calibration_session_id': _calibrationSession!['id'],
      });
      final d = resp['data'] as Map<String, dynamic>;
      _calibrationSession = d['session'] as Map<String, dynamic>;
      await fetchCalibrationStatus();
      return d;
    } catch (e) {
      _error = e.toString();
      return null;
    } finally {
      _isBusy = false;
      notifyListeners();
    }
  }

  @override
  void dispose() {
    stopMonitoring();
    super.dispose();
  }
}
