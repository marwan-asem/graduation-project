from __future__ import annotations

import cv2
import numpy as np

from app.core.exceptions import FaceRecognitionError


class FaceDetector:
    def __init__(self) -> None:
        cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        self.detector = cv2.CascadeClassifier(cascade_path)
        if self.detector.empty():
            raise FaceRecognitionError("OpenCV face detector could not be loaded.")

    def detect(self, frame: np.ndarray) -> list[tuple[int, int, int, int]]:
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray = cv2.equalizeHist(gray)
        faces = self.detector.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=4,
            minSize=(60, 60),
        )
        boxes = [(int(x), int(y), int(w), int(h)) for x, y, w, h in faces]
        return sorted(boxes, key=lambda box: box[2] * box[3], reverse=True)

    def crop(self, frame: np.ndarray, box: tuple[int, int, int, int]) -> np.ndarray:
        x, y, w, h = box
        return frame[y : y + h, x : x + w]
