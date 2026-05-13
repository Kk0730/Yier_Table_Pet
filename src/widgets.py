"""Reusable Qt widgets used by the desktop pet UI."""
from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QGraphicsOpacityEffect, QLabel, QWidget

from .constants import BROWN, PINK, WHITE


class BubbleLabel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.text = ""
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.opacity = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self.opacity)
        self.opacity.setOpacity(0)
        self.hide()

    def set_message(self, text):
        self.text = text
        self.adjust_size()
        self.update()

    def adjust_size(self):
        metrics = self.fontMetrics()
        wrapped = self.wrap_text(self.text, 14)
        width = max(126, min(260, max(metrics.horizontalAdvance(line) for line in wrapped) + 44))
        height = 28 * len(wrapped) + 48
        self.resize(width, height)

    def wrap_text(self, text, limit):
        lines = []
        current = ""
        for char in text:
            current += char
            if len(current) >= limit:
                lines.append(current)
                current = ""
        if current:
            lines.append(current)
        return lines[:3] or [""]
        if len(lines) > 3:
            lines = lines[:3]
            lines[-1] = lines[-1].rstrip("，。~啦呀喔") + "..."
        return lines or [""]

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = self.rect().adjusted(4, 4, -4, -22)
        path = QPainterPath()
        path.addRoundedRect(rect, 22, 22)
        tail = QPainterPath()
        tail.moveTo(42, rect.bottom() - 2)
        tail.lineTo(58, self.height() - 6)
        tail.lineTo(76, rect.bottom() - 2)
        tail.closeSubpath()
        path = path.united(tail)

        painter.setPen(QPen(BROWN, 4))
        painter.setBrush(WHITE)
        painter.drawPath(path)
        painter.setPen(QPen(PINK, 3))
        painter.drawArc(18, 15, 30, 30, 190 * 16, 85 * 16)

        painter.setPen(BROWN)
        wrapped = self.wrap_text(self.text, 14)
        y = 18
        for line in wrapped:
            painter.drawText(QRect(22, y, self.width() - 44, 26), Qt.AlignmentFlag.AlignLeft, line)
            y += 25


class IconButton(QLabel):
    def __init__(self, icon_path, command, tooltip, parent=None):
        super().__init__(parent)
        self.command = command
        self.setToolTip(tooltip)
        self.setPixmap(QPixmap(str(icon_path)).scaled(42, 42, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        self.setFixedSize(46, 46)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.opacity = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self.opacity)
        self.opacity.setOpacity(0)
        self.hide()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.command()
