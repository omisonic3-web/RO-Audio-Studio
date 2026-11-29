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
    fade_ins_ms: list[int] | None = None,
    fade_outs_ms: list[int] | None = None,
) -> Path:
    """Combine WAV segments with per-segment gain and linear fades, preserving sources."""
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

    def validate_fades(values, label):
        if values is None:
            return [0] * len(source_paths)
        if len(values) != len(source_paths) or any(
            isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 5000
            for value in values
        ):
            raise ValueError(f"Trebuie să existe o valoare {label} între 0 și 5000 ms pentru fiecare segment.")
        return list(values)

    fade_ins = validate_fades(fade_ins_ms, "fade-in")
    fade_outs = validate_fades(fade_outs_ms, "fade-out")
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
            fade_in_frames = min(int(rate * fade_ins[index] / 1000), len(frames) // (2 * channels))
            fade_out_frames = min(int(rate * fade_outs[index] / 1000), len(frames) // (2 * channels))
            if (gain != 1.0 or fade_in_frames or fade_out_frames) and frames:
                samples = array.array("h")
                samples.frombytes(frames)
                if sys.byteorder != "little":
                    samples.byteswap()
                frame_count = len(samples) // channels
                for frame in range(frame_count):
                    envelope = 1.0
                    if fade_in_frames and frame < fade_in_frames:
                        envelope *= frame / max(1, fade_in_frames)
                    remaining = frame_count - 1 - frame
                    if fade_out_frames and remaining < fade_out_frames:
                        envelope *= remaining / max(1, fade_out_frames)
                    factor = gain * envelope
                    if factor != 1.0:
                        for channel in range(channels):
                            sample_index = frame * channels + channel
                            samples[sample_index] = max(-32768, min(32767, int(round(samples[sample_index] * factor))))
                if sys.byteorder != "little":
                    samples.byteswap()
                frames = samples.tobytes()
            output.writeframes(frames)
    return target


def render_segment_preview(
    source: str | Path,
    destination: str | Path,
    volume: float = 1.0,
    fade_in_ms: int = 0,
    fade_out_ms: int = 0,
) -> Path:
    """Render one segment's current timeline effects to a separate preview WAV."""
    return combine_segments(
        [source],
        destination,
        gap_ms=0,
        volumes=[volume],
        fade_ins_ms=[fade_in_ms],
        fade_outs_ms=[fade_out_ms],
    )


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
