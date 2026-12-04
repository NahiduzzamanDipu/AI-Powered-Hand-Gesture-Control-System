"""Configurable, one-shot keyboard shortcut dispatch."""


class KeyboardController:
    def __init__(self, pyautogui_module=None):
        if pyautogui_module is None:
            import pyautogui as pyautogui_module
        self.pg = pyautogui_module
        self.aliases = {"win": "winleft", "windows": "winleft", "control": "ctrl", "escape": "esc"}

    def trigger(self, keys):
        if not keys:
            return
        normalized = [self.aliases.get(str(key).lower(), str(key).lower()) for key in keys]
        self.pg.hotkey(*normalized)
