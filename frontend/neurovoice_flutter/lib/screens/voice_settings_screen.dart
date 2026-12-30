import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import '../providers/auth_provider.dart';
import '../services/tts_service.dart';
import '../theme/app_theme.dart';
import '../utils/intent_constants.dart';

class VoiceSettingsScreen extends StatefulWidget {
  const VoiceSettingsScreen({super.key});

  @override
  State<VoiceSettingsScreen> createState() => _VoiceSettingsScreenState();
}

class _VoiceSettingsScreenState extends State<VoiceSettingsScreen> {
  final TtsService _tts = TtsService();
  late String _language;
  late double _rate;
  late double _pitch;
  late double _volume;
  late String _voice;
  late bool _requireConfirmation;
  late bool _visualFb;
  late bool _audioFb;
  late bool _vibrationFb;
  late bool _consent;
  late bool _cloningEnabled;
  List<Map<String, String>> _voices = const [];

  @override
  void initState() {
    super.initState();
    final s = context.read<AuthProvider>().settings;
    _language = s.language;
    _rate = s.ttsRate;
    _pitch = s.ttsPitch;
    _volume = s.ttsVolume;
    _voice = s.ttsVoice;
    _requireConfirmation = s.requireConfirmation;
    _visualFb = s.neuroplasticityVisual;
    _audioFb = s.neuroplasticityAudio;
    _vibrationFb = s.neuroplasticityVibration;
    _consent = s.voiceCloningConsent;
    _cloningEnabled = s.voiceCloningEnabled;
    _loadVoices();
  }

  Future<void> _loadVoices() async {
    final loaded = await _tts.loadVoices();
    if (mounted) setState(() => _voices = loaded);
  }

  Future<void> _requestConsentDialog() async {
    final granted = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: AppTheme.surfaceNavy,
        title: const Text('Personalized Voice Consent'),
        content: const Text(
          'Voice personalization is strictly optional and requires explicit consent.\n\n'
          'By granting consent, you confirm that any uploaded voice recordings belong '
          'to you (or someone who has granted documented legal permission). NeuroVoice '
          'never clones another person’s voice without permission and always provides '
          'standard Text-to-Speech as an offline fallback.',
        ),
        actions: [
          TextButton(onPressed: () => Navigator.of(ctx).pop(false), child: const Text('Decline')),
          ElevatedButton(
            onPressed: () => Navigator.of(ctx).pop(true),
            child: const Text('I Give Explicit Consent'),
          ),
        ],
      ),
    );
    if (granted == true) {
      setState(() {
        _consent = true;
        _cloningEnabled = true;
      });
    }
  }

  Future<void> _save() async {
    final auth = context.read<AuthProvider>();
    final ok = await auth.saveSettings({
      'language': _language,
      'tts_rate': _rate,
      'tts_pitch': _pitch,
      'tts_volume': _volume,
      'tts_voice': _voice,
      'require_confirmation': _requireConfirmation,
      'neuroplasticity_visual': _visualFb,
      'neuroplasticity_audio': _audioFb,
      'neuroplasticity_vibration': _vibrationFb,
      'voice_cloning_consent': _consent,
      'voice_cloning_enabled': _cloningEnabled && _consent,
    });
    if (mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(ok ? 'Voice & communication settings saved.' : (auth.error ?? 'Save failed.')),
        ),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final previewMap = {
      'en': 'Hello, this is your NeuroVoice speech preview.',
      'ta': 'வணக்கம், இது உங்கள் நியூரோவாய்ஸ் குரல் முன்னோட்டம்.',
      'hi': 'नमस्ते, यह आपकी न्यूरोवॉइस आवाज़ का पूर्वावलोकन है।',
    };

    return Scaffold(
      appBar: AppBar(title: const Text('Voice & Language')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Text('Language & Speech Output', style: Theme.of(context).textTheme.titleMedium),
                  const SizedBox(height: 12),
                  DropdownButtonFormField<String>(
                    initialValue: _language,
                    decoration: const InputDecoration(labelText: 'Communication Language'),
                    items: IntentConstants.languageNames.entries
                        .map((e) => DropdownMenuItem(value: e.key, child: Text(e.value)))
                        .toList(),
                    onChanged: (v) {
                      if (v != null) setState(() => _language = v);
                    },
                  ),
                  const SizedBox(height: 12),
                  DropdownButtonFormField<String>(
                    initialValue: _voices.any((v) => v['name'] == _voice) ? _voice : 'default',
                    decoration: const InputDecoration(labelText: 'TTS Voice'),
                    items: [
                      const DropdownMenuItem(value: 'default', child: Text('System Default Voice')),
                      ..._voices.map((v) => DropdownMenuItem(
                            value: v['name'],
                            child: Text('${v['name']} (${v['locale']})'),
                          )),
                    ],
                    onChanged: (v) {
                      if (v != null) setState(() => _voice = v);
                    },
                  ),
                  const SizedBox(height: 12),
                  Text('Speech Rate: ${_rate.toStringAsFixed(2)}'),
                  Slider(
                    value: _rate.clamp(0.1, 1.5),
                    min: 0.1,
                    max: 1.5,
                    onChanged: (v) => setState(() => _rate = v),
                  ),
                  Text('Pitch: ${_pitch.toStringAsFixed(2)}'),
                  Slider(
                    value: _pitch.clamp(0.5, 2.0),
                    min: 0.5,
                    max: 2.0,
                    onChanged: (v) => setState(() => _pitch = v),
                  ),
                  Text('Volume: ${(_volume * 100).toStringAsFixed(0)}%'),
                  Slider(
                    value: _volume.clamp(0.0, 1.0),
                    min: 0.0,
                    max: 1.0,
                    onChanged: (v) => setState(() => _volume = v),
                  ),
                  const SizedBox(height: 6),
                  OutlinedButton.icon(
                    icon: const Icon(Icons.play_arrow),
                    label: const Text('Preview Voice'),
                    onPressed: () => _tts.speak(
                      text: previewMap[_language] ?? previewMap['en']!,
                      language: _language,
                      rate: _rate,
                      pitch: _pitch,
                      volume: _volume,
                      voiceName: _voice,
                    ),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 14),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text('Personalized Voice Cloning (Optional)',
                      style: Theme.of(context).textTheme.titleMedium),
                  const SizedBox(height: 6),
                  const Text(
                    'Requires explicit informed consent. Standard TTS is always used when no authorized external provider is configured.',
                    style: TextStyle(fontSize: 12, color: AppTheme.mutedSlate),
                  ),
                  SwitchListTile(
                    contentPadding: EdgeInsets.zero,
                    title: const Text('Enable Personalized Voice'),
                    subtitle: Text(_consent ? 'Consent granted' : 'Consent not granted'),
                    value: _cloningEnabled,
                    onChanged: (val) {
                      if (val && !_consent) {
                        _requestConsentDialog();
                      } else {
                        setState(() => _cloningEnabled = val);
                      }
                    },
                  ),
                  if (_consent)
                    TextButton(
                      onPressed: () => setState(() {
                        _consent = false;
                        _cloningEnabled = false;
                      }),
                      child: const Text('Revoke Consent', style: TextStyle(color: AppTheme.dangerRed)),
                    ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 14),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text('Safety & Neuroplasticity Feedback',
                      style: Theme.of(context).textTheme.titleMedium),
                  SwitchListTile(
                    contentPadding: EdgeInsets.zero,
                    title: const Text('Require Confirmation Before Speaking'),
                    subtitle: const Text('Reduces accidental communication alerts'),
                    value: _requireConfirmation,
                    onChanged: (v) => setState(() => _requireConfirmation = v),
                  ),
                  SwitchListTile(
                    contentPadding: EdgeInsets.zero,
                    title: const Text('Visual Feedback'),
                    value: _visualFb,
                    onChanged: (v) => setState(() => _visualFb = v),
                  ),
                  SwitchListTile(
                    contentPadding: EdgeInsets.zero,
                    title: const Text('Audio Tone Feedback'),
                    value: _audioFb,
                    onChanged: (v) => setState(() => _audioFb = v),
                  ),
                  SwitchListTile(
                    contentPadding: EdgeInsets.zero,
                    title: const Text('Vibration Feedback'),
                    value: _vibrationFb,
                    onChanged: (v) => setState(() => _vibrationFb = v),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 16),
          ElevatedButton.icon(
            icon: const Icon(Icons.save_outlined),
            label: const Text('Save Settings'),
            onPressed: _save,
          ),
        ],
      ),
    );
  }
}
