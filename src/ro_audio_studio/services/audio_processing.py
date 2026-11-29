"""Small, dependency-free WAV processing tools for RO Audio Studio."""
from __future__ import annotations

import math
import struct
import wave
from pathlib import Path


def _read_pcm16(path: Path):
    with wave.open(str(path), "rb") as wav:
        if wav.getcomptype() != "NONE":
            raise ValueError("Sunt acceptate doar fișiere WAV PCM necomprimate.")
        channels = wav.getnchannels()
        sample_width = wav.getsampwidth()
        rate = wav.getframerate()
        frames = wav.readframes(wav.getnframes())
    if sample_width != 2:
        raise ValueError("În această versiune sunt acceptate fișiere WAV PCM pe 16 biți.")
    if channels not in (1, 2):
        raise ValueError("Sunt acceptate fișiere mono sau stereo.")
    usable = len(frames) - (len(frames) % (2 * channels))
    samples = list(struct.unpack("<" + "h" * (usable // 2), frames[:usable]))
    return channels, rate, samples


def process_wav(
    source: str | Path,
    destination: str | Path,
    *,
    normalize: bool = True,
    trim_silence: bool = True,
    fade_ms: int = 20,
    threshold_db: float = -45.0,
    target_peak_db: float = -1.0,
    target_lufs: float | None = None,
    lufs_peak_ceiling_dbfs: float = -1.0,
) -> Path:
    """Process 16-bit mono/stereo PCM WAV and write a separate output file."""
    source_path = Path(source)
    destination_path = Path(destination)
    if not source_path.is_file():
        raise FileNotFoundError(f"Fișierul audio nu există: {source_path}")
    if source_path.resolve() == destination_path.resolve():
        raise ValueError("Alege un fișier de ieșire diferit de original.")
    if fade_ms < 0 or fade_ms > 5000:
        raise ValueError("Fade-ul trebuie să fie între 0 și 5000 ms.")

    channels, rate, samples = _read_pcm16(source_path)
    if not samples:
        raise ValueError("Fișierul WAV nu conține audio.")

    frame_count = len(samples) // channels
    if trim_silence:
        threshold = max(1, int(32767 * (10 ** (threshold_db / 20))))
        active = [
            frame for frame in range(frame_count)
            if max(abs(samples[frame * channels + c]) for c in range(channels)) >= threshold
        ]
        if not active:
            raise ValueError("Fișierul conține doar liniște; nu există audio de păstrat.")
        first, last = active[0], active[-1] + 1
        samples = samples[first * channels:last * channels]
        frame_count = last - first

    if normalize and target_lufs is None:
        peak = max(abs(value) for value in samples)
        if peak:
            target = 32767 * (10 ** (target_peak_db / 20))
            gain = target / peak
            samples = [max(-32768, min(32767, int(round(value * gain)))) for value in samples]

    if target_lufs is not None:
        if not -36.0 <= float(target_lufs) <= -5.0:
            raise ValueError("Ținta LUFS trebuie să fie între -36 și -5 LUFS.")
        if not -6.0 <= float(lufs_peak_ceiling_dbfs) <= 0.0:
            raise ValueError("Plafonul de vârf trebuie să fie între -6 și 0 dBFS.")
        try:
            import numpy as np
            import pyloudnorm as pyln
        except ImportError as exc:
            raise RuntimeError(
                "Normalizarea LUFS necesită modulul opțional pyloudnorm. "
                "Instalează-l cu: pip install -r requirements-audio.txt"
            ) from exc
        audio = np.asarray(samples, dtype=np.float64).reshape(-1, channels) / 32768.0
        meter = pyln.Meter(rate)
        measured_lufs = meter.integrated_loudness(audio)
        if not math.isfinite(float(measured_lufs)):
            raise ValueError("Nu se poate măsura loudness-ul: semnalul este prea scurt sau prea liniștit.")
        desired_gain = 10.0 ** ((float(target_lufs) - float(measured_lufs)) / 20.0)
        peak = max(abs(value) for value in samples) / 32768.0
        if peak > 0:
            ceiling = 10.0 ** (float(lufs_peak_ceiling_dbfs) / 20.0)
            desired_gain = min(desired_gain, ceiling / peak)
        samples = [max(-32768, min(32767, int(round(value * desired_gain)))) for value in samples]

    fade_frames = min(int(rate * fade_ms / 1000), frame_count // 2)
    if fade_frames:
        for frame in range(fade_frames):
            factor = frame / max(1, fade_frames)
            for channel in range(channels):
                index = frame * channels + channel
                samples[index] = int(samples[index] * factor)
                tail_index = (frame_count - 1 - frame) * channels + channel
                samples[tail_index] = int(samples[tail_index] * factor)

    destination_path.parent.mkdir(parents=True, exist_ok=True)
    packed = struct.pack("<" + "h" * len(samples), *samples)
    with wave.open(str(destination_path), "wb") as wav:
        wav.setnchannels(channels)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(packed)
    return destination_path


def play_wav(path: str | Path) -> None:
    """Play a WAV asynchronously on Windows using the standard library."""
    import sys
    if sys.platform != "win32":
        raise RuntimeError("Previzualizarea directă este disponibilă momentan pe Windows.")
    import winsound
    winsound.PlaySound(str(Path(path)), winsound.SND_FILENAME | winsound.SND_ASYNC)


def stop_playback() -> None:
    import sys
    if sys.platform == "win32":
        import winsound
        winsound.PlaySound(None, winsound.SND_PURGE)
