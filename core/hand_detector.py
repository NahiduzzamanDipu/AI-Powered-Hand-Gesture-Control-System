"""MediaPipe Tasks Hand Landmarker adapter with an OpenCV overlay."""
from pathlib import Path
import time
import cv2


class HandDetector:
    CONNECTIONS = (
        (0, 1), (1, 2), (2, 3), (3, 4), (0, 5), (5, 6), (6, 7), (7, 8),
        (5, 9), (9, 10), (10, 11), (11, 12), (9, 13), (13, 14), (14, 15),
        (15, 16), (13, 17), (17, 18), (18, 19), (19, 20), (0, 17),
    )

    def __init__(self, max_hands=2, detection_confidence=0.65, tracking_confidence=0.6):
        try:
            import mediapipe as mp
        except ImportError as exc:
            raise RuntimeError("MediaPipe is missing. Run install.bat, then restart the app.") from exc
        model = Path(__file__).resolve().parents[1] / "assets" / "hand_landmarker.task"
        if not model.is_file():
            raise RuntimeError("Hand Landmarker model is missing. Run install.bat while online to download it.")
        self.mp = mp
        options = mp.tasks.vision.HandLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(model_asset_path=str(model)),
            running_mode=mp.tasks.vision.RunningMode.VIDEO,
            num_hands=max_hands,
            min_hand_detection_confidence=detection_confidence,
            min_hand_presence_confidence=tracking_confidence,
            min_tracking_confidence=tracking_confidence,
        )
        self.landmarker = mp.tasks.vision.HandLandmarker.create_from_options(options)
        self.last_timestamp = 0

    def process(self, frame):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image = self.mp.Image(image_format=self.mp.ImageFormat.SRGB, data=rgb)
        timestamp = max(self.last_timestamp + 1, int(time.perf_counter() * 1000))
        self.last_timestamp = timestamp
        result = self.landmarker.detect_for_video(image, timestamp)
        hands = []
        height, width = frame.shape[:2]
        if result.hand_landmarks:
            for i, hand in enumerate(result.hand_landmarks):
                handedness, confidence = "Right", 0.0
                if result.handedness and i < len(result.handedness) and result.handedness[i]:
                    category = result.handedness[i][0]
                    handedness, confidence = category.category_name, float(category.score)
                    # The camera image is mirrored before inference, which
                    # swaps MediaPipe's handedness labels for the real hand.
                    handedness = "Left" if handedness == "Right" else "Right"
                points = [(p.x, p.y, p.z) for p in hand]
                pixels = [(int(x * width), int(y * height)) for x, y, _ in points]
                for start, end in self.CONNECTIONS:
                    cv2.line(frame, pixels[start], pixels[end], (73, 214, 173), 2, cv2.LINE_AA)
                for x, y in pixels:
                    cv2.circle(frame, (x, y), 4, (239, 246, 255), -1, cv2.LINE_AA)
                hands.append({"points": points, "handedness": handedness, "confidence": confidence})
        return hands

    def close(self):
        self.landmarker.close()
