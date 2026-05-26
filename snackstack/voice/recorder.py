"""Optional voice input using OpenAI transcription."""

from __future__ import annotations

import tempfile

import sounddevice as sd
import soundfile as sf

from snackstack.config import get_openai_client


def transcribe_microphone(seconds: int = 5, sample_rate: int = 16_000) -> str:
    """Record from the microphone and transcribe the audio."""

    print(f"Listening for {seconds} seconds...")
    audio = sd.rec(int(seconds * sample_rate), samplerate=sample_rate, channels=1)
    sd.wait()

    with tempfile.NamedTemporaryFile(suffix=".wav") as tmp:
        sf.write(tmp.name, audio, sample_rate)
        with open(tmp.name, "rb") as audio_file:
            transcript = get_openai_client().audio.transcriptions.create(
                model="whisper-1",
                file=audio_file,
            )
    return transcript.text
