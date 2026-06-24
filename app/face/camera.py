from __future__ import annotations

import cv2
import numpy as np

from app.core.exceptions import FaceRecognitionError


class Camera:
    def __init__(self, index: int = 0) -> None:
        self.index = index
        self.capture: cv2.VideoCapture | None = None
        self.backend_name = ""

    def open(self) -> None:
        self.release()
        backends = [
            ("Microsoft Media Foundation", cv2.CAP_MSMF),
            ("DirectShow", cv2.CAP_DSHOW),
            ("Default OpenCV backend", cv2.CAP_ANY),
        ]
        errors: list[str] = []
        for name, backend in backends:
            capture = cv2.VideoCapture(self.index, backend)
            if not capture.isOpened():
                capture.release()
                errors.append(f"{name}: could not open")
                continue

            capture.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
            capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
            ok, frame = self._read_warm_frame(capture)
            if ok and frame is not None:
                self.capture = capture
                self.backend_name = name
                return

            capture.release()
            errors.append(f"{name}: opened but returned a black/empty frame")

        raise FaceRecognitionError(
            "Could not open a visible webcam stream. "
            "Close other camera apps, check Windows camera privacy settings, "
            "or try another CAMERA_INDEX in .env. Details: " + "; ".join(errors)
        )

    def read(self):
        if not self.capture:
            raise FaceRecognitionError("Camera is not open.")
        ok, frame = self.capture.read()
        if not ok or frame is None:
            raise FaceRecognitionError("Could not read a frame from the webcam.")
        return frame

    def release(self) -> None:
        if self.capture:
            self.capture.release()
            self.capture = None

    def reopen(self, index: int) -> None:
        self.index = index
        self.open()

    def _read_warm_frame(self, capture: cv2.VideoCapture) -> tuple[bool, np.ndarray | None]:
        last_frame = None
        for _ in range(20):
            ok, frame = capture.read()
            if ok and frame is not None:
                last_frame = frame
                if self._has_visible_pixels(frame):
                    return True, frame
        return False, last_frame

    def _has_visible_pixels(self, frame: np.ndarray) -> bool:
        if frame.size == 0:
            return False
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        return float(gray.mean()) > 3.0 and float(gray.std()) > 1.0
