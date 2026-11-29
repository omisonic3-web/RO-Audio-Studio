from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


@dataclass
class TTSRequest:
    text: str
    output_path: Path
    language: str = "ro"
    speaker_wav: Path | None = None
    speed: float = 1.0


@dataclass
class EngineStatus:
    available: bool
    message: str


class TTSEngine(Protocol):
    name: str

    def status(self) -> EngineStatus: ...
    def generate(self, request: TTSRequest) -> Path: ...
