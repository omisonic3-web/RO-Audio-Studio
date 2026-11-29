from pathlib import Path

from ro_audio_studio.engines.tts import CoquiXTTS, TTSRequest


class VoiceGenerationService:
    def __init__(self, use_gpu: bool = False):
        self.engine = CoquiXTTS(use_gpu=use_gpu)

    def generate(self, text: str, speaker_wav: str, output_path: Path, speed: float = 1.0) -> Path:
        request = TTSRequest(
            text=text,
            output_path=output_path,
            language="ro",
            speaker_wav=Path(speaker_wav) if speaker_wav else None,
            speed=speed,
        )
        return self.engine.generate(request)
