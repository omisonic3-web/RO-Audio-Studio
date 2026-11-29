"""Save and load non-destructive RO Audio Studio timeline projects."""
from __future__ import annotations

import json
from pathlib import Path

PROJECT_FORMAT_VERSION = 1
MAX_GAP_MS = 3000
MAX_CROSSFADE_MS = 3000


def _validate_master_volume(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0.0 <= float(value) <= 2.0:
        raise ValueError("Volumul master trebuie să fie între 0% și 200%.")
    return float(value)


def _validate_crossfade(value):
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= MAX_CROSSFADE_MS:
        raise ValueError("Crossfade-ul trebuie să fie un număr întreg între 0 și 3000 ms.")
    return value


def save_timeline_project(
    paths, destination, gap_ms=250, project_name=None, volumes=None,
    fade_ins_ms=None, fade_outs_ms=None, master_volume=1.0, crossfade_ms=0,
):
    """Save timeline order and settings; audio files are referenced, never copied."""
    if isinstance(gap_ms, bool) or not isinstance(gap_ms, int) or not 0 <= gap_ms <= MAX_GAP_MS:
        raise ValueError("Pauza trebuie să fie un număr întreg între 0 și 3000 ms.")
    master_volume = _validate_master_volume(master_volume)
    crossfade_ms = _validate_crossfade(crossfade_ms)
    target = Path(destination).expanduser()
    if target.suffix.lower() != ".roaudio":
        raise ValueError("Proiectele RO Audio Studio trebuie salvate cu extensia .roaudio.")
    source_paths = [Path(item).expanduser().resolve() for item in paths]
    if any(not path.is_file() for path in source_paths):
        missing = next(path for path in source_paths if not path.is_file())
        raise FileNotFoundError(f"Nu există fișierul audio: {missing}")
    if volumes is None:
        volumes = [1.0] * len(source_paths)
    if len(volumes) != len(source_paths) or any(
        isinstance(value, bool) or not isinstance(value, (int, float)) or not 0.0 <= float(value) <= 2.0
        for value in volumes
    ):
        raise ValueError("Trebuie să existe un volum valid între 0% și 200% pentru fiecare segment.")
    def validate_fades(values, label):
        if values is None:
            return [0] * len(source_paths)
        if not isinstance(values, list) or len(values) != len(source_paths) or any(
            isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 5000
            for value in values
        ):
            raise ValueError(f"Trebuie să existe o valoare {label} între 0 și 5000 ms pentru fiecare segment.")
        return list(values)
    fade_ins = validate_fades(fade_ins_ms, "fade-in")
    fade_outs = validate_fades(fade_outs_ms, "fade-out")
    payload = {
        "format": "ro-audio-studio-timeline",
        "format_version": PROJECT_FORMAT_VERSION,
        "project_name": (project_name or target.stem).strip() or target.stem,
        "gap_ms": gap_ms,
        "master_volume": master_volume,
        "crossfade_ms": crossfade_ms,
        "segments": [str(path) for path in source_paths],
        "volumes": [float(value) for value in volumes],
        "fade_ins_ms": fade_ins,
        "fade_outs_ms": fade_outs,
    }
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + ".tmp")
    try:
        temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        temporary.replace(target)
    finally:
        if temporary.exists():
            temporary.unlink()
    return target


def load_timeline_project(source):
    """Load project metadata and report missing source audio without discarding it."""
    project_path = Path(source).expanduser()
    if not project_path.is_file():
        raise FileNotFoundError(f"Proiectul nu există: {project_path}")
    try:
        payload = json.loads(project_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ValueError("Fișierul proiect nu conține JSON valid.") from exc
    if not isinstance(payload, dict) or payload.get("format") != "ro-audio-studio-timeline":
        raise ValueError("Fișierul nu este un proiect RO Audio Studio.")
    if payload.get("format_version") != PROJECT_FORMAT_VERSION:
        raise ValueError("Versiune de proiect necunoscută sau incompatibilă.")
    paths = payload.get("segments")
    if not isinstance(paths, list) or any(not isinstance(item, str) or not item.strip() for item in paths):
        raise ValueError("Lista segmentelor din proiect este invalidă.")
    gap_ms = payload.get("gap_ms")
    if isinstance(gap_ms, bool) or not isinstance(gap_ms, int) or not 0 <= gap_ms <= MAX_GAP_MS:
        raise ValueError("Valoarea pauzei din proiect este invalidă.")
    master_volume = _validate_master_volume(payload.get("master_volume", 1.0))
    crossfade_ms = _validate_crossfade(payload.get("crossfade_ms", 0))
    resolved = [Path(item).expanduser() for item in paths]
    volumes = payload.get("volumes", [1.0] * len(resolved))
    if not isinstance(volumes, list) or len(volumes) != len(resolved) or any(
        isinstance(value, bool) or not isinstance(value, (int, float)) or not 0.0 <= float(value) <= 2.0
        for value in volumes
    ):
        raise ValueError("Lista volumelor din proiect este invalidă.")
    def load_fades(key, label):
        values = payload.get(key, [0] * len(resolved))
        if not isinstance(values, list) or len(values) != len(resolved) or any(
            isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 5000
            for value in values
        ):
            raise ValueError(f"Lista valorilor {label} din proiect este invalidă.")
        return list(values)
    fade_ins = load_fades("fade_ins_ms", "fade-in")
    fade_outs = load_fades("fade_outs_ms", "fade-out")
    return {
        "project_path": project_path.resolve(),
        "project_name": str(payload.get("project_name") or project_path.stem),
        "paths": resolved,
        "gap_ms": gap_ms,
        "master_volume": master_volume,
        "crossfade_ms": crossfade_ms,
        "volumes": [float(value) for value in volumes],
        "fade_ins_ms": fade_ins,
        "fade_outs_ms": fade_outs,
        "missing_files": [path for path in resolved if not path.is_file()],
    }
