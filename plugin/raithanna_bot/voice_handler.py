"""
Phase 13: Multilingual Voice Assistant Handler (Kannada, English, Hindi).
Handles live speech transcripts, spoken response normalization (preserving scientific
names & safety-critical dosage units), and transparent audio upload validation.
Never fabricates fake hardcoded speech transcriptions.
"""
from __future__ import annotations

import logging
import re
from typing import Any, Dict

logger = logging.getLogger(__name__)


def format_for_speech(text: str, lang: str = "kn") -> str:
    """
    Converts structured agricultural markdown output into natural, clear spoken text
    suitable for Web Speech Synthesis / TTS while preserving numeric dosages and units.
    """
    if not text:
        return ""
    cleaned = re.sub(r"https?://\S+", "", text)
    cleaned = cleaned.replace("**", "").replace("*", "").replace("`", "")
    # Remove decorative emojis while keeping Kannada/Devanagari/ASCII punctuation and numbers
    cleaned = re.sub(r"[\U00010000-\U0010ffff]", "", cleaned)
    cleaned = re.sub(r"\[([^\]]+)\]:?", r"\1.", cleaned)

    # Expand critical chemical dosage units cleanly for natural TTS pronunciation
    if lang == "kn":
        cleaned = re.sub(r"\bg/L\b", "ಗ್ರಾಂ ಪ್ರತಿ ಲೀಟರ್ ನೀರಿಗೆ", cleaned)
        cleaned = re.sub(r"\bml/L\b", "ಮಿಲಿ ಲೀಟರ್ ಪ್ರತಿ ಲೀಟರ್ ನೀರಿಗೆ", cleaned)
        cleaned = re.sub(r"\bkg/ha\b", "ಕೆ.ಜಿ ಪ್ರತಿ ಹೆಕ್ಟೇರ್‌ಗೆ", cleaned)
    elif lang == "hi":
        cleaned = re.sub(r"\bg/L\b", "ग्राम प्रति लीटर पानी में", cleaned)
        cleaned = re.sub(r"\bml/L\b", "मिलीलीटर प्रति लीटर पानी में", cleaned)
        cleaned = re.sub(r"\bkg/ha\b", "किग्रा प्रति हेक्टेयर", cleaned)
    else:
        cleaned = re.sub(r"\bg/L\b", "grams per liter", cleaned)
        cleaned = re.sub(r"\bml/L\b", "milliliters per liter", cleaned)
        cleaned = re.sub(r"\bkg/ha\b", "kilograms per hectare", cleaned)

    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def process_voice_audio(
    audio_bytes: bytes,
    filename: str = "voice.webm",
    lang: str = "kn",
    client_transcript: str | None = None,
) -> Dict[str, Any]:
    """
    Processes voice audio or client-transcribed speech.
    If client_transcript is provided (e.g. from Web Speech API / device STT), uses it directly.
    If raw audio bytes are uploaded without an offline Whisper/Vosk model installed,
    transparently reports that client STT or text fallback is needed rather than faking a query.
    """
    lang_norm = (lang or "kn").lower()
    if client_transcript and client_transcript.strip():
        return {
            "status": "success",
            "stt_mode": "client_speech_api",
            "language": lang_norm,
            "transcribed_text": client_transcript.strip(),
            "message": "Speech transcript accepted.",
        }

    size_kb = round(len(audio_bytes or b"") / 1024.0, 2)
    if not audio_bytes or len(audio_bytes) < 64:
        return {
            "status": "error",
            "stt_mode": "none",
            "language": lang_norm,
            "transcribed_text": "",
            "message": "Empty or corrupted audio recording received. Please speak again or type your question.",
        }

    # Check if optional local speech_recognition / faster-whisper is installed
    try:
        import faster_whisper  # type: ignore
        has_whisper = True
    except ImportError:
        has_whisper = False

    if not has_whisper:
        return {
            "status": "stt_unavailable",
            "stt_mode": "server_stt_not_installed",
            "size_kb": size_kb,
            "filename": filename,
            "language": lang_norm,
            "transcribed_text": "",
            "message": (
                "Server-side offline Whisper STT is not installed on this host. "
                "Please use live browser Voice Call / Mic (kn-IN / en-IN / hi-IN Web Speech API) or type your question."
            ),
        }

    return {
        "status": "stt_unavailable",
        "stt_mode": "unsupported_audio_codec",
        "size_kb": size_kb,
        "language": lang_norm,
        "transcribed_text": "",
        "message": "Please use browser live microphone or text input.",
    }
