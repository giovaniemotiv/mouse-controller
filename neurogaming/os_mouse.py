import os
import threading
from typing import Tuple

USE_PYNPUT = True
try:
    from pynput.mouse import Controller, Button
except Exception:
    USE_PYNPUT = False


class OSMouseAdapter:
    def __init__(self, allow_system_mouse: bool = False):
        # By default don't perform real OS mouse moves unless explicitly allowed
        self.allow_system_mouse = allow_system_mouse and USE_PYNPUT
        self._controller = Controller() if self.allow_system_mouse and USE_PYNPUT else None

    def move_by(self, dx: int, dy: int) -> None:
        if not self.allow_system_mouse:
            return
        if self._controller:
            current = self._controller.position
            self._controller.position = (current[0] + dx, current[1] + dy)

    def click(self, action: str, auto_release_time: float = 0.0) -> None:
        if not self.allow_system_mouse:
            return
        if not self._controller:
            return
            
        if action == "LeftPress":
            self._controller.press(Button.left)
        elif action == "LeftRelease":
            self._controller.release(Button.left)
        elif action == "RightPress":
            self._controller.press(Button.right)
        elif action == "RightRelease":
            self._controller.release(Button.right)
        elif action == "LeftAutoRelease":
            self._controller.press(Button.left)
            # Spawn a timer to release automatically
            if auto_release_time > 0:
                t = threading.Timer(auto_release_time, lambda: self._controller.release(Button.left))
                t.daemon = True
                t.start()
            else:
                self._controller.release(Button.left) # Instant click if 0

        # Legacy fallback if needed
        elif action == "MouseDown":
            self._controller.press(Button.left)
        elif action == "MouseUp":
            self._controller.release(Button.left)
        elif action == "Click":
            self._controller.click(Button.left)
