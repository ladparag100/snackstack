"""Voice input: transcribing audio to text via OpenAI."""

from __future__ import annotations

import io
import os

from foodie.config import get_openai_client

DEFAULT_TRANSCRIBE_LANGUAGE = "en"


def transcribe_audio(
    audio_bytes: bytes, filename: str = "input.wav", language: str | None = None
) -> str:
    """Transcribe raw audio bytes (e.g. from a browser recording) to text.

    Pins the expected language (ISO-639-1, e.g. "en") instead of letting
    Whisper auto-detect it. Auto-detection on short, noisy browser clips
    otherwise flips between languages and produces garbled transcripts.
    Override with OPENAI_TRANSCRIBE_LANGUAGE in .env, or pass language=""
    to fall back to auto-detection.
    """

    if language is None:
        language = os.getenv("OPENAI_TRANSCRIBE_LANGUAGE", DEFAULT_TRANSCRIBE_LANGUAGE)

    buffer = io.BytesIO(audio_bytes)
    buffer.name = filename
    kwargs = {"model": "whisper-1", "file": buffer}
    if language:
        kwargs["language"] = language

    transcript = get_openai_client().audio.transcriptions.create(**kwargs)
    return transcript.text


def transcribe_microphone(seconds: int = 5, sample_rate: int = 16_000) -> str:
    """Record from the local microphone and transcribe the audio.

    Requires the optional `voice` dependency group (sounddevice, soundfile).
    """

    import tempfile

    import sounddevice as sd
    import soundfile as sf

    print(f"Listening for {seconds} seconds...")
    audio = sd.rec(int(seconds * sample_rate), samplerate=sample_rate, channels=1)
    sd.wait()

    with tempfile.NamedTemporaryFile(suffix=".wav") as tmp:
        sf.write(tmp.name, audio, sample_rate)
        with open(tmp.name, "rb") as audio_file:
            return transcribe_audio(audio_file.read())
