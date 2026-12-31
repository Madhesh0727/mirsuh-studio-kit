#!/usr/bin/env python3
"""
Effective local STT helper using faster-whisper (`small`, CPU int8).
Decodes audio via FFmpeg into 16kHz mono float32 PCM (bypasses PyAV compatibility issues).
"""
import os
import subprocess
import sys
import numpy as np
from faster_whisper import WhisperModel

MODEL_SIZE = os.environ.get("MIRSUH_WHISPER_MODEL", "small")

def decode_with_ffmpeg(path: str) -> np.ndarray:
    res = subprocess.run(
        ["ffmpeg", "-nostdin", "-loglevel", "error", "-i", path, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
        capture_output=True,
        check=True,
        timeout=30,
    )
    return np.frombuffer(res.stdout, dtype=np.int16).astype(np.float32) / 32768.0

def main() -> None:
    if len(sys.argv) < 2:
        sys.exit(1)
    audio = decode_with_ffmpeg(sys.argv[1])
    if audio.size == 0:
        print("")
        return
    try:
        model = WhisperModel(MODEL_SIZE, device="cpu", compute_type="int8")
    except Exception:
        model = WhisperModel("base", device="cpu", compute_type="int8")
    segments, _info = model.transcribe(
        audio,
        beam_size=3,
        vad_filter=True,
        vad_parameters={"min_silence_duration_ms": 350},
    )
    text = " ".join(seg.text.strip() for seg in segments if seg.text.strip()).strip()
    print(text)

if __name__ == "__main__":
    main()
