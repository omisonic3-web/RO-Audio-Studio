# RO Audio Studio

**Romanian AI Voice & Professional Audio Studio** — a local-first desktop workspace for Romanian speech generation, voice processing, sound effects, ambience and music.

> Status: early foundation (v0.2.0). The interface, modular engine contracts and local environment diagnostics are being built before heavyweight AI models are added.

## Goals

- Romanian-first text-to-speech workflow.
- Optional local AI engines; no cloud account required by the core application.
- CPU-friendly defaults, with GPU acceleration opt-in.
- Independent engines so TTS, SFX, ambience and music can evolve separately.
- WAV-first export; optional formats added through explicit integrations.
- Clear model/licence attribution and consent-aware voice cloning.

## Current foundation

- Desktop GUI built with Python's standard-library Tkinter.
- Voice workspace with Romanian text input, voice reference selection and generation settings.
- Pluggable TTS engine interface and optional Coqui XTTS-v2 adapter.
- Manual system diagnostics for Python, Tkinter, PyTorch, Coqui, CUDA, disk space and output-folder permissions.
- No AI model is downloaded automatically and no third-party package is required to open the interface.
- Sound workspace is reserved for the next implementation stage.

## Requirements

- Windows 10/11, macOS or Linux.
- Python 3.10–3.11 recommended for the optional Coqui TTS stack. Python 3.12+ may require a compatible PyTorch/Coqui release.
- Tkinter (usually included with Windows Python).

## Run the application

```powershell
git clone https://github.com/omisonic3-web/RO-Audio-Studio.git
cd RO-Audio-Studio
python app.py
```

## System diagnostics

Open the application and select **Diagnostic sistem** in the bottom-right corner. The check is manual and read-only except for a temporary write test in the configured export folder. It does not install dependencies, download models or upload any data.

## Optional Romanian TTS engine

The Coqui adapter is optional and may require a large model download, substantial RAM and CPU time. On systems with 2 GB VRAM, start with CPU mode.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements-tts.txt
```

Then choose **Coqui XTTS-v2** in the application. The first generation downloads model files unless already cached. Provide a WAV reference recording only when using voice conditioning/cloning, and only with the speaker's informed permission.

## Project structure

```text
app.py
src/ro_audio_studio/
  config.py
  engines/tts/
  services/
    diagnostics.py
    generation.py
  ui/main_window.py
tests/
```

## Privacy and consent

Voice reference recordings can contain biometric-like identifying information. Keep them local, obtain explicit permission from the speaker, and never use the tool to impersonate someone or mislead listeners. The app does not upload recordings.

## Roadmap

1. Foundation, desktop UI and environment diagnostics.
2. Reliable Romanian TTS engine integration and model diagnostics.
3. Voice library, pronunciation dictionary and audio post-processing.
4. Procedural sound effects and ambience.
5. Instrumental music tools, project management and export presets.
6. Packaging, tests and performance tuning.

## Licence

A project licence will be selected before public distribution. Check each integrated model and dependency licence independently.

## Romanian pronunciation dictionary

The TTS service performs lightweight whitespace cleanup and expands a few common Romanian abbreviations. You can add local pronunciation overrides in `data/pronunciation.json` as JSON key/value pairs. The left side is matched as a whole word or phrase (case-insensitive); the right side is the text spoken by the TTS engine. This is a simple text substitution layer, not a phoneme editor. Invalid or missing files are ignored safely.
