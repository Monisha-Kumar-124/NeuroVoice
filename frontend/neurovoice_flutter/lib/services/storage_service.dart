import 'package:shared_preferences/shared_preferences.dart';

/// Persistent local key-value storage for JWT token, user role, bedside mode, and backend URL override.
class StorageService {
  static const String _tokenKey = 'nv_auth_token';
  static const String _roleKey = 'nv_user_role';
  static const String _bedsideModeKey = 'nv_bedside_mode';
  static const String _bedsideLabelKey = 'nv_bedside_device_label';
  static const String _baseUrlKey = 'nv_api_base_url';

  Future<String?> getToken() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getString(_tokenKey);
  }

  Future<void> saveSession(
    String token,
    String role, {
    bool bedsideMode = false,
    String? deviceLabel,
  }) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_tokenKey, token);
    await prefs.setString(_roleKey, role);
    await prefs.setBool(_bedsideModeKey, bedsideMode);
    if (deviceLabel != null && deviceLabel.trim().isNotEmpty) {
      await prefs.setString(_bedsideLabelKey, deviceLabel.trim());
    } else {
      await prefs.remove(_bedsideLabelKey);
    }
  }

  Future<bool> getBedsideMode() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getBool(_bedsideModeKey) ?? false;
  }

  Future<void> setBedsideMode(bool enabled) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setBool(_bedsideModeKey, enabled);
  }

  Future<String?> getBedsideDeviceLabel() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getString(_bedsideLabelKey);
  }

  Future<String?> getRole() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getString(_roleKey);
  }

  Future<void> clearSession() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove(_tokenKey);
    await prefs.remove(_roleKey);
    await prefs.remove(_bedsideModeKey);
    await prefs.remove(_bedsideLabelKey);
  }

  Future<String?> getBaseUrlOverride() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getString(_baseUrlKey);
  }

  Future<void> setBaseUrlOverride(String url) async {
    final prefs = await SharedPreferences.getInstance();
    if (url.trim().isEmpty) {
      await prefs.remove(_baseUrlKey);
    } else {
      await prefs.setString(_baseUrlKey, url.trim());
    }
  }
}
