"""Sentence-aware text segmentation for long Romanian TTS passages."""
from __future__ import annotations

import re


def split_text(text: str, max_chars: int = 240) -> list[str]:
    """Split text at paragraph/sentence boundaries, hard-splitting only long sentences."""
    if max_chars < 40:
        raise ValueError("Limita unui segment trebuie să fie de minimum 40 de caractere.")
    normalized = re.sub(r"\s+", " ", str(text or "")).strip()
    if not normalized:
        return []

    sentences = re.split(r"(?<=[.!?…])\s+", normalized)
    chunks: list[str] = []
    current = ""

    def add_piece(piece: str) -> None:
        nonlocal current
        piece = piece.strip()
        if not piece:
            return
        if len(piece) <= max_chars:
            candidate = f"{current} {piece}".strip()
            if len(candidate) <= max_chars:
                current = candidate
            else:
                if current:
                    chunks.append(current)
                current = piece
            return

        words = piece.split()
        for word in words:
            if len(word) > max_chars:
                if current:
                    chunks.append(current)
                    current = ""
                for start in range(0, len(word), max_chars):
                    part = word[start:start + max_chars]
                    if len(part) == max_chars:
                        chunks.append(part)
                    else:
                        current = part
                continue
            candidate = f"{current} {word}".strip()
            if len(candidate) <= max_chars:
                current = candidate
            else:
                if current:
                    chunks.append(current)
                current = word

    for sentence in sentences:
        add_piece(sentence)

    if current:
        chunks.append(current)
    return chunks
