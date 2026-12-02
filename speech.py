from __future__ import annotations

import os
import tempfile


def list_voices():
    try:
        import pyttsx3
        engine = pyttsx3.init()
        voices = engine.getProperty("voices") or []
        result = [(getattr(v, "name", "Voice"), getattr(v, "id", "")) for v in voices]
        engine.stop()
        return result
    except Exception:
        return []


def save_speech(text: str, output_path: str, voice_id: str = "", rate: int = 175) -> str:
    if not (text or "").strip():
        raise ValueError("There is no text to speak.")
    import pyttsx3
    engine = pyttsx3.init()
    try:
        if voice_id:
            engine.setProperty("voice", voice_id)
        engine.setProperty("rate", int(rate))
        engine.save_to_file(text, output_path)
        engine.runAndWait()
    finally:
        engine.stop()
    if not os.path.isfile(output_path) or os.path.getsize(output_path) < 500:
        raise RuntimeError("Windows text-to-speech did not create an audio file. Try another voice or provide your own audio.")
    return output_path


def speak_now(text: str, voice_id: str = "", rate: int = 175) -> None:
    if not (text or "").strip():
        raise ValueError("There is no text to speak.")
    import pyttsx3
    engine = pyttsx3.init()
    try:
        if voice_id:
            engine.setProperty("voice", voice_id)
        engine.setProperty("rate", int(rate))
        engine.say(text)
        engine.runAndWait()
    finally:
        engine.stop()
