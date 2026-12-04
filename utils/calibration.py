"""Four-corner camera-space calibration helpers."""
from statistics import median


class CalibrationCapture:
    CORNERS = ("top_left", "top_right", "bottom_right", "bottom_left")

    def __init__(self):
        self.samples = {corner: [] for corner in self.CORNERS}

    def add_sample(self, corner, point):
        if corner not in self.samples:
            raise ValueError(f"Unknown corner: {corner}")
        self.samples[corner].append((float(point[0]), float(point[1])))

    def result(self):
        if any(not values for values in self.samples.values()):
            raise ValueError("Capture all four corners before saving calibration")
        points = {key: (median(x for x, _ in values), median(y for _, y in values)) for key, values in self.samples.items()}
        left = (points["top_left"][0] + points["bottom_left"][0]) / 2
        right = (points["top_right"][0] + points["bottom_right"][0]) / 2
        top = (points["top_left"][1] + points["top_right"][1]) / 2
        bottom = (points["bottom_left"][1] + points["bottom_right"][1]) / 2
        if right - left < 0.15 or bottom - top < 0.15:
            raise ValueError("Calibration points are too close together; repeat with a wider hand range")
        return {"left": left, "top": top, "right": right, "bottom": bottom}
