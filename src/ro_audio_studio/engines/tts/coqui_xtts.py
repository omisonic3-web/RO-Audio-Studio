from pathlib import Path
import wave

from .base import EngineStatus, TTSRequest


class CoquiXTTS:
    """Optional Coqui XTTS-v2 adapter. Imports heavy dependencies only on use."""

    name = "Coqui XTTS-v2"

    def __init__(self, use_gpu: bool = False):
        self.use_gpu = use_gpu
        self._tts = None

    def status(self) -> EngineStatus:
        try:
            import TTS  # noqa: F401
            return EngineStatus(True, "Pachetul Coqui TTS este instalat. Modelul se încarcă la prima generare.")
        except ImportError:
            return EngineStatus(
                False,
                "Motorul nu este instalat. Consultă README.md și requirements-tts.txt.",
            )

    def _load(self):
        if self._tts is None:
            try:
                from TTS.api import TTS
            except ImportError as exc:
                raise RuntimeError(
                    "Lipsește pachetul Coqui TTS. Instalează dependențele opționale din requirements-tts.txt."
                ) from exc

            try:
                self._tts = TTS(
                    model_name="tts_models/multilingual/multi-dataset/xtts_v2",
                    progress_bar=True,
                    gpu=self.use_gpu,
                )
            except Exception as exc:
                raise RuntimeError(
                    "Modelul XTTS-v2 nu a putut fi încărcat. Verifică internetul la prima descărcare, "
                    "versiunile PyTorch/Coqui și memoria disponibilă. Detalii: " + str(exc)
                ) from exc
        return self._tts

    @staticmethod
    def _validate_speaker_wav(speaker: Path) -> None:
        if not speaker.is_file():
            raise FileNotFoundError(f"Înregistrarea vocală nu există: {speaker}")
        try:
            with wave.open(str(speaker), "rb") as wav:
                channels = wav.getnchannels()
                sample_width = wav.getsampwidth()
                frame_rate = wav.getframerate()
                frames = wav.getnframes()
                compression = wav.getcomptype()
        except (wave.Error, EOFError) as exc:
            raise ValueError("Referința vocală trebuie să fie un fișier WAV valid, necomprimat.") from exc

        if channels not in (1, 2):
            raise ValueError("Referința vocală trebuie să fie mono sau stereo.")
        if sample_width != 2 or compression != "NONE":
            raise ValueError("Referința vocală trebuie să fie WAV PCM pe 16 biți.")
        if frame_rate < 16000:
            raise ValueError("Referința vocală trebuie să aibă minimum 16 kHz.")
        if frames / float(frame_rate) < 0.5:
            raise ValueError("Referința vocală trebuie să aibă cel puțin 0,5 secunde.")

    def generate(self, request: TTSRequest) -> Path:
        text = request.text.strip()
        if not text:
            raise ValueError("Introdu textul care trebuie transformat în voce.")
        if request.language != "ro":
            raise ValueError("Această versiune este configurată pentru limba română (ro).")
        if not 0.5 <= request.speed <= 2.0:
            raise ValueError("Viteza trebuie să fie între 0.5 și 2.0.")

        if not request.speaker_wav:
            raise ValueError(
                "XTTS-v2 are nevoie de o înregistrare WAV de referință pentru voce. "
                "Adaugă o înregistrare pentru care ai permisiunea explicită a vorbitorului."
            )
        speaker = Path(request.speaker_wav).expanduser()
        self._validate_speaker_wav(speaker)

        output = Path(request.output_path).expanduser()
        if output.resolve() == speaker.resolve():
            raise ValueError("Fișierul rezultat nu poate suprascrie înregistrarea de referință.")
        output.parent.mkdir(parents=True, exist_ok=True)

        # Validate all user inputs before loading XTTS, which may download a large model.
        engine = self._load()
        kwargs = {
            "text": text,
            "file_path": str(output),
            "language": "ro",
            "speaker_wav": str(speaker),
            "speed": request.speed,
            "split_sentences": True,
        }

        try:
            engine.tts_to_file(**kwargs)
        except Exception as exc:
            raise RuntimeError("Generarea vocală a eșuat: " + str(exc)) from exc

        if not output.is_file() or output.stat().st_size == 0:
            raise RuntimeError("Motorul nu a produs fișierul audio așteptat.")
        return output
