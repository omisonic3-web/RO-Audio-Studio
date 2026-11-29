from pathlib import Path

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

    def generate(self, request: TTSRequest) -> Path:
        text = request.text.strip()
        if not text:
            raise ValueError("Introdu textul care trebuie transformat în voce.")
        if request.language != "ro":
            raise ValueError("Această versiune este configurată pentru limba română (ro).")
        if not 0.5 <= request.speed <= 2.0:
            raise ValueError("Viteza trebuie să fie între 0.5 și 2.0.")

        output = Path(request.output_path)
        output.parent.mkdir(parents=True, exist_ok=True)
        engine = self._load()

        kwargs = {
            "text": text,
            "file_path": str(output),
            "language": "ro",
            "speed": request.speed,
        }
        if request.speaker_wav:
            speaker = Path(request.speaker_wav)
            if not speaker.is_file():
                raise FileNotFoundError(f"Înregistrarea vocală nu există: {speaker}")
            kwargs["speaker_wav"] = str(speaker)
        else:
            raise ValueError(
                "XTTS-v2 are nevoie de o înregistrare WAV de referință pentru voce. "
                "Adaugă o înregistrare pentru care ai permisiunea explicită a vorbitorului."
            )

        try:
            engine.tts_to_file(**kwargs)
        except Exception as exc:
            raise RuntimeError("Generarea vocală a eșuat: " + str(exc)) from exc

        if not output.is_file() or output.stat().st_size == 0:
            raise RuntimeError("Motorul nu a produs fișierul audio așteptat.")
        return output
