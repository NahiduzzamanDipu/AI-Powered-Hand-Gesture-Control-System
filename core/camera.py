"""OpenCV camera discovery with Windows virtual-camera backend fallback."""
import time
import cv2


class Camera:
    BACKENDS = (
        ("DirectShow", cv2.CAP_DSHOW),
        ("Media Foundation", cv2.CAP_MSMF),
        ("Auto", cv2.CAP_ANY),
    )

    def __init__(self, index=0, width=1280, height=720):
        self.index = int(index)
        self.width = int(width)
        self.height = int(height)
        self.capture = None
        self.backend_name = None
        self.pending_frame = None

    @staticmethod
    def _open_frame(index, backend):
        capture = cv2.VideoCapture(index, backend)
        if not capture.isOpened():
            capture.release()
            return None, None
        frame = None
        # Virtual cameras can take a moment to publish their first frame.
        for _ in range(3):
            ok, candidate = capture.read()
            if ok and candidate is not None:
                frame = candidate
                break
            time.sleep(0.04)
        if frame is None:
            capture.release()
            return None, None
        return capture, frame

    def open(self):
        self.release()
        errors = []
        for backend_name, backend in self.BACKENDS:
            capture, frame = self._open_frame(self.index, backend)
            if capture is None:
                errors.append(backend_name)
                continue
            self.capture = capture
            self.pending_frame = frame
            self.backend_name = backend_name
            capture.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
            capture.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
            capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            return capture
        raise RuntimeError(
            f"Camera {self.index} did not provide a video frame through {', '.join(errors)}. "
            "Use Settings → Detect cameras and select an input that returns a frame. "
            "Camo is registered in Windows on this PC; its working camera index may differ from the saved index."
        )

    @classmethod
    def discover(cls, max_index=8):
        """Return usable numeric camera indices and their first working backend."""
        found = []
        for index in range(max(1, int(max_index) + 1)):
            for backend_name, backend in cls.BACKENDS:
                capture, _frame = cls._open_frame(index, backend)
                if capture is not None:
                    capture.release()
                    found.append({"index": index, "backend": backend_name})
                    break
        return found

    def read(self):
        if self.capture is None:
            raise RuntimeError("Camera is not open")
        if self.pending_frame is not None:
            frame, self.pending_frame = self.pending_frame, None
        else:
            ok, frame = self.capture.read()
            if not ok or frame is None:
                return None
        return cv2.flip(frame, 1)

    def release(self):
        if self.capture is not None:
            self.capture.release()
            self.capture = None
        self.pending_frame = None
        self.backend_name = None
