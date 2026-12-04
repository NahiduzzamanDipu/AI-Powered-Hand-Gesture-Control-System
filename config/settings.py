"""JSON settings with safe defaults and forward-compatible loading."""
import copy
import json
from pathlib import Path

DEFAULTS = {
    "camera_index": 0, "camera_width": 1280, "camera_height": 720, "max_hands": 2,
    "detection_confidence": 0.65, "tracking_confidence": 0.6,
    "sensitivity": 1.0, "smoothing": 0.32, "pinch_threshold": 0.052,
    "gesture_hold_frames": 4, "click_cooldown": 0.32, "drag_hold_seconds": 0.48,
    "scroll_sensitivity": 1.0,
    "target_fps": 30,
    "gesture_enabled": {"move": True, "click": True, "right_click": True, "scroll": True, "drag": True, "shortcuts": True},
    "shortcut_mapping": {"three_fingers": ["alt", "tab"], "four_fingers": ["win", "d"], "thumb_only": []},
    "calibration": None,
}


class SettingsStore:
    def __init__(self, path=None):
        self.path = Path(path) if path else Path(__file__).with_name("settings.json")
        self.data = copy.deepcopy(DEFAULTS)
        self.load()

    def load(self):
        if self.path.exists():
            try:
                loaded = json.loads(self.path.read_text(encoding="utf-8"))
                self._merge(self.data, loaded)
            except (OSError, json.JSONDecodeError, TypeError):
                pass
        return self.data

    @staticmethod
    def _merge(target, source):
        for key, value in source.items():
            if key in target and isinstance(target[key], dict) and isinstance(value, dict):
                SettingsStore._merge(target[key], value)
            elif key in target:
                target[key] = value

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.data, indent=2) + "\n", encoding="utf-8")
