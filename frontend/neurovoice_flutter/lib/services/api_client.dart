import 'dart:convert';
import 'package:http/http.dart' as http;

import '../config/api_config.dart';

class ApiException implements Exception {
  final int statusCode;
  final String message;
  final dynamic details;

  const ApiException({
    required this.statusCode,
    required this.message,
    this.details,
  });

  @override
  String toString() => message;
}

/// REST API client for the NeuroVoice Flask backend.
class ApiClient {
  String _baseUrl;
  String? _token;
  final http.Client _http;

  ApiClient({String? baseUrl, http.Client? client})
      : _baseUrl = ApiConfig.resolveBaseUrl(baseUrl),
        _http = client ?? http.Client();

  String get baseUrl => _baseUrl;
  String? get token => _token;

  void setBaseUrl(String url) {
    _baseUrl = ApiConfig.resolveBaseUrl(url);
  }

  void setToken(String? token) {
    _token = token;
  }

  Uri _uri(String path, [Map<String, String>? query]) {
    final normalizedPath = path.startsWith('/') ? path : '/$path';
    final uri = Uri.parse('$_baseUrl$normalizedPath');
    return query == null || query.isEmpty ? uri : uri.replace(queryParameters: query);
  }

  Map<String, String> _headers() {
    final headers = <String, String>{
      'Content-Type': 'application/json; charset=utf-8',
      'Accept': 'application/json',
    };
    if (_token != null && _token!.isNotEmpty) {
      headers['Authorization'] = 'Bearer $_token';
    }
    return headers;
  }

  Map<String, dynamic> _decode(http.Response response) {
    Map<String, dynamic> body;
    try {
      final decoded = jsonDecode(utf8.decode(response.bodyBytes));
      body = decoded is Map<String, dynamic> ? decoded : {'data': decoded};
    } catch (_) {
      throw ApiException(
        statusCode: response.statusCode,
        message: 'Unexpected response from server (${response.statusCode}).',
      );
    }

    if (response.statusCode >= 200 && response.statusCode < 300) {
      return body;
    }

    throw ApiException(
      statusCode: response.statusCode,
      message: body['error']?.toString() ?? body['message']?.toString() ?? 'Request failed.',
      details: body['details'],
    );
  }

  Future<Map<String, dynamic>> get(String path, {Map<String, String>? query}) async {
    try {
      final resp = await _http
          .get(_uri(path, query), headers: _headers())
          .timeout(const Duration(seconds: 15));
      return _decode(resp);
    } on ApiException {
      rethrow;
    } catch (e) {
      throw ApiException(
        statusCode: 0,
        message: 'Cannot reach NeuroVoice backend at $_baseUrl. Check server status and URL.',
        details: e.toString(),
      );
    }
  }

  Future<Map<String, dynamic>> post(String path, {Map<String, dynamic>? body}) async {
    try {
      final resp = await _http
          .post(
            _uri(path),
            headers: _headers(),
            body: jsonEncode(body ?? <String, dynamic>{}),
          )
          .timeout(const Duration(seconds: 20));
      return _decode(resp);
    } on ApiException {
      rethrow;
    } catch (e) {
      throw ApiException(
        statusCode: 0,
        message: 'Cannot reach NeuroVoice backend at $_baseUrl. Check server status and URL.',
        details: e.toString(),
      );
    }
  }

  Future<Map<String, dynamic>> put(String path, {Map<String, dynamic>? body}) async {
    try {
      final resp = await _http
          .put(
            _uri(path),
            headers: _headers(),
            body: jsonEncode(body ?? <String, dynamic>{}),
          )
          .timeout(const Duration(seconds: 15));
      return _decode(resp);
    } on ApiException {
      rethrow;
    } catch (e) {
      throw ApiException(
        statusCode: 0,
        message: 'Cannot reach NeuroVoice backend at $_baseUrl. Check server status and URL.',
        details: e.toString(),
      );
    }
  }
}
