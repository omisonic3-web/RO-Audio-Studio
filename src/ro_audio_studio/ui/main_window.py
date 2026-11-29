import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path

from ro_audio_studio.config import APP_NAME, APP_VERSION, OUTPUT_DIR
from ro_audio_studio.engines.tts import CoquiXTTS
from ro_audio_studio.services.diagnostics import format_diagnostics, run_diagnostics
from ro_audio_studio.services.generation import VoiceGenerationService


class MainWindow:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(f"{APP_NAME} · v{APP_VERSION}")
        self.root.geometry("1040x720")
        self.root.minsize(820, 600)
        self.root.configure(bg="#10141c")

        self.text_value = tk.StringVar()
        self.reference_value = tk.StringVar()
        self.output_value = tk.StringVar(value=str(OUTPUT_DIR / "voce_romana.wav"))
        self.speed_value = tk.DoubleVar(value=1.0)
        self.gpu_value = tk.BooleanVar(value=False)
        self.status_value = tk.StringVar(value="Pregătit · motorul AI se instalează separat")

        self._style()
        self._build()
        self._refresh_engine_status()

    def _style(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TFrame", background="#10141c")
        style.configure("Panel.TFrame", background="#19212d")
        style.configure("TLabel", background="#10141c", foreground="#e8edf5", font=("Segoe UI", 10))
        style.configure("Muted.TLabel", background="#10141c", foreground="#9aa8ba", font=("Segoe UI", 9))
        style.configure("Panel.TLabel", background="#19212d", foreground="#e8edf5", font=("Segoe UI", 10))
        style.configure("Title.TLabel", background="#10141c", foreground="#ffffff", font=("Segoe UI Semibold", 23))
        style.configure("Accent.TButton", font=("Segoe UI Semibold", 10), padding=(16, 10))
        style.configure("TNotebook", background="#10141c", borderwidth=0)
        style.configure("TNotebook.Tab", padding=(18, 10), background="#202a38", foreground="#dce5f1")
        style.map("TNotebook.Tab", background=[("selected", "#315f91")], foreground=[("selected", "#ffffff")])

    def _build(self):
        outer = ttk.Frame(self.root, padding=24)
        outer.pack(fill="both", expand=True)

        header = ttk.Frame(outer)
        header.pack(fill="x", pady=(0, 20))
        ttk.Label(header, text="RO AUDIO STUDIO", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            header,
            text="Studio local pentru voci românești și producție audio",
            style="Muted.TLabel",
        ).pack(anchor="w", pady=(4, 0))

        notebook = ttk.Notebook(outer)
        notebook.pack(fill="both", expand=True)

        voice_tab = ttk.Frame(notebook, padding=18)
        sound_tab = ttk.Frame(notebook, padding=18)
        notebook.add(voice_tab, text="  VOCE ROMÂNEASCĂ  ")
        notebook.add(sound_tab, text="  SUNETE & MUZICĂ  ")
        self._build_voice_tab(voice_tab)
        self._build_sound_tab(sound_tab)

        footer = ttk.Frame(outer)
        footer.pack(fill="x", pady=(14, 0))
        ttk.Label(footer, textvariable=self.status_value, style="Muted.TLabel").pack(side="left")
        ttk.Button(footer, text="Diagnostic sistem", command=self._show_diagnostics).pack(side="right")

    def _build_voice_tab(self, parent):
        ttk.Label(parent, text="Generator vocal", font=("Segoe UI Semibold", 16)).pack(anchor="w")
        ttk.Label(
            parent,
            text="Scrie textul în română, selectează o înregistrare vocală de referință și generează un fișier WAV.",
            style="Muted.TLabel",
            wraplength=850,
        ).pack(anchor="w", pady=(5, 14))

        ttk.Label(parent, text="Text de transformat în vorbire").pack(anchor="w")
        self.text_box = tk.Text(
            parent, height=8, wrap="word", bg="#19212d", fg="#f0f4fa",
            insertbackground="#ffffff", relief="flat", padx=12, pady=12,
            font=("Segoe UI", 11),
        )
        self.text_box.pack(fill="x", pady=(6, 14))
        self.text_box.insert("1.0", "Bun venit la RO Audio Studio! Acesta este primul nostru test de voce în limba română.")

        row = ttk.Frame(parent)
        row.pack(fill="x", pady=4)
        ttk.Label(row, text="Înregistrare WAV de referință").pack(side="left")
        ttk.Entry(row, textvariable=self.reference_value).pack(side="left", fill="x", expand=True, padx=10)
        ttk.Button(row, text="Alege fișier", command=self._choose_reference).pack(side="left")

        controls = ttk.Frame(parent)
        controls.pack(fill="x", pady=12)
        ttk.Label(controls, text="Viteză").pack(side="left")
        ttk.Scale(controls, from_=0.5, to=2.0, variable=self.speed_value, orient="horizontal", length=180).pack(side="left", padx=10)
        ttk.Label(controls, text="CPU implicit").pack(side="left", padx=(18, 6))
        ttk.Checkbutton(controls, text="Folosește GPU (experimental)", variable=self.gpu_value).pack(side="left")

        out_row = ttk.Frame(parent)
        out_row.pack(fill="x", pady=(4, 12))
        ttk.Label(out_row, text="Fișier rezultat").pack(side="left")
        ttk.Entry(out_row, textvariable=self.output_value).pack(side="left", fill="x", expand=True, padx=10)
        ttk.Button(out_row, text="Salvează în…", command=self._choose_output).pack(side="left")

        actions = ttk.Frame(parent)
        actions.pack(fill="x", pady=6)
        self.generate_button = ttk.Button(actions, text="GENEREAZĂ VOCEA", style="Accent.TButton", command=self._generate)
        self.generate_button.pack(side="left")
        ttk.Button(actions, text="Deschide folderul export", command=self._open_output_folder).pack(side="left", padx=10)

        self.voice_status = ttk.Label(parent, text="Motor: verificare…", style="Muted.TLabel", wraplength=850)
        self.voice_status.pack(anchor="w", pady=(14, 0))

    def _build_sound_tab(self, parent):
        ttk.Label(parent, text="Producție audio", font=("Segoe UI Semibold", 16)).pack(anchor="w")
        ttk.Label(
            parent,
            text="Spațiu pregătit pentru efecte sonore, ambianțe, muzică instrumentală și procesare audio.",
            style="Muted.TLabel",
            wraplength=850,
        ).pack(anchor="w", pady=(5, 18))
        cards = ttk.Frame(parent)
        cards.pack(fill="x")
        for title, description in [
            ("Efecte sonore", "UI, jocuri, mecanice, magice și cinematice"),
            ("Ambianțe", "Ploaie, furtună, pădure, apă, foc și vânt"),
            ("Muzică", "Instrumentală, MIDI și fundaluri pentru proiecte"),
            ("Procesare", "Normalizare, EQ, compresie și conversie"),
        ]:
            card = ttk.Frame(cards, style="Panel.TFrame", padding=16)
            card.pack(fill="x", pady=5)
            ttk.Label(card, text=title, style="Panel.TLabel", font=("Segoe UI Semibold", 11)).pack(anchor="w")
            ttk.Label(card, text=description, style="Panel.TLabel").pack(anchor="w", pady=(4, 0))

    def _refresh_engine_status(self):
        status = CoquiXTTS(use_gpu=self.gpu_value.get()).status()
        self.voice_status.configure(text=f"Motor: {status.message}")

    def _show_diagnostics(self):
        try:
            report = run_diagnostics()
            details = format_diagnostics(report)
            messagebox.showinfo("Diagnostic sistem", details)
        except Exception as exc:
            messagebox.showerror("Diagnostic", f"Verificarea a eșuat:\n{exc}")

    def _choose_reference(self):
        path = filedialog.askopenfilename(
            title="Alege înregistrarea vocală",
            filetypes=[("Fișiere WAV", "*.wav"), ("Toate fișierele", "*.*")],
        )
        if path:
            self.reference_value.set(path)

    def _choose_output(self):
        path = filedialog.asksaveasfilename(
            title="Salvează vocea generată",
            defaultextension=".wav",
            initialfile="voce_romana.wav",
            filetypes=[("Audio WAV", "*.wav")],
        )
        if path:
            self.output_value.set(path)

    def _open_output_folder(self):
        folder = Path(self.output_value.get()).expanduser().parent
        folder.mkdir(parents=True, exist_ok=True)
        import os
        os.startfile(str(folder)) if hasattr(os, "startfile") else messagebox.showinfo("Folder export", str(folder))

    def _generate(self):
        text = self.text_box.get("1.0", "end").strip()
        output = Path(self.output_value.get()).expanduser()
        reference = self.reference_value.get().strip()
        if not text:
            messagebox.showwarning("Text lipsă", "Introdu textul care trebuie rostit.")
            return
        if not reference:
            messagebox.showwarning("Referință vocală", "Alege o înregistrare WAV de referință pentru XTTS-v2.")
            return
        if output.suffix.lower() != ".wav":
            messagebox.showwarning("Format", "În această etapă exportul este WAV.")
            return

        self.generate_button.configure(state="disabled")
        self.status_value.set("Se pregătește motorul vocal…")

        def worker():
            try:
                service = VoiceGenerationService(use_gpu=self.gpu_value.get())
                result = service.generate(text, reference, output, float(self.speed_value.get()))
                self.root.after(0, lambda: self._generation_done(result))
            except Exception as exc:
                error = str(exc)
                self.root.after(0, lambda error=error: self._generation_failed(error))

        threading.Thread(target=worker, daemon=True).start()

    def _generation_done(self, path: Path):
        self.generate_button.configure(state="normal")
        self.status_value.set(f"Generare finalizată: {path}")
        messagebox.showinfo("Gata", f"Fișier audio creat:\n{path}")

    def _generation_failed(self, error: str):
        self.generate_button.configure(state="normal")
        self.status_value.set("Generarea nu a reușit.")
        messagebox.showerror("Eroare la generare", error)


def run():
    root = tk.Tk()
    MainWindow(root)
    root.mainloop()
