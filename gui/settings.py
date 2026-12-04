"""Settings page with live-adjustable controller options."""
import tkinter as tk
from tkinter import ttk


class SettingsPage(ttk.Frame):
    def __init__(self, master, app, **kwargs):
        super().__init__(master, padding=24, **kwargs)
        self.app = app
        ttk.Label(self, text="Settings", style="PageTitle.TLabel").pack(anchor="w")
        ttk.Label(self, text="Preferences save automatically on this computer.", style="Muted.TLabel").pack(anchor="w", pady=(4, 20))
        viewport = ttk.Frame(self)
        viewport.pack(fill="both", expand=True)
        canvas = tk.Canvas(viewport, background=app.BG, highlightthickness=0)
        scrollbar = ttk.Scrollbar(viewport, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        area = ttk.Frame(canvas)
        canvas_window = canvas.create_window((0, 0), window=area, anchor="nw")
        area.bind("<Configure>", lambda _event: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda event: canvas.itemconfigure(canvas_window, width=event.width))
        area.columnconfigure(1, weight=1)
        self._slider(area, 0, "Cursor sensitivity", "sensitivity", 0.5, 2.0, "{:.2f}×")
        self._slider(area, 1, "Cursor smoothing", "smoothing", 0.08, 0.8, "{:.2f}")
        self._slider(area, 2, "Pinch distance", "pinch_threshold", 0.025, 0.1, "{:.3f}")
        self._slider(area, 3, "Scroll sensitivity", "scroll_sensitivity", 0.4, 2.0, "{:.2f}×")
        ttk.Label(area, text="Camera index", style="CardTitle.TLabel").grid(row=4, column=0, sticky="w", pady=14)
        self.camera_var = tk.StringVar(value=f"Camera {app.settings['camera_index']} · current")
        self.camera_combo = ttk.Combobox(area, textvariable=self.camera_var, values=[self.camera_var.get()], state="readonly", width=24)
        self.camera_combo.grid(row=4, column=1, sticky="w", padx=14)
        self.camera_combo.bind("<<ComboboxSelected>>", self._camera_changed)
        ttk.Button(area, text="Detect cameras", command=app.scan_cameras).grid(row=4, column=2, sticky="w", padx=8)
        ttk.Label(area, text="Camera resolution", style="CardTitle.TLabel").grid(row=5, column=0, sticky="w", pady=14)
        resolutions = {"640 × 480": (640, 480), "1280 × 720": (1280, 720), "1920 × 1080": (1920, 1080)}
        initial = next((label for label, size in resolutions.items() if size == (app.settings["camera_width"], app.settings["camera_height"])), "1280 × 720")
        self.resolution_var = tk.StringVar(value=initial)
        resolution = ttk.Combobox(area, textvariable=self.resolution_var, values=list(resolutions), state="readonly", width=16)
        resolution.grid(row=5, column=1, sticky="w", padx=14)
        resolution.bind("<<ComboboxSelected>>", lambda _event: self._resolution_changed(resolutions))
        ttk.Label(area, text="Target frame rate", style="CardTitle.TLabel").grid(row=6, column=0, sticky="w", pady=14)
        self._slider(area, 6, "", "target_fps", 15, 60, "{:.0f} FPS")
        ttk.Label(area, text="Detection confidence", style="CardTitle.TLabel").grid(row=7, column=0, sticky="w", pady=14)
        self._slider(area, 7, "", "detection_confidence", 0.3, 0.9, "{:.2f}")
        ttk.Label(area, text="Tracking confidence", style="CardTitle.TLabel").grid(row=8, column=0, sticky="w", pady=14)
        self._slider(area, 8, "", "tracking_confidence", 0.3, 0.9, "{:.2f}")
        for row, key, label in ((9, "three_fingers", "Three-finger shortcut"), (10, "four_fingers", "Four-finger shortcut"), (11, "thumb_only", "Thumb shortcut")):
            ttk.Label(area, text=label, style="CardTitle.TLabel").grid(row=row, column=0, sticky="w", pady=14)
            self._shortcut_entry(area, row, key)
        resolution_text = f"Detected screen resolution: {app.root.winfo_screenwidth()} × {app.root.winfo_screenheight()} pixels. Camo must show its phone feed and have its camera extension enabled. Shortcuts use key names separated by +, such as ctrl+shift+s. Camera changes stop the current controller."
        ttk.Label(area, text=resolution_text, style="Muted.TLabel", wraplength=700).grid(row=12, column=0, columnspan=3, sticky="w", pady=(14, 20))

    def _shortcut_entry(self, area, row, key):
        value = tk.StringVar(value="+".join(self.app.settings["shortcut_mapping"].get(key, [])))
        entry = ttk.Entry(area, textvariable=value, width=28)
        entry.grid(row=row, column=1, sticky="w", padx=14)
        entry.bind("<FocusOut>", lambda _event: self._save_shortcut(key, value.get()))
        entry.bind("<Return>", lambda _event: self._save_shortcut(key, value.get()))

    def _save_shortcut(self, key, raw):
        self.app.settings["shortcut_mapping"][key] = [part.strip().lower() for part in raw.split("+") if part.strip()]
        self.app.store.save()

    def _slider(self, area, row, label, key, low, high, fmt):
        if label:
            ttk.Label(area, text=label, style="CardTitle.TLabel").grid(row=row, column=0, sticky="w", pady=14)
        value = tk.DoubleVar(value=self.app.settings[key])
        value_label = ttk.Label(area, text=fmt.format(value.get()), style="Muted.TLabel", width=8)
        value_label.grid(row=row, column=2, padx=8)
        def changed(raw):
            number = float(raw)
            value_label.configure(text=fmt.format(number))
            self.app.update_setting(key, number)
        ttk.Scale(area, from_=low, to=high, variable=value, command=changed).grid(row=row, column=1, sticky="ew", padx=14)

    def _camera_changed(self, _event=None):
        raw = self.camera_var.get().split("·", 1)[0].replace("Camera", "").strip()
        self.app.update_setting("camera_index", int(raw))

    def set_cameras(self, cameras):
        current_index = int(self.app.settings["camera_index"])
        values = [f"Camera {item['index']} · {item['backend']}" for item in cameras]
        current = next((value for value in values if value.startswith(f"Camera {current_index} ·")), None)
        if current is None:
            current = f"Camera {current_index} · not detected"
            values.insert(0, current)
        self.camera_combo.configure(values=values)
        self.camera_var.set(current)

    def _resolution_changed(self, resolutions):
        width, height = resolutions[self.resolution_var.get()]
        self.app.update_setting("camera_width", width)
        self.app.update_setting("camera_height", height)
