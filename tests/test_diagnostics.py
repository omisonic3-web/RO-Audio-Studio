import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


class DiagnosticsTests(unittest.TestCase):
    def test_diagnostics_return_expected_fields(self):
        from ro_audio_studio.services.diagnostics import run_diagnostics

        report = run_diagnostics()
        for key in (
            "python", "operating_system", "tkinter_available",
            "pytorch_installed", "coqui_installed", "output_writable",
            "warnings", "cuda_available",
        ):
            self.assertIn(key, report)
        self.assertIsInstance(report["warnings"], list)

    def test_report_formatter_is_readable(self):
        from ro_audio_studio.services.diagnostics import format_diagnostics

        report = {
            "operating_system": "Windows 11", "architecture": "AMD64",
            "python": "3.11.0", "python_supported": True,
            "tkinter_available": True, "pytorch_installed": False,
            "coqui_installed": False, "cuda_available": False,
            "cuda_device": None, "model_cache_exists": False,
            "output_writable": True, "free_disk_gb": 10.0,
            "warnings": ["Exemplu"],
        }
        rendered = format_diagnostics(report)
        self.assertIn("RO AUDIO STUDIO", rendered)
        self.assertIn("Exemplu", rendered)
        self.assertIn("Nicio instalare", rendered)


if __name__ == "__main__":
    unittest.main()
