"""Voice synthesis engine with standard TTS metadata and consent-gated voice cloning interface."""

from __future__ import annotations

from abc import ABC, abstractmethod

from communication.translations import SUPPORTED_LANGUAGES


class ConsentRequiredError(PermissionError):
    """Raised when personalized voice cloning is requested without explicit user consent."""


class BaseVoiceCloningProvider(ABC):
    """Abstract interface for authorized, consent-based personalized voice providers."""

    provider_name: str = "none"

    @abstractmethod
    def is_configured(self) -> bool:
        """Return True if credentials/endpoints are configured."""

    @abstractmethod
    def synthesize(self, text: str, language: str, voice_profile_id: str | None = None) -> dict:
        """Generate personalized audio metadata/payload."""


class NullVoiceCloningProvider(BaseVoiceCloningProvider):
    """Default safe provider when no external voice cloning API is configured."""

    provider_name = "none"

    def is_configured(self) -> bool:
        return False

    def synthesize(self, text: str, language: str, voice_profile_id: str | None = None) -> dict:
        raise RuntimeError("No external voice cloning provider is configured; using standard TTS.")


class VoiceSynthesisEngine:
    """Prepares speech synthesis instructions with local pyttsx3 fallback and consent gate."""

    def __init__(self, cloning_provider: BaseVoiceCloningProvider | None = None) -> None:
        self.cloning_provider = cloning_provider or NullVoiceCloningProvider()

    @staticmethod
    def local_pyttsx3_available() -> bool:
        try:
            import pyttsx3  # type: ignore  # noqa: F401

            return True
        except ImportError:
            return False

    def synthesize(
        self,
        text: str,
        language: str = "en",
        rate: float = 0.5,
        pitch: float = 1.0,
        volume: float = 1.0,
        voice_name: str = "default",
        use_voice_cloning: bool = False,
        consent_granted: bool = False,
        speak_on_server: bool = False,
    ) -> dict:
        lang = language if language in SUPPORTED_LANGUAGES else "en"
        tts_locale = SUPPORTED_LANGUAGES[lang]["tts_locale"]
        rate = max(0.1, min(2.0, float(rate)))
        pitch = max(0.5, min(2.0, float(pitch)))
        volume = max(0.0, min(1.0, float(volume)))

        # Strictly enforce explicit consent before any voice cloning attempt
        if use_voice_cloning and not consent_granted:
            raise ConsentRequiredError(
                "Explicit informed consent is required before using personalized voice cloning. "
                "You must authorize use of your own voice recordings."
            )

        mode = "standard_tts"
        provider_used = "client_flutter_tts"
        fallback_reason: str | None = None

        if use_voice_cloning and consent_granted:
            if self.cloning_provider.is_configured():
                try:
                    result = self.cloning_provider.synthesize(text=text, language=lang)
                    return {
                        "mode": "personalized_voice",
                        "provider": self.cloning_provider.provider_name,
                        "text": text,
                        "language": lang,
                        "tts_locale": tts_locale,
                        "audio": result,
                        "fallback_used": False,
                    }
                except Exception as exc:
                    fallback_reason = f"Voice cloning provider unavailable ({exc}); fell back to standard TTS."
            else:
                fallback_reason = (
                    "No external personalized voice provider is configured. "
                    "Using standard Text-to-Speech fallback."
                )

        server_spoken = False
        if speak_on_server and self.local_pyttsx3_available():
            try:
                import pyttsx3  # type: ignore

                engine = pyttsx3.init()
                engine.setProperty("volume", volume)
                engine.setProperty("rate", int(120 + rate * 140))
                engine.say(text)
                engine.runAndWait()
                server_spoken = True
                provider_used = "local_pyttsx3"
            except Exception:
                server_spoken = False

        return {
            "mode": mode,
            "provider": provider_used,
            "text": text,
            "language": lang,
            "tts_locale": tts_locale,
            "voice_name": voice_name,
            "rate": round(rate, 2),
            "pitch": round(pitch, 2),
            "volume": round(volume, 2),
            "server_spoken": server_spoken,
            "fallback_used": fallback_reason is not None,
            "fallback_reason": fallback_reason,
            "consent_status": "granted" if consent_granted else "not_granted",
        }
