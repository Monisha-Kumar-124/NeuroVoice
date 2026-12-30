/// Typed data models matching the NeuroVoice Flask REST API responses.
class AppUser {
  final int id;
  final String email;
  final String fullName;
  final String role;
  final String? phone;

  const AppUser({
    required this.id,
    required this.email,
    required this.fullName,
    required this.role,
    this.phone,
  });

  factory AppUser.fromJson(Map<String, dynamic> json) => AppUser(
        id: (json['id'] as num?)?.toInt() ?? 0,
        email: json['email']?.toString() ?? '',
        fullName: json['full_name']?.toString() ?? '',
        role: json['role']?.toString() ?? 'patient',
        phone: json['phone']?.toString(),
      );

  bool get isPatient => role == 'patient';
  bool get isCaregiver => role == 'caregiver';
}

class PatientProfile {
  final int id;
  final int userId;
  final String? fullName;
  final String? email;
  final String? phone;
  final String? conditionNotes;
  final String preferredLanguage;
  final String preferredDeviceType;
  final String electrodeConfig;
  final String? emergencyContactName;
  final String? emergencyContactPhone;
  final bool isCalibrated;
  final String? lastIntent;
  final String? lastCommunicationAt;
  final double neuroplasticityProgress;

  const PatientProfile({
    required this.id,
    required this.userId,
    this.fullName,
    this.email,
    this.phone,
    this.conditionNotes,
    this.preferredLanguage = 'en',
    this.preferredDeviceType = 'simulated',
    this.electrodeConfig = 'FP1,FP2,A1',
    this.emergencyContactName,
    this.emergencyContactPhone,
    this.isCalibrated = false,
    this.lastIntent,
    this.lastCommunicationAt,
    this.neuroplasticityProgress = 0.0,
  });

  factory PatientProfile.fromJson(Map<String, dynamic> json) => PatientProfile(
        id: (json['id'] as num?)?.toInt() ?? 0,
        userId: (json['user_id'] as num?)?.toInt() ?? 0,
        fullName: json['full_name']?.toString(),
        email: json['email']?.toString(),
        phone: json['phone']?.toString(),
        conditionNotes: json['condition_notes']?.toString(),
        preferredLanguage: json['preferred_language']?.toString() ?? 'en',
        preferredDeviceType: json['preferred_device_type']?.toString() ?? 'simulated',
        electrodeConfig: json['electrode_config']?.toString() ?? 'FP1,FP2,A1',
        emergencyContactName: json['emergency_contact_name']?.toString(),
        emergencyContactPhone: json['emergency_contact_phone']?.toString(),
        isCalibrated: json['is_calibrated'] == true,
        lastIntent: json['last_intent']?.toString(),
        lastCommunicationAt: json['last_communication_at']?.toString(),
        neuroplasticityProgress: (json['neuroplasticity_progress'] as num?)?.toDouble() ?? 0.0,
      );
}

class EegStatus {
  final bool connected;
  final String? deviceType;
  final String? displayName;
  final bool isSimulated;
  final List<String> channels;
  final double? samplingRate;
  final int? sessionId;
  final Map<String, dynamic>? signalQuality;

  const EegStatus({
    this.connected = false,
    this.deviceType,
    this.displayName,
    this.isSimulated = false,
    this.channels = const [],
    this.samplingRate,
    this.sessionId,
    this.signalQuality,
  });

  factory EegStatus.fromJson(Map<String, dynamic> json) => EegStatus(
        connected: json['connected'] == true,
        deviceType: json['device_type']?.toString(),
        displayName: json['display_name']?.toString(),
        isSimulated: json['is_simulated'] == true,
        channels: (json['channels'] as List?)?.map((e) => e.toString()).toList() ?? const [],
        samplingRate: (json['sampling_rate'] as num?)?.toDouble(),
        sessionId: (json['session_id'] as num?)?.toInt(),
        signalQuality: json['signal_quality'] is Map<String, dynamic>
            ? json['signal_quality'] as Map<String, dynamic>
            : null,
      );
}

class CommunicationRecord {
  final int id;
  final int patientId;
  final String? patientName;
  final String intent;
  final String? topCandidateIntent;
  final String sentence;
  final String language;
  final double confidence;
  final double? signalQuality;
  final String source;
  final bool isSimulated;
  final String status;
  final String priority;
  final bool caregiverNotified;
  final Map<String, dynamic>? neuroplasticityFeedback;
  final String? createdAt;

  const CommunicationRecord({
    required this.id,
    required this.patientId,
    this.patientName,
    required this.intent,
    this.topCandidateIntent,
    required this.sentence,
    required this.language,
    required this.confidence,
    this.signalQuality,
    required this.source,
    required this.isSimulated,
    required this.status,
    required this.priority,
    required this.caregiverNotified,
    this.neuroplasticityFeedback,
    this.createdAt,
  });

  factory CommunicationRecord.fromJson(Map<String, dynamic> json) => CommunicationRecord(
        id: (json['id'] as num?)?.toInt() ?? 0,
        patientId: (json['patient_id'] as num?)?.toInt() ?? 0,
        patientName: json['patient_name']?.toString(),
        intent: json['intent']?.toString() ?? 'uncertain',
        topCandidateIntent: json['top_candidate_intent']?.toString(),
        sentence: json['sentence']?.toString() ?? '',
        language: json['language']?.toString() ?? 'en',
        confidence: (json['confidence'] as num?)?.toDouble() ?? 0.0,
        signalQuality: (json['signal_quality'] as num?)?.toDouble(),
        source: json['source']?.toString() ?? 'manual_assist',
        isSimulated: json['is_simulated'] == true,
        status: json['status']?.toString() ?? 'pending_confirmation',
        priority: json['priority']?.toString() ?? 'normal',
        caregiverNotified: json['caregiver_notified'] == true,
        neuroplasticityFeedback: json['neuroplasticity_feedback'] is Map<String, dynamic>
            ? json['neuroplasticity_feedback'] as Map<String, dynamic>
            : null,
        createdAt: json['created_at']?.toString(),
      );
}

class CaregiverNotificationItem {
  final int id;
  final int communicationId;
  final int patientId;
  final String? patientName;
  final String intent;
  final String severity;
  final String message;
  final double confidence;
  final bool isSimulated;
  final String status;
  final String? createdAt;

  const CaregiverNotificationItem({
    required this.id,
    required this.communicationId,
    required this.patientId,
    this.patientName,
    required this.intent,
    required this.severity,
    required this.message,
    required this.confidence,
    required this.isSimulated,
    required this.status,
    this.createdAt,
  });

  factory CaregiverNotificationItem.fromJson(Map<String, dynamic> json) =>
      CaregiverNotificationItem(
        id: (json['id'] as num?)?.toInt() ?? 0,
        communicationId: (json['communication_id'] as num?)?.toInt() ?? 0,
        patientId: (json['patient_id'] as num?)?.toInt() ?? 0,
        patientName: json['patient_name']?.toString(),
        intent: json['intent']?.toString() ?? '',
        severity: json['severity']?.toString() ?? 'normal',
        message: json['message']?.toString() ?? '',
        confidence: (json['confidence'] as num?)?.toDouble() ?? 0.0,
        isSimulated: json['is_simulated'] == true,
        status: json['status']?.toString() ?? 'unread',
        createdAt: json['created_at']?.toString(),
      );
}

class UserSettingsModel {
  final String language;
  final double confidenceThreshold;
  final double emergencyThreshold;
  final bool requireConfirmation;
  final String ttsVoice;
  final double ttsRate;
  final double ttsPitch;
  final double ttsVolume;
  final bool voiceCloningEnabled;
  final bool voiceCloningConsent;
  final bool neuroplasticityVisual;
  final bool neuroplasticityAudio;
  final bool neuroplasticityVibration;
  final double notchFrequency;

  const UserSettingsModel({
    this.language = 'en',
    this.confidenceThreshold = 0.65,
    this.emergencyThreshold = 0.80,
    this.requireConfirmation = true,
    this.ttsVoice = 'default',
    this.ttsRate = 0.5,
    this.ttsPitch = 1.0,
    this.ttsVolume = 1.0,
    this.voiceCloningEnabled = false,
    this.voiceCloningConsent = false,
    this.neuroplasticityVisual = true,
    this.neuroplasticityAudio = true,
    this.neuroplasticityVibration = false,
    this.notchFrequency = 50.0,
  });

  factory UserSettingsModel.fromJson(Map<String, dynamic> json) => UserSettingsModel(
        language: json['language']?.toString() ?? 'en',
        confidenceThreshold: (json['confidence_threshold'] as num?)?.toDouble() ?? 0.65,
        emergencyThreshold: (json['emergency_threshold'] as num?)?.toDouble() ?? 0.80,
        requireConfirmation: json['require_confirmation'] != false,
        ttsVoice: json['tts_voice']?.toString() ?? 'default',
        ttsRate: (json['tts_rate'] as num?)?.toDouble() ?? 0.5,
        ttsPitch: (json['tts_pitch'] as num?)?.toDouble() ?? 1.0,
        ttsVolume: (json['tts_volume'] as num?)?.toDouble() ?? 1.0,
        voiceCloningEnabled: json['voice_cloning_enabled'] == true,
        voiceCloningConsent: json['voice_cloning_consent'] == true,
        neuroplasticityVisual: json['neuroplasticity_visual'] != false,
        neuroplasticityAudio: json['neuroplasticity_audio'] != false,
        neuroplasticityVibration: json['neuroplasticity_vibration'] == true,
        notchFrequency: (json['notch_frequency'] as num?)?.toDouble() ?? 50.0,
      );

  Map<String, dynamic> toJson() => {
        'language': language,
        'confidence_threshold': confidenceThreshold,
        'emergency_threshold': emergencyThreshold,
        'require_confirmation': requireConfirmation,
        'tts_voice': ttsVoice,
        'tts_rate': ttsRate,
        'tts_pitch': ttsPitch,
        'tts_volume': ttsVolume,
        'voice_cloning_enabled': voiceCloningEnabled,
        'voice_cloning_consent': voiceCloningConsent,
        'neuroplasticity_visual': neuroplasticityVisual,
        'neuroplasticity_audio': neuroplasticityAudio,
        'neuroplasticity_vibration': neuroplasticityVibration,
        'notch_frequency': notchFrequency,
      };
}
