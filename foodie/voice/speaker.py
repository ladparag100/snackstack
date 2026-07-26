"""Voice output: synthesizing speech from text via OpenAI TTS."""

from __future__ import annotations

import os

from openai import PermissionDeniedError

from foodie.config import get_openai_client

DEFAULT_TTS_MODEL = "tts-1"


def synthesize_speech(text: str, voice: str = "alloy") -> bytes:
    """Generate speech audio (WAV bytes) for text using OpenAI TTS."""

    client = get_openai_client()
    model = os.getenv("OPENAI_TTS_MODEL", DEFAULT_TTS_MODEL)

    try:
        response = client.audio.speech.create(
            model=model,
            voice=voice,
            input=text,
            response_format="wav",
        )
    except PermissionDeniedError:
        if model == DEFAULT_TTS_MODEL:
            raise
        response = client.audio.speech.create(
            model=DEFAULT_TTS_MODEL,
            voice=voice,
            input=text,
            response_format="wav",
        )

    return response.read()


def speak_text(text: str, voice: str = "alloy") -> None:
    """Generate speech for text and play it through the local speakers.

    Requires the optional `voice` dependency group (sounddevice, soundfile).
    """

    from io import BytesIO

    import sounddevice as sd
    import soundfile as sf

    audio_bytes = synthesize_speech(text, voice=voice)
    audio, sample_rate = sf.read(BytesIO(audio_bytes), dtype="float32")
    sd.play(audio, sample_rate)
    sd.wait()
