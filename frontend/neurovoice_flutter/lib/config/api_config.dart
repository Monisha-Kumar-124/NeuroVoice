import 'package:flutter/foundation.dart';

/// Backend API URL resolver supporting:
/// - Build-time override: `--dart-define=API_BASE_URL=http://192.168.1.10:5000`
/// - Runtime user override saved in SharedPreferences (e.g. physical Android LAN IP)
/// - Android emulator default: `http://10.0.2.2:5000`
/// - Windows / Linux / macOS / Web default: `http://127.0.0.1:5000`
class ApiConfig {
  static const String _envBaseUrl = String.fromEnvironment('API_BASE_URL');

  static String get defaultBaseUrl {
    if (_envBaseUrl.trim().isNotEmpty) {
      return _normalize(_envBaseUrl);
    }
    if (kIsWeb) {
      final host = Uri.base.host.toLowerCase();
      if (host.isNotEmpty && host != 'localhost' && host != '127.0.0.1') {
        return _normalize(Uri.base.origin);
      }
      return 'http://127.0.0.1:5000';
    }
    switch (defaultTargetPlatform) {
      case TargetPlatform.android:
        return 'http://10.0.2.2:5000';
      case TargetPlatform.windows:
      case TargetPlatform.linux:
      case TargetPlatform.macOS:
      case TargetPlatform.iOS:
      case TargetPlatform.fuchsia:
        return 'http://127.0.0.1:5000';
    }
  }

  static String _normalize(String url) {
    final trimmed = url.trim();
    return trimmed.endsWith('/') ? trimmed.substring(0, trimmed.length - 1) : trimmed;
  }

  static String resolveBaseUrl(String? overrideUrl) {
    if (overrideUrl != null && overrideUrl.trim().isNotEmpty) {
      return _normalize(overrideUrl);
    }
    return defaultBaseUrl;
  }
}
