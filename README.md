# RO Audio Studio

**Romanian AI Voice & Professional Audio Studio** — a local-first desktop workspace for Romanian speech generation and audio production.

> Status: early foundation. The Romanian voice workspace, environment diagnostics and dependency-free WAV processing are available. AI model execution remains optional.

## Current features

- Romanian-first desktop GUI built with Python Tkinter.
- Optional Coqui XTTS-v2 adapter; CPU mode is the default.
- Manual environment diagnostics for Python, Tkinter, PyTorch, Coqui, CUDA, disk space and export permissions.
- Romanian text cleanup and local pronunciation overrides in `data/pronunciation.json`.
- WAV processing: peak normalization, leading/trailing silence trimming, fade-in/fade-out and Windows preview controls.
- Processing accepts uncompressed PCM WAV, 16-bit, mono or stereo. Other formats/bit depths are rejected clearly.
- Processing writes to a separate destination; it never overwrites the source.
- No AI model is downloaded automatically and no audio is uploaded.

## Requirements

- Windows 10/11, macOS or Linux.
- Python 3.10–3.11 recommended for the optional Coqui stack.
- Tkinter (usually included with Windows Python).
- WAV processing uses only Python's standard library. Audio preview currently uses Windows `winsound`.

## Run

```powershell
git clone https://github.com/omisonic3-web/RO-Audio-Studio.git
cd RO-Audio-Studio
python app.py
```

## WAV processing

Open the **PROCESARE AUDIO** tab, choose a PCM WAV source and a different output path, select operations, then choose **PROCESEAZĂ ȘI EXPORTĂ WAV**. Preview buttons play source or processed WAV asynchronously on Windows; use **OPREȘTE REDAREA** to stop playback.

## Optional Romanian TTS engine

The Coqui adapter is optional and can require a large model download, substantial RAM and CPU time. On systems with 2 GB VRAM, use CPU mode.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements-tts.txt
```

The first generation may download XTTS-v2 model files. Provide a WAV reference only when you have the speaker's informed permission. Keep recordings local.

## Project structure

```text
app.py
src/ro_audio_studio/
  engines/tts/
  services/
    audio_processing.py
    diagnostics.py
    generation.py
    text_preprocessing.py
  ui/main_window.py
tests/
```

## Privacy and consent

Voice reference recordings can contain biometric-like identifying information. Keep them local, obtain explicit permission, and never use the tool to impersonate someone or mislead listeners.

## Roadmap

1. Foundation, desktop UI and environment diagnostics.
2. Reliable Romanian TTS integration and model diagnostics.
3. Voice library and pronunciation dictionary.
4. WAV processing and export presets.
5. Procedural sound effects, ambience and instrumental music.
6. Packaging, tests and performance tuning.

## Licence

A project licence will be selected before public distribution. Check each integrated model and dependency licence independently.
