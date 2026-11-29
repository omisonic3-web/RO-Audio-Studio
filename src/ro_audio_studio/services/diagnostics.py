"""Lightweight, opt-in diagnostics for the local audio workstation."""
from __future__ import annotations

import importlib.util
import os
import platform
import shutil
import sys
import tempfile
from pathlib import Path

from ro_audio_studio.config import MODEL_CACHE_DIR, OUTPUT_DIR


def _module_available(name: str) -> bool:
    try:
        return importlib.util.find_spec(name) is not None
    except (ImportError, ValueError, ModuleNotFoundError):
        return False


def run_diagnostics() -> dict[str, object]:
    """Collect environment details without installing packages or downloading models."""
    report: dict[str, object] = {
        "python": platform.python_version(),
        "python_supported": (3, 10) <= sys.version_info[:2] <= (3, 11),
        "operating_system": f"{platform.system()} {platform.release()}",
        "architecture": platform.machine(),
        "tkinter_available": _module_available("tkinter"),
        "pytorch_installed": _module_available("torch"),
        "coqui_installed": _module_available("TTS"),
        "model_cache_exists": MODEL_CACHE_DIR.exists(),
        "model_cache_path": str(MODEL_CACHE_DIR),
        "output_path": str(OUTPUT_DIR),
        "output_writable": False,
        "free_disk_gb": None,
        "cuda_available": False,
        "cuda_device": None,
        "warnings": [],
    }

    warnings: list[str] = []
    try:
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(prefix=".ro_audio_check_", dir=OUTPUT_DIR, delete=True):
            pass
        report["output_writable"] = True
    except OSError as exc:
        warnings.append(f"Folderul de export nu poate fi scris: {exc}")

    try:
        report["free_disk_gb"] = round(shutil.disk_usage(OUTPUT_DIR).free / (1024 ** 3), 2)
    except OSError:
        warnings.append("Nu s-a putut determina spațiul liber pe disc.")

    if report["pytorch_installed"]:
        try:
            import torch  # Optional dependency; imported only when diagnostics are requested.

            report["pytorch_version"] = torch.__version__
            report["cuda_available"] = bool(torch.cuda.is_available())
            if report["cuda_available"]:
                report["cuda_device"] = torch.cuda.get_device_name(0)
            else:
                warnings.append("PyTorch nu detectează CUDA; generarea va folosi CPU.")
        except Exception as exc:  # Broken or incompatible optional installations are diagnostic data.
            warnings.append(f"PyTorch nu poate fi inițializat: {exc}")
    else:
        warnings.append("PyTorch nu este instalat. Motorul AI nu poate porni încă.")

    if not report["coqui_installed"]:
        warnings.append("Coqui TTS nu este instalat. Interfața poate funcționa fără el.")

    if not report["python_supported"]:
        warnings.append("Pentru integrarea Coqui este recomandat Python 3.10 sau 3.11.")

    if not report["output_writable"]:
        warnings.append("Alege un folder de export în care ai drept de scriere.")

    report["warnings"] = warnings
    return report


def format_diagnostics(report: dict[str, object]) -> str:
    """Format diagnostic results as readable Romanian text for the desktop UI."""
    lines = [
        "RO AUDIO STUDIO — DIAGNOSTIC",
        "",
        f"Windows / sistem: {report['operating_system']}",
        f"Arhitectură: {report['architecture']}",
        f"Python: {report['python']} "
        f"({'recomandat' if report['python_supported'] else 'în afara versiunii recomandate pentru Coqui'})",
        f"Tkinter: {'disponibil' if report['tkinter_available'] else 'lipsește'}",
        f"PyTorch: {'instalat' if report['pytorch_installed'] else 'neinstalat'}",
        f"Coqui TTS: {'instalat' if report['coqui_installed'] else 'neinstalat'}",
        f"CUDA: {'disponibil' if report['cuda_available'] else 'indisponibil / CPU'}",
        f"GPU: {report['cuda_device'] or 'nedetectat'}",
        f"Cache modele: {'există' if report['model_cache_exists'] else 'nu există încă'}",
        f"Export: {'scriere permisă' if report['output_writable'] else 'nu se poate scrie'}",
        f"Spațiu liber: {report['free_disk_gb'] if report['free_disk_gb'] is not None else 'necunoscut'} GB",
        "",
        "OBSERVAȚII",
    ]
    warnings = report["warnings"]
    if warnings:
        lines.extend(f"• {warning}" for warning in warnings)
    else:
        lines.append("• Nu au fost detectate probleme de mediu.")
    lines.extend(["", "Nicio instalare sau descărcare nu a fost pornită."])
    return "\n".join(lines)
