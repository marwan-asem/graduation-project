from __future__ import annotations

import cv2
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import QMessageBox


def show_error(parent, message: str) -> None:
    QMessageBox.critical(parent, "Error", message)


def show_info(parent, message: str) -> None:
    QMessageBox.information(parent, "Information", message)


def cv_frame_to_pixmap(frame) -> QPixmap:
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    height, width, channels = rgb.shape
    bytes_per_line = channels * width
    image = QImage(rgb.data, width, height, bytes_per_line, QImage.Format_RGB888)
    return QPixmap.fromImage(image.copy())
