"""Non-destructive WAV segment timeline utilities."""
from __future__ import annotations

import wave
from pathlib import Path


def combine_segments(paths: list[str | Path], destination: str | Path, gap_ms: int = 250) -> Path:
    """Combine ordered PCM16 mono/stereo WAV segments without modifying sources."""
    if not paths:
        raise ValueError("Adaugă cel puțin un segment audio.")
    if not 0 <= gap_ms <= 3000:
        raise ValueError("Pauza trebuie să fie între 0 și 3000 ms.")

    source_paths = [Path(item).expanduser() for item in paths]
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
            output.writeframes(frames)
    return target
