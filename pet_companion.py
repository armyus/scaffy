import sys
import json
import time
import re
import urllib.request
import urllib.error
import pyperclip
from PyQt6.QtCore import Qt, QPoint, QTimer, QThread, pyqtSignal, QRectF
from PyQt6.QtWidgets import (
    QApplication, QWidget, QLabel, QVBoxLayout, 
    QGraphicsDropShadowEffect
)
from PyQt6.QtGui import QPainter, QColor, QBrush, QPen, QFont, QPolygonF

OLLAMA_ENDPOINT = "http://localhost:11434/api/generate"

PROMPT_TEMPLATE = """You are Scaffy, a master technical companion.
Explain this snippet in 3 clean parts:
1. Concept: Short 2-3 word concept name.
2. Analogy: An intuitive, non-jargon real-world metaphor.
3. Example: A simple input -> output scenario.
4. Code: 1 to 2 lines of clear Python or formula.

--- EXAMPLE ---
Snippet: "Attention(Q, K, V) = softmax(Q * K^T / sqrt(d_k)) * V"
Output:
{{
  "concept": "Scaled Dot-Product Attention",
  "analogy": "Like looking up a book in a library: Query is your search request, Key is the shelf label, and Value is the book itself.",
  "example": "Matching a keyword with library tags to pick out the best chapter.",
  "code": "weights = softmax(Q @ K.T / sqrt(d_k))\\noutput = weights @ V"
}}

--- CURRENT TASK ---
Snippet: "{snippet}"
Output:
"""

def query_brain(snippet: str) -> dict:
    prompt = PROMPT_TEMPLATE.format(snippet=snippet)
    payload = {
        "model": "qwen2.5:0.5b",
        "prompt": prompt,
        "format": "json",
        "stream": False,
        "options": {
            "temperature": 0.2,
            "num_predict": 180
        }
    }

    req = urllib.request.Request(
        OLLAMA_ENDPOINT,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )

    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            res = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        error_details = e.read().decode("utf-8")
        print(f"❌ Ollama HTTP Error: {error_details}")
        raise RuntimeError(error_details)

    raw = res["response"]
    try:
        return json.loads(raw)
    except Exception:
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if match:
            return json.loads(match.group(0))
        return {
            "concept": "Breakdown",
            "analogy": raw,
            "example": "",
            "code": ""
        }

class BrainWorker(QThread):
    finished = pyqtSignal(dict)

    def __init__(self, text):
        super().__init__()
        self.text = text

    def run(self):
        try:
            data = query_brain(self.text)
            self.finished.emit(data)
        except Exception as e:
            self.finished.emit({
                "concept": "Notice",
                "analogy": f"Error: {e}",
                "example": "",
                "code": ""
            })


class ScaffyPet(QWidget):
    """Pure Desktop Pet: No clutter, just the companion."""
    def __init__(self):
        super().__init__()

        # Frameless, transparent, always on top
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.SubWindow
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        self.old_pos = None
        self.last_text = ""
        self.pet_state = "idle"  # idle, thinking, alert
        self.frame = 0

        self.init_ui()

        # Position at bottom right of screen
        screen = QApplication.primaryScreen().geometry()
        self.move(screen.width() - 320, screen.height() - 360)

        # Animation Loop (Smooth 12 FPS)
        self.anim_timer = QTimer(self)
        self.anim_timer.timeout.connect(self.tick_animation)
        self.anim_timer.start(80)

        # Background Clipboard Poller
        self.poll_timer = QTimer(self)
        self.poll_timer.timeout.connect(self.check_clipboard)
        self.poll_timer.start(700)

    def init_ui(self):
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(6)
        self.layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # 1. Thought / Speech Bubble (Hidden by default!)
        self.bubble = QWidget(self)
        self.bubble.setStyleSheet("""
            QWidget {
                background-color: #0F172A;
                border: 1px solid #334155;
                border-left: 4px solid #6366F1;
                border-radius: 12px;
            }
        """)
        bubble_shadow = QGraphicsDropShadowEffect(self)
        bubble_shadow.setBlurRadius(16)
        bubble_shadow.setColor(QColor(0, 0, 0, 160))
        bubble_shadow.setOffset(0, 4)
        self.bubble.setGraphicsEffect(bubble_shadow)

        b_layout = QVBoxLayout(self.bubble)
        b_layout.setContentsMargins(14, 12, 14, 12)
        b_layout.setSpacing(6)

        self.b_title = QLabel("✨ Concept")
        self.b_title.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        self.b_title.setStyleSheet("color: #818CF8; border: none;")

        self.b_analogy = QLabel("Analogy...")
        self.b_analogy.setFont(QFont("Segoe UI", 9))
        self.b_analogy.setStyleSheet("color: #F8FAFC; border: none;")
        self.b_analogy.setWordWrap(True)

        self.b_example = QLabel("")
        self.b_example.setFont(QFont("Segoe UI", 8))
        self.b_example.setStyleSheet("background: #1E293B; color: #38BDF8; padding: 6px; border-radius: 6px; border: none;")
        self.b_example.setWordWrap(True)
        self.b_example.hide()

        self.b_code = QLabel("")
        self.b_code.setFont(QFont("Consolas", 8))
        self.b_code.setStyleSheet("background: #020617; color: #4ADE80; padding: 6px; border-radius: 6px; border: none;")
        self.b_code.setWordWrap(True)
        self.b_code.hide()

        # Close hint
        self.b_hint = QLabel("✕ Click bubble to dismiss")
        self.b_hint.setFont(QFont("Segoe UI", 7))
        self.b_hint.setStyleSheet("color: #64748B; border: none;")
        self.b_hint.setAlignment(Qt.AlignmentFlag.AlignRight)

        b_layout.addWidget(self.b_title)
        b_layout.addWidget(self.b_analogy)
        b_layout.addWidget(self.b_example)
        b_layout.addWidget(self.b_code)
        b_layout.addWidget(self.b_hint)

        self.bubble.setFixedWidth(280)
        self.bubble.hide()  # 👈 ONLY THE PET IS SHOWN INITIALLY!

        # Clicking the bubble dismisses it
        self.bubble.mousePressEvent = lambda e: self.bubble.hide()

        self.layout.addWidget(self.bubble, alignment=Qt.AlignmentFlag.AlignCenter)
        self.setFixedSize(300, 320)

    # --- Mouse Drag Support ---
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

    def tick_animation(self):
        self.frame = (self.frame + 1) % 24
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Mascot anchor coordinates (bottom center of widget)
        center_x = 150
        base_y = 260
        bounce = 2 if self.frame % 6 in [2, 3] else 0

        body = QColor("#6366F1")
        face = QColor("#1E1B4B")
        ear_inner = QColor("#A5B4FC")

        # 1. Ears
        p.setBrush(QBrush(body))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawPolygon([
            QPoint(center_x - 26, base_y - 20 - bounce), 
            QPoint(center_x - 16, base_y - 42 - bounce), 
            QPoint(center_x - 6, base_y - 22 - bounce)
        ])
        p.drawPolygon([
            QPoint(center_x + 6, base_y - 22 - bounce), 
            QPoint(center_x + 16, base_y - 42 - bounce), 
            QPoint(center_x + 26, base_y - 20 - bounce)
        ])

        # 2. Body
        p.setBrush(QBrush(body))
        p.drawRoundedRect(center_x - 32, base_y - 24 - bounce, 64, 52, 22, 22)

        # 3. Belly
        p.setBrush(QBrush(QColor("#EEF2FF")))
        p.drawRoundedRect(center_x - 18, base_y - bounce, 36, 26, 12, 12)

        # 4. Eyes & Mood
        p.setBrush(QBrush(face))
        if self.pet_state == "thinking":
            p.setPen(QPen(face, 2.5))
            p.drawLine(center_x - 18, base_y - 8 - bounce, center_x - 8, base_y - 8 - bounce)
            p.drawLine(center_x + 8, base_y - 10 - bounce, center_x + 18, base_y - 6 - bounce)
            # Question spark
            p.setPen(QPen(QColor("#F59E0B"), 2.5))
            p.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
            p.drawText(center_x + 28, base_y - 28, "?")
        elif self.pet_state == "alert":
            p.setPen(Qt.PenStyle.NoPen)
            p.drawEllipse(center_x - 18, base_y - 12 - bounce, 8, 9)
            p.drawEllipse(center_x + 10, base_y - 12 - bounce, 8, 9)
            p.setBrush(QBrush(QColor("#FFFFFF")))
            p.drawEllipse(center_x - 16, base_y - 11 - bounce, 3, 3)
            p.drawEllipse(center_x + 12, base_y - 11 - bounce, 3, 3)
        else: # idle
            is_blink = (self.frame == 0 or self.frame == 1)
            if is_blink:
                p.setPen(QPen(face, 2.5))
                p.drawLine(center_x - 18, base_y - 9 - bounce, center_x - 8, base_y - 9 - bounce)
                p.drawLine(center_x + 8, base_y - 9 - bounce, center_x + 18, base_y - 9 - bounce)
            else:
                p.setPen(Qt.PenStyle.NoPen)
                p.drawEllipse(center_x - 17, base_y - 11 - bounce, 7, 7)
                p.drawEllipse(center_x + 10, base_y - 11 - bounce, 7, 7)

        # 5. Cheeks
        p.setBrush(QBrush(QColor(244, 114, 182, 190)))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(center_x - 24, base_y - 3 - bounce, 5, 4)
        p.drawEllipse(center_x + 19, base_y - 3 - bounce, 5, 4)

    def check_clipboard(self):
        try:
            text = pyperclip.paste().strip()
            if text and text != self.last_text and len(text) > 12 and len(text) < 1500:
                self.last_text = text
                self.trigger_analysis(text)
        except Exception:
            pass

    def trigger_analysis(self, snippet: str):
        self.pet_state = "thinking"
        self.b_title.setText("🧠 Thinking...")
        self.b_analogy.setText(f'"{snippet[:60]}..."')
        self.b_example.hide()
        self.b_code.hide()
        self.bubble.show()

        self.worker = BrainWorker(snippet)
        self.worker.finished.connect(self.on_finished)
        self.worker.start()

    def on_finished(self, data: dict):
        self.pet_state = "alert"
        self.b_title.setText(f"✨ {data.get('concept', 'Breakdown')}")
        self.b_analogy.setText(f"💡 {data.get('analogy', '')}")

        if data.get("example"):
            self.b_example.setText(f"🎯 {data['example']}")
            self.b_example.show()

        if data.get("code"):
            self.b_code.setText(f"{data['code']}")
            self.b_code.show()

        self.bubble.show()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    pet = ScaffyPet()
    pet.show()
    print("🐾 Scaffy Desktop Pet is active! Copy any text to summon thoughts.")
    sys.exit(app.exec())