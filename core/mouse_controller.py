"""Guarded PyAutoGUI adapter for cursor, clicks, drag, and wheel input."""
from utils.smoothing import ExponentialSmoother


class MouseController:
    def __init__(self, sensitivity=1.0, smoothing=0.32, calibration=None, pyautogui_module=None):
        if pyautogui_module is None:
            try:
                import pyautogui as pyautogui_module
            except ImportError as exc:
                raise RuntimeError("PyAutoGUI is missing. Run install.bat, then restart the app.") from exc
        self.pg = pyautogui_module
        self.pg.FAILSAFE = True
        self.pg.PAUSE = 0
        self.sensitivity = max(0.25, min(2.5, float(sensitivity)))
        self.smoother = ExponentialSmoother(smoothing)
        self.screen_width, self.screen_height = self.pg.size()
        self.calibration = calibration or {"left": 0.08, "top": 0.08, "right": 0.92, "bottom": 0.92}
        self.dragging = False
        self.last_position = None

    def set_sensitivity(self, value):
        self.sensitivity = max(0.25, min(2.5, float(value)))

    def set_smoothing(self, value):
        self.smoother.amount = max(0.05, min(0.9, float(value)))

    def move_from_normalized(self, x, y):
        region = self.calibration
        width = max(0.01, region["right"] - region["left"])
        height = max(0.01, region["bottom"] - region["top"])
        nx = max(0.0, min(1.0, (x - region["left"]) / width))
        ny = max(0.0, min(1.0, (y - region["top"]) / height))
        # Sensitivity changes travel relative to the screen center.
        nx = max(0.0, min(1.0, 0.5 + (nx - 0.5) * self.sensitivity))
        ny = max(0.0, min(1.0, 0.5 + (ny - 0.5) * self.sensitivity))
        point = self.smoother.update((nx * (self.screen_width - 1), ny * (self.screen_height - 1)))
        self.pg.moveTo(int(point[0]), int(point[1]))
        self.last_position = (int(point[0]), int(point[1]))
        return self.last_position

    def click(self):
        self.pg.click()

    def right_click(self):
        self.pg.click(button="right")

    def begin_drag(self):
        if not self.dragging:
            self.pg.mouseDown()
            self.dragging = True

    def end_drag(self):
        if self.dragging:
            self.pg.mouseUp()
            self.dragging = False

    def scroll(self, vertical=0, horizontal=0):
        if vertical:
            self.pg.scroll(int(vertical))
        if horizontal:
            self.pg.hscroll(int(horizontal))

    def release_all(self):
        if self.dragging:
            try:
                self.pg.mouseUp()
            finally:
                self.dragging = False

