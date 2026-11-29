import os
import tempfile
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk
from pathlib import Path

from ro_audio_studio.config import APP_NAME, APP_VERSION, OUTPUT_DIR
from ro_audio_studio.engines.tts import CoquiXTTS
from ro_audio_studio.services.audio_processing import play_wav, process_wav, stop_playback
from ro_audio_studio.services.diagnostics import format_diagnostics, run_diagnostics
from ro_audio_studio.services.generation import VoiceGenerationService
from ro_audio_studio.services import voice_library
from ro_audio_studio.services.voice_presets import get_preset, list_presets
from ro_audio_studio.services import model_manager


class MainWindow:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(f"{APP_NAME} · v{APP_VERSION}")
        self.root.geometry("1240x860")
        self.root.minsize(980, 700)
        self.root.configure(bg="#0b1020")
        self.text_value = tk.StringVar()
        self.reference_value = tk.StringVar()
        self.output_value = tk.StringVar(value=str(OUTPUT_DIR / "voce_romana.wav"))
        self.speed_value = tk.DoubleVar(value=1.0)
        self.keep_segments_value = tk.BooleanVar(value=True)
        self.preset_value = tk.StringVar(value="Narator")
        self.preset_description = tk.StringVar(value=get_preset("Narator").description)
        self.status_value = tk.StringVar(value="Pregătit · generare vocală pe CPU")
        self.audio_input = tk.StringVar()
        self.audio_output = tk.StringVar(value=str(OUTPUT_DIR / "audio_procesat.wav"))
        self.audio_status = tk.StringVar(value="Alege un fișier WAV pentru a începe.")
        self.lufs_value = tk.BooleanVar(value=False)
        self.lufs_target_value = tk.StringVar(value="-16 LUFS · Podcast")
        self.library_status = tk.StringVar(value="Înregistrările sunt păstrate numai pe acest calculator.")
        self.model_status = tk.StringVar(value="Verificare model local…")
        self.voice_entries = []
        self._style()
        self._build()
        self._refresh_engine_status()
        self._refresh_voice_library()
        self._check_model_status()

    def _style(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        # Paletă premium: grafit, suprafețe ridicate și accent violet-albastru.
        self.colors = {
            "background": "#0b1020",
            "surface": "#121a2b",
            "surface_alt": "#182338",
            "border": "#26344d",
            "text": "#f4f7ff",
            "muted": "#91a0b8",
            "accent": "#7c8cff",
            "accent_hover": "#6879f2",
            "success": "#55d6a5",
        }
        bg = self.colors["background"]
        surface = self.colors["surface"]
        surface_alt = self.colors["surface_alt"]
        text = self.colors["text"]
        muted = self.colors["muted"]
        accent = self.colors["accent"]

        style.configure(".", font=("Segoe UI", 10))
        style.configure("TFrame", background=bg)
        style.configure("Panel.TFrame", background=surface, relief="flat")
        style.configure("TLabel", background=bg, foreground=text, font=("Segoe UI", 10))
        style.configure("Muted.TLabel", background=bg, foreground=muted, font=("Segoe UI", 9))
        style.configure("Panel.TLabel", background=surface, foreground=text, font=("Segoe UI", 10))
        style.configure("Title.TLabel", background=bg, foreground=text, font=("Segoe UI Semibold", 25))
        style.configure("Eyebrow.TLabel", background=bg, foreground=accent, font=("Segoe UI Semibold", 9))
        style.configure("TButton", background=surface_alt, foreground=text, borderwidth=0,
                        padding=(12, 8), font=("Segoe UI Semibold", 9), focusthickness=0)
        style.map("TButton", background=[("active", "#263653"), ("disabled", "#182033")],
                  foreground=[("disabled", "#66738a")])
        style.configure("Accent.TButton", background=accent, foreground="#ffffff",
                        font=("Segoe UI Semibold", 10), padding=(18, 11), borderwidth=0)
        style.map("Accent.TButton", background=[("active", self.colors["accent_hover"]),
                                                ("disabled", "#3c4568")])
        style.configure("TEntry", fieldbackground=surface_alt, foreground=text,
                        insertcolor=text, bordercolor=self.colors["border"], padding=8)
        style.configure("TCombobox", fieldbackground=surface_alt, background=surface_alt,
                        foreground=text, arrowcolor=text, padding=7)
        style.map("TCombobox", fieldbackground=[("readonly", surface_alt)],
                  foreground=[("readonly", text)])
        style.configure("TCheckbutton", background=bg, foreground=text, padding=4)
        style.map("TCheckbutton", background=[("active", bg)], foreground=[("active", text)])
        style.configure("TLabelframe", background=bg, foreground=muted, bordercolor=self.colors["border"])
        style.configure("TLabelframe.Label", background=bg, foreground=accent,
                        font=("Segoe UI Semibold", 9))
        style.configure("TNotebook", background=bg, borderwidth=0, tabmargins=(0, 0, 0, 0))
        style.configure("TNotebook.Tab", padding=(18, 12), background=surface,
                        foreground=muted, borderwidth=0, font=("Segoe UI Semibold", 9))
        style.map("TNotebook.Tab", background=[("selected", surface_alt), ("active", "#202e47")],
                  foreground=[("selected", text), ("active", text)])
        style.configure("Horizontal.TScale", background=bg, troughcolor=surface_alt)
        style.configure("TSpinbox", fieldbackground=surface_alt, foreground=text,
                        arrowcolor=text, padding=5)

    def _build(self):
        outer = ttk.Frame(self.root, padding=(22, 18))
        outer.pack(fill="both", expand=True)

        header = ttk.Frame(outer)
        header.pack(fill="x", pady=(0, 18))
        brand = ttk.Frame(header)
        brand.pack(side="left", fill="x", expand=True)
        mark = tk.Label(brand, text="R", bg="#7c8cff", fg="#ffffff",
                        font=("Segoe UI Black", 17), width=2, height=1, padx=4, pady=3)
        mark.pack(side="left", padx=(0, 12))
        title_area = ttk.Frame(brand)
        title_area.pack(side="left", fill="x")
        ttk.Label(title_area, text="RO AUDIO STUDIO", style="Title.TLabel").pack(anchor="w")
        ttk.Label(title_area, text="CREATIVE AUDIO WORKSPACE  ·  ROMÂNĂ FIRST",
                  style="Eyebrow.TLabel").pack(anchor="w", pady=(1, 0))

        system_chip = tk.Label(header, text="●  LOCAL  ·  CPU MODE",
                               bg="#142b2b", fg="#75dfb7",
                               font=("Segoe UI Semibold", 9), padx=13, pady=8)
        system_chip.pack(side="right", padx=(10, 0))
        version_chip = tk.Label(header, text=f"v{APP_VERSION}",
                                bg="#182338", fg="#aab8d0",
                                font=("Segoe UI", 9), padx=11, pady=8)
        version_chip.pack(side="right")

        # Navigare laterală: filele sunt păstrate, dar comenzile sunt grupate într-un meniu clar.
        try:
            ttk.Style().layout("Hidden.TNotebook.Tab", [])
        except tk.TclError:
            pass

        workspace = ttk.Frame(outer)
        workspace.pack(fill="both", expand=True)
        sidebar = tk.Frame(workspace, bg="#10182a", width=226,
                           highlightthickness=1, highlightbackground="#26344d")
        sidebar.pack(side="left", fill="y", padx=(0, 16))
        sidebar.pack_propagate(False)

        tk.Label(sidebar, text="SPAȚIU DE LUCRU", bg="#10182a", fg="#71819c",
                 font=("Segoe UI Semibold", 8), padx=18, pady=18).pack(anchor="w")
        self.navigation_buttons = {}
        self.section_pages = {}
        notebook = ttk.Notebook(workspace, style="Hidden.TNotebook")
        notebook.pack(side="left", fill="both", expand=True)

        sections = [
            ("home", "⌂", "Prezentare generală", "WORKSPACE"),
            ("voice", "◉", "Studio vocal", None),
            ("library", "♫", "Bibliotecă vocală", None),
            ("sound", "✧", "Sunete & muzică", "CREAȚIE"),
            ("process", "◌", "Procesare audio", None),
            ("timeline", "▤", "Editor segmente", None),
        ]
        for key, glyph, label, group in sections:
            if group:
                tk.Label(sidebar, text=group, bg="#10182a", fg="#71819c",
                         font=("Segoe UI Semibold", 8), padx=18, pady=12).pack(anchor="w")
            button = tk.Button(
                sidebar, text=f"  {glyph}     {label}", anchor="w",
                command=lambda selected=key: self._show_section(selected),
                bg="#10182a", fg="#aab8d0", activebackground="#202e47",
                activeforeground="#ffffff", relief="flat", bd=0,
                font=("Segoe UI Semibold", 9), padx=16, pady=12,
                cursor="hand2", highlightthickness=0
            )
            button.pack(fill="x", padx=9, pady=2)
            self.navigation_buttons[key] = button

        local_card = tk.Frame(sidebar, bg="#142b2b", padx=12, pady=12)
        local_card.pack(side="bottom", fill="x", padx=12, pady=14)
        tk.Label(local_card, text="●  MOD LOCAL", bg="#142b2b", fg="#75dfb7",
                 font=("Segoe UI Semibold", 9)).pack(anchor="w")
        tk.Label(local_card, text="Fișierele tale rămân\npe acest calculator.",
                 bg="#142b2b", fg="#a4b9b2", justify="left",
                 font=("Segoe UI", 8)).pack(anchor="w", pady=(5, 0))

        self.scroll_canvases = {}
        page_contents = {}
        for key in ("home", "voice", "library", "sound", "process", "timeline"):
            page = ttk.Frame(notebook)
            notebook.add(page, text=key)
            self.section_pages[key] = page
            page_contents[key] = self._create_scrollable_page(page, key)

        self.workspace_notebook = notebook
        self._build_home_tab(page_contents["home"])
        self._build_voice_tab(page_contents["voice"])
        self._build_library_tab(page_contents["library"])
        self._build_sound_tab(page_contents["sound"])
        self._build_process_tab(page_contents["process"])
        self._build_timeline_tab(page_contents["timeline"])
        self._show_section("home")

        footer = ttk.Frame(outer)
        footer.pack(fill="x", pady=(12, 0))
        ttk.Label(footer, textvariable=self.status_value, style="Muted.TLabel").pack(side="left")
        ttk.Button(footer, text="Diagnostic sistem", command=self._show_diagnostics).pack(side="right")

    def _create_scrollable_page(self, page, key):
        """Create a vertically scrollable content area for one workspace page."""
        container = ttk.Frame(page)
        container.pack(fill="both", expand=True)

        canvas = tk.Canvas(
            container, bg=self.colors["background"], highlightthickness=0,
            borderwidth=0, yscrollincrement=24
        )
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        content = ttk.Frame(canvas, padding=22)
        window_id = canvas.create_window((0, 0), window=content, anchor="nw")

        def update_scroll_region(_event=None):
            canvas.configure(scrollregion=canvas.bbox("all"))

        def fit_content_width(event):
            canvas.itemconfigure(window_id, width=event.width)

        content.bind("<Configure>", update_scroll_region)
        canvas.bind("<Configure>", fit_content_width)

        def activate_scroll(_event=None):
            self._active_scroll_canvas = canvas

        canvas.bind("<Enter>", activate_scroll)
        content.bind("<Enter>", activate_scroll)
        self.scroll_canvases[key] = canvas

        if not hasattr(self, "_mousewheel_bound"):
            self._active_scroll_canvas = canvas
            self.root.bind_all("<MouseWheel>", self._on_mousewheel)
            self.root.bind_all("<Button-4>", self._on_mousewheel)
            self.root.bind_all("<Button-5>", self._on_mousewheel)
            self._mousewheel_bound = True

        return content

    def _on_mousewheel(self, event):
        canvas = getattr(self, "_active_scroll_canvas", None)
        if canvas is None or not canvas.winfo_exists():
            return
        if getattr(event, "num", None) == 4:
            delta = -3
        elif getattr(event, "num", None) == 5:
            delta = 3
        else:
            delta = -int(event.delta / 120) if event.delta else 0
        if delta:
            canvas.yview_scroll(delta, "units")

    def _show_section(self, key):
        page = self.section_pages.get(key)
        if page is None:
            return
        self.workspace_notebook.select(page)
        self._active_scroll_canvas = self.scroll_canvases.get(key)
        for name, button in self.navigation_buttons.items():
            active = name == key
            button.configure(
                bg="#25345a" if active else "#10182a",
                fg="#ffffff" if active else "#aab8d0",
                activebackground="#25345a" if active else "#202e47",
            )
        self.status_value.set({
            "home": "Bun venit · alege un instrument din meniul lateral.",
            "voice": "Studio vocal · text-to-speech în limba română.",
            "library": "Bibliotecă vocală · gestionare locală.",
            "sound": "Sunete & muzică · spațiu de lucru în pregătire.",
            "process": "Procesare audio · instrumente WAV locale.",
            "timeline": "Editor segmente · proiecte audio non-distructive.",
        }.get(key, "Pregătit."))

    def _build_home_tab(self, parent):
        ttk.Label(parent, text="Bun venit în studio.", style="Eyebrow.TLabel").pack(anchor="w")
        ttk.Label(parent, text="Ce dorești să creezi astăzi?", style="Title.TLabel").pack(anchor="w", pady=(5, 4))
        ttk.Label(
            parent,
            text="Un spațiu simplu pentru voci românești și editare audio locală.",
            style="Muted.TLabel",
        ).pack(anchor="w", pady=(0, 22))

        hero = tk.Frame(parent, bg="#182642", padx=22, pady=22,
                        highlightthickness=1, highlightbackground="#30466d")
        hero.pack(fill="x", pady=(0, 18))
        tk.Label(hero, text="STUDIO VOCAL  ·  ROMÂNĂ", bg="#182642", fg="#a9b5ff",
                 font=("Segoe UI Semibold", 9)).pack(anchor="w")
        tk.Label(hero, text="Transformă textul în voce.", bg="#182642", fg="#ffffff",
                 font=("Segoe UI Semibold", 21)).pack(anchor="w", pady=(8, 5))
        tk.Label(hero, text="Scrie textul, alege vocea de referință și exportă rezultatul în WAV.",
                 bg="#182642", fg="#b3bfd4", font=("Segoe UI", 10)).pack(anchor="w")
        tk.Button(
            hero, text="Deschide Studio vocal  →", command=lambda: self._show_section("voice"),
            bg="#7c8cff", fg="#ffffff", activebackground="#6879f2",
            activeforeground="#ffffff", relief="flat", bd=0, padx=18, pady=11,
            font=("Segoe UI Semibold", 10), cursor="hand2"
        ).pack(anchor="w", pady=(18, 0))

        ttk.Label(parent, text="INSTRUMENTE", style="Eyebrow.TLabel").pack(anchor="w", pady=(4, 10))
        cards = ttk.Frame(parent)
        cards.pack(fill="x")
        items = [
            ("01", "Studio vocal", "Generează vorbire în limba română.", "voice"),
            ("02", "Bibliotecă vocală", "Organizează referințele WAV.", "library"),
            ("03", "Procesare audio", "Normalizează, curăță și exportă.", "process"),
            ("04", "Editor segmente", "Reordonează și mixează segmente.", "timeline"),
        ]
        for index, (number, title, description, key) in enumerate(items):
            card = tk.Frame(cards, bg="#121a2b", padx=16, pady=16,
                            highlightthickness=1, highlightbackground="#26344d")
            card.grid(row=index // 2, column=index % 2, sticky="nsew",
                      padx=(0 if index % 2 == 0 else 8, 8 if index % 2 == 0 else 0),
                      pady=6)
            tk.Label(card, text=number, bg="#121a2b", fg="#7c8cff",
                     font=("Segoe UI Semibold", 9)).pack(anchor="w")
            tk.Label(card, text=title, bg="#121a2b", fg="#f4f7ff",
                     font=("Segoe UI Semibold", 12)).pack(anchor="w", pady=(8, 4))
            tk.Label(card, text=description, bg="#121a2b", fg="#91a0b8",
                     font=("Segoe UI", 9), wraplength=280, justify="left").pack(anchor="w")
            tk.Button(
                card, text="Deschide  →", command=lambda selected=key: self._show_section(selected),
                bg="#202e47", fg="#dce5f5", activebackground="#2b3d5d",
                activeforeground="#ffffff", relief="flat", bd=0, padx=10, pady=7,
                font=("Segoe UI Semibold", 9), cursor="hand2"
            ).pack(anchor="w", pady=(12, 0))
        cards.grid_columnconfigure(0, weight=1)
        cards.grid_columnconfigure(1, weight=1)

    def _build_voice_tab(self, parent):
        ttk.Label(parent, text="Creează vocea ta", font=("Segoe UI Semibold", 18)).pack(anchor="w")
        ttk.Label(parent, text="Scrie textul în română, selectează o înregistrare vocală de referință și generează un fișier WAV.", style="Muted.TLabel", wraplength=850).pack(anchor="w", pady=(5, 14))
        ttk.Label(parent, text="Text de transformat în vorbire").pack(anchor="w")
        self.text_box = tk.Text(parent, height=8, wrap="word", bg="#19212d", fg="#f0f4fa", insertbackground="#ffffff", relief="flat", padx=12, pady=12, font=("Segoe UI", 11))
        self.text_box.pack(fill="x", pady=(6, 14))
        self.text_box.insert("1.0", "Bun venit la RO Audio Studio! Acesta este primul nostru test de voce în limba română.")
        row = ttk.Frame(parent)
        row.pack(fill="x", pady=4)
        ttk.Label(row, text="Înregistrare WAV de referință").pack(side="left")
        ttk.Entry(row, textvariable=self.reference_value).pack(side="left", fill="x", expand=True, padx=10)
        ttk.Button(row, text="Alege fișier", command=self._choose_reference).pack(side="left")
        ttk.Button(row, text="Din bibliotecă", command=self._use_selected_voice).pack(side="left", padx=(6, 0))
        preset_row = ttk.Frame(parent)
        preset_row.pack(fill="x", pady=(2, 4))
        ttk.Label(preset_row, text="Preset vocal").pack(side="left")
        preset_box = ttk.Combobox(preset_row, textvariable=self.preset_value, values=list_presets(), state="readonly", width=22)
        preset_box.pack(side="left", padx=10)
        preset_box.bind("<<ComboboxSelected>>", self._apply_voice_preset)
        ttk.Label(parent, textvariable=self.preset_description, style="Muted.TLabel", wraplength=850).pack(anchor="w", pady=(0, 5))
        controls = ttk.Frame(parent)
        controls.pack(fill="x", pady=8)
        ttk.Label(controls, text="Viteză (ajustabilă)").pack(side="left")
        ttk.Scale(controls, from_=0.5, to=2.0, variable=self.speed_value, orient="horizontal", length=180).pack(side="left", padx=10)
        ttk.Label(controls, text="Mod CPU · stabil").pack(side="left", padx=(18, 6))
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
        ttk.Checkbutton(parent, text="Păstrează și segmentele WAV individuale (recomandat)", variable=self.keep_segments_value).pack(anchor="w", pady=(4, 0))
        self.voice_status = ttk.Label(parent, text="Motor: verificare…", style="Muted.TLabel", wraplength=850)
        self.voice_status.pack(anchor="w", pady=(14, 0))
        model_panel = ttk.LabelFrame(parent, text="Model XTTS-v2 · administrare locală", padding=10)
        model_panel.pack(fill="x", pady=(12, 0))
        ttk.Label(model_panel, textvariable=self.model_status, style="Muted.TLabel", wraplength=800).pack(anchor="w", pady=(0, 8))
        model_actions = ttk.Frame(model_panel)
        model_actions.pack(anchor="w")
        ttk.Button(model_actions, text="Verifică modelul", command=self._check_model_status).pack(side="left")
        self.download_model_button = ttk.Button(model_actions, text="Descarcă modelul…", command=self._download_model)
        self.download_model_button.pack(side="left", padx=8)

    def _build_library_tab(self, parent):
        ttk.Label(parent, text="Biblioteca vocală", font=("Segoe UI Semibold", 18)).pack(anchor="w")
        ttk.Label(parent, text="Păstrează organizate înregistrările WAV folosite ca referințe pentru XTTS-v2. Fișierele și descrierile rămân pe calculatorul tău.", style="Muted.TLabel", wraplength=850).pack(anchor="w", pady=(5, 12))
        self.voice_list = tk.Listbox(parent, height=13, bg="#19212d", fg="#f0f4fa", selectbackground="#315f91", selectforeground="#ffffff", relief="flat", highlightthickness=0, font=("Segoe UI", 10), activestyle="none")
        self.voice_list.pack(fill="both", expand=True, pady=(0, 12))
        self.voice_list.bind("<Double-Button-1>", lambda _event: self._use_selected_voice())
        actions = ttk.Frame(parent)
        actions.pack(fill="x")
        ttk.Button(actions, text="Adaugă voce…", style="Accent.TButton", command=self._add_library_voice).pack(side="left")
        ttk.Button(actions, text="Folosește pentru TTS", command=self._use_selected_voice).pack(side="left", padx=8)
        ttk.Button(actions, text="Previzualizează", command=self._preview_library_voice).pack(side="left")
        ttk.Button(actions, text="Elimină", command=self._remove_library_voice).pack(side="left", padx=8)
        ttk.Button(actions, text="Reîmprospătează", command=self._refresh_voice_library).pack(side="right")
        ttk.Label(parent, textvariable=self.library_status, style="Muted.TLabel", wraplength=850).pack(anchor="w", pady=(12, 0))

    def _build_sound_tab(self, parent):
        ttk.Label(parent, text="Sunete & muzică", font=("Segoe UI Semibold", 18)).pack(anchor="w")
        ttk.Label(parent, text="Spațiu pregătit pentru efecte sonore, ambianțe și muzică instrumentală. Procesarea WAV este disponibilă în fila următoare.", style="Muted.TLabel", wraplength=850).pack(anchor="w", pady=(5, 18))
        for title, description in [
            ("Efecte sonore", "UI, jocuri, mecanice, magice și cinematice"),
            ("Ambianțe", "Ploaie, furtună, pădure, apă, foc și vânt"),
            ("Muzică", "Instrumentală, MIDI și fundaluri pentru proiecte"),
        ]:
            card = ttk.Frame(parent, style="Panel.TFrame", padding=16)
            card.pack(fill="x", pady=5)
            ttk.Label(card, text=title, style="Panel.TLabel", font=("Segoe UI Semibold", 11)).pack(anchor="w")
            ttk.Label(card, text=description, style="Panel.TLabel").pack(anchor="w", pady=(4, 0))

    def _build_process_tab(self, parent):
        ttk.Label(parent, text="Procesare audio", font=("Segoe UI Semibold", 18)).pack(anchor="w")
        ttk.Label(parent, text="Instrumente locale, fără AI și fără dependențe suplimentare. Originalul nu este modificat.", style="Muted.TLabel", wraplength=850).pack(anchor="w", pady=(5, 18))
        source = ttk.Frame(parent)
        source.pack(fill="x", pady=6)
        ttk.Label(source, text="Fișier sursă").pack(side="left")
        ttk.Entry(source, textvariable=self.audio_input).pack(side="left", fill="x", expand=True, padx=10)
        ttk.Button(source, text="Alege WAV…", command=self._choose_audio_input).pack(side="left")
        dest = ttk.Frame(parent)
        dest.pack(fill="x", pady=6)
        ttk.Label(dest, text="Fișier rezultat").pack(side="left")
        ttk.Entry(dest, textvariable=self.audio_output).pack(side="left", fill="x", expand=True, padx=10)
        ttk.Button(dest, text="Salvează în…", command=self._choose_audio_output).pack(side="left")
        self.normalize_value = tk.BooleanVar(value=True)
        self.trim_value = tk.BooleanVar(value=True)
        self.fade_value = tk.IntVar(value=20)
        options = ttk.LabelFrame(parent, text="Operațiuni", padding=14)
        options.pack(fill="x", pady=16)
        ttk.Checkbutton(options, text="Normalizează volumul la -1 dBFS (peak)", variable=self.normalize_value).pack(anchor="w", pady=4)
        lufs_row = ttk.Frame(options)
        lufs_row.pack(fill="x", pady=4)
        ttk.Checkbutton(lufs_row, text="Normalizează loudness (LUFS)", variable=self.lufs_value).pack(side="left")
        ttk.Combobox(
            lufs_row, textvariable=self.lufs_target_value, state="readonly", width=22,
            values=("-16 LUFS · Podcast", "-18 LUFS · Voce", "-19 LUFS · Mono", "-23 LUFS · EBU"),
        ).pack(side="left", padx=10)
        ttk.Label(options, text="LUFS folosește pyloudnorm opțional; plafonul de vârf este -1 dBFS. Dacă plafonul limitează câștigul, ținta LUFS poate să nu fie atinsă.", style="Muted.TLabel", wraplength=800).pack(anchor="w", pady=(2, 4))
        ttk.Checkbutton(options, text="Elimină liniștea de la început și sfârșit", variable=self.trim_value).pack(anchor="w", pady=4)
        fade_row = ttk.Frame(options)
        fade_row.pack(fill="x", pady=5)
        ttk.Label(fade_row, text="Fade in / out (ms)").pack(side="left")
        ttk.Scale(fade_row, from_=0, to=500, variable=self.fade_value, orient="horizontal", length=260).pack(side="left", padx=12)
        self.fade_label = ttk.Label(fade_row, text="20 ms")
        self.fade_label.pack(side="left")
        self.fade_value.trace_add("write", lambda *_: self.fade_label.configure(text=f"{self.fade_value.get()} ms"))
        actions = ttk.Frame(parent)
        actions.pack(fill="x", pady=8)
        ttk.Button(actions, text="PREVIZUALIZEAZĂ SURSĂ", command=self._preview_source).pack(side="left")
        ttk.Button(actions, text="PREVIZUALIZEAZĂ REZULTAT", command=self._preview_result).pack(side="left", padx=8)
        ttk.Button(actions, text="OPREȘTE REDAREA", command=self._stop_audio).pack(side="left")
        ttk.Button(parent, text="PROCESEAZĂ ȘI EXPORTĂ WAV", style="Accent.TButton", command=self._process_audio).pack(anchor="w", pady=14)
        ttk.Label(parent, textvariable=self.audio_status, style="Muted.TLabel", wraplength=850).pack(anchor="w", pady=8)


    def _build_timeline_tab(self, parent):
        self.timeline_paths = []
        self.timeline_volumes = []
        self.timeline_fade_ins = []
        self.timeline_fade_outs = []
        self.timeline_volume_value = tk.DoubleVar(value=100.0)
        self.timeline_fade_in_value = tk.IntVar(value=0)
        self.timeline_fade_out_value = tk.IntVar(value=0)
        self.timeline_gap = tk.IntVar(value=250)
        self.timeline_master_volume = tk.DoubleVar(value=100.0)
        self.timeline_crossfade = tk.IntVar(value=0)
        self.timeline_export_rate = tk.StringVar(value="48 kHz · Video")
        self.timeline_export_channels = tk.StringVar(value="Păstrează sursa")
        ttk.Label(parent, text="Editor de segmente", font=("Segoe UI Semibold", 18)).pack(anchor="w")
        ttk.Label(parent, text="Încarcă folderul cu segmente WAV generate. Reordonarea și eliminarea sunt non-distructive: fișierele originale nu sunt șterse sau modificate.", style="Muted.TLabel", wraplength=850).pack(anchor="w", pady=(5, 14))
        source = ttk.Frame(parent)
        source.pack(fill="x", pady=(0, 10))
        ttk.Button(source, text="Încarcă folder segmente…", command=self._timeline_load_folder).pack(side="left")
        ttk.Button(source, text="Adaugă fișiere WAV…", command=self._timeline_add_files).pack(side="left", padx=8)
        ttk.Button(source, text="Deschide proiect…", command=self._timeline_open_project).pack(side="left", padx=(8, 0))
        ttk.Button(source, text="Salvează proiect…", command=self._timeline_save_project).pack(side="left", padx=8)
        self.timeline_status = tk.StringVar(value="Niciun segment încărcat.")
        ttk.Label(parent, textvariable=self.timeline_status, style="Muted.TLabel").pack(anchor="w", pady=(0, 8))
        body = ttk.Frame(parent)
        body.pack(fill="both", expand=True)
        self.timeline_list = tk.Listbox(body, bg="#19212d", fg="#f0f4fa", selectbackground="#315f91", selectforeground="#ffffff", relief="flat", highlightthickness=0, font=("Segoe UI", 10), activestyle="none")
        self.timeline_list.pack(side="left", fill="both", expand=True)
        self.timeline_list.bind("<<ListboxSelect>>", lambda _event: self._timeline_selection_changed())
        controls = ttk.Frame(body)
        controls.pack(side="left", fill="y", padx=(12, 0))
        ttk.Button(controls, text="↑ Mută sus", command=lambda: self._timeline_move(-1)).pack(fill="x", pady=3)
        ttk.Button(controls, text="↓ Mută jos", command=lambda: self._timeline_move(1)).pack(fill="x", pady=3)
        ttk.Button(controls, text="Previzualizează original", command=self._timeline_preview).pack(fill="x", pady=(12, 3))
        ttk.Button(controls, text="Previzualizează efecte", command=self._timeline_preview_effects).pack(fill="x", pady=3)
        ttk.Button(controls, text="Oprește redarea", command=self._timeline_stop_preview).pack(fill="x", pady=3)
        ttk.Button(controls, text="Elimină din listă", command=self._timeline_remove).pack(fill="x", pady=3)
        ttk.Label(controls, text="Volum segment").pack(anchor="w", pady=(14, 2))
        self.timeline_volume_label = tk.StringVar(value="100%")
        ttk.Label(controls, textvariable=self.timeline_volume_label, style="Muted.TLabel").pack(anchor="w")
        self.timeline_volume_scale = ttk.Scale(controls, from_=0, to=200, variable=self.timeline_volume_value, command=self._timeline_set_volume)
        self.timeline_volume_scale.pack(fill="x", pady=4)
        ttk.Button(controls, text="Resetează la 100%", command=self._timeline_reset_volume).pack(fill="x", pady=3)
        ttk.Label(controls, text="Fade-in (ms)").pack(anchor="w", pady=(14, 2))
        ttk.Spinbox(controls, from_=0, to=5000, increment=50, textvariable=self.timeline_fade_in_value, width=8).pack(fill="x")
        ttk.Label(controls, text="Fade-out (ms)").pack(anchor="w", pady=(8, 2))
        ttk.Spinbox(controls, from_=0, to=5000, increment=50, textvariable=self.timeline_fade_out_value, width=8).pack(fill="x")
        self.timeline_fade_in_value.trace_add("write", self._timeline_set_fades)
        self.timeline_fade_out_value.trace_add("write", self._timeline_set_fades)
        waveform_header = ttk.Frame(parent)
        waveform_header.pack(fill="x", pady=(10, 4))
        ttk.Label(waveform_header, text="Formă de undă · segment selectat").pack(side="left")
        self.timeline_waveform_status = tk.StringVar(value="Selectează un segment pentru vizualizare.")
        ttk.Label(waveform_header, textvariable=self.timeline_waveform_status, style="Muted.TLabel").pack(side="right")
        self.waveform_canvas = tk.Canvas(parent, height=92, bg="#19212d", highlightthickness=0)
        self.waveform_canvas.pack(fill="x", pady=(0, 6))
        self.waveform_canvas.bind("<Configure>", lambda _event: self._timeline_draw_waveform())
        options = ttk.Frame(parent)
        options.pack(fill="x", pady=12)
        ttk.Label(options, text="Pauză (ms)").pack(side="left")
        ttk.Spinbox(options, from_=0, to=3000, increment=50, textvariable=self.timeline_gap, width=7).pack(side="left", padx=(6, 14))
        ttk.Label(options, text="Crossfade (ms)").pack(side="left")
        ttk.Spinbox(options, from_=0, to=3000, increment=50, textvariable=self.timeline_crossfade, width=7).pack(side="left", padx=6)
        mixer = ttk.LabelFrame(parent, text="Mixer proiect", padding=12)
        mixer.pack(fill="x", pady=(4, 10))
        ttk.Label(mixer, text="Volum master").pack(side="left")
        self.timeline_master_label = tk.StringVar(value="100%")
        ttk.Label(mixer, textvariable=self.timeline_master_label, style="Muted.TLabel").pack(side="left", padx=8)
        ttk.Scale(mixer, from_=0, to=200, variable=self.timeline_master_volume, command=self._timeline_set_master).pack(side="left", fill="x", expand=True, padx=10)
        ttk.Button(mixer, text="Resetează", command=self._timeline_reset_master).pack(side="right")
        ttk.Label(parent, text="Crossfade-ul înlocuiește pauza dintre segmente atunci când este activ.").pack(anchor="w")
        export_box = ttk.LabelFrame(parent, text="Setări export WAV · PCM 16-bit", padding=10)
        export_box.pack(fill="x", pady=(8, 4))
        ttk.Label(export_box, text="Frecvență").pack(side="left")
        ttk.Combobox(
            export_box, textvariable=self.timeline_export_rate, state="readonly", width=18,
            values=("22.05 kHz · Compact", "44.1 kHz · CD", "48 kHz · Video"),
        ).pack(side="left", padx=(6, 18))
        ttk.Label(export_box, text="Canale").pack(side="left")
        ttk.Combobox(
            export_box, textvariable=self.timeline_export_channels, state="readonly", width=18,
            values=("Păstrează sursa", "Mono", "Stereo"),
        ).pack(side="left", padx=6)
        preview_row = ttk.Frame(parent)
        preview_row.pack(fill="x", pady=(6, 4))
        ttk.Button(preview_row, text="PREVIZUALIZEAZĂ PROIECTUL COMPLET", command=self._timeline_preview_project).pack(side="left")
        ttk.Button(preview_row, text="OPREȘTE REDAREA", command=self._timeline_stop_preview).pack(side="left", padx=8)
        ttk.Button(parent, text="EXPORTĂ TIMELINE-UL ÎNTR-UN WAV", style="Accent.TButton", command=self._timeline_export).pack(anchor="w", pady=6)

    def _timeline_save_project(self):
        if not self.timeline_paths:
            messagebox.showwarning("Proiect gol", "Adaugă cel puțin un segment înainte de salvare.")
            return
        destination = filedialog.asksaveasfilename(
            title="Salvează proiectul RO Audio Studio",
            defaultextension=".roaudio",
            filetypes=[("Proiect RO Audio Studio", "*.roaudio")],
            initialfile="proiect_audio.roaudio",
        )
        if not destination:
            return
        try:
            from ro_audio_studio.services.timeline_project import save_timeline_project
            result = save_timeline_project(
                self.timeline_paths,
                destination,
                gap_ms=int(self.timeline_gap.get()),
                volumes=self.timeline_volumes,
                fade_ins_ms=self.timeline_fade_ins,
                fade_outs_ms=self.timeline_fade_outs,
                master_volume=float(self.timeline_master_volume.get()) / 100.0,
                crossfade_ms=int(self.timeline_crossfade.get()),
            )
            self.timeline_status.set(f"Proiect salvat: {result.name}")
            messagebox.showinfo(
                "Proiect salvat",
                f"Proiectul a fost salvat. Fișierele WAV originale nu au fost copiate sau modificate.\\n\\n{result}",
            )
        except Exception as exc:
            messagebox.showerror("Salvare proiect", str(exc))

    def _timeline_open_project(self):
        source = filedialog.askopenfilename(
            title="Deschide proiect RO Audio Studio",
            filetypes=[("Proiect RO Audio Studio", "*.roaudio"), ("Toate fișierele", "*.*")],
        )
        if not source:
            return
        try:
            from ro_audio_studio.services.timeline_project import load_timeline_project
            project = load_timeline_project(source)
            self.timeline_paths = project["paths"]
            self.timeline_volumes = project["volumes"]
            self.timeline_fade_ins = project["fade_ins_ms"]
            self.timeline_fade_outs = project["fade_outs_ms"]
            self.timeline_gap.set(project["gap_ms"])
            self.timeline_master_volume.set(project["master_volume"] * 100.0)
            self.timeline_crossfade.set(project["crossfade_ms"])
            self.timeline_master_label.set(f"{round(project['master_volume'] * 100)}%")
            self._timeline_refresh()
            missing = project["missing_files"]
            if missing:
                preview = "\\n".join(str(path) for path in missing[:5])
                extra = f"\\n… și încă {len(missing) - 5} fișiere." if len(missing) > 5 else ""
                self.timeline_status.set(
                    f"Proiect încărcat · {len(missing)} fișiere sursă lipsesc."
                )
                messagebox.showwarning(
                    "Unele segmente lipsesc",
                    "Proiectul a fost deschis, dar următoarele fișiere WAV nu au fost găsite.\\n"
                    "Mutarea fișierelor sursă după salvarea proiectului poate produce această situație.\\n\\n"
                    f"{preview}{extra}",
                )
            else:
                self.timeline_status.set(
                    f"Proiect: {project['project_name']} · {len(self.timeline_paths)} segmente încărcate."
                )
                messagebox.showinfo(
                    "Proiect deschis",
                    f"Proiectul „{project['project_name']}” a fost încărcat cu succes.",
                )
        except Exception as exc:
            messagebox.showerror("Deschidere proiect", str(exc))

    def _timeline_draw_waveform(self):
        if not hasattr(self, "waveform_canvas"):
            return
        canvas = self.waveform_canvas
        canvas.delete("all")
        width = max(canvas.winfo_width(), 100)
        height = max(canvas.winfo_height(), 40)
        center = height // 2
        canvas.create_line(0, center, width, center, fill="#405064")
        index = self._timeline_selected_index()
        if index is None or index >= len(self.timeline_paths):
            self.timeline_waveform_status.set("Selectează un segment pentru vizualizare.")
            return
        try:
            from ro_audio_studio.services.audio_timeline import waveform_peaks
            peaks = waveform_peaks(self.timeline_paths[index], points=max(1, width // 2))
            if not peaks:
                self.timeline_waveform_status.set("Fișier audio gol.")
                return
            for point, peak in enumerate(peaks):
                x = int(point * (width - 1) / max(1, len(peaks) - 1))
                amplitude = max(1, int(peak * (height * 0.44)))
                canvas.create_line(x, center - amplitude, x, center + amplitude, fill="#62a8ed", width=1)
            self.timeline_waveform_status.set(f"{self.timeline_paths[index].name} · {len(peaks)} puncte")
        except Exception as exc:
            self.timeline_waveform_status.set(f"Nu se poate afișa forma de undă: {exc}")

    def _timeline_refresh(self):
        self.timeline_list.delete(0, tk.END)
        while len(self.timeline_volumes) < len(self.timeline_paths):
            self.timeline_volumes.append(1.0)
        self.timeline_volumes = self.timeline_volumes[:len(self.timeline_paths)]
        for values in (self.timeline_fade_ins, self.timeline_fade_outs):
            values.extend([0] * (len(self.timeline_paths) - len(values)))
            del values[len(self.timeline_paths):]
        for index, path in enumerate(self.timeline_paths, start=1):
            position = index - 1
            volume = round(self.timeline_volumes[position] * 100)
            fade_in, fade_out = self.timeline_fade_ins[position], self.timeline_fade_outs[position]
            self.timeline_list.insert(tk.END, f"{index:02d}. {path.name}  ·  {volume}%  ·  IN {fade_in} ms / OUT {fade_out} ms")
        self.timeline_status.set(f"{len(self.timeline_paths)} segmente · ordinea din listă va fi folosită la export.")
        self._timeline_draw_waveform()
        selected = self._timeline_selected_index()
        if selected is not None and selected < len(self.timeline_volumes):
            self.timeline_volume_value.set(self.timeline_volumes[selected] * 100)
            self.timeline_volume_label.set(f"{round(self.timeline_volumes[selected] * 100)}%")
            self.timeline_fade_in_value.set(self.timeline_fade_ins[selected])
            self.timeline_fade_out_value.set(self.timeline_fade_outs[selected])
        else:
            self.timeline_volume_value.set(100.0)
            self.timeline_volume_label.set("100%")
            self.timeline_fade_in_value.set(0)
            self.timeline_fade_out_value.set(0)

    def _timeline_load_folder(self):
        folder = filedialog.askdirectory(title="Alege folderul cu segmente WAV")
        if folder:
            self.timeline_paths = sorted(Path(folder).glob("*.wav"), key=lambda item: item.name.lower())
            self.timeline_volumes = [1.0] * len(self.timeline_paths)
            self.timeline_fade_ins = [0] * len(self.timeline_paths)
            self.timeline_fade_outs = [0] * len(self.timeline_paths)
            self._timeline_refresh()

    def _timeline_add_files(self):
        files = filedialog.askopenfilenames(title="Adaugă segmente WAV", filetypes=[("Fișiere WAV", "*.wav")])
        known = {path.resolve() for path in self.timeline_paths}
        for item in files:
            path = Path(item)
            if path.resolve() not in known:
                self.timeline_paths.append(path)
                self.timeline_volumes.append(1.0)
                self.timeline_fade_ins.append(0)
                self.timeline_fade_outs.append(0)
                known.add(path.resolve())
        self._timeline_refresh()

    def _timeline_selected_index(self):
        selection = self.timeline_list.curselection()
        return selection[0] if selection else None

    def _timeline_move(self, offset):
        index = self._timeline_selected_index()
        if index is None:
            return
        target = index + offset
        if 0 <= target < len(self.timeline_paths):
            self.timeline_paths[index], self.timeline_paths[target] = self.timeline_paths[target], self.timeline_paths[index]
            self.timeline_volumes[index], self.timeline_volumes[target] = self.timeline_volumes[target], self.timeline_volumes[index]
            self.timeline_fade_ins[index], self.timeline_fade_ins[target] = self.timeline_fade_ins[target], self.timeline_fade_ins[index]
            self.timeline_fade_outs[index], self.timeline_fade_outs[target] = self.timeline_fade_outs[target], self.timeline_fade_outs[index]
            self._timeline_refresh()
            self.timeline_list.selection_set(target)

    def _timeline_remove(self):
        index = self._timeline_selected_index()
        if index is not None:
            self.timeline_paths.pop(index)
            self.timeline_volumes.pop(index)
            self.timeline_fade_ins.pop(index)
            self.timeline_fade_outs.pop(index)
            self._timeline_refresh()
            if self.timeline_paths:
                self.timeline_list.selection_set(min(index, len(self.timeline_paths) - 1))

    def _timeline_selection_changed(self):
        self._timeline_draw_waveform()
        index = self._timeline_selected_index()
        if index is not None and index < len(self.timeline_volumes):
            self.timeline_volume_value.set(self.timeline_volumes[index] * 100)
            self.timeline_volume_label.set(f"{round(self.timeline_volumes[index] * 100)}%")
            self.timeline_fade_in_value.set(self.timeline_fade_ins[index])
            self.timeline_fade_out_value.set(self.timeline_fade_outs[index])

    def _timeline_set_fades(self, *_args):
        index = self._timeline_selected_index()
        if index is None or index >= len(self.timeline_paths):
            return
        try:
            fade_in = max(0, min(5000, int(self.timeline_fade_in_value.get())))
            fade_out = max(0, min(5000, int(self.timeline_fade_out_value.get())))
        except (tk.TclError, ValueError):
            return
        self.timeline_fade_ins[index] = fade_in
        self.timeline_fade_outs[index] = fade_out
        self._timeline_refresh_labels()

    def _timeline_set_volume(self, value):
        index = self._timeline_selected_index()
        if index is None or index >= len(self.timeline_volumes):
            return
        gain = max(0.0, min(2.0, float(value) / 100.0))
        self.timeline_volumes[index] = gain
        self.timeline_volume_label.set(f"{round(gain * 100)}%")
        self._timeline_refresh_labels()

    def _timeline_refresh_labels(self):
        selected = self._timeline_selected_index()
        self.timeline_list.delete(0, tk.END)
        for index, path in enumerate(self.timeline_paths, start=1):
            position = index - 1
            volume = round(self.timeline_volumes[position] * 100)
            fade_in, fade_out = self.timeline_fade_ins[position], self.timeline_fade_outs[position]
            self.timeline_list.insert(tk.END, f"{index:02d}. {path.name}  ·  {volume}%  ·  IN {fade_in} ms / OUT {fade_out} ms")
        if selected is not None and selected < len(self.timeline_paths):
            self.timeline_list.selection_set(selected)

    def _timeline_set_master(self, value):
        gain = max(0.0, min(2.0, float(value) / 100.0))
        self.timeline_master_label.set(f"{round(gain * 100)}%")

    def _timeline_reset_master(self):
        self.timeline_master_volume.set(100.0)
        self.timeline_master_label.set("100%")

    def _timeline_reset_volume(self):
        index = self._timeline_selected_index()
        if index is None:
            return
        self.timeline_volumes[index] = 1.0
        self.timeline_volume_value.set(100.0)
        self.timeline_volume_label.set("100%")
        self._timeline_refresh_labels()

    def _timeline_preview(self):
        index = self._timeline_selected_index()
        if index is None:
            messagebox.showinfo("Editor segmente", "Selectează un segment pentru previzualizare.")
            return
        try:
            play_wav(self.timeline_paths[index])
        except Exception as exc:
            messagebox.showerror("Previzualizare", str(exc))

    def _timeline_stop_preview(self):
        try:
            stop_playback()
        except Exception:
            pass
        preview_path = getattr(self, "_timeline_preview_path", None)
        if preview_path:
            try:
                Path(preview_path).unlink(missing_ok=True)
            except OSError:
                pass
            self._timeline_preview_path = None
        self.timeline_status.set("Previzualizarea a fost oprită.")

    def _timeline_preview_effects(self):
        index = self._timeline_selected_index()
        if index is None or index >= len(self.timeline_paths):
            messagebox.showinfo("Editor segmente", "Selectează un segment pentru previzualizare.")
            return
        try:
            self._timeline_stop_preview()
            descriptor, preview_name = tempfile.mkstemp(prefix="ro_audio_preview_", suffix=".wav")
            os.close(descriptor)
            preview_path = Path(preview_name)
            from ro_audio_studio.services.audio_timeline import render_segment_preview
            render_segment_preview(
                self.timeline_paths[index],
                preview_path,
                volume=self.timeline_volumes[index],
                fade_in_ms=self.timeline_fade_ins[index],
                fade_out_ms=self.timeline_fade_outs[index],
            )
            self._timeline_preview_path = preview_path
            play_wav(preview_path)
            self.timeline_status.set(
                f"Previzualizare cu efecte: {self.timeline_paths[index].name} · "
                f"{round(self.timeline_volumes[index] * 100)}% · "
                f"IN {self.timeline_fade_ins[index]} ms / OUT {self.timeline_fade_outs[index]} ms"
            )
        except Exception as exc:
            self._timeline_stop_preview()
            messagebox.showerror("Previzualizare cu efecte", str(exc))

    def _timeline_preview_project(self):
        if not self.timeline_paths:
            messagebox.showwarning("Timeline gol", "Încarcă mai întâi segmente WAV.")
            return
        try:
            self._timeline_stop_preview()
            descriptor, preview_name = tempfile.mkstemp(prefix="ro_audio_project_preview_", suffix=".wav")
            os.close(descriptor)
            preview_path = Path(preview_name)
            from ro_audio_studio.services.audio_timeline import render_timeline_preview
            render_timeline_preview(
                self.timeline_paths, preview_path,
                gap_ms=int(self.timeline_gap.get()),
                volumes=self.timeline_volumes,
                fade_ins_ms=self.timeline_fade_ins,
                fade_outs_ms=self.timeline_fade_outs,
                master_volume=float(self.timeline_master_volume.get()) / 100.0,
                crossfade_ms=int(self.timeline_crossfade.get()),
            )
            self._timeline_preview_path = preview_path
            play_wav(preview_path)
            self.timeline_status.set(
                f"Previzualizare proiect complet · master {round(self.timeline_master_volume.get())}%"
            )
        except Exception as exc:
            self._timeline_stop_preview()
            messagebox.showerror("Previzualizare proiect", str(exc))

    def _timeline_export(self):
        if not self.timeline_paths:
            messagebox.showwarning("Timeline gol", "Încarcă sau adaugă mai întâi segmente WAV.")
            return
        destination = filedialog.asksaveasfilename(title="Exportă timeline", defaultextension=".wav", filetypes=[("WAV PCM", "*.wav")], initialfile="voce_editata.wav")
        if not destination:
            return
        try:
            from ro_audio_studio.services.audio_timeline import combine_segments
            result = combine_segments(
                self.timeline_paths, destination, gap_ms=int(self.timeline_gap.get()),
                volumes=self.timeline_volumes, fade_ins_ms=self.timeline_fade_ins,
                fade_outs_ms=self.timeline_fade_outs,
                master_volume=float(self.timeline_master_volume.get()) / 100.0,
                crossfade_ms=int(self.timeline_crossfade.get()),
                output_sample_rate={
                    "22.05 kHz · Compact": 22050,
                    "44.1 kHz · CD": 44100,
                    "48 kHz · Video": 48000,
                }[self.timeline_export_rate.get()],
                output_channels={
                    "Păstrează sursa": None, "Mono": 1, "Stereo": 2,
                }[self.timeline_export_channels.get()],
            )
            self.timeline_status.set(f"Export finalizat: {result}")
            messagebox.showinfo("Export reușit", f"Timeline exportat în:\n{result}")
        except Exception as exc:
            messagebox.showerror("Export timeline", str(exc))

    def _apply_voice_preset(self, _event=None):
        preset = get_preset(self.preset_value.get())
        self.speed_value.set(preset.speed)
        self.preset_description.set(preset.description + " Poți regla manual viteza după selectare.")

    def _refresh_engine_status(self):
        status = CoquiXTTS(use_gpu=False).status()
        self.voice_status.configure(text=f"Motor: {status.message} · accelerarea GPU este dezactivată.")

    def _check_model_status(self):
        try:
            report = model_manager.inspect_model()
            if report["installed"]:
                self.model_status.set(f"{report['message']}\\nLocație: {report['path']}")
            else:
                self.model_status.set(report["message"] + " Descărcarea este opțională și pornește numai la apăsarea butonului.")
        except Exception as exc:
            self.model_status.set(f"Verificarea modelului a eșuat: {exc}")

    def _download_model(self):
        status = CoquiXTTS(use_gpu=False).status()
        if not status.available:
            messagebox.showwarning("Coqui TTS lipsește", "Instalează mai întâi motorul din requirements-tts.txt într-un mediu virtual.")
            return
        prompt = "Se vor descărca fișierele modelului XTTS-v2. Descărcarea poate necesita câțiva GB de spațiu și internet.\\n\\nModelul nu va fi încărcat în memoria RAM și nu începe generarea audio. Continui?"
        if not messagebox.askyesno("Descărcare XTTS-v2", prompt):
            return
        self.download_model_button.configure(state="disabled")
        self.model_status.set("Se descarcă/verifică fișierele modelului…")
        def worker():
            try:
                result = model_manager.download_model()
                self.root.after(0, lambda result=result: self._model_download_done(result))
            except Exception as exc:
                error = str(exc)
                self.root.after(0, lambda error=error: self._model_download_failed(error))
        threading.Thread(target=worker, daemon=True).start()

    def _model_download_done(self, result):
        self.download_model_button.configure(state="normal")
        self.model_status.set(f"{result['message']}\\nFișier model: {result['model_path']}")
        messagebox.showinfo("Model pregătit", "Fișierele modelului au fost descărcate. La prima generare, XTTS va trebui încărcat în RAM.")

    def _model_download_failed(self, error):
        self.download_model_button.configure(state="normal")
        self.model_status.set("Descărcarea modelului nu a reușit.")
        messagebox.showerror("Manager model", error)

    def _show_diagnostics(self):
        try:
            messagebox.showinfo("Diagnostic sistem", format_diagnostics(run_diagnostics()))
        except Exception as exc:
            messagebox.showerror("Diagnostic", f"Verificarea a eșuat:\n{exc}")

    def _refresh_voice_library(self):
        self.voice_list.delete(0, tk.END)
        try:
            self.voice_entries = voice_library.list_voices()
            for entry in self.voice_entries:
                self.voice_list.insert(tk.END, f"{entry['name']}  ·  {entry.get('description') or 'Fără descriere'}")
            self.library_status.set(f"{len(self.voice_entries)} voci în biblioteca locală · numai WAV-urile copiate aici sunt gestionate de aplicație.")
        except Exception as exc:
            self.voice_entries = []
            self.library_status.set(f"Biblioteca nu poate fi citită: {exc}")

    def _selected_library_entry(self):
        selection = self.voice_list.curselection()
        if not selection:
            messagebox.showinfo("Bibliotecă vocală", "Selectează mai întâi o voce din listă.")
            return None
        index = selection[0]
        if index >= len(self.voice_entries):
            return None
        return self.voice_entries[index]

    def _add_library_voice(self):
        source = filedialog.askopenfilename(title="Importă înregistrare vocală", filetypes=[("WAV PCM", "*.wav")])
        if not source:
            return
        name = simpledialog.askstring("Nume voce", "Cum dorești să apară această voce în bibliotecă?", parent=self.root)
        if not name:
            return
        description = simpledialog.askstring("Descriere", "Descriere opțională (ex. feminină, narativă, caldă):", parent=self.root) or ""
        consent = messagebox.askyesno("Confirmarea permisiunii", "Confirmi că persoana a cărei voce este înregistrată și-a dat acordul explicit pentru folosirea acestei înregistrări ca referință vocală?\n\nFișierul va fi copiat local în biblioteca aplicației.")
        if not consent:
            self.library_status.set("Import anulat: nu a fost confirmată permisiunea explicită.")
            return
        try:
            entry = voice_library.add_voice(source, name, description, permission_confirmed=True)
            self._refresh_voice_library()
            self.library_status.set(f"Vocea „{entry['name']}” a fost copiată în biblioteca locală.")
        except Exception as exc:
            messagebox.showerror("Import voce", str(exc))

    def _use_selected_voice(self):
        entry = self._selected_library_entry()
        if entry:
            path = Path(voice_library.PROJECT_ROOT) / entry["file"]
            self.reference_value.set(str(path))
            self.status_value.set(f"Referință vocală selectată: {entry['name']}")

    def _preview_library_voice(self):
        entry = self._selected_library_entry()
        if entry:
            try:
                play_wav(Path(voice_library.PROJECT_ROOT) / entry["file"])
            except Exception as exc:
                messagebox.showerror("Previzualizare", str(exc))

    def _remove_library_voice(self):
        entry = self._selected_library_entry()
        if not entry:
            return
        if not messagebox.askyesno("Elimină vocea", f"Elimini „{entry['name']}” din bibliotecă?"):
            return
        delete_audio = messagebox.askyesno("Șterge și fișierul?", "Dorești să ștergi definitiv și copia WAV stocată în biblioteca aplicației? Fișierul original importat nu este afectat.")
        try:
            voice_library.remove_voice(entry["id"], delete_audio=delete_audio)
            self._refresh_voice_library()
        except Exception as exc:
            messagebox.showerror("Eliminare voce", str(exc))

    def _choose_reference(self):
        path = filedialog.askopenfilename(title="Alege înregistrarea vocală", filetypes=[("Fișiere WAV", "*.wav"), ("Toate fișierele", "*.*")])
        if path:
            self.reference_value.set(path)

    def _choose_output(self):
        path = filedialog.asksaveasfilename(title="Salvează vocea generată", defaultextension=".wav", initialfile="voce_romana.wav", filetypes=[("Audio WAV", "*.wav")])
        if path:
            self.output_value.set(path)

    def _choose_audio_input(self):
        path = filedialog.askopenfilename(title="Alege fișier WAV", filetypes=[("Fișiere WAV", "*.wav")])
        if path:
            self.audio_input.set(path)
            self.audio_status.set(f"Sursă selectată: {Path(path).name}")

    def _choose_audio_output(self):
        path = filedialog.asksaveasfilename(title="Exportă WAV procesat", defaultextension=".wav", initialfile="audio_procesat.wav", filetypes=[("Audio WAV", "*.wav")])
        if path:
            self.audio_output.set(path)

    def _preview_source(self):
        self._preview_path(self.audio_input.get())

    def _preview_result(self):
        self._preview_path(self.audio_output.get())

    def _preview_path(self, value):
        if not value or not Path(value).is_file():
            messagebox.showwarning("Fișier lipsă", "Alege mai întâi un fișier WAV existent.")
            return
        try:
            play_wav(value)
        except Exception as exc:
            messagebox.showerror("Previzualizare", str(exc))

    def _stop_audio(self):
        try:
            stop_playback()
        except Exception as exc:
            messagebox.showerror("Redare", str(exc))

    def _process_audio(self):
        source, destination = self.audio_input.get().strip(), self.audio_output.get().strip()
        if not source or not destination:
            messagebox.showwarning("Fișiere lipsă", "Alege fișierul sursă și destinația.")
            return
        try:
            selected_lufs = float(self.lufs_target_value.get().split()[0]) if self.lufs_value.get() else None
            result = process_wav(
                source, destination, normalize=self.normalize_value.get(),
                trim_silence=self.trim_value.get(), fade_ms=int(self.fade_value.get()),
                target_lufs=selected_lufs,
            )
            self.audio_status.set(f"Export finalizat: {result}")
            messagebox.showinfo("Procesare terminată", f"Fișier creat:\n{result}")
        except Exception as exc:
            messagebox.showerror("Procesare audio", str(exc))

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
        self.status_value.set("Se pregătește motorul vocal pe CPU…")
        def worker():
            try:
                service = VoiceGenerationService(use_gpu=False)
                result = service.generate(text, reference, output, float(self.speed_value.get()), keep_segments=self.keep_segments_value.get())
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
