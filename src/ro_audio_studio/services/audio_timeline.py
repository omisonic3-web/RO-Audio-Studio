"""Non-destructive WAV segment timeline and project mixer utilities."""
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
    master_volume: float = 1.0,
    crossfade_ms: int = 0,
    output_sample_rate: int | None = None,
    output_channels: int | None = None,
) -> Path:
    """Render a timeline with per-clip effects and project mixing, preserving sources.

    When crossfade_ms is nonzero it replaces the inter-segment silence (gap_ms).
    """
    if not paths:
        raise ValueError("Adaugă cel puțin un segment audio.")
    if isinstance(gap_ms, bool) or not isinstance(gap_ms, int) or not 0 <= gap_ms <= 3000:
        raise ValueError("Pauza trebuie să fie între 0 și 3000 ms.")
    if isinstance(crossfade_ms, bool) or not isinstance(crossfade_ms, int) or not 0 <= crossfade_ms <= 3000:
        raise ValueError("Crossfade-ul trebuie să fie între 0 și 3000 ms.")
    if isinstance(master_volume, bool) or not isinstance(master_volume, (int, float)) or not 0.0 <= float(master_volume) <= 2.0:
        raise ValueError("Volumul master trebuie să fie între 0% și 200%.")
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

    segments = []
    params = None
    for index, path in enumerate(source_paths):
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
                raw = wav.readframes(wav.getnframes())
        except (wave.Error, EOFError) as exc:
            raise ValueError(f"Fișier WAV invalid: {path.name}") from exc
        samples = array.array("h")
        samples.frombytes(raw)
        if sys.byteorder != "little":
            samples.byteswap()
        channels = current[0]
        frame_count = len(samples) // channels
        fade_in = min(int(current[2] * fade_ins[index] / 1000), frame_count)
        fade_out = min(int(current[2] * fade_outs[index] / 1000), frame_count)
        gain = gains[index]
        for frame in range(frame_count):
            envelope = 1.0
            if fade_in and frame < fade_in:
                envelope *= frame / max(1, fade_in)
            remaining = frame_count - 1 - frame
            if fade_out and remaining < fade_out:
                envelope *= remaining / max(1, fade_out)
            factor = gain * envelope
            if factor != 1.0:
                for channel in range(channels):
                    pos = frame * channels + channel
                    samples[pos] = max(-32768, min(32767, int(round(samples[pos] * factor))))
        segments.append(samples)

    channels, _width, rate, _compression = params
    combined = array.array("h")
    gap_frames = int(rate * gap_ms / 1000)
    crossfade_frames = int(rate * crossfade_ms / 1000)
    for index, segment in enumerate(segments):
        if index == 0:
            combined.extend(segment)
            continue
        if crossfade_frames:
            overlap = min(crossfade_frames, len(combined) // channels, len(segment) // channels)
            if overlap:
                start = len(combined) - overlap * channels
                for frame in range(overlap):
                    incoming = frame / max(1, overlap - 1)
                    outgoing = 1.0 - incoming
                    for channel in range(channels):
                        pos = start + frame * channels + channel
                        mixed = combined[pos] * outgoing + segment[frame * channels + channel] * incoming
                        combined[pos] = max(-32768, min(32767, int(round(mixed))))
                combined.extend(segment[overlap * channels:])
            else:
                combined.extend(segment)
        else:
            combined.extend([0] * (gap_frames * channels))
            combined.extend(segment)

    master = float(master_volume)
    if master != 1.0:
        for index, sample in enumerate(combined):
            combined[index] = max(-32768, min(32767, int(round(sample * master))))
    if output_channels is not None and output_channels not in (1, 2):
        raise ValueError("Exportul acceptă mono (1) sau stereo (2) canale.")
    if output_sample_rate is not None and (
        isinstance(output_sample_rate, bool) or not isinstance(output_sample_rate, int)
        or output_sample_rate not in (22050, 44100, 48000)
    ):
        raise ValueError("Frecvența de export trebuie să fie 22050, 44100 sau 48000 Hz.")

    target_channels = output_channels or channels
    if target_channels != channels:
        converted = array.array("h")
        for frame in range(len(combined) // channels):
            if channels == 1:
                sample = combined[frame]
                converted.extend((sample, sample))
            else:
                left, right = combined[frame * 2:frame * 2 + 2]
                converted.append(int(round((left + right) / 2)))
        combined = converted
        channels = target_channels

    target_rate = output_sample_rate or rate
    if target_rate != rate and combined:
        source_frames = len(combined) // channels
        target_frames = max(1, int(round(source_frames * target_rate / rate)))
        resampled = array.array("h")
        for frame in range(target_frames):
            source_position = frame * rate / target_rate
            left_frame = min(int(source_position), source_frames - 1)
            right_frame = min(left_frame + 1, source_frames - 1)
            fraction = source_position - left_frame
            for channel in range(channels):
                left = combined[left_frame * channels + channel]
                right = combined[right_frame * channels + channel]
                sample = int(round(left + (right - left) * fraction))
                resampled.append(max(-32768, min(32767, sample)))
        combined = resampled
    if sys.byteorder != "little":
        combined.byteswap()
    target.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(target), "wb") as output:
        output.setnchannels(channels)
        output.setsampwidth(2)
        output.setframerate(target_rate)
        output.writeframes(combined.tobytes())
    return target


def render_segment_preview(source, destination, volume=1.0, fade_in_ms=0, fade_out_ms=0):
    """Render one segment's current timeline effects to a separate preview WAV."""
    return combine_segments(
        [source], destination, gap_ms=0, volumes=[volume],
        fade_ins_ms=[fade_in_ms], fade_outs_ms=[fade_out_ms],
    )


def render_timeline_preview(
    paths, destination, gap_ms=250, volumes=None, fade_ins_ms=None,
    fade_outs_ms=None, master_volume=1.0, crossfade_ms=0,
    output_sample_rate=None, output_channels=None,
):
    """Render the complete project mix to a temporary WAV for auditioning."""
    return combine_segments(
        paths, destination, gap_ms=gap_ms, volumes=volumes,
        fade_ins_ms=fade_ins_ms, fade_outs_ms=fade_outs_ms,
        master_volume=master_volume, crossfade_ms=crossfade_ms,
        output_sample_rate=output_sample_rate, output_channels=output_channels,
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
            channels, width = wav.getnchannels(), wav.getsampwidth()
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
                    peak = max(peak, max(abs(value) for value in samples[index:index + channels]))
                peaks.append(peak / 32768.0)
            return peaks
    except (wave.Error, EOFError) as exc:
        raise ValueError(f"Fișier WAV invalid: {path.name}") from exc
