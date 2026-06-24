from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class RecognitionResult:
    student_id: int
    confidence: float
    distance: float


class FaceRecognizer:
    def __init__(self, threshold: float) -> None:
        self.threshold = threshold

    def recognize(
        self, embedding: list[float], candidates: list[tuple[int, list[float]]]
    ) -> RecognitionResult | None:
        best = self.best_match(embedding, candidates)

        if best and best.confidence >= self.threshold:
            return best
        return None

    def best_match(
        self, embedding: list[float], candidates: list[tuple[int, list[float]]]
    ) -> RecognitionResult | None:
        if not candidates:
            return None

        probe = np.array(embedding, dtype="float32")
        best: RecognitionResult | None = None
        for student_id, candidate_embedding in candidates:
            candidate = np.array(candidate_embedding, dtype="float32")
            if probe.shape != candidate.shape:
                continue
            distance = float(np.linalg.norm(probe - candidate))
            confidence = max(0.0, min(1.0, 1.0 / (1.0 + distance)))
            if best is None or confidence > best.confidence:
                best = RecognitionResult(student_id=student_id, confidence=confidence, distance=distance)
        return best
