import unittest

from core.mouse_controller import MouseController
from utils.calibration import CalibrationCapture
from utils.smoothing import ExponentialSmoother


class FakePyAutoGUI:
    FAILSAFE = False
    PAUSE = 1
    def __init__(self):
        self.calls = []
    def size(self): return (1000, 800)
    def moveTo(self, x, y): self.calls.append(("move", x, y))
    def click(self, **kwargs): self.calls.append(("click", kwargs))
    def mouseDown(self): self.calls.append(("down",))
    def mouseUp(self): self.calls.append(("up",))
    def scroll(self, n): self.calls.append(("scroll", n))
    def hscroll(self, n): self.calls.append(("hscroll", n))


class ControlTests(unittest.TestCase):
    def test_cursor_maps_and_clamps_to_screen(self):
        fake = FakePyAutoGUI()
        mouse = MouseController(pyautogui_module=fake)
        self.assertEqual(mouse.move_from_normalized(-1, 2), (0, 799))
        self.assertEqual(fake.calls[-1], ("move", 0, 799))

    def test_drag_release_and_scroll(self):
        fake = FakePyAutoGUI()
        mouse = MouseController(pyautogui_module=fake)
        mouse.begin_drag()
        mouse.begin_drag()
        mouse.release_all()
        mouse.scroll(2, -1)
        self.assertEqual([call[0] for call in fake.calls], ["down", "up", "scroll", "hscroll"])

    def test_smoother_and_calibration(self):
        smoother = ExponentialSmoother(0.5)
        self.assertEqual(smoother.update((0, 0)), (0, 0))
        self.assertEqual(smoother.update((10, 4)), (5.0, 2.0))
        capture = CalibrationCapture()
        for corner, point in (("top_left", (0.2, 0.2)), ("top_right", (0.8, 0.2)), ("bottom_right", (0.8, 0.8)), ("bottom_left", (0.2, 0.8))):
            capture.add_sample(corner, point)
        self.assertEqual(capture.result(), {"left": 0.2, "top": 0.2, "right": 0.8, "bottom": 0.8})


if __name__ == "__main__":
    unittest.main()
