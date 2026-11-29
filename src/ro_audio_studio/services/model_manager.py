"""Explicit, opt-in management of the Coqui XTTS-v2 model files."""
from __future__ import annotations

import os
from pathlib import Path

MODEL_NAME = "tts_models/multilingual/multi-dataset/xtts_v2"
MODEL_FOLDER = MODEL_NAME.replace("/", "--")


def _cache_roots() -> tuple[Path, ...]:
    roots = []
    configured = os.environ.get("TTS_HOME")
    if configured:
        roots.append(Path(configured).expanduser())
    if os.environ.get("LOCALAPPDATA"):
        roots.append(Path(os.environ["LOCALAPPDATA"]) / "tts")
    roots.extend([
        Path.home() / ".local" / "share" / "tts",
        Path.home() / ".cache" / "tts",
        Path.home() / "AppData" / "Local" / "tts",
    ])
    unique = []
    for root in roots:
        if root not in unique:
            unique.append(root)
    return tuple(unique)


def inspect_model() -> dict[str, object]:
    """Inspect common Coqui cache locations without importing AI libraries or downloading."""
    for root in _cache_roots():
        candidate = root / MODEL_FOLDER
        if candidate.is_dir():
            config = candidate / "config.json"
            weights = candidate / "model.pth"
            if config.is_file() and weights.is_file():
                return {
                    "installed": True,
                    "path": str(candidate),
                    "config_path": str(config),
                    "weights_path": str(weights),
                    "message": "Model XTTS-v2 găsit în cache-ul local.",
                }
    return {
        "installed": False,
        "path": None,
        "config_path": None,
        "weights_path": None,
        "message": "Modelul XTTS-v2 nu a fost găsit în locațiile standard de cache.",
    }


def download_model() -> dict[str, str]:
    """Download model assets only after an explicit user action; does not initialize inference."""
    try:
        from TTS.utils.manage import ModelManager
    except ImportError as exc:
        raise RuntimeError(
            "Lipsește Coqui TTS. Instalează mai întâi dependențele din requirements-tts.txt."
        ) from exc

    try:
        result = ModelManager().download_model(MODEL_NAME)
    except Exception as exc:
        raise RuntimeError(
            "Descărcarea modelului XTTS-v2 a eșuat. Verifică internetul și spațiul liber. "
            f"Detalii: {exc}"
        ) from exc

    model_path = None
    config_path = None
    if isinstance(result, (tuple, list)):
        if len(result) > 0:
            model_path = result[0]
        if len(result) > 1:
            config_path = result[1]
    elif isinstance(result, dict):
        model_path = result.get("model_path") or result.get("model_file")
        config_path = result.get("config_path") or result.get("config_file")

    if model_path:
        model_path = Path(model_path).expanduser()
    if config_path:
        config_path = Path(config_path).expanduser()

    if not model_path or not model_path.is_file():
        detected = inspect_model()
        if detected["installed"]:
            model_path = Path(str(detected["weights_path"]))
            config_path = Path(str(detected["config_path"]))
        else:
            raise RuntimeError(
                "Managerul Coqui a terminat descărcarea, dar nu am putut confirma fișierele modelului."
            )

    if not config_path or not config_path.is_file():
        possible_config = model_path.parent / "config.json"
        config_path = possible_config if possible_config.is_file() else None

    return {
        "model_path": str(model_path),
        "config_path": str(config_path) if config_path else "",
        "message": "Fișierele modelului au fost descărcate/verificate. Motorul nu a fost încărcat în RAM.",
    }
