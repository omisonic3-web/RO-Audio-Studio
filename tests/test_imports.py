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

    def test_lufs_normalization_rejects_invalid_target_before_optional_import(self):
        from ro_audio_studio.services.audio_processing import process_wav
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "source.wav"
            with wave.open(str(source), "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(16000)
                wav.writeframes(b"\\x10\\x00" * 16000)
            with self.assertRaisesRegex(ValueError, "Ținta LUFS"):
                process_wav(source, Path(folder) / "out.wav", normalize=False, trim_silence=False, target_lufs=-40)

    def test_lufs_normalization_reports_optional_dependency(self):
        from ro_audio_studio.services.audio_processing import process_wav
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "source.wav"
            with wave.open(str(source), "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(16000)
                wav.writeframes(b"\\x10\\x00" * 16000)
            with patch.dict(sys.modules, {"pyloudnorm": None}):
                with self.assertRaisesRegex(RuntimeError, "requirements-audio.txt"):
                    process_wav(source, Path(folder) / "out.wav", normalize=False, trim_silence=False, target_lufs=-16)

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

    def test_text_segmentation_preserves_sentence_order_and_limits_size(self):
        from ro_audio_studio.services.text_segmentation import split_text
        parts = split_text("Prima propoziție. A doua propoziție este ceva mai lungă! A treia.", max_chars=40)
        self.assertEqual(" ".join(parts), "Prima propoziție. A doua propoziție este ceva mai lungă! A treia.")
        self.assertTrue(all(len(part) <= 40 for part in parts))

    def test_segmented_generation_combines_wav_and_keeps_individual_segments(self):
        import struct
        from ro_audio_studio.services.generation import VoiceGenerationService

        class FakeEngine:
            def __init__(self):
                self.calls = []

            def generate(self, request):
                self.calls.append(request.text)
                with wave.open(str(request.output_path), "wb") as wav:
                    wav.setnchannels(1)
                    wav.setsampwidth(2)
                    wav.setframerate(8000)
                    wav.writeframes(struct.pack("<h", 1000) * 800)
                return request.output_path

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            speaker = root / "speaker.wav"
            with wave.open(str(speaker), "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(16000)
                wav.writeframes(b"\\x00\\x00" * 16000)
            engine = FakeEngine()
            output = root / "final.wav"
            service = VoiceGenerationService(engine=engine)
            result = service.generate(
                "Prima propoziție. " + ("Acesta este un text suficient de lung. " * 8),
                str(speaker),
                output,
                keep_segments=True,
                max_segment_chars=80,
                gap_ms=100,
            )
            self.assertTrue(result.is_file())
            self.assertGreater(len(engine.calls), 1)
            self.assertEqual(len(list((root / "final_segments").glob("*.wav"))), len(engine.calls))
            with wave.open(str(output), "rb") as wav:
                self.assertEqual(wav.getframerate(), 8000)
                self.assertGreater(wav.getnframes(), 800 * len(engine.calls))

    def test_audio_timeline_combines_in_selected_order_with_gap(self):
        import struct
        from ro_audio_studio.services.audio_timeline import combine_segments
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            paths = []
            for name, value in (("a.wav", 100), ("b.wav", 200)):
                path = root / name
                with wave.open(str(path), "wb") as wav:
                    wav.setnchannels(1)
                    wav.setsampwidth(2)
                    wav.setframerate(8000)
                    wav.writeframes(struct.pack("<h", value) * 80)
                paths.append(path)
            output = combine_segments([paths[1], paths[0]], root / "timeline.wav", gap_ms=10)
            with wave.open(str(output), "rb") as wav:
                samples = struct.unpack("<" + "h" * wav.getnframes(), wav.readframes(wav.getnframes()))
            self.assertEqual(samples[:80], (200,) * 80)
            self.assertEqual(samples[160:240], (100,) * 80)
            self.assertEqual(len(samples), 240)

    def test_audio_timeline_rejects_mixed_sample_rates_and_source_overwrite(self):
        from ro_audio_studio.services.audio_timeline import combine_segments
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            first, second = root / "first.wav", root / "second.wav"
            for path, rate in ((first, 8000), (second, 16000)):
                with wave.open(str(path), "wb") as wav:
                    wav.setnchannels(1)
                    wav.setsampwidth(2)
                    wav.setframerate(rate)
                    wav.writeframes(b"\\x00\\x00" * 100)
            with self.assertRaisesRegex(ValueError, "același format"):
                combine_segments([first, second], root / "out.wav")
            with self.assertRaisesRegex(ValueError, "diferit"):
                combine_segments([first], first)


    def test_timeline_project_round_trip_preserves_order_and_gap(self):
        from ro_audio_studio.services.timeline_project import save_timeline_project, load_timeline_project
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            first, second = root / "first.wav", root / "second.wav"
            for path in (first, second):
                with wave.open(str(path), "wb") as wav:
                    wav.setnchannels(1)
                    wav.setsampwidth(2)
                    wav.setframerate(16000)
                    wav.writeframes(b"\\x00\\x00" * 100)
            project_file = root / "session.roaudio"
            save_timeline_project([second, first], project_file, gap_ms=425, project_name="Test sesiune")
            loaded = load_timeline_project(project_file)
            self.assertEqual(loaded["paths"], [second, first])
            self.assertEqual(loaded["gap_ms"], 425)
            self.assertEqual(loaded["project_name"], "Test sesiune")
            self.assertEqual(loaded["missing_files"], [])

    def test_timeline_project_reports_missing_audio_without_losing_reference(self):
        import json
        from ro_audio_studio.services.timeline_project import load_timeline_project
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            missing = root / "moved" / "segment.wav"
            project_file = root / "session.roaudio"
            project_file.write_text(json.dumps({
                "format": "ro-audio-studio-timeline",
                "format_version": 1,
                "project_name": "Recuperare",
                "gap_ms": 250,
                "segments": [str(missing)],
            }), encoding="utf-8")
            loaded = load_timeline_project(project_file)
            self.assertEqual(loaded["paths"], [missing])
            self.assertEqual(loaded["missing_files"], [missing])

    def test_timeline_project_rejects_invalid_gap_and_format(self):
        import json
        from ro_audio_studio.services.timeline_project import save_timeline_project, load_timeline_project
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            audio = root / "segment.wav"
            with wave.open(str(audio), "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(16000)
                wav.writeframes(b"\\x00\\x00" * 100)
            with self.assertRaises(ValueError):
                save_timeline_project([audio], root / "bad.roaudio", gap_ms=4000)
            invalid = root / "invalid.roaudio"
            invalid.write_text(json.dumps({
                "format": "ro-audio-studio-timeline",
                "format_version": 1,
                "project_name": "Invalid",
                "gap_ms": 4000,
                "segments": [str(audio)],
            }), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "pauzei"):
                load_timeline_project(invalid)


    def test_timeline_waveform_peaks_are_normalized_and_downsampled(self):
        import struct
        from ro_audio_studio.services.audio_timeline import waveform_peaks
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "waveform.wav"
            values = [0, 16384, -8192, 0, 32767, 0, -32768, 0]
            with wave.open(str(source), "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(16000)
                wav.writeframes(struct.pack("<" + "h" * len(values), *values))
            peaks = waveform_peaks(source, points=4)
            self.assertEqual(len(peaks), 4)
            self.assertAlmostEqual(peaks[0], 0.5, places=3)
            self.assertAlmostEqual(peaks[1], 0.25, places=3)
            self.assertAlmostEqual(peaks[2], 32767 / 32768, places=5)
            self.assertAlmostEqual(peaks[3], 1.0, places=5)
            with self.assertRaises(ValueError):
                waveform_peaks(source, points=0)


    def test_audio_timeline_applies_per_segment_gain_and_clips_pcm16(self):
        import struct
        from ro_audio_studio.services.audio_timeline import combine_segments
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            first, second = root / "first.wav", root / "second.wav"
            for path, sample in ((first, 10000), (second, 20000)):
                with wave.open(str(path), "wb") as wav:
                    wav.setnchannels(1)
                    wav.setsampwidth(2)
                    wav.setframerate(8000)
                    wav.writeframes(struct.pack("<h", sample) * 4)
            output = combine_segments([first, second], root / "mixed.wav", gap_ms=0, volumes=[0.5, 2.0])
            with wave.open(str(output), "rb") as wav:
                samples = struct.unpack("<" + "h" * wav.getnframes(), wav.readframes(wav.getnframes()))
            self.assertEqual(samples[:4], (5000,) * 4)
            self.assertEqual(samples[4:], (32767,) * 4)
            with self.assertRaisesRegex(ValueError, "fiecare segment"):
                combine_segments([first, second], root / "bad.wav", volumes=[1.0])
            with self.assertRaisesRegex(ValueError, "200%"):
                combine_segments([first], root / "bad_gain.wav", volumes=[2.5])

    def test_segment_preview_renders_current_volume_and_fades_without_touching_source(self):
        import struct
        from ro_audio_studio.services.audio_timeline import render_segment_preview
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "source.wav"
            with wave.open(str(source), "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(1000)
                wav.writeframes(struct.pack("<" + "h" * 8, *([10000] * 8)))
            original = source.read_bytes()
            output = render_segment_preview(source, root / "preview.wav", volume=0.5, fade_in_ms=4, fade_out_ms=4)
            with wave.open(str(output), "rb") as wav:
                samples = struct.unpack("<" + "h" * wav.getnframes(), wav.readframes(wav.getnframes()))
            self.assertEqual(samples, (0, 1250, 2500, 3750, 3750, 2500, 1250, 0))
            self.assertEqual(source.read_bytes(), original)
            self.assertNotEqual(source, output)

    def test_timeline_fades_are_applied_independently_and_preserve_sources(self):
        import struct
        from ro_audio_studio.services.audio_timeline import combine_segments
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "fade.wav"
            values = [10000] * 8
            with wave.open(str(source), "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(1000)
                wav.writeframes(struct.pack("<" + "h" * len(values), *values))
            original = source.read_bytes()
            output = combine_segments([source], root / "faded.wav", gap_ms=0, fade_ins_ms=[4], fade_outs_ms=[4])
            with wave.open(str(output), "rb") as wav:
                actual = struct.unpack("<" + "h" * wav.getnframes(), wav.readframes(wav.getnframes()))
            self.assertEqual(actual, (0, 2500, 5000, 7500, 7500, 5000, 2500, 0))
            self.assertEqual(source.read_bytes(), original)

    def test_timeline_rejects_invalid_fade_settings(self):
        from ro_audio_studio.services.audio_timeline import combine_segments
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "source.wav"
            with wave.open(str(source), "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(8000)
                wav.writeframes(b"\\x01\\x00" * 20)
            with self.assertRaisesRegex(ValueError, "fade-in"):
                combine_segments([source], root / "bad.wav", fade_ins_ms=[6000])
            with self.assertRaisesRegex(ValueError, "fade-out"):
                combine_segments([source], root / "bad.wav", fade_outs_ms=[-1])

    def test_timeline_project_round_trip_preserves_segment_fades(self):
        from ro_audio_studio.services.timeline_project import save_timeline_project, load_timeline_project
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "segment.wav"
            with wave.open(str(source), "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(16000)
                wav.writeframes(b"\\x00\\x00" * 100)
            project_file = root / "fades.roaudio"
            save_timeline_project([source], project_file, fade_ins_ms=[125], fade_outs_ms=[350])
            loaded = load_timeline_project(project_file)
            self.assertEqual(loaded["fade_ins_ms"], [125])
            self.assertEqual(loaded["fade_outs_ms"], [350])

    def test_timeline_project_round_trip_preserves_segment_volumes(self):
        from ro_audio_studio.services.timeline_project import save_timeline_project, load_timeline_project
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            first, second = root / "first.wav", root / "second.wav"
            for path in (first, second):
                with wave.open(str(path), "wb") as wav:
                    wav.setnchannels(1)
                    wav.setsampwidth(2)
                    wav.setframerate(16000)
                    wav.writeframes(b"\\x00\\x00" * 10)
            project_file = root / "volumes.roaudio"
            save_timeline_project([first, second], project_file, volumes=[0.75, 1.5])
            loaded = load_timeline_project(project_file)
            self.assertEqual(loaded["volumes"], [0.75, 1.5])

    def test_timeline_project_defaults_legacy_projects_to_unity_volume(self):
        import json
        from ro_audio_studio.services.timeline_project import load_timeline_project
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            audio = root / "segment.wav"
            with wave.open(str(audio), "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(16000)
                wav.writeframes(b"\\x00\\x00" * 10)
            project_file = root / "legacy.roaudio"
            project_file.write_text(json.dumps({
                "format": "ro-audio-studio-timeline",
                "format_version": 1,
                "project_name": "Legacy",
                "gap_ms": 250,
                "segments": [str(audio)],
            }), encoding="utf-8")
            self.assertEqual(load_timeline_project(project_file)["volumes"], [1.0])

    def test_project_mixer_master_volume_and_crossfade(self):
        import struct
        from ro_audio_studio.services.audio_timeline import combine_segments, render_timeline_preview
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            first, second = root / "one.wav", root / "two.wav"
            for path, sample in ((first, 10000), (second, 20000)):
                with wave.open(str(path), "wb") as wav:
                    wav.setnchannels(1)
                    wav.setsampwidth(2)
                    wav.setframerate(1000)
                    wav.writeframes(struct.pack("<h", sample) * 10)
            original_first, original_second = first.read_bytes(), second.read_bytes()
            output = combine_segments(
                [first, second], root / "crossfade.wav", gap_ms=500,
                master_volume=0.5, crossfade_ms=4,
            )
            with wave.open(str(output), "rb") as wav:
                actual = struct.unpack("<" + "h" * wav.getnframes(), wav.readframes(wav.getnframes()))
            self.assertEqual(len(actual), 16)
            self.assertEqual(actual[:6], (5000,) * 6)
            self.assertEqual(actual[6:10], (5000, 6666, 8334, 10000))
            self.assertEqual(actual[-6:], (10000,) * 6)
            self.assertEqual(first.read_bytes(), original_first)
            self.assertEqual(second.read_bytes(), original_second)
            preview = render_timeline_preview(
                [first, second], root / "preview.wav", gap_ms=0, master_volume=0.25,
            )
            self.assertTrue(preview.is_file())
            with wave.open(str(preview), "rb") as wav:
                samples = struct.unpack("<" + "h" * wav.getnframes(), wav.readframes(wav.getnframes()))
            self.assertEqual(samples[:10], (2500,) * 10)

    def test_project_mixer_rejects_invalid_master_and_crossfade(self):
        from ro_audio_studio.services.audio_timeline import combine_segments
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "source.wav"
            with wave.open(str(source), "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(8000)
                wav.writeframes(b"\\x01\\x00" * 20)
            with self.assertRaisesRegex(ValueError, "master"):
                combine_segments([source], Path(folder) / "bad.wav", master_volume=2.1)
            with self.assertRaisesRegex(ValueError, "Crossfade"):
                combine_segments([source], Path(folder) / "bad.wav", crossfade_ms=4000)

    def test_timeline_project_round_trip_preserves_mixer_settings(self):
        from ro_audio_studio.services.timeline_project import save_timeline_project, load_timeline_project
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "clip.wav"
            with wave.open(str(source), "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(16000)
                wav.writeframes(b"\\x00\\x00" * 50)
            project_file = root / "mixer.roaudio"
            save_timeline_project([source], project_file, master_volume=1.35, crossfade_ms=425)
            loaded = load_timeline_project(project_file)
            self.assertEqual(loaded["master_volume"], 1.35)
            self.assertEqual(loaded["crossfade_ms"], 425)

    def test_legacy_timeline_project_defaults_mixer_settings(self):
        import json
        from ro_audio_studio.services.timeline_project import load_timeline_project
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "clip.wav"
            with wave.open(str(source), "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(16000)
                wav.writeframes(b"\\x00\\x00" * 10)
            project_file = root / "old.roaudio"
            project_file.write_text(json.dumps({
                "format": "ro-audio-studio-timeline", "format_version": 1,
                "project_name": "Old", "gap_ms": 250, "segments": [str(source)],
            }), encoding="utf-8")
            loaded = load_timeline_project(project_file)
            self.assertEqual(loaded["master_volume"], 1.0)
            self.assertEqual(loaded["crossfade_ms"], 0)


    def test_export_resamples_and_converts_channels_without_touching_source(self):
        import struct
        from ro_audio_studio.services.audio_timeline import combine_segments
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "mono.wav"
            with wave.open(str(source), "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(22050)
                wav.writeframes(struct.pack("<hhhh", 0, 1000, 2000, 3000))
            original = source.read_bytes()
            output = combine_segments(
                [source], root / "stereo48.wav", gap_ms=0,
                output_sample_rate=48000, output_channels=2,
            )
            with wave.open(str(output), "rb") as wav:
                self.assertEqual(wav.getframerate(), 48000)
                self.assertEqual(wav.getnchannels(), 2)
                self.assertEqual(wav.getsampwidth(), 2)
                self.assertEqual(wav.getnframes(), 9)
                samples = struct.unpack("<" + "h" * wav.getnframes() * 2, wav.readframes(wav.getnframes()))
            self.assertEqual(samples[0::2], samples[1::2])
            self.assertEqual(source.read_bytes(), original)

    def test_export_stereo_to_mono_averages_channels(self):
        import struct
        from ro_audio_studio.services.audio_timeline import combine_segments
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "stereo.wav"
            with wave.open(str(source), "wb") as wav:
                wav.setnchannels(2)
                wav.setsampwidth(2)
                wav.setframerate(44100)
                wav.writeframes(struct.pack("<hhhh", 1000, 3000, -1000, 1000))
            output = combine_segments([source], root / "mono.wav", gap_ms=0, output_channels=1)
            with wave.open(str(output), "rb") as wav:
                self.assertEqual(wav.getnchannels(), 1)
                self.assertEqual(struct.unpack("<hh", wav.readframes(2)), (2000, 0))

    def test_export_rejects_unsupported_sample_rate_and_channels(self):
        from ro_audio_studio.services.audio_timeline import combine_segments
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "source.wav"
            with wave.open(str(source), "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(16000)
                wav.writeframes(b"\\x00\\x00" * 10)
            with self.assertRaisesRegex(ValueError, "Frecvența"):
                combine_segments([source], root / "bad_rate.wav", output_sample_rate=32000)
            with self.assertRaisesRegex(ValueError, "canale"):
                combine_segments([source], root / "bad_channels.wav", output_channels=3)


if __name__ == "__main__":
    unittest.main()
