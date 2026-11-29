"""Local, consent-aware library for WAV speaker references."""
from __future__ import annotations

import json
import shutil
import uuid
import wave
from datetime import datetime, timezone
from pathlib import Path

from ro_audio_studio.config import PROJECT_ROOT

DATA_DIR = PROJECT_ROOT / "data"
VOICE_DIR = DATA_DIR / "voices"
INDEX_PATH = DATA_DIR / "voice_library.json"


def _load() -> list[dict]:
    if not INDEX_PATH.exists():
        return []
    try:
        data = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Biblioteca de voci nu poate fi citită: {exc}") from exc
    if not isinstance(data, list):
        raise ValueError("Indexul bibliotecii are un format invalid.")
    return data


def _save(entries: list[dict]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    temporary = INDEX_PATH.with_suffix(".tmp")
    temporary.write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(INDEX_PATH)


def list_voices() -> list[dict]:
    """Return library entries whose local audio file still exists."""
    entries = _load()
    return [entry for entry in entries if (PROJECT_ROOT / entry["file"]).is_file()]


def add_voice(source: str | Path, name: str, description: str = "", *, permission_confirmed: bool = False) -> dict:
    """Copy a valid WAV reference into the local library after explicit consent."""
    source_path = Path(source).expanduser().resolve()
    clean_name = name.strip()
    if not permission_confirmed:
        raise PermissionError("Este necesară confirmarea permisiunii explicite a persoanei înregistrate.")
    if not clean_name:
        raise ValueError("Numele vocii nu poate fi gol.")
    if not source_path.is_file():
        raise FileNotFoundError("Fișierul WAV selectat nu există.")
    try:
        with wave.open(str(source_path), "rb") as wav:
            if wav.getcomptype() != "NONE" or wav.getsampwidth() != 2 or wav.getnchannels() not in (1, 2):
                raise ValueError("Folosește WAV PCM necomprimat, pe 16 biți, mono sau stereo.")
            if wav.getnframes() < wav.getframerate() // 2:
                raise ValueError("Înregistrarea trebuie să aibă cel puțin 0,5 secunde.")
    except wave.Error as exc:
        raise ValueError(f"Fișier WAV invalid: {exc}") from exc

    VOICE_DIR.mkdir(parents=True, exist_ok=True)
    voice_id = uuid.uuid4().hex
    target = VOICE_DIR / f"{voice_id}.wav"
    shutil.copy2(source_path, target)
    entry = {
        "id": voice_id,
        "name": clean_name,
        "description": description.strip(),
        "file": target.relative_to(PROJECT_ROOT).as_posix(),
        "permission_confirmed": True,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    try:
        entries = _load()
        entries.append(entry)
        _save(entries)
    except Exception:
        target.unlink(missing_ok=True)
        raise
    return entry


def remove_voice(voice_id: str, *, delete_audio: bool = False) -> bool:
    """Remove an entry; optionally delete its copied local WAV."""
    entries = _load()
    match = next((item for item in entries if item.get("id") == voice_id), None)
    if match is None:
        return False
    remaining = [item for item in entries if item.get("id") != voice_id]
    _save(remaining)
    if delete_audio:
        audio_path = PROJECT_ROOT / match["file"]
        try:
            audio_path.unlink(missing_ok=True)
        except OSError:
            pass
    return True
