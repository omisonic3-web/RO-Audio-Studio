import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


class FoundationTests(unittest.TestCase):
    def test_core_modules_import_without_ai_dependencies(self):
        from ro_audio_studio.engines.tts import CoquiXTTS, TTSRequest
        from ro_audio_studio.services.generation import VoiceGenerationService

        self.assertEqual(CoquiXTTS.name, "Coqui XTTS-v2")
        self.assertTrue(callable(VoiceGenerationService))
        self.assertTrue(TTSRequest)


if __name__ == "__main__":
    unittest.main()
