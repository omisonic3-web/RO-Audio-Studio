import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


class RomanianTextPreprocessingTests(unittest.TestCase):
    def test_whitespace_and_abbreviations(self):
        from ro_audio_studio.services.text_preprocessing import preprocess_romanian_text

        actual = preprocess_romanian_text("  Bună   ziua, dl. Popescu!\n\n\nVă rog.  ")
        self.assertEqual(actual, "Bună ziua, domnul Popescu!\n\nVă rog.")

    def test_custom_pronunciation_is_case_insensitive_and_word_bounded(self):
        from ro_audio_studio.services.text_preprocessing import preprocess_romanian_text

        actual = preprocess_romanian_text(
            "Merg la București, apoi în Bucureșteni.",
            {"București": "Bu-cu-rești"},
        )
        self.assertEqual(actual, "Merg la Bu-cu-rești, apoi în Bucureșteni.")

    def test_empty_text_is_safe(self):
        from ro_audio_studio.services.text_preprocessing import preprocess_romanian_text

        self.assertEqual(preprocess_romanian_text("   "), "")


if __name__ == "__main__":
    unittest.main()
