from pathlib import Path

from ro_audio_studio.engines.tts import CoquiXTTS, TTSRequest
from ro_audio_studio.services.text_preprocessing import preprocess_romanian_text


class VoiceGenerationService:
    def __init__(self, use_gpu: bool = False):
        self.engine = CoquiXTTS(use_gpu=use_gpu)

    def generate(self, text: str, speaker_wav: str, output_path: Path, speed: float = 1.0) -> Path:
        prepared_text = preprocess_romanian_text(text)
        if not prepared_text:
            raise ValueError("Textul este gol după pregătirea pentru pronunție.")

        request = TTSRequest(
            text=prepared_text,
            output_path=output_path,
            language="ro",
            speaker_wav=Path(speaker_wav) if speaker_wav else None,
            speed=speed,
        )
        return self.engine.generate(request)
