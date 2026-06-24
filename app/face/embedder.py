from __future__ import annotations

import cv2
import numpy as np


class LocalFaceEmbedder:
    """Offline OpenCV embedding baseline.

    This produces normalized grayscale vectors from aligned face crops. It is
    intentionally isolated so a production embedding model can replace it
    without touching UI, attendance, or database code.
    """

    model_name = "opencv-local-grayscale-v1"
    embedding_dimension = 1024

    def embed(self, face_crop: np.ndarray) -> list[float]:
        gray = cv2.cvtColor(face_crop, cv2.COLOR_BGR2GRAY)
        resized = cv2.resize(gray, (32, 32), interpolation=cv2.INTER_AREA)
        normalized = resized.astype("float32") / 255.0
        vector = normalized.flatten()
        vector = vector - float(vector.mean())
        norm = float(np.linalg.norm(vector))
        if norm > 0:
            vector = vector / norm
        return vector.astype(float).tolist()

    def mean_embedding(self, embeddings: list[list[float]]) -> list[float]:
        if not embeddings:
            raise ValueError("At least one embedding is required.")
        arr = np.array(embeddings, dtype="float32")
        mean = arr.mean(axis=0)
        norm = float(np.linalg.norm(mean))
        if norm > 0:
            mean = mean / norm
        return mean.astype(float).tolist()
