import unittest

from core.gesture_recognition import GestureRecognizer
from core.gesture_state import GestureStabilizer


def points(extended=(), pinch=False):
    result = [(0.5, 0.7, 0.0) for _ in range(21)]
    # Camera preview is mirrored, so a right thumb extends left in the frame.
    result[3] = (0.45, 0.55, 0.0)
    result[4] = (0.42 if "thumb" in extended else 0.48, 0.55, 0.0)
    for tip, joint, name in ((8, 6, "index"), (12, 10, "middle"), (16, 14, "ring"), (20, 18, "pinky")):
        result[joint] = (0.5, 0.5, 0.0)
        result[tip] = (0.5, 0.25 if name in extended else 0.72, 0.0)
    if pinch:
        result[4] = result[8]
    return result


class GestureTests(unittest.TestCase):
    def setUp(self):
        self.recognizer = GestureRecognizer()

    def test_fist_and_open_palm(self):
        self.assertEqual(self.recognizer.classify(points())[0], "Closed fist")
        self.assertEqual(self.recognizer.classify(points({"thumb", "index", "middle", "ring", "pinky"}))[0], "Open palm")

    def test_index_and_two_finger_poses(self):
        self.assertEqual(self.recognizer.classify(points({"index"}))[0], "Move cursor")
        self.assertEqual(self.recognizer.classify(points({"index", "middle"}))[0], "Two fingers")

    def test_pinch_and_shortcut_poses(self):
        self.assertEqual(self.recognizer.classify(points({"index"}, pinch=True))[0], "Pinch")
        self.assertEqual(self.recognizer.classify(points({"thumb"}))[0], "Thumb gesture")
        self.assertEqual(self.recognizer.classify(points({"index", "middle", "ring"}))[0], "Three fingers")
        self.assertEqual(self.recognizer.classify(points({"index", "middle", "ring", "pinky"}))[0], "Four fingers")

    def test_temporal_confirmation(self):
        stable = GestureStabilizer(required_frames=3)
        self.assertEqual(stable.update("Move cursor"), "No hand")
        self.assertEqual(stable.update("Move cursor"), "No hand")
        self.assertEqual(stable.update("Move cursor"), "Move cursor")


if __name__ == "__main__":
    unittest.main()
