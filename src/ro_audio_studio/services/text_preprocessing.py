"""Romanian text cleanup and optional local pronunciation overrides."""
from __future__ import annotations

import json
import re
from pathlib import Path

from ro_audio_studio.config import PROJECT_ROOT

DEFAULT_ABBREVIATIONS = {
    "dna.": "doamna",
    "dl.": "domnul",
    "dr.": "doctor",
    "str.": "strada",
    "nr.": "numărul",
    "etc.": "etcetera",
    "ș.a.": "și altele",
}
DICTIONARY_PATH = PROJECT_ROOT / "data" / "pronunciation.json"


def load_pronunciation_dictionary(path: Path = DICTIONARY_PATH) -> dict[str, str]:
    """Load optional user substitutions. Invalid or missing files safely fall back to {}."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    if not isinstance(data, dict):
        return {}
    return {
        str(source).strip(): str(target).strip()
        for source, target in data.items()
        if str(source).strip() and str(target).strip()
    }


def preprocess_romanian_text(
    text: str,
    pronunciation_map: dict[str, str] | None = None,
) -> str:
    """Normalize whitespace and expand common abbreviations and custom pronunciations."""
    cleaned = str(text or "").replace("\u00a0", " ")
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    cleaned = re.sub(r" *\n *", "\n", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    cleaned = cleaned.strip()

    for abbreviation, expansion in DEFAULT_ABBREVIATIONS.items():
        pattern = re.compile(r"(?<!\w)" + re.escape(abbreviation), re.IGNORECASE)
        cleaned = pattern.sub(expansion, cleaned)

    substitutions = pronunciation_map if pronunciation_map is not None else load_pronunciation_dictionary()
    for source, target in sorted(substitutions.items(), key=lambda item: len(item[0]), reverse=True):
        source = str(source).strip()
        target = str(target).strip()
        if not source or not target:
            continue
        pattern = re.compile(r"(?<!\w)" + re.escape(source) + r"(?!\w)", re.IGNORECASE)
        cleaned = pattern.sub(lambda _match, replacement=target: replacement, cleaned)

    return cleaned
