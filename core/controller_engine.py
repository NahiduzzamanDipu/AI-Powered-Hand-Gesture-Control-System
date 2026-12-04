"""Real-time camera/vision/input loop isolated from the Tk event thread."""
import threading
import time
import traceback
import cv2

from core.camera import Camera
from core.gesture_recognition import GestureRecognizer
from core.gesture_state import GestureStabilizer
from core.hand_detector import HandDetector
from core.keyboard_controller import KeyboardController
from core.mouse_controller import MouseController


class ControllerEngine:
    def __init__(self, settings, emit):
        self.settings = settings
        self.emit = emit
        self.stop_event = threading.Event()
        self.thread = None
        self.paused = False
        self.mouse = None

    @property
    def running(self):
        return self.thread is not None and self.thread.is_alive()

    def start(self):
        if self.running:
            return
        self.stop_event.clear()
        self.thread = threading.Thread(target=self._run, name="gesture-controller", daemon=True)
        self.thread.start()

    def stop(self):
        self.stop_event.set()
        if self.mouse:
            self.mouse.release_all()
        self.paused = False

    def set_paused(self, value):
        value = bool(value)
        if value != self.paused:
            self.paused = value
            self.emit({"type": "paused", "paused": self.paused})

    def _run(self):
        camera = detector = escape_listener = None
        try:
            from pynput import keyboard as pynput_keyboard
            escape_listener = pynput_keyboard.GlobalHotKeys({"<esc>": self.stop})
            escape_listener.start()
            camera = Camera(self.settings["camera_index"], self.settings["camera_width"], self.settings["camera_height"])
            camera.open()
            detector = HandDetector(self.settings["max_hands"], self.settings["detection_confidence"], self.settings["tracking_confidence"])
            self.mouse = MouseController(self.settings["sensitivity"], self.settings["smoothing"], self.settings.get("calibration"))
            keyboard = KeyboardController(self.mouse.pg)
            recognizer = GestureRecognizer(self.settings["pinch_threshold"])
            self.recognizer = recognizer
            stabilizer = GestureStabilizer(self.settings["gesture_hold_frames"])
            enabled = self.settings["gesture_enabled"]
            shortcuts = self.settings["shortcut_mapping"]
            last_action = 0.0
            pinch_started = None
            pinch_dragging = False
            previous_two = None
            two_started_at = None
            two_moved = False
            two_clicked = False
            scroll_x_accum = scroll_y_accum = 0.0
            previous_stable = "No hand"
            shortcut_armed = True
            fps, previous_time = 0.0, time.perf_counter()
            self.emit({"type": "status", "text": f"Camera {camera.index} connected via {camera.backend_name}"})
            while not self.stop_event.is_set():
                frame_started = time.perf_counter()
                frame = camera.read()
                if frame is None:
                    self.emit({"type": "status", "text": "Camera frame unavailable"})
                    time.sleep(0.03)
                    continue
                hands = detector.process(frame)
                now = time.perf_counter()
                fps = 0.9 * fps + 0.1 / max(now - previous_time, 1e-4) if fps else 1 / max(now - previous_time, 1e-4)
                previous_time = now
                gesture, info, confidence = "No hand", {}, 0.0
                if hands:
                    primary = hands[0]
                    gesture, info = recognizer.classify(primary["points"], primary["handedness"])
                    confidence = primary["confidence"]
                stable = stabilizer.update(gesture)
                if stable == "Closed fist":
                    self.set_paused(True)
                elif stable == "Open palm":
                    self.set_paused(False)
                elif not hands:
                    stabilizer.reset()
                    stable = "No hand"
                if self.paused or self.stop_event.is_set():
                    if pinch_dragging:
                        self.mouse.end_drag()
                        pinch_dragging = False
                    pinch_started = None
                elif hands:
                    point = info.get("index")
                    if stable == "Move cursor" and enabled["move"] and point:
                        self.mouse.move_from_normalized(*point)
                    pinching = bool(info.get("pinching"))
                    if pinching:
                        if pinch_started is None:
                            pinch_started = now
                        if point and enabled["move"]:
                            self.mouse.move_from_normalized(*point)
                        if enabled["drag"] and now - pinch_started >= self.settings["drag_hold_seconds"] and not pinch_dragging:
                            self.mouse.begin_drag()
                            pinch_dragging = True
                    elif pinch_started is not None:
                        held = now - pinch_started
                        if pinch_dragging:
                            self.mouse.end_drag()
                            pinch_dragging = False
                        elif enabled["click"] and held < self.settings["drag_hold_seconds"] and now - last_action >= self.settings["click_cooldown"]:
                            self.mouse.click()
                            last_action = now
                        pinch_started = None
                    if stable == "Two fingers" and info.get("two_finger_center"):
                        center = info["two_finger_center"]
                        if previous_two is None:
                            two_started_at, two_moved, two_clicked = now, False, False
                            scroll_x_accum = scroll_y_accum = 0.0
                        elif enabled["scroll"]:
                            dx, dy = center[0] - previous_two[0], center[1] - previous_two[1]
                            if abs(dy) > 0.0015 or abs(dx) > 0.0015:
                                two_moved = True
                                scroll_y_accum += -dy * 180 * self.settings["scroll_sensitivity"]
                                scroll_x_accum += dx * 180 * self.settings["scroll_sensitivity"]
                                amount = max(-8, min(8, int(round(scroll_y_accum))))
                                horizontal = max(-8, min(8, int(round(scroll_x_accum))))
                                if amount or horizontal:
                                    self.mouse.scroll(amount, horizontal)
                                    scroll_y_accum -= amount
                                    scroll_x_accum -= horizontal
                        if (not two_moved and not two_clicked and two_started_at is not None
                                and now - two_started_at >= 0.35 and enabled["right_click"]
                                and now - last_action >= self.settings["click_cooldown"]):
                            self.mouse.right_click()
                            last_action = now
                            two_clicked = True
                        previous_two = center
                    else:
                        previous_two = None
                        two_started_at, two_moved, two_clicked = None, False, False
                    shortcut_labels = {"Three fingers": "three_fingers", "Four fingers": "four_fingers", "Thumb gesture": "thumb_only"}
                    if stable not in shortcut_labels:
                        shortcut_armed = True
                    elif enabled["shortcuts"] and shortcut_armed and stable != previous_stable:
                        keyboard.trigger(shortcuts.get(shortcut_labels[stable], []))
                        shortcut_armed = False
                else:
                    if pinch_dragging:
                        self.mouse.end_drag()
                    pinch_started = None
                    pinch_dragging = False
                    previous_two = None
                previous_stable = stable
                if hands:
                    cv2.putText(frame, stable, (18, 38), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (72, 230, 174), 2, cv2.LINE_AA)
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                cursor = self.mouse.last_position if self.mouse else None
                self.emit({"type": "frame", "image": rgb, "gesture": stable, "hands": len(hands), "confidence": confidence, "fps": fps, "cursor": cursor, "point": info.get("index") if info else None})
                frame_budget = 1 / max(10, min(60, self.settings["target_fps"]))
                time.sleep(max(0.001, frame_budget - (time.perf_counter() - frame_started)))
        except Exception as exc:
            self.emit({"type": "error", "text": f"{exc}\n{traceback.format_exc(limit=2)}"})
        finally:
            if escape_listener:
                escape_listener.stop()
            if self.mouse:
                self.mouse.release_all()
            if detector:
                detector.close()
            if camera:
                camera.release()
            self.emit({"type": "stopped"})
