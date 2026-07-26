"""Voice input: transcribing audio to text via OpenAI."""

from __future__ import annotations

import io

from foodie.config import get_openai_client


def transcribe_audio(audio_bytes: bytes, filename: str = "input.wav") -> str:
    """Transcribe raw audio bytes (e.g. from a browser recording) to text."""

    buffer = io.BytesIO(audio_bytes)
    buffer.name = filename
    transcript = get_openai_client().audio.transcriptions.create(
        model="whisper-1",
        file=buffer,
    )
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
