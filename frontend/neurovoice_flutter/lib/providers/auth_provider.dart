import 'package:flutter/foundation.dart';

import '../models/neurovoice_models.dart';
import '../services/api_client.dart';
import '../services/storage_service.dart';

class AuthProvider extends ChangeNotifier {
  final ApiClient apiClient;
  final StorageService storage;

  AppUser? _user;
  PatientProfile? _patientProfile;
  Map<String, dynamic>? _caregiverProfile;
  UserSettingsModel _settings = const UserSettingsModel();
  bool _isBedsideMode = false;
  String? _bedsideDeviceLabel;
  bool _isLoading = false;
  bool _initialized = false;
  String? _error;

  AuthProvider({required this.apiClient, required this.storage});

  AppUser? get user => _user;
  PatientProfile? get patientProfile => _patientProfile;
  Map<String, dynamic>? get caregiverProfile => _caregiverProfile;
  UserSettingsModel get settings => _settings;
  bool get isBedsideMode => _isBedsideMode;
  String? get bedsideDeviceLabel => _bedsideDeviceLabel;
  bool get isAuthenticated => _user != null && apiClient.token != null;
  bool get isLoading => _isLoading;
  bool get initialized => _initialized;
  String? get error => _error;
  String get baseUrl => apiClient.baseUrl;

  Future<void> initialize() async {
    final savedUrl = await storage.getBaseUrlOverride();
    if (savedUrl != null && savedUrl.isNotEmpty) {
      apiClient.setBaseUrl(savedUrl);
    }
    final token = await storage.getToken();
    if (token != null && token.isNotEmpty) {
      apiClient.setToken(token);
      _isBedsideMode = await storage.getBedsideMode();
      _bedsideDeviceLabel = await storage.getBedsideDeviceLabel();
      try {
        await refreshMe();
      } catch (_) {
        _isBedsideMode = false;
        _bedsideDeviceLabel = null;
        await storage.clearSession();
        apiClient.setToken(null);
      }
    }
    _initialized = true;
    notifyListeners();
  }

  Future<void> updateBaseUrl(String newUrl) async {
    apiClient.setBaseUrl(newUrl);
    await storage.setBaseUrlOverride(apiClient.baseUrl);
    notifyListeners();
  }

  Future<bool> checkServerHealth() async {
    try {
      final resp = await apiClient.get('/api/health');
      return resp['success'] == true;
    } catch (_) {
      return false;
    }
  }

  Future<void> refreshMe() async {
    final resp = await apiClient.get('/api/auth/me');
    final data = resp['data'] as Map<String, dynamic>;
    _user = AppUser.fromJson(data['user'] as Map<String, dynamic>);
    final profile = data['profile'] as Map<String, dynamic>?;
    if (_user!.isPatient && profile != null) {
      _patientProfile = PatientProfile.fromJson(profile);
    } else if (_user!.isCaregiver) {
      _caregiverProfile = profile;
    }
    await fetchSettings();
    notifyListeners();
  }

  Future<bool> login(String email, String password) async {
    _isLoading = true;
    _error = null;
    notifyListeners();
    try {
      final resp = await apiClient.post('/api/auth/login', body: {
        'email': email.trim(),
        'password': password,
      });
      final data = resp['data'] as Map<String, dynamic>;
      final token = data['access_token'] as String;
      _user = AppUser.fromJson(data['user'] as Map<String, dynamic>);
      apiClient.setToken(token);
      await storage.saveSession(token, _user!.role);

      final profile = data['profile'] as Map<String, dynamic>?;
      if (_user!.isPatient && profile != null) {
        _patientProfile = PatientProfile.fromJson(profile);
      } else {
        _caregiverProfile = profile;
      }
      await fetchSettings();
      return true;
    } catch (e) {
      _error = e.toString();
      return false;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<bool> register({
    required String fullName,
    required String email,
    required String password,
    required String role,
    String? phone,
    String preferredLanguage = 'en',
  }) async {
    _isLoading = true;
    _error = null;
    notifyListeners();
    try {
      final resp = await apiClient.post('/api/auth/register', body: {
        'full_name': fullName.trim(),
        'email': email.trim(),
        'password': password,
        'role': role,
        'phone': phone?.trim(),
        'preferred_language': preferredLanguage,
      });
      final data = resp['data'] as Map<String, dynamic>;
      final token = data['access_token'] as String;
      _user = AppUser.fromJson(data['user'] as Map<String, dynamic>);
      apiClient.setToken(token);
      await storage.saveSession(token, _user!.role);

      final profile = data['profile'] as Map<String, dynamic>?;
      if (_user!.isPatient && profile != null) {
        _patientProfile = PatientProfile.fromJson(profile);
      } else {
        _caregiverProfile = profile;
      }
      await fetchSettings();
      return true;
    } catch (e) {
      _error = e.toString();
      return false;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<void> logout() async {
    try {
      if (apiClient.token != null) {
        await apiClient.post('/api/auth/logout');
      }
    } catch (_) {}
    _user = null;
    _patientProfile = null;
    _caregiverProfile = null;
    _isBedsideMode = false;
    _bedsideDeviceLabel = null;
    apiClient.setToken(null);
    await storage.clearSession();
    notifyListeners();
  }

  Future<bool> pairBedsideDevice(String code, {String? deviceLabel}) async {
    _isLoading = true;
    _error = null;
    notifyListeners();
    try {
      final resp = await apiClient.post('/api/auth/pair-bedside', body: {
        'code': code.trim(),
        if (deviceLabel != null && deviceLabel.trim().isNotEmpty)
          'device_label': deviceLabel.trim(),
      });
      final data = resp['data'] as Map<String, dynamic>;
      final token = data['access_token'] as String;
      _user = AppUser.fromJson(data['user'] as Map<String, dynamic>);
      _caregiverProfile = null;
      _isBedsideMode = true;
      _bedsideDeviceLabel = data['device_label']?.toString();
      apiClient.setToken(token);
      await storage.saveSession(
        token,
        _user!.role,
        bedsideMode: true,
        deviceLabel: _bedsideDeviceLabel,
      );
      final profile = data['profile'] as Map<String, dynamic>?;
      if (profile != null) {
        _patientProfile = PatientProfile.fromJson(profile);
      }
      await fetchSettings();
      return true;
    } catch (e) {
      _error = e.toString();
      return false;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<bool> launchBedsideForPatient(
    int patientId, {
    String exitPin = '1234',
    String? deviceLabel,
  }) async {
    _isLoading = true;
    _error = null;
    notifyListeners();
    try {
      final resp = await apiClient.post(
        '/api/caregiver/patients/$patientId/launch-bedside',
        body: {
          'exit_pin': exitPin.trim(),
          if (deviceLabel != null && deviceLabel.trim().isNotEmpty)
            'device_label': deviceLabel.trim(),
        },
      );
      final data = resp['data'] as Map<String, dynamic>;
      final token = data['access_token'] as String;
      _user = AppUser.fromJson(data['user'] as Map<String, dynamic>);
      _caregiverProfile = null;
      _isBedsideMode = true;
      _bedsideDeviceLabel = data['device_label']?.toString();
      apiClient.setToken(token);
      await storage.saveSession(
        token,
        _user!.role,
        bedsideMode: true,
        deviceLabel: _bedsideDeviceLabel,
      );
      final profile = data['profile'] as Map<String, dynamic>?;
      if (profile != null) {
        _patientProfile = PatientProfile.fromJson(profile);
      }
      await fetchSettings();
      return true;
    } catch (e) {
      _error = e.toString();
      return false;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<bool> verifyBedsidePin(String pin) async {
    _error = null;
    try {
      final resp = await apiClient.post('/api/auth/verify-bedside-pin', body: {
        'pin': pin.trim(),
      });
      return resp['data']?['verified'] == true;
    } catch (e) {
      _error = e.toString();
      notifyListeners();
      return false;
    }
  }

  Future<void> clearBedsideFlag() async {
    _isBedsideMode = false;
    await storage.setBedsideMode(false);
    notifyListeners();
  }

  Future<void> fetchSettings() async {
    if (apiClient.token == null) return;
    try {
      final resp = await apiClient.get('/api/settings');
      _settings = UserSettingsModel.fromJson(resp['data'] as Map<String, dynamic>);
      notifyListeners();
    } catch (_) {}
  }

  Future<bool> saveSettings(Map<String, dynamic> updates) async {
    _error = null;
    try {
      final resp = await apiClient.put('/api/settings', body: updates);
      _settings = UserSettingsModel.fromJson(resp['data'] as Map<String, dynamic>);
      if (_patientProfile != null && updates.containsKey('language')) {
        await refreshMe();
      }
      notifyListeners();
      return true;
    } catch (e) {
      _error = e.toString();
      notifyListeners();
      return false;
    }
  }

  Future<bool> updatePatientProfile(Map<String, dynamic> updates) async {
    _error = null;
    try {
      final resp = await apiClient.put('/api/patient/profile', body: updates);
      _patientProfile = PatientProfile.fromJson(resp['data'] as Map<String, dynamic>);
      notifyListeners();
      return true;
    } catch (e) {
      _error = e.toString();
      notifyListeners();
      return false;
    }
  }

  Future<bool> linkCaregiver(String email) async {
    _error = null;
    try {
      await apiClient.post('/api/patient/caregivers/link', body: {
        'caregiver_email': email.trim(),
      });
      return true;
    } catch (e) {
      _error = e.toString();
      notifyListeners();
      return false;
    }
  }

  void clearError() {
    _error = null;
    notifyListeners();
  }
}
