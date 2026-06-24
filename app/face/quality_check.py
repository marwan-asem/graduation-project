from __future__ import annotations

import cv2
import numpy as np


class FaceQualityCheck:
    def is_usable(self, face_crop: np.ndarray) -> tuple[bool, str]:
        if face_crop.size == 0:
            return False, "Empty face crop."
        height, width = face_crop.shape[:2]
        if width < 80 or height < 80:
            return False, "Face is too small."

        gray = cv2.cvtColor(face_crop, cv2.COLOR_BGR2GRAY)
        brightness = float(gray.mean())
        if brightness < 45:
            return False, "Face is too dark."
        if brightness > 220:
            return False, "Face is too bright."

        sharpness = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        if sharpness < 20:
            return False, "Face is blurry."

        return True, "OK"
