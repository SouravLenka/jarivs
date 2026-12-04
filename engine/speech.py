"""Offline speech-to-text using a local Faster-Whisper model."""
from __future__ import annotations

import tempfile
from pathlib import Path

from engine.config import WHISPER_COMPUTE_TYPE, WHISPER_DEVICE, WHISPER_MODEL

_model = None


def _get_model():
    global _model
    if _model is None:
        try:
            from faster_whisper import WhisperModel
        except ImportError as exc:
            raise RuntimeError(
                "Install local speech recognition with: pip install faster-whisper"
            ) from exc
        # The model is cached after its first download and then works offline.
        _model = WhisperModel(
            WHISPER_MODEL,
            device=WHISPER_DEVICE,
            compute_type=WHISPER_COMPUTE_TYPE,
        )
    return _model


def transcribe_audio(audio_data) -> str:
    """Transcribe SpeechRecognition AudioData without sending audio online."""
    wav_bytes = audio_data.get_wav_data(convert_rate=16000, convert_width=2)
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_file:
            temp_file.write(wav_bytes)
            temp_path = Path(temp_file.name)

        model = _get_model()
        segments, _info = model.transcribe(
            str(temp_path),
            beam_size=3,
            vad_filter=True,
            language="en" if WHISPER_MODEL.endswith(".en") else None,
        )
        return " ".join(segment.text.strip() for segment in segments).strip()
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)
