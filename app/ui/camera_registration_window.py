from __future__ import annotations

import cv2
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import QLabel, QPushButton, QVBoxLayout, QWidget

from app.core.config import get_settings
from app.database.connection import session_scope
from app.database.models import Student, User
from app.face.camera import Camera
from app.face.detector import FaceDetector
from app.face.embedder import LocalFaceEmbedder
from app.face.quality_check import FaceQualityCheck
from app.services.face_template_service import FaceTemplateService
from app.ui.qt_helpers import cv_frame_to_pixmap, show_error, show_info


class CameraRegistrationWindow(QWidget):
    template_saved = Signal()

    def __init__(self, actor: User, student: Student) -> None:
        super().__init__()
        self.actor = actor
        self.student = student
        self.setWindowTitle(f"Capture Face - {student.full_name}")
        self.setMinimumSize(760, 560)

        self.camera = Camera(get_settings().camera_index)
        self.detector = FaceDetector()
        self.embedder = LocalFaceEmbedder()
        self.quality = FaceQualityCheck()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_frame)
        self.current_frame = None
        self.current_faces: list[tuple[int, int, int, int]] = []
        self.embeddings: list[list[float]] = []

        self.video = QLabel()
        self.video.setMinimumSize(720, 420)
        self.video.setAlignment(Qt.AlignCenter)
        self.status = QLabel("Capture 3 to 5 usable face samples.")
        self.camera_info = QLabel(f"Camera index: {self.camera.index}")
        self.capture_button = QPushButton("Capture Sample")
        self.capture_button.clicked.connect(self.capture_sample)
        self.capture_button.setEnabled(False)
        self.next_camera_button = QPushButton("Try Next Camera")
        self.next_camera_button.clicked.connect(self.try_next_camera)
        self.save_button = QPushButton("Save Pending Template")
        self.save_button.clicked.connect(self.save_template)
        self.save_button.setEnabled(False)

        layout = QVBoxLayout(self)
        layout.addWidget(self.video)
        layout.addWidget(self.status)
        layout.addWidget(self.camera_info)
        layout.addWidget(self.capture_button)
        layout.addWidget(self.next_camera_button)
        layout.addWidget(self.save_button)

        try:
            self.camera.open()
            self.camera_info.setText(
                f"Camera index: {self.camera.index} | Backend: {self.camera.backend_name}"
            )
            self.capture_button.setEnabled(True)
            self.timer.start(30)
        except Exception as exc:
            show_error(self, str(exc))
            self.status.setText(str(exc))

    def update_frame(self) -> None:
        try:
            frame = self.camera.read()
            self.current_faces = self.detector.detect(frame)
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            brightness = float(gray.mean())
            for box in self.current_faces:
                x, y, w, h = box
                cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 180, 80), 2)
            self.current_frame = frame
            self.status.setText(
                f"Faces visible: {len(self.current_faces)} | "
                f"Captured samples: {len(self.embeddings)} / 5 | "
                f"Brightness: {brightness:.1f}"
            )
            self.video.setPixmap(
                cv_frame_to_pixmap(frame).scaled(
                    self.video.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation
                )
            )
        except Exception as exc:
            self.status.setText(str(exc))

    def try_next_camera(self) -> None:
        self.timer.stop()
        self.capture_button.setEnabled(False)
        self.save_button.setEnabled(False)
        next_index = self.camera.index + 1
        if next_index > 4:
            next_index = 0
        try:
            self.camera.reopen(next_index)
            self.current_frame = None
            self.current_faces = []
            self.camera_info.setText(
                f"Camera index: {self.camera.index} | Backend: {self.camera.backend_name}"
            )
            self.status.setText("Camera switched. Wait for the preview, then capture samples.")
            self.capture_button.setEnabled(True)
            self.save_button.setEnabled(len(self.embeddings) >= 3)
            self.timer.start(30)
        except Exception as exc:
            self.camera_info.setText(f"Camera index: {next_index}")
            self.status.setText(str(exc))
            show_error(self, str(exc))
            self.timer.start(30)

    def capture_sample(self) -> None:
        if self.current_frame is None:
            show_error(self, "Camera frame is not ready yet.")
            return
        faces = self.current_faces
        if len(faces) != 1:
            show_error(
                self,
                f"Exactly one face must be visible. Detected faces: {len(faces)}. "
                "Move closer, improve lighting, and keep only one person in view.",
            )
            return
        crop = self.detector.crop(self.current_frame, faces[0])
        usable, message = self.quality.is_usable(crop)
        if not usable:
            self.status.setText(message)
            show_error(self, message)
            return
        if len(self.embeddings) >= 5:
            show_error(self, "You already captured 5 samples. Save the pending template.")
            return
        self.embeddings.append(self.embedder.embed(crop))
        self.status.setText(f"Captured {len(self.embeddings)} sample(s).")
        self.save_button.setEnabled(len(self.embeddings) >= 3)

    def save_template(self) -> None:
        try:
            embedding = self.embedder.mean_embedding(self.embeddings)
            with session_scope() as session:
                FaceTemplateService(session).store_pending_template(
                    self.actor,
                    self.student.id,
                    embedding,
                    self.embedder.model_name,
                    self.embedder.embedding_dimension,
                )
            show_info(self, "Pending face template saved. Admin approval is still required.")
            self.template_saved.emit()
            self.close()
        except Exception as exc:
            show_error(self, str(exc))

    def closeEvent(self, event) -> None:
        self.timer.stop()
        self.camera.release()
        super().closeEvent(event)
