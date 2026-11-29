"""Non-destructive WAV segment timeline utilities."""
from __future__ import annotations

import array
import math
import sys
import wave
from pathlib import Path


def combine_segments(
    paths: list[str | Path],
    destination: str | Path,
    gap_ms: int = 250,
    volumes: list[float] | None = None,
) -> Path:
    """Combine ordered PCM16 mono/stereo WAV segments with optional per-segment gain."""
    if not paths:
        raise ValueError("Adaugă cel puțin un segment audio.")
    if isinstance(gap_ms, bool) or not isinstance(gap_ms, int) or not 0 <= gap_ms <= 3000:
        raise ValueError("Pauza trebuie să fie între 0 și 3000 ms.")

    source_paths = [Path(item).expanduser() for item in paths]
    if volumes is None:
        volumes = [1.0] * len(source_paths)
    if len(volumes) != len(source_paths):
        raise ValueError("Trebuie să existe un nivel de volum pentru fiecare segment.")
    gains = []
    for value in volumes:
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0.0 <= float(value) <= 2.0:
            raise ValueError("Volumul fiecărui segment trebuie să fie între 0% și 200%.")
        gains.append(float(value))

    target = Path(destination).expanduser()
    if any(path.resolve() == target.resolve() for path in source_paths):
        raise ValueError("Fișierul exportat trebuie să fie diferit de segmentele sursă.")

    audio_frames = []
    params = None
    for path in source_paths:
        if not path.is_file():
            raise FileNotFoundError(f"Segmentul nu există: {path}")
        try:
            with wave.open(str(path), "rb") as wav:
                current = (wav.getnchannels(), wav.getsampwidth(), wav.getframerate(), wav.getcomptype())
                if current[0] not in (1, 2) or current[1] != 2 or current[3] != "NONE":
                    raise ValueError(f"{path.name}: este necesar WAV PCM pe 16 biți, mono sau stereo.")
                if params is None:
                    params = current
                elif current != params:
                    raise ValueError("Toate segmentele trebuie să aibă același format audio și aceeași frecvență.")
                audio_frames.append(wav.readframes(wav.getnframes()))
        except (wave.Error, EOFError) as exc:
            raise ValueError(f"Fișier WAV invalid: {path.name}") from exc

    channels, width, rate, _ = params
    silence = b"\x00" * int(rate * gap_ms / 1000) * channels * width
    target.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(target), "wb") as output:
        output.setnchannels(channels)
        output.setsampwidth(width)
        output.setframerate(rate)
        for index, frames in enumerate(audio_frames):
            if index:
                output.writeframes(silence)
            gain = gains[index]
            if gain != 1.0 and frames:
                samples = array.array("h")
                samples.frombytes(frames)
                if sys.byteorder != "little":
                    samples.byteswap()
                for sample_index, sample in enumerate(samples):
                    samples[sample_index] = max(-32768, min(32767, int(round(sample * gain))))
                if sys.byteorder != "little":
                    samples.byteswap()
                frames = samples.tobytes()
            output.writeframes(frames)
    return target


def waveform_peaks(source: str | Path, points: int = 500) -> list[float]:
    """Return normalized peak amplitudes for a compact PCM16 waveform preview."""
    import struct

    if isinstance(points, bool) or not isinstance(points, int) or points < 1:
        raise ValueError("Numărul de puncte trebuie să fie un întreg pozitiv.")
    path = Path(source).expanduser()
    if not path.is_file():
        raise FileNotFoundError(f"Fișierul nu există: {path}")
    try:
        with wave.open(str(path), "rb") as wav:
            channels = wav.getnchannels()
            width = wav.getsampwidth()
            if channels not in (1, 2) or width != 2 or wav.getcomptype() != "NONE":
                raise ValueError("Forma de undă necesită WAV PCM pe 16 biți, mono sau stereo.")
            total_frames = wav.getnframes()
            if total_frames == 0:
                return []
            bins = min(points, total_frames)
            frames_per_bin = math.ceil(total_frames / bins)
            peaks = []
            for _ in range(bins):
                raw = wav.readframes(frames_per_bin)
                sample_count = len(raw) // 2
                if not sample_count:
                    break
                samples = struct.unpack("<" + "h" * sample_count, raw)
                peak = 0
                for index in range(0, len(samples), channels):
                    frame_peak = max(abs(value) for value in samples[index:index + channels])
                    peak = max(peak, frame_peak)
                peaks.append(peak / 32768.0)
            return peaks
    except (wave.Error, EOFError) as exc:
        raise ValueError(f"Fișier WAV invalid: {path.name}") from exc
