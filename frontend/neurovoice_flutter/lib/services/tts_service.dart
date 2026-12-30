import 'package:flutter/foundation.dart';
import 'package:flutter_tts/flutter_tts.dart';

import '../utils/intent_constants.dart';

/// Safe cross-platform wrapper around flutter_tts that gracefully handles
/// environments where native TTS plugins are unavailable (e.g., headless tests / Linux desktop).
class TtsService {
  FlutterTts? _tts;
  bool _initialized = false;
  List<Map<String, String>> _voices = const [];

  List<Map<String, String>> get availableVoices => _voices;

  Future<void> _ensureInit() async {
    if (_initialized) return;
    _initialized = true;
    try {
      _tts = FlutterTts();
      final rawVoices = await _tts!.getVoices;
      if (rawVoices is List) {
        _voices = rawVoices
            .whereType<Map>()
            .map((v) => {
                  'name': v['name']?.toString() ?? 'default',
                  'locale': v['locale']?.toString() ?? 'en-US',
                })
            .take(30)
            .toList();
      }
    } catch (e) {
      debugPrint('TTS initialization unavailable in this environment: $e');
      _tts = null;
    }
  }

  Future<bool> speak({
    required String text,
    String language = 'en',
    double rate = 0.5,
    double pitch = 1.0,
    double volume = 1.0,
    String voiceName = 'default',
  }) async {
    await _ensureInit();
    if (_tts == null) return false;
    try {
      await _tts!.stop();
      await _tts!.setLanguage(IntentConstants.ttsLocaleFor(language));
      await _tts!.setSpeechRate(rate.clamp(0.1, 1.5));
      await _tts!.setPitch(pitch.clamp(0.5, 2.0));
      await _tts!.setVolume(volume.clamp(0.0, 1.0));
      if (voiceName != 'default') {
        final match = _voices.where((v) => v['name'] == voiceName).toList();
        if (match.isNotEmpty) {
          await _tts!.setVoice(match.first);
        }
      }
      await _tts!.speak(text);
      return true;
    } catch (e) {
      debugPrint('TTS speak error: $e');
      return false;
    }
  }

  Future<void> stop() async {
    try {
      await _tts?.stop();
    } catch (_) {}
  }

  Future<List<Map<String, String>>> loadVoices() async {
    await _ensureInit();
    return _voices;
  }
}
