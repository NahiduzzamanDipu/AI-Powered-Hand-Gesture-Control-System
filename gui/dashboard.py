"""Main desktop dashboard and Tk event loop."""
import queue
import tkinter as tk
from tkinter import ttk, messagebox
import time
import threading

from PIL import Image, ImageTk

from config.settings import SettingsStore
from core.controller_engine import ControllerEngine
from gui.gesture_guide import GestureGuide
from gui.settings import SettingsPage
from utils.calibration import CalibrationCapture


class Dashboard:
    BG = "#0b1220"
    PANEL = "#111c2e"
    CARD = "#17243a"
    TEXT = "#edf4ff"
    MUTED = "#91a2bb"
    ACCENT = "#48d6ad"
    BLUE = "#6798ff"

    def __init__(self, root):
        self.root = root
        self.root.title("Gesture · Vision Controller")
        self.root.geometry("1180x760")
        self.root.minsize(980, 650)
        self.root.configure(bg=self.BG)
        self.store = SettingsStore()
        self.settings = self.store.data
        self.events = queue.Queue()
        self.engine = None
        self.latest_point = None
        self.frame_photo = None
        self.paused = False
        self.enabled_vars = {}
        self._styles()
        self._layout()
        self.root.bind_all("<Escape>", self._escape_stop)
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.root.after(40, self._poll)
        self.root.after(300, self._startup_check)

    def _styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background=self.BG)
        style.configure("Card.TFrame", background=self.CARD)
        style.configure("TLabel", background=self.BG, foreground=self.TEXT, font=("Segoe UI", 10))
        style.configure("Muted.TLabel", background=self.BG, foreground=self.MUTED, font=("Segoe UI", 9))
        style.configure("PageTitle.TLabel", background=self.BG, foreground=self.TEXT, font=("Segoe UI Semibold", 20))
        style.configure("CardTitle.TLabel", background=self.CARD, foreground=self.TEXT, font=("Segoe UI Semibold", 11))
        style.configure("Card.TLabel", background=self.CARD, foreground=self.MUTED, font=("Segoe UI", 9))
        style.configure("TNotebook", background=self.BG, borderwidth=0)
        style.configure("TNotebook.Tab", background=self.PANEL, foreground=self.MUTED, padding=(18, 11), font=("Segoe UI Semibold", 9))
        style.map("TNotebook.Tab", background=[("selected", self.CARD)], foreground=[("selected", self.TEXT)])
        style.configure("TCheckbutton", background=self.CARD, foreground=self.TEXT, font=("Segoe UI", 9))
        style.map("TCheckbutton", background=[("active", self.CARD)])
        style.configure("TScale", background=self.CARD, troughcolor="#283854")

    def _layout(self):
        header = tk.Frame(self.root, bg=self.BG, padx=24, pady=16)
        header.pack(fill="x")
        tk.Label(header, text="GESTURE", fg=self.ACCENT, bg=self.BG, font=("Segoe UI Semibold", 10)).pack(side="left")
        tk.Label(header, text="VISION CONTROLLER", fg=self.TEXT, bg=self.BG, font=("Segoe UI", 10)).pack(side="left", padx=(8, 0))
        self.top_status = tk.Label(header, text="●  Ready", fg=self.MUTED, bg=self.BG, font=("Segoe UI Semibold", 9))
        self.top_status.pack(side="right")
        self.tabs = ttk.Notebook(self.root)
        self.tabs.pack(fill="both", expand=True, padx=18, pady=(0, 18))
        self.dashboard_tab = ttk.Frame(self.tabs, padding=18)
        self.tabs.add(self.dashboard_tab, text="  Dashboard  ")
        self.tabs.add(GestureGuide(self.tabs), text="  Gesture guide  ")
        self.settings_page = SettingsPage(self.tabs, self)
        self.tabs.add(self.settings_page, text="  Settings  ")
        self._dashboard_content()

    def _dashboard_content(self):
        body = ttk.Frame(self.dashboard_tab)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=7)
        body.columnconfigure(1, weight=4)
        body.rowconfigure(0, weight=1)
        preview_card = tk.Frame(body, bg="#030812", highlightthickness=1, highlightbackground="#273750")
        preview_card.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        preview_card.rowconfigure(0, weight=1)
        preview_card.columnconfigure(0, weight=1)
        self.preview = tk.Label(preview_card, bg="#030812", fg=self.MUTED, text="Camera preview\n\nPress Start Controller to connect your webcam", font=("Segoe UI", 12))
        self.preview.grid(row=0, column=0, sticky="nsew")
        self.preview_bar = tk.Label(preview_card, text="NO CAMERA FEED", bg="#111c2e", fg=self.MUTED, anchor="w", padx=14, pady=8, font=("Segoe UI Semibold", 8))
        self.preview_bar.grid(row=1, column=0, sticky="ew")
        side = tk.Frame(body, bg=self.BG)
        side.grid(row=0, column=1, sticky="nsew")
        side.columnconfigure(0, weight=1)
        self._metric(side, 0, "DETECTED GESTURE", "No hand", "gesture_value")
        self._metric(side, 1, "TRACKING", "Waiting for camera", "tracking_value")
        self._metric(side, 2, "FRAME RATE", "— FPS", "fps_value")
        self._metric(side, 3, "DETECTION CONFIDENCE", "—", "confidence_value")
        self._metric(side, 4, "CURSOR POSITION", "—", "cursor_value")
        controls = tk.Frame(side, bg=self.CARD, padx=14, pady=14)
        controls.grid(row=5, column=0, sticky="ew", pady=(6, 8))
        tk.Label(controls, text="CONTROLLER", bg=self.CARD, fg=self.MUTED, font=("Segoe UI Semibold", 8)).pack(anchor="w", pady=(0, 10))
        row = tk.Frame(controls, bg=self.CARD)
        row.pack(fill="x")
        self.start_btn = tk.Button(row, text="Start Controller", command=self.start, bg=self.ACCENT, fg="#071712", activebackground="#6de7c2", relief="flat", font=("Segoe UI Semibold", 9), padx=10, pady=9, cursor="hand2")
        self.start_btn.pack(side="left", fill="x", expand=True)
        self.stop_btn = tk.Button(row, text="Emergency stop", command=self.stop, bg="#a53d52", fg="white", activebackground="#c24b62", relief="flat", font=("Segoe UI Semibold", 9), padx=10, pady=9, cursor="hand2")
        self.stop_btn.pack(side="left", fill="x", expand=True, padx=(8, 0))
        self.pause_btn = tk.Button(controls, text="Pause control", command=self.toggle_pause, bg="#253550", fg=self.TEXT, activebackground="#344968", relief="flat", font=("Segoe UI Semibold", 9), pady=8, cursor="hand2")
        self.pause_btn.pack(fill="x", pady=(8, 0))
        toggles = tk.Frame(side, bg=self.CARD, padx=14, pady=12)
        toggles.grid(row=6, column=0, sticky="ew")
        tk.Label(toggles, text="GESTURE ACTIONS", bg=self.CARD, fg=self.MUTED, font=("Segoe UI Semibold", 8)).pack(anchor="w", pady=(0, 7))
        for key, title in (("move", "Cursor movement"), ("click", "Pinch click / drag"), ("right_click", "Right-click"), ("scroll", "Scrolling"), ("shortcuts", "Keyboard shortcuts")):
            var = tk.BooleanVar(value=self.settings["gesture_enabled"][key])
            ttk.Checkbutton(toggles, text=title, variable=var, command=lambda k=key, v=var: self._toggle_gesture(k, v)).pack(anchor="w", pady=2)
            self.enabled_vars[key] = var
        tk.Button(side, text="Calibrate hand movement area", command=self.calibrate, bg=self.PANEL, fg=self.BLUE, activebackground="#1c2b43", relief="flat", font=("Segoe UI Semibold", 9), pady=10, cursor="hand2").grid(row=7, column=0, sticky="ew", pady=(8, 0))

    def _metric(self, parent, row, title, value, attr):
        card = tk.Frame(parent, bg=self.CARD, padx=14, pady=11)
        card.grid(row=row, column=0, sticky="ew", pady=(0, 8))
        tk.Label(card, text=title, bg=self.CARD, fg=self.MUTED, font=("Segoe UI Semibold", 8)).pack(anchor="w")
        label = tk.Label(card, text=value, bg=self.CARD, fg=self.TEXT, font=("Segoe UI Semibold", 13), anchor="w")
        label.pack(anchor="w", pady=(3, 0))
        setattr(self, attr, label)

    def _startup_check(self):
        try:
            import cv2  # noqa: F401
            import mediapipe  # noqa: F401
            import pyautogui  # noqa: F401
            import pynput  # noqa: F401
        except ImportError as exc:
            self._status("Dependencies missing", error=True)
            messagebox.showwarning("Setup required", f"Some application dependencies are not installed ({exc}).\n\nRun install.bat in the project folder, then launch with run.bat.")

    def _status(self, text, error=False):
        self.top_status.configure(text=f"●  {text}", fg="#ff8193" if error else self.ACCENT)

    def start(self):
        if self.engine and self.engine.running:
            return
        self.engine = ControllerEngine(self.settings, self.events.put)
        self.engine.start()
        self.start_btn.configure(state="disabled")
        self._status("Starting camera")
        self.tracking_value.configure(text="Connecting…")

    def stop(self):
        if self.engine:
            self.engine.stop()
        self.paused = False
        self.pause_btn.configure(text="Pause control")
        self._status("Stopped")
        self.tracking_value.configure(text="Stopped")
        self.preview_bar.configure(text="CAMERA RELEASED  ·  PRESS START TO RECONNECT")
        if not self.engine or not self.engine.running:
            self.engine = None
            self.start_btn.configure(state="normal")
        else:
            self.start_btn.configure(state="disabled")
            self._status("Stopping controller")

    def toggle_pause(self):
        if not self.engine or not self.engine.running:
            self.start()
            return
        self.paused = not self.paused
        self.engine.set_paused(self.paused)
        self.pause_btn.configure(text="Resume control" if self.paused else "Pause control")

    def update_setting(self, key, value):
        if key in ("camera_index", "camera_width", "camera_height", "detection_confidence", "tracking_confidence") and self.engine and self.engine.running:
            self.stop()
        self.settings[key] = value
        if self.engine and self.engine.mouse:
            if key == "sensitivity":
                self.engine.mouse.set_sensitivity(value)
            elif key == "smoothing":
                self.engine.mouse.set_smoothing(value)
        if key == "pinch_threshold" and self.engine and getattr(self.engine, "recognizer", None):
            self.engine.recognizer.pinch_threshold = float(value)
        self.store.save()

    def _toggle_gesture(self, key, var):
        self.settings["gesture_enabled"][key] = bool(var.get())
        if key == "click":
            self.settings["gesture_enabled"]["drag"] = bool(var.get())
        self.store.save()

    def scan_cameras(self):
        if getattr(self, "scanning_cameras", False):
            return
        if self.engine and self.engine.running:
            self.stop()
            self.root.after(600, self._start_camera_scan)
            return
        self._start_camera_scan()

    def _start_camera_scan(self):
        if getattr(self, "scanning_cameras", False):
            return
        self.scanning_cameras = True
        self._status("Scanning camera inputs")
        def scan():
            try:
                from core.camera import Camera
                cameras = Camera.discover(max_index=8)
                self.events.put({"type": "cameras", "items": cameras})
            except Exception as exc:
                self.events.put({"type": "camera_scan_error", "text": str(exc)})
        threading.Thread(target=scan, name="camera-scan", daemon=True).start()

    def _escape_stop(self, _event=None):
        self.stop()
        self.preview.configure(image="", text="Controller stopped\n\nPress Start Controller to resume")
        return "break"

    def calibrate(self):
        started_here = not (self.engine and self.engine.running)
        if started_here:
            self.start()
        dialog = tk.Toplevel(self.root)
        dialog.title("Movement calibration")
        dialog.configure(bg=self.BG)
        dialog.geometry("470x260")
        dialog.transient(self.root)
        capture = CalibrationCapture()
        position = {"index": 0}
        ttk.Label(dialog, text="Calibrate hand movement", style="PageTitle.TLabel").pack(anchor="w", padx=20, pady=(20, 10))
        instruction = ttk.Label(dialog, text="", wraplength=410, style="Muted.TLabel")
        instruction.pack(anchor="w", padx=20, pady=8)
        count = ttk.Label(dialog, text="", style="Muted.TLabel")
        count.pack(anchor="w", padx=20)
        corners = [("top_left", "top-left"), ("top_right", "top-right"), ("bottom_right", "bottom-right"), ("bottom_left", "bottom-left")]
        def show_step():
            if position["index"] >= len(corners):
                try:
                    self.settings["calibration"] = capture.result()
                    if self.engine and self.engine.mouse:
                        self.engine.mouse.calibration = self.settings["calibration"]
                    self.store.save()
                    instruction.configure(text="Calibration saved. Cursor movement now uses this hand region.")
                    button.configure(text="Done", command=dialog.destroy)
                except ValueError as exc:
                    messagebox.showerror("Calibration incomplete", str(exc), parent=dialog)
                return
            _, pretty = corners[position["index"]]
            instruction.configure(text=f"Move your index fingertip to the {pretty} of the camera movement area. Keep your hand visible, then capture the position.")
            count.configure(text=f"Position {position['index'] + 1} of 4")
            button.configure(text="Capture position", command=capture_current)
        def capture_current():
            if not self.latest_point:
                messagebox.showinfo("Hand not detected", "Show your hand to the camera before capturing.", parent=dialog)
                return
            key, _ = corners[position["index"]]
            capture.add_sample(key, self.latest_point)
            position["index"] += 1
            show_step()
        button = tk.Button(dialog, text="Capture position", command=capture_current, bg=self.ACCENT, fg="#071712", relief="flat", padx=15, pady=9)
        button.pack(anchor="w", padx=20, pady=18)
        dialog.protocol("WM_DELETE_WINDOW", lambda: (dialog.destroy(), self.stop() if started_here else None))
        show_step()

    def _poll(self):
        try:
            while True:
                event = self.events.get_nowait()
                if event["type"] == "frame":
                    image = Image.fromarray(event["image"])
                    area_w = max(400, self.preview.winfo_width())
                    area_h = max(280, self.preview.winfo_height())
                    image.thumbnail((area_w, area_h), Image.Resampling.LANCZOS)
                    self.frame_photo = ImageTk.PhotoImage(image)
                    self.preview.configure(image=self.frame_photo, text="")
                    self.latest_point = event.get("point")
                    self.gesture_value.configure(text=event["gesture"])
                    self.tracking_value.configure(text=f"{event['hands']} hand{'s' if event['hands'] != 1 else ''} detected" if event["hands"] else "Searching for hand…")
                    self.fps_value.configure(text=f"{event['fps']:.0f} FPS")
                    self.confidence_value.configure(text=f"{event['confidence']:.0%}" if event["hands"] else "—")
                    self.cursor_value.configure(text=f"{event['cursor'][0]}, {event['cursor'][1]}" if event["cursor"] else "—")
                    self.preview_bar.configure(text=f"LIVE  ·  {event['hands']} HAND(S)  ·  ESC TO STOP")
                    self._status("Controller active")
                elif event["type"] == "status":
                    self._status(event["text"])
                    self.tracking_value.configure(text=event["text"])
                elif event["type"] == "cameras":
                    self.scanning_cameras = False
                    self.settings_page.set_cameras(event["items"])
                    if event["items"]:
                        listing = "\n".join(f"Camera {item['index']} — {item['backend']}" for item in event["items"])
                        messagebox.showinfo("Camera inputs found", f"Select the Camo camera in Settings → Camera index.\n\n{listing}")
                        self._status(f"Found {len(event['items'])} camera input(s)")
                    else:
                        messagebox.showwarning("No camera inputs found", "Open Camo Studio and make sure the phone preview is visible. Camo's status should show Ready or Active, and its camera extension must be installed. Then scan again. If another app is using the camera, close it and retry.")
                        self._status("No camera inputs found", error=True)
                elif event["type"] == "camera_scan_error":
                    self.scanning_cameras = False
                    self._status("Camera scan failed", error=True)
                    messagebox.showerror("Camera scan failed", event["text"])
                elif event["type"] == "error":
                    self._status("Controller error", error=True)
                    self.tracking_value.configure(text=event["text"].splitlines()[0])
                    messagebox.showerror("Controller could not start", event["text"].splitlines()[0])
                elif event["type"] == "paused":
                    self.paused = event["paused"]
                    self.pause_btn.configure(text="Resume control" if self.paused else "Pause control")
                elif event["type"] == "stopped":
                    if self.engine and not self.engine.running:
                        self.engine = None
                    self.start_btn.configure(state="normal")
                    self._status("Stopped")
        except queue.Empty:
            pass
        self.root.after(40, self._poll)

    def close(self):
        if self.engine:
            thread = self.engine.thread
            self.engine.stop()
            if thread and thread.is_alive():
                thread.join(timeout=2.0)
        self.root.destroy()
