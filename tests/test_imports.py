import sys
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


class FoundationTests(unittest.TestCase):
    def test_model_manager_detects_local_xtts_files_without_ai_imports(self):
        from ro_audio_studio.services import model_manager
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            model_dir = root / model_manager.MODEL_FOLDER
            model_dir.mkdir()
            (model_dir / "config.json").write_text("{}", encoding="utf-8")
            (model_dir / "model.pth").write_bytes(b"weights")
            with patch.object(model_manager, "_cache_roots", return_value=(root,)):
                result = model_manager.inspect_model()
            self.assertTrue(result["installed"])
            self.assertEqual(Path(result["weights_path"]), model_dir / "model.pth")

    def test_model_manager_reports_missing_model_without_downloading(self):
        from ro_audio_studio.services import model_manager
        with patch.object(model_manager, "_cache_roots", return_value=()):
            result = model_manager.inspect_model()
        self.assertFalse(result["installed"])
        self.assertIsNone(result["path"])

    def test_romanian_voice_presets_are_available_and_valid(self):
        from ro_audio_studio.services.voice_presets import get_preset, list_presets
        self.assertEqual(len(list_presets()), 6)
        self.assertIn("Audiobook", list_presets())
        self.assertAlmostEqual(get_preset("Audiobook").speed, 0.92)
        with self.assertRaises(ValueError):
            get_preset("Preset inexistent")

    def test_core_modules_import_without_ai_dependencies(self):
        from ro_audio_studio.engines.tts import CoquiXTTS, TTSRequest
        from ro_audio_studio.services.generation import VoiceGenerationService
        self.assertEqual(CoquiXTTS.name, "Coqui XTTS-v2")
        self.assertTrue(callable(VoiceGenerationService))
        self.assertTrue(TTSRequest)

    def test_wav_processing_trims_normalizes_and_preserves_original(self):
        import struct
        from ro_audio_studio.services.audio_processing import process_wav
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "source.wav"
            target = Path(folder) / "processed.wav"
            samples = ([0] * 800) + ([1000] * 1600) + ([0] * 800)
            with wave.open(str(source), "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(8000)
                wav.writeframes(struct.pack("<" + "h" * len(samples), *samples))
            original_size = source.stat().st_size
            process_wav(source, target, fade_ms=0)
            with wave.open(str(target), "rb") as wav:
                self.assertEqual(wav.getnframes(), 1600)
                processed = struct.unpack("<" + "h" * 1600, wav.readframes(1600))
            self.assertGreater(max(processed), 28000)
            self.assertEqual(source.stat().st_size, original_size)

    def test_wav_processing_rejects_overwriting_source(self):
        from ro_audio_studio.services.audio_processing import process_wav
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "source.wav"
            with wave.open(str(source), "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(8000)
                wav.writeframes(b"\x00\x00" * 100)
            with self.assertRaises(ValueError):
                process_wav(source, source)

    def test_voice_library_requires_explicit_permission(self):
        from ro_audio_studio.services.voice_library import add_voice
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "reference.wav"
            with wave.open(str(source), "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(8000)
                wav.writeframes(b"\x01\x00" * 8000)
            with self.assertRaises(PermissionError):
                add_voice(source, "Voce test", permission_confirmed=False)

    def test_voice_library_copies_and_lists_local_reference(self):
        from ro_audio_studio.services import voice_library
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "reference.wav"
            with wave.open(str(source), "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(8000)
                wav.writeframes(b"\x01\x00" * 8000)
            with patch.object(voice_library, "PROJECT_ROOT", root), patch.object(voice_library, "DATA_DIR", root / "data"), patch.object(voice_library, "VOICE_DIR", root / "data" / "voices"), patch.object(voice_library, "INDEX_PATH", root / "data" / "voice_library.json"):
                entry = voice_library.add_voice(source, "Voce test", "Mostră", permission_confirmed=True)
                self.assertEqual(len(voice_library.list_voices()), 1)
                self.assertTrue((root / entry["file"]).is_file())
                self.assertTrue(voice_library.remove_voice(entry["id"], delete_audio=True))
                self.assertEqual(voice_library.list_voices(), [])

    def test_xtts_validates_reference_before_loading_model(self):
        from ro_audio_studio.engines.tts.coqui_xtts import CoquiXTTS
        from ro_audio_studio.engines.tts.base import TTSRequest
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            invalid = root / "low_rate.wav"
            with wave.open(str(invalid), "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(8000)
                wav.writeframes(b"\\x00\\x00" * 8000)
            engine = CoquiXTTS()
            with patch.object(engine, "_load") as load:
                with self.assertRaisesRegex(ValueError, "16 kHz"):
                    engine.generate(TTSRequest("Salut!", root / "out.wav", speaker_wav=invalid))
                load.assert_not_called()

    def test_xtts_passes_sentence_splitting_to_engine(self):
        from ro_audio_studio.engines.tts.coqui_xtts import CoquiXTTS
        from ro_audio_studio.engines.tts.base import TTSRequest

        class FakeEngine:
            def __init__(self):
                self.kwargs = None

            def tts_to_file(self, **kwargs):
                self.kwargs = kwargs
                Path(kwargs["file_path"]).write_bytes(b"fake wav output")

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            speaker = root / "speaker.wav"
            with wave.open(str(speaker), "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(16000)
                wav.writeframes(b"\\x00\\x00" * 16000)
            fake = FakeEngine()
            engine = CoquiXTTS()
            with patch.object(engine, "_load", return_value=fake):
                result = engine.generate(TTSRequest("Salut!", root / "out.wav", speaker_wav=speaker))
            self.assertTrue(result.is_file())
            self.assertTrue(fake.kwargs["split_sentences"])
            self.assertEqual(fake.kwargs["language"], "ro")
            self.assertEqual(fake.kwargs["speed"], 1.0)


if __name__ == "__main__":
    unittest.main()
