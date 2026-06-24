from __future__ import annotations

import cv2
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QLabel, QListWidget, QPushButton, QVBoxLayout, QWidget

from app.core.config import get_settings
from app.database.connection import session_scope
from app.database.models import Lecture, User
from app.face.camera import Camera
from app.face.detector import FaceDetector
from app.face.embedder import LocalFaceEmbedder
from app.face.recognizer import FaceRecognizer
from app.services.attendance_service import AttendanceService
from app.ui.qt_helpers import cv_frame_to_pixmap, show_error


class CameraAttendanceWindow(QWidget):
    def __init__(self, actor: User, lecture: Lecture) -> None:
        super().__init__()
        self.actor = actor
        self.lecture = lecture
        self.settings = get_settings()
        self.setWindowTitle(f"Attendance - Lecture {lecture.lecture_number}")
        self.setMinimumSize(820, 620)

        self.camera = Camera(self.settings.camera_index)
        self.detector = FaceDetector()
        self.embedder = LocalFaceEmbedder()
        self.recognizer = FaceRecognizer(self.settings.face_match_threshold)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.process_frame)
        self.seen_students: set[int] = set()

        self.video = QLabel()
        self.video.setMinimumSize(780, 430)
        self.video.setAlignment(Qt.AlignCenter)
        self.status = QLabel("Recognition is running.")
        self.debug_status = QLabel(
            f"Threshold: {self.settings.face_match_threshold:.2f}. "
            "Only approved templates for enrolled students are used."
        )
        self.recognized_list = QListWidget()
        stop_button = QPushButton("Stop Attendance")
        stop_button.clicked.connect(self.close)

        layout = QVBoxLayout(self)
        layout.addWidget(self.video)
        layout.addWidget(self.status)
        layout.addWidget(self.debug_status)
        layout.addWidget(self.recognized_list)
        layout.addWidget(stop_button)

        try:
            self.camera.open()
            self.timer.start(50)
        except Exception as exc:
            show_error(self, str(exc))

    def process_frame(self) -> None:
        try:
            frame = self.camera.read()
            faces = self.detector.detect(frame)
            best_debug = "No face detected"
            template_count = 0
            with session_scope() as session:
                service = AttendanceService(session)
                templates = service.approved_templates_for_lecture(self.actor, self.lecture.id)
                template_count = len(templates)
                candidates = [(template.student_id, template.embedding) for template in templates]
                students_by_id = {
                    template.student_id: template.student.full_name for template in templates
                }
                for box in faces:
                    x, y, w, h = box
                    crop = self.detector.crop(frame, box)
                    embedding = self.embedder.embed(crop)
                    best = self.recognizer.best_match(embedding, candidates)
                    result = self.recognizer.recognize(embedding, candidates)
                    color = (40, 40, 220)
                    label = "Unknown"
                    if best:
                        best_name = students_by_id.get(best.student_id, "Student")
                        best_debug = (
                            f"Best match: {best_name} | confidence {best.confidence:.2f} | "
                            f"threshold {self.recognizer.threshold:.2f}"
                        )
                        label = f"Unknown {best.confidence:.2f}"
                    elif not candidates:
                        best_debug = "No approved face templates for enrolled students in this subject."
                    if result:
                        record = service.mark_present(
                            self.actor, self.lecture.id, result.student_id, result.confidence
                        )
                        color = (0, 180, 80)
                        label = f"{students_by_id.get(result.student_id, 'Student')} {result.confidence:.2f}"
                        if result.student_id not in self.seen_students:
                            self.seen_students.add(result.student_id)
                            self.recognized_list.addItem(
                                f"{record.recognized_at:%H:%M:%S} - {label}"
                            )
                    cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
                    cv2.putText(frame, label, (x, max(20, y - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
            self.status.setText(
                f"Faces visible: {len(faces)} | Approved enrolled templates: {template_count} | "
                f"Present saved: {len(self.seen_students)}"
            )
            self.debug_status.setText(best_debug)
            self.video.setPixmap(
                cv_frame_to_pixmap(frame).scaled(
                    self.video.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation
                )
            )
        except Exception as exc:
            self.status.setText(str(exc))

    def closeEvent(self, event) -> None:
        self.timer.stop()
        self.camera.release()
        super().closeEvent(event)
