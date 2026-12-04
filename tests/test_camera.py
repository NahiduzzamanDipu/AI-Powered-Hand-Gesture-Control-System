import unittest
from unittest.mock import Mock, patch

from core.camera import Camera


class CameraTests(unittest.TestCase):
    @patch("core.camera.cv2.VideoCapture")
    def test_open_failure_is_reported_and_released(self, video_capture):
        capture = Mock()
        capture.isOpened.return_value = False
        video_capture.return_value = capture
        camera = Camera(index=7)
        with self.assertRaisesRegex(RuntimeError, "Camera 7 did not provide a video frame"):
            camera.open()
        self.assertEqual(capture.release.call_count, len(Camera.BACKENDS))
        self.assertIsNone(camera.capture)

    def test_open_falls_back_to_media_foundation(self):
        capture = Mock()
        frame = object()
        with patch.object(Camera, "_open_frame", side_effect=[(None, None), (capture, frame)]) as open_frame:
            camera = Camera(index=1)
            camera.open()
        self.assertIs(camera.capture, capture)
        self.assertIs(camera.pending_frame, frame)
        self.assertEqual(camera.backend_name, "Media Foundation")
        self.assertEqual(open_frame.call_count, 2)


if __name__ == "__main__":
    unittest.main()
