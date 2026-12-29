import sys
import json
import urllib.request
from PyQt6.QtCore import Qt, QPoint, QTimer, QRectF
from PyQt6.QtWidgets import QApplication, QWidget, QLabel, QVBoxLayout
from PyQt6.QtGui import QPainter, QColor, QBrush, QPen, QFont

class AnimatedMascot(QWidget):
    """Draws a custom animated companion character using vector primitives."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(90, 90)
        self.state = "idle"  # idle, thinking, alert
        self.frame = 0

        # Animation timer (30 FPS for smooth character motion)
        self.anim_timer = QTimer(self)
        self.anim_timer.timeout.connect(self.update_animation)
        self.anim_timer.start(100)  # 10 fps sprite tick

    def update_animation(self):
        self.frame = (self.frame + 1) % 20
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Body bounce offset
        bounce = 2 if self.frame % 4 in [1, 2] else 0

        # Colors
        body_color = QColor("#6366F1")       # Indigo modern companion
        belly_color = QColor("#EEF2FF")      # Soft lilac belly
        eye_color = QColor("#1E1B4B")        # Deep navy eyes
        accent_color = QColor("#F59E0B")     # Amber alert/thinking

        # 1. Ears
        painter.setBrush(QBrush(body_color))
        painter.setPen(Qt.PenStyle.NoPen)
        # Left ear
        painter.drawPolygon([QPoint(22, 28 - bounce), QPoint(32, 10 - bounce), QPoint(40, 26 - bounce)])
        # Right ear
        painter.drawPolygon([QPoint(50, 26 - bounce), QPoint(58, 10 - bounce), QPoint(68, 28 - bounce)])

        # 2. Main Body (Cute Rounded Capsule)
        painter.setBrush(QBrush(body_color))
        painter.drawRoundedRect(18, 24 - bounce, 54, 52, 24, 24)

        # 3. Belly Patch
        painter.setBrush(QBrush(belly_color))
        painter.drawRoundedRect(28, 44 - bounce, 34, 26, 14, 14)

        # 4. Eyes & Expressions based on State
        painter.setBrush(QBrush(eye_color))

        if self.state == "thinking":
            # Swirling / squinting eyes
            painter.setPen(QPen(eye_color, 3))
            painter.drawLine(30, 38 - bounce, 38, 38 - bounce)
            painter.drawLine(52, 36 - bounce, 60, 40 - bounce)
            # Floating "?" spark
            painter.setPen(QPen(accent_color, 3))
            painter.setFont(QFont("Arial", 12, QFont.Weight.Bold))
            painter.drawText(68, 20, "?")

        elif self.state == "alert":
            # Wide awake eyes
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(29, 34 - bounce, 8, 10)
            painter.drawEllipse(53, 34 - bounce, 8, 10)
            # Catchlights
            painter.setBrush(QBrush(QColor("#FFFFFF")))
            painter.drawEllipse(31, 36 - bounce, 3, 3)
            painter.drawEllipse(55, 36 - bounce, 3, 3)
            # "!" spark
            painter.setPen(QPen(QColor("#10B981"), 3))
            painter.setFont(QFont("Arial", 12, QFont.Weight.Bold))
            painter.drawText(70, 20, "!")

        else: # idle
            # Normal eyes with natural blinking
            is_blinking = (self.frame == 0 or self.frame == 1)
            if is_blinking:
                painter.setPen(QPen(eye_color, 3))
                painter.drawLine(30, 38 - bounce, 38, 38 - bounce)
                painter.drawLine(52, 38 - bounce, 60, 38 - bounce)
            else:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.drawEllipse(30, 35 - bounce, 7, 7)
                painter.drawEllipse(53, 35 - bounce, 7, 7)

        # 5. Little Blush Cheeks
        painter.setBrush(QBrush(QColor(244, 114, 182, 160))) # Soft pink
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(23, 42 - bounce, 6, 4)
        painter.drawEllipse(61, 42 - bounce, 6, 4)


class DesktopPetWindow(QWidget):
    """The transparent, draggable floating desktop container."""
    def __init__(self):
        super().__init__()

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.SubWindow
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.old_pos = None

        # Build UI Layout
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # 1. Speech Bubble (Clean Minimalist Card)
        self.bubble = QLabel("Scaffy is observing...")
        self.bubble.setFont(QFont("Segoe UI", 9, QFont.Weight.Medium))
        self.bubble.setStyleSheet("""
            QLabel {
                background-color: #1E293B;
                color: #F8FAFC;
                padding: 6px 14px;
                border-radius: 12px;
                border: 1px solid #334155;
            }
        """)
        self.bubble.setWordWrap(True)
        self.bubble.setMaximumWidth(200)
        self.bubble.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # 2. Animated Character
        self.mascot = AnimatedMascot(self)

        layout.addWidget(self.bubble, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.mascot, alignment=Qt.AlignmentFlag.AlignCenter)
        self.setLayout(layout)

        # Screen Placement: Drop onto taskbar area
        screen = QApplication.primaryScreen().geometry()
        self.target_y = screen.height() - 200
        self.current_y = screen.height() - 320 # Starts slightly higher
        self.x_pos = screen.width() - 240
        self.move(self.x_pos, self.current_y)

        # Physics Timer: Smooth entry drop
        self.drop_timer = QTimer(self)
        self.drop_timer.timeout.connect(self.animate_drop)
        self.drop_timer.start(16)

        # Backend Status Sync (Poller)
        self.poll_timer = QTimer(self)
        self.poll_timer.timeout.connect(self.sync_with_server)
        self.poll_timer.start(1500) # relaxed interval to prevent server spam

    def animate_drop(self):
        """Creates a smooth dropping/landing effect."""
        if self.current_y < self.target_y:
            self.current_y += 4
            self.move(self.x_pos, self.current_y)
        else:
            self.drop_timer.stop()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.old_pos = event.globalPosition().toPoint()

    def mouseMoveEvent(self, event):
        if self.old_pos:
            delta = event.globalPosition().toPoint() - self.old_pos
            self.move(self.x() + delta.x(), self.y() + delta.y())
            self.old_pos = event.globalPosition().toPoint()

    def mouseReleaseEvent(self, event):
        self.old_pos = None

    def set_pet_state(self, state: str, text: str):
        self.mascot.state = state
        self.bubble.setText(text)
        if state == "alert":
            self.bubble.setStyleSheet("background-color: #4F46E5; color: white; padding: 6px 14px; border-radius: 12px;")
        elif state == "thinking":
            self.bubble.setStyleSheet("background-color: #D97706; color: white; padding: 6px 14px; border-radius: 12px;")
        else:
            self.bubble.setStyleSheet("background-color: #1E293B; color: #F8FAFC; padding: 6px 14px; border-radius: 12px;")

    def sync_with_server(self):
        try:
            req = urllib.request.Request("http://127.0.0.1:8000/pet-status")
            with urllib.request.urlopen(req, timeout=0.8) as response:
                data = json.loads(response.read().decode("utf-8"))
                self.set_pet_state(data.get("state", "idle"), data.get("message", "Observing..."))
        except Exception:
            pass


if __name__ == "__main__":
    app = QApplication(sys.argv)
    pet = DesktopPetWindow()
    pet.show()
    sys.exit(app.exec())