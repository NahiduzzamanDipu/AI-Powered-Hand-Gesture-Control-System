"""Landmark-based gesture vocabulary with normalized distance thresholds."""
import math


def distance(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


class GestureRecognizer:
    # MCP landmark indices: wrist, thumb tip, index/middle/ring/pinky tips.
    TIP_IDS = (4, 8, 12, 16, 20)

    def __init__(self, pinch_threshold=0.052):
        self.pinch_threshold = float(pinch_threshold)

    @staticmethod
    def finger_states(points, handedness="Right"):
        if len(points) < 21:
            raise ValueError("A hand needs all 21 landmarks")
        # Camera frames are mirrored for a natural preview; in that coordinate
        # space the right thumb extends left and the left thumb extends right.
        thumb_extended = points[4][0] < points[3][0] if handedness == "Right" else points[4][0] > points[3][0]
        return [thumb_extended] + [points[tip][1] < points[tip - 2][1] for tip in (8, 12, 16, 20)]

    def classify(self, points, handedness="Right"):
        if len(points) < 21:
            return "No hand", {"fingers": 0, "pinching": False, "index": None, "two_finger_center": None}
        states = self.finger_states(points, handedness)
        pinching = distance(points[4], points[8]) < self.pinch_threshold
        extended = sum(states[1:])
        if pinching:
            label = "Pinch"
        elif not any(states):
            label = "Closed fist"
        elif all(states):
            label = "Open palm"
        elif extended == 1 and states[1]:
            label = "Move cursor"
        elif extended == 0 and states[0]:
            label = "Thumb gesture"
        elif extended == 2 and states[1] and states[2]:
            label = "Two fingers"
        elif extended == 3 and states[1:4] == [True, True, True]:
            label = "Three fingers"
        elif extended >= 4:
            label = "Four fingers"
        else:
            label = "Gesture"
        center = ((points[8][0] + points[12][0]) / 2, (points[8][1] + points[12][1]) / 2) if extended >= 2 else None
        return label, {"fingers": sum(states), "pinching": pinching, "index": points[8][:2], "two_finger_center": center, "states": states}
