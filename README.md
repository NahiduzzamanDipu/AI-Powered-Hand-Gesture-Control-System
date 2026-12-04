# Gesture · Vision Controller

A Windows desktop virtual mouse that uses your webcam and MediaPipe Hands to turn hand poses into cursor, click, drag, scroll, and keyboard actions. Camera frames are processed locally; the app does not record or upload video.

## Requirements

- Windows 10 or 11, 64-bit
- Python 3.11, 3.12, or 3.13
- A working webcam and Windows camera permission
- An internet connection for the first dependency install

Python 3.14 is intentionally not selected by the installer. Use one of the supported versions above so the pinned computer-vision wheels are available.

## Install and launch

1. Install Python 3.11–3.13 and enable the Python launcher (`py`).
2. Double-click `install.bat` and wait for dependencies to install.
3. Double-click `run.bat`.
4. Open Camo Studio, connect your phone with Camo Camera, and make sure the phone feed is visible. The Camo status should be Ready or Active. Then press **Start Controller**. Put one hand in view and keep it inside the camera preview.
5. Use **Calibrate hand movement area** to sample the four corners of the range you can comfortably reach.

The controller detects up to two hands and displays all detected landmarks. The first detected hand is used for control. The installer downloads Google's Hand Landmarker model into `assets`; after setup, inference runs locally. The detector uses MediaPipe's current Hand Landmarker Tasks API and video mode for frame-to-frame tracking ([official guide](https://developers.google.com/edge/mediapipe/solutions/vision/hand_landmarker?tab=Python)). Windows camera input tries DirectShow, Media Foundation, and OpenCV's automatic backend. Use **Settings → Detect cameras** to scan indexes and choose the Camo input. Close the application or press **Emergency stop** to release the camera and stop input. Press **Escape** at any time while the controller is running to stop it, including when another application has focus. PyAutoGUI's corner failsafe is also enabled.

## Gesture controls

| Pose | Action |
| --- | --- |
| Index finger extended | Move the cursor |
| Index and thumb pinch, then release | Left click; two quick taps can produce a double click |
| Hold index-thumb pinch | Drag while holding; release the pinch to drop |
| Index and middle fingers extended | A still pose right-clicks; move vertically to scroll, horizontally to horizontal-scroll |
| Closed fist | Pause control |
| Open palm | Resume control |
| Three fingers | Configurable shortcut; defaults to Alt+Tab |
| Four fingers | Configurable shortcut; defaults to Win+D |
| Thumb only | Optional configurable shortcut; empty by default |

Poses are stabilized over consecutive frames to reduce accidental actions. Movement, click/drag, right-click, scroll, and keyboard shortcuts can be toggled from the dashboard. Adjust cursor sensitivity, smoothing, pinch distance, and scroll sensitivity in **Settings**. Shortcut key names are entered with `+`, for example `ctrl+shift+s`.

## Settings and data

`config/settings.json` stores camera index, tracking thresholds, gesture toggles, shortcut mappings, and calibration bounds. Settings save on this device. Choose another camera index from **Settings**; stop and restart the controller for the new camera selection to take effect. The default active hand region uses the center 84% of the image until calibration is saved.

## Controls and safety

- **Emergency stop** and **Escape** stop tracking and release any held mouse button.
- A closed fist pauses cursor and gesture actions; an open palm resumes them.
- Webcam initialization errors appear in the UI; check Windows Settings → Privacy & security → Camera if access is denied.
- Keyboard shortcuts send only the configured keystrokes. The default shortcut for the thumb gesture is disabled.
- This software does not issue shell commands or inspect personal files.

## Run unit tests

```powershell
\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The unit tests cover landmark gesture classification, temporal stabilization, smoothing, calibration bounds, and mouse actions through a fake input backend. Camera accuracy and real pointer behavior still depend on lighting, webcam framing, and the laptop's input environment.
