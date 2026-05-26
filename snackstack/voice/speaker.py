"""Optional voice output using OpenAI TTS."""

from __future__ import annotations

import os
from io import BytesIO

from openai import PermissionDeniedError
import sounddevice as sd
import soundfile as sf

from snackstack.config import get_openai_client

DEFAULT_TTS_MODEL = "tts-1"


def speak_text(text: str, voice: str = "alloy") -> None:
    """Generate speech for text and play it through the speakers."""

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

    audio_bytes = response.read()
    audio, sample_rate = sf.read(BytesIO(audio_bytes), dtype="float32")
    sd.play(audio, sample_rate)
    sd.wait()
