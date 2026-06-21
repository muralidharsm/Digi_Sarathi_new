"""Language & Voice Agent.

Removes the language barrier that blocks digital adoption:
  - text-to-speech  (gTTS if installed)
  - speech-to-text  (faster-whisper / openai-whisper if installed)
  - translation     (deep-translator / IndicTrans2 if installed)

All three degrade gracefully: if a library is missing, the feature is simply
skipped and the app keeps working in text + English. This keeps the project
runnable for a solo student with limited setup time.
"""
from __future__ import annotations
import tempfile

from .. import config

NAME = "Language & Voice Agent"


# ----------------------------------------------------- translation
def translate(text: str, target: str, source: str = "auto") -> str:
    if target == "en" and source in ("en", "auto"):
        return text
    try:
        from deep_translator import GoogleTranslator  # free, no API key
        return GoogleTranslator(source=source, target=target).translate(text)
    except Exception:
        return text  # fall back to original text


def to_english(text: str, source_lang: str) -> str:
    return translate(text, "en", source=source_lang) if source_lang != "en" else text


def from_english(text: str, target_lang: str) -> str:
    return translate(text, target_lang, source="en") if target_lang != "en" else text


# ----------------------------------------------------- text-to-speech
def speak(text: str, lang: str = "en") -> bytes | None:
    """Return MP3 audio bytes for `text`, or None if TTS is unavailable."""
    try:
        from gtts import gTTS
        tts = gTTS(text=text, lang=lang if lang in config.SUPPORTED_LANGUAGES else "en")
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
            tts.save(f.name)
            f.seek(0)
            return open(f.name, "rb").read()
    except Exception:
        return None


# ----------------------------------------------------- speech-to-text
def transcribe(audio_path: str) -> str | None:
    """Transcribe an audio file to text, or None if STT is unavailable."""
    try:
        from faster_whisper import WhisperModel
        model = WhisperModel("base", device="cpu", compute_type="int8")
        segments, _ = model.transcribe(audio_path)
        return " ".join(s.text for s in segments).strip()
    except Exception:
        try:
            import whisper
            model = whisper.load_model("base")
            return model.transcribe(audio_path)["text"].strip()
        except Exception:
            return None


def capabilities() -> dict[str, bool]:
    """Report which voice/translation features are live (for a UI badge)."""
    caps = {"translate": False, "tts": False, "stt": False}
    try:
        import deep_translator  # noqa
        caps["translate"] = True
    except Exception:
        pass
    try:
        import gtts  # noqa
        caps["tts"] = True
    except Exception:
        pass
    try:
        import faster_whisper  # noqa
        caps["stt"] = True
    except Exception:
        try:
            import whisper  # noqa
            caps["stt"] = True
        except Exception:
            pass
    return caps
