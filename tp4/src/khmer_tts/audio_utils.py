"""Small audio helpers shared by the training and inference notebooks."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import soundfile as sf


def trim_silence(
    waveform: np.ndarray,
    sample_rate: int,
    threshold_db: float = -30.0,
    lead_padding: float = 0.10,
    tail_padding: float = 0.15,
) -> np.ndarray:
    """Trim leading and trailing silence with a short safety padding."""
    waveform = np.asarray(waveform, dtype=np.float32).reshape(-1)
    if waveform.size == 0:
        return waveform

    frame_size = max(1, int(sample_rate) // 50)
    padding = (-waveform.size) % frame_size
    frames = np.pad(waveform, (0, padding)).reshape(-1, frame_size)
    rms = np.sqrt(np.mean(frames**2, axis=1))

    peak = float(rms.max()) if rms.size else 0.0
    if peak <= 0.0:
        return waveform

    active = np.flatnonzero(rms > peak * 10 ** (threshold_db / 20.0))
    if active.size == 0:
        return waveform

    start = max(0, int(active[0] * frame_size - lead_padding * sample_rate))
    end = min(
        waveform.size,
        int((active[-1] + 1) * frame_size + tail_padding * sample_rate),
    )
    return waveform[start:end]


def save_wav(path: str | Path, waveform: np.ndarray, sample_rate: int) -> Path:
    """Write a mono float waveform to a 16-bit PCM WAV file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(
        str(path),
        np.asarray(waveform, dtype=np.float32),
        int(sample_rate),
        subtype="PCM_16",
    )
    return path


def duration_seconds(waveform: np.ndarray, sample_rate: int) -> float:
    """Return the duration of a waveform in seconds."""
    return float(np.asarray(waveform).size) / float(sample_rate)
