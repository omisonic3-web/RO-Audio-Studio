# RO Audio Studio

**Romanian AI Voice & Professional Audio Studio** — a local-first desktop workspace for Romanian speech generation and audio production.

> Status: early foundation. Romanian TTS workspace, sentence-aware segmented generation, optional per-segment WAV export, a non-destructive WAV timeline editor with project save/load, waveform previews, per-segment effects, project master volume and crossfade mixing, configurable WAV sample rate and channel export, LUFS loudness normalization, six voice presets, XTTS input validation, a local model manager, environment diagnostics, WAV processing and a local voice-reference library are available. AI model execution remains optional.

## Current features

- Romanian-first desktop GUI built with Python Tkinter.
- Optional Coqui XTTS-v2 adapter; CPU mode is the default.
- XTTS validates reference WAV format, sample rate and duration before loading the model. Long text is split into sentence-aware chunks, generated separately and assembled into one PCM WAV with configurable inter-segment silence. Individual segment WAVs can also be retained in a sibling folder.
- **Romanian voice presets:** Narrator, Audiobook, Documentary, Advertisement, Conversation and Expressive Voice. Each preset selects a practical starting speed; speed remains manually adjustable. Presets do not alter speaker identity or guarantee acting style.
- Manual environment diagnostics for Python, Tkinter, PyTorch, Coqui, CUDA, disk space and export permissions.
- Romanian text cleanup and local pronunciation overrides.
- **Voice Library:** import named WAV speaker references, add descriptions, select them for TTS and remove library entries. Import requires explicit confirmation that the recorded speaker gave permission. Files and metadata stay local.
- **WAV processing:** peak normalization, optional integrated loudness normalization (LUFS via the optional `pyloudnorm` package), leading/trailing silence trimming, fade-in/fade-out and Windows preview controls. LUFS gain is capped at -1 dBFS sample peak; if this ceiling is reached, the selected loudness target may not be achieved.
- Processing accepts uncompressed PCM WAV, 16-bit, mono or stereo. Other formats/bit depths are rejected clearly.
- Processing writes to a separate destination; it never overwrites the source.
- **Timeline editor:** view a compact waveform preview for the selected WAV segment, set each segment's volume independently (0–200%) and linear fade-in/fade-out (0–5000 ms), and save/reopen order, per-segment volume and fades, master volume, crossfade and pause settings in a `.roaudio` project file. Preview the complete project mix before export. The crossfade setting replaces the pause between clips while active. WAV export supports 22.05 kHz (compact), 44.1 kHz (CD), or 48 kHz (video), plus source/mono/stereo channel selection. Sample-rate conversion uses linear interpolation; stereo-to-mono uses channel averaging, and mono-to-stereo duplicates the mono signal. Mixer, volume, fades and export conversion are applied only to the rendered preview/export WAV; source files remain unchanged. The editor can render a temporary preview of the selected segment with its current volume and fades, play the untouched original for comparison, and stop playback. Projects reference the original WAV files rather than copying or modifying them; missing source files are reported when reopening.\n- No AI model is downloaded automatically and no audio is uploaded.

## Requirements

- Windows 10/11, macOS or Linux.
- Python 3.10–3.11 recommended for the optional Coqui stack.
- Tkinter (usually included with Windows Python).
- Basic WAV processing uses only Python's standard library. Optional LUFS normalization requires NumPy and pyloudnorm (`pip install -r requirements-audio.txt`). Audio preview currently uses Windows `winsound`.

## Run

```powershell
git clone https://github.com/omisonic3-web/RO-Audio-Studio.git
cd RO-Audio-Studio
python app.py
```

## Voice Library

Open **BIBLIOTECA VOCALĂ**, choose **Adaugă voce**, select a WAV PCM 16-bit mono/stereo recording, provide a label and optional description, and confirm you have the speaker's explicit permission. The app copies the recording into `data/voices/` and stores metadata in `data/voice_library.json`. Use **Folosește pentru TTS** to select a library entry as the XTTS reference. Removing an entry asks whether its copied WAV should also be deleted.

## WAV processing

Open **PROCESARE AUDIO**, choose a PCM WAV source and a different output path, select operations, then choose **PROCESEAZĂ ȘI EXPORTĂ WAV**. Preview buttons play source or processed WAV asynchronously on Windows; use **OPREȘTE REDAREA** to stop playback.

## Optional LUFS normalization

To enable integrated loudness measurement and normalization, install the optional audio requirements:

```powershell
pip install -r requirements-audio.txt
```

Choose a target such as -16 LUFS for podcast-style speech or -23 LUFS for an EBU-oriented programme. The processor applies a -1 dBFS sample-peak ceiling to reduce clipping risk; this is not a true-peak limiter, and the final loudness can remain below target when the ceiling prevents the required gain. Processing remains local.

## Optional Romanian TTS engine

The Coqui adapter is optional and can require a large model download, substantial RAM and CPU time. On systems with 2 GB VRAM, use CPU mode.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements-tts.txt
```

Use the **Descarcă modelul…** control in the voice tab to explicitly download model assets before generation. This step does not initialize inference or load model weights into RAM. The first generation loads XTTS-v2 for inference. The app checks the reference recording before starting that download/load step: use uncompressed PCM WAV, 16-bit, mono/stereo, at least 16 kHz and 0.5 seconds. Sentence splitting is enabled to help process longer passages in smaller parts. Use reference recordings only with the speaker's informed permission. Keep recordings local.

## Privacy and consent

Voice reference recordings can contain sensitive identifying audio. Obtain explicit permission, keep files local, and never use the tool to impersonate someone or mislead listeners. Library metadata and WAV files are not uploaded by the app.

## Roadmap

1. Foundation, desktop UI and environment diagnostics.
2. Reliable Romanian TTS integration and model diagnostics.
3. Voice library and pronunciation dictionary.
4. WAV processing and export presets.
5. Procedural sound effects, ambience and instrumental music.
6. Sentence-aware segmented generation and optional individual segment export.\n7. Packaging, tests and performance tuning.

## Licence

A project licence will be selected before public distribution. Check each integrated model and dependency licence independently.
