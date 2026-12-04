"""Temporal filtering for gesture labels."""
from collections import deque


class GestureStabilizer:
    def __init__(self, required_frames: int = 4, history_size: int = 7):
        self.required_frames = max(1, required_frames)
        self.history = deque(maxlen=max(self.required_frames, history_size))
        self.current = "No hand"

    def update(self, gesture: str) -> str:
        self.history.append(gesture)
        if len(self.history) >= self.required_frames:
            candidate = self.history[-1]
            if sum(item == candidate for item in list(self.history)[-self.required_frames:]) >= self.required_frames:
                self.current = candidate
        return self.current

    def reset(self) -> None:
        self.history.clear()
        self.current = "No hand"
