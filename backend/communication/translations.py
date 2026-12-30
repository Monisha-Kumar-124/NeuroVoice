"""Centralized UTF-8 multilingual intent-to-sentence dictionary (English, Tamil, Hindi)."""

from __future__ import annotations

SUPPORTED_LANGUAGES: dict[str, dict[str, str]] = {
    "en": {"name": "English", "native_name": "English", "tts_locale": "en-US"},
    "ta": {"name": "Tamil", "native_name": "தமிழ்", "tts_locale": "ta-IN"},
    "hi": {"name": "Hindi", "native_name": "हिन्दी", "tts_locale": "hi-IN"},
}

TRANSLATIONS: dict[str, dict[str, str]] = {
    "en": {
        "yes": "Yes.",
        "no": "No.",
        "thirst": "I am thirsty. Please give me some water.",
        "food": "I am hungry. I need food.",
        "restroom": "I need to use the restroom.",
        "pain": "I am experiencing pain. Please help me.",
        "help": "I need assistance.",
        "emergency": "This is an emergency. Please help me immediately.",
        "uncertain": "Signal uncertain. Please repeat or confirm your intent.",
    },
    "ta": {
        "yes": "ஆம்.",
        "no": "இல்லை.",
        "thirst": "எனக்கு தாகமாக உள்ளது. தயவுசெய்து தண்ணீர் கொடுங்கள்.",
        "food": "எனக்கு பசிக்கிறது. எனக்கு உணவு வேண்டும்.",
        "restroom": "எனக்கு கழிவறை செல்ல வேண்டும்.",
        "pain": "எனக்கு வலி ஏற்படுகிறது. தயவுசெய்து உதவுங்கள்.",
        "help": "எனக்கு உதவி தேவை.",
        "emergency": "இது அவசர நிலை. தயவுசெய்து உடனடியாக உதவுங்கள்.",
        "uncertain": "சிக்னல் தெளிவாக இல்லை. தயவுசெய்து மீண்டும் முயற்சிக்கவும் அல்லது உறுதிப்படுத்தவும்.",
    },
    "hi": {
        "yes": "हाँ।",
        "no": "नहीं।",
        "thirst": "मुझे प्यास लगी है। कृपया मुझे पानी दीजिए।",
        "food": "मुझे भूख लगी है। मुझे खाना चाहिए।",
        "restroom": "मुझे शौचालय जाना है।",
        "pain": "मुझे दर्द हो रहा है। कृपया मेरी मदद कीजिए।",
        "help": "मुझे सहायता की आवश्यकता है।",
        "emergency": "यह आपात स्थिति है। कृपया तुरंत मेरी मदद कीजिए।",
        "uncertain": "सिग्नल स्पष्ट नहीं है। कृपया दोहराएँ या अपनी बात की पुष्टि करें।",
    },
}

INTENT_LABELS: dict[str, dict[str, str]] = {
    "en": {
        "yes": "YES",
        "no": "NO",
        "thirst": "THIRST",
        "food": "FOOD",
        "restroom": "RESTROOM",
        "pain": "PAIN",
        "help": "HELP",
        "emergency": "EMERGENCY",
    },
    "ta": {
        "yes": "ஆம்",
        "no": "இல்லை",
        "thirst": "தாகம்",
        "food": "உணவு",
        "restroom": "கழிவறை",
        "pain": "வலி",
        "help": "உதவி",
        "emergency": "அவசரம்",
    },
    "hi": {
        "yes": "हाँ",
        "no": "नहीं",
        "thirst": "प्यास",
        "food": "भोजन",
        "restroom": "शौचालय",
        "pain": "दर्द",
        "help": "मदद",
        "emergency": "आपातकाल",
    },
}
