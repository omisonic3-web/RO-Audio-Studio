from __future__ import annotations

import tempfile
import wave
from pathlib import Path

from ro_audio_studio.engines.tts import CoquiXTTS, TTSRequest
from ro_audio_studio.services.text_preprocessing import preprocess_romanian_text
from ro_audio_studio.services.text_segmentation import split_text


class VoiceGenerationService:
    def __init__(self, use_gpu: bool = False, engine=None):
        self.engine = engine or CoquiXTTS(use_gpu=use_gpu)

    @staticmethod
    def _combine_wav_files(segment_paths: list[Path], destination: Path, gap_ms: int = 250) -> Path:
        if not segment_paths:
            raise ValueError("Nu există segmente audio de combinat.")
        if gap_ms < 0 or gap_ms > 3000:
            raise ValueError("Pauza dintre segmente trebuie să fie între 0 și 3000 ms.")

        params = None
        frames: list[bytes] = []
        for path in segment_paths:
            try:
                with wave.open(str(path), "rb") as wav:
                    current = (wav.getnchannels(), wav.getsampwidth(), wav.getframerate(), wav.getcomptype())
                    if params is None:
                        params = current
                    elif current != params:
                        raise ValueError("Segmentele audio au formate WAV incompatibile.")
                    if wav.getcomptype() != "NONE" or wav.getsampwidth() != 2:
                        raise ValueError("Motorul trebuie să producă WAV PCM pe 16 biți.")
                    frames.append(wav.readframes(wav.getnframes()))
            except (wave.Error, EOFError) as exc:
                raise ValueError(f"Segment WAV invalid: {path.name}") from exc

        assert params is not None
        channels, sample_width, sample_rate, _compression = params
        silence = b"\x00" * int(sample_rate * gap_ms / 1000) * channels * sample_width
        destination.parent.mkdir(parents=True, exist_ok=True)
        with wave.open(str(destination), "wb") as output:
            output.setnchannels(channels)
            output.setsampwidth(sample_width)
            output.setframerate(sample_rate)
            for index, data in enumerate(frames):
                if index:
                    output.writeframes(silence)
                output.writeframes(data)
        return destination

    def generate(
        self,
        text: str,
        speaker_wav: str,
        output_path: Path,
        speed: float = 1.0,
        keep_segments: bool = False,
        gap_ms: int = 250,
        max_segment_chars: int = 240,
    ) -> Path:
        prepared_text = preprocess_romanian_text(text)
        if not prepared_text:
            raise ValueError("Textul este gol după pregătirea pentru pronunție.")

        segments = split_text(prepared_text, max_chars=max_segment_chars)
        output_path = Path(output_path).expanduser()
        speaker = Path(speaker_wav).expanduser() if speaker_wav else None
        if speaker and output_path.resolve() == speaker.resolve():
            raise ValueError("Fișierul rezultat nu poate suprascrie înregistrarea de referință.")

        output_path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="ro_audio_segments_") as temporary:
            temporary_dir = Path(temporary)
            generated: list[Path] = []
            for index, segment in enumerate(segments, start=1):
                segment_path = temporary_dir / f"segment_{index:03d}.wav"
                request = TTSRequest(
                    text=segment,
                    output_path=segment_path,
                    language="ro",
                    speaker_wav=speaker,
                    speed=speed,
                )
                generated_path = self.engine.generate(request)
                if not generated_path.is_file() or generated_path.stat().st_size == 0:
                    raise RuntimeError(f"Segmentul {index} nu a produs un fișier audio valid.")
                generated.append(generated_path)

            self._combine_wav_files(generated, output_path, gap_ms=gap_ms)

            if keep_segments:
                segment_folder = output_path.parent / f"{output_path.stem}_segments"
                segment_folder.mkdir(parents=True, exist_ok=True)
                for index, segment_path in enumerate(generated, start=1):
                    target = segment_folder / f"segment_{index:03d}.wav"
                    target.write_bytes(segment_path.read_bytes())

        return output_path
