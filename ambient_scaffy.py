import sys
import os
import json
import time
import re
import urllib.request
import urllib.error
import pyperclip
from PyQt6.QtCore import Qt, QPoint, QTimer, QThread, pyqtSignal
from PyQt6.QtWidgets import (
    QApplication, QWidget, QLabel, QVBoxLayout, 
    QHBoxLayout, QGraphicsDropShadowEffect
)
from PyQt6.QtGui import QPainter, QColor, QBrush, QPen, QFont

# Suppress Qt DPI warning
os.environ["QT_ENABLE_HIGHDPI_SCALING"] = "1"

OLLAMA_ENDPOINT = "http://localhost:11434/api/generate"

PROMPT_TEMPLATE = """You are Scaffy, a brilliant technical reading companion.
The user highlighted this difficult text from a paper. Explain it concisely in 3 parts:
1. Concept: Short 2-3 word concept name.
2. Analogy: An intuitive, non-jargon real-world metaphor.
3. Example: A simple input -> output scenario.
4. Code: 1 to 2 lines of clear Python code or formula.

--- EXAMPLE ---
Snippet: "Attention(Q, K, V) = softmax(Q * K^T / sqrt(d_k)) * V"
Output:
{{
  "concept": "Attention Mechanism",
  "analogy": "Like looking up a book in a library: Query is your search request, Key is the catalog tag, and Value is the book itself.",
  "example": "Matching a keyword 'neural net' with book tags to find the most relevant chapter.",
  "code": "weights = softmax(Q @ K.T / sqrt(d_k))\\noutput = weights @ V"
}}

--- CURRENT TASK ---
Snippet: "{snippet}"
Output:
"""

def query_brain_sync(snippet: str) -> dict:
    prompt = PROMPT_TEMPLATE.format(snippet=snippet)
    payload = {
        "model": "qwen2.5:0.5b",
        "prompt": prompt,
        "format": "json",
        "stream": False,
        "options": {
            "temperature": 0.2,
            "num_predict": 180,
            "num_gpu": 0
        }
    }

    req = urllib.request.Request(
        OLLAMA_ENDPOINT,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )

    with urllib.request.urlopen(req, timeout=15) as resp:
        res = json.loads(resp.read().decode("utf-8"))

    raw = res["response"]
    try:
        return json.loads(raw)
    except Exception:
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if match:
            return json.loads(match.group(0))
        return {
            "concept": "Concept Breakdown",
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
            data = query_brain_sync(self.text)
            self.finished.emit(data)
        except Exception as e:
            self.finished.emit({
                "concept": "Note",
                "analogy": f"Inference notice: {e}",
                "example": "",
                "code": ""
            })


class SleekMascot(QWidget):
    """Modern animated vector companion with clean glowing visuals."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(70, 70)
        self.state = "idle"
        self.frame = 0

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(80)

    def tick(self):
        self.frame = (self.frame + 1) % 24
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        bounce = 2 if self.frame % 6 in [2, 3] else 0

        body = QColor("#6366F1")
        face = QColor("#1E1B4B")
        ear_inner = QColor("#A5B4FC")

        # Ears
        p.setBrush(QBrush(body))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawPolygon([QPoint(16, 22 - bounce), QPoint(24, 6 - bounce), QPoint(32, 20 - bounce)])
        p.drawPolygon([QPoint(38, 20 - bounce), QPoint(46, 6 - bounce), QPoint(54, 22 - bounce)])

        # Inner Ears
        p.setBrush(QBrush(ear_inner))
        p.drawPolygon([QPoint(19, 21 - bounce), QPoint(24, 10 - bounce), QPoint(29, 20 - bounce)])
        p.drawPolygon([QPoint(41, 20 - bounce), QPoint(46, 10 - bounce), QPoint(51, 21 - bounce)])

        # Body Capsule
        p.setBrush(QBrush(body))
        p.drawRoundedRect(12, 18 - bounce, 46, 44, 18, 18)

        # Eyes
        p.setBrush(QBrush(face))
        if self.state == "thinking":
            p.setPen(QPen(face, 2.5))
            p.drawLine(22, 32 - bounce, 29, 32 - bounce)
            p.drawLine(41, 30 - bounce, 48, 34 - bounce)
            p.setPen(QPen(QColor("#F59E0B"), 2.5))
            p.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
            p.drawText(54, 14, "?")
        elif self.state == "alert":
            p.setPen(Qt.PenStyle.NoPen)
            p.drawEllipse(22, 28 - bounce, 7, 8)
            p.drawEllipse(41, 28 - bounce, 7, 8)
            p.setBrush(QBrush(QColor("#FFFFFF")))
            p.drawEllipse(23, 29 - bounce, 3, 3)
            p.drawEllipse(42, 29 - bounce, 3, 3)
            p.setPen(QPen(QColor("#10B981"), 2.5))
            p.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
            p.drawText(54, 14, "!")
        else: # idle
            is_blink = (self.frame == 0 or self.frame == 1)
            if is_blink:
                p.setPen(QPen(face, 2.5))
                p.drawLine(22, 31 - bounce, 29, 31 - bounce)
                p.drawLine(41, 31 - bounce, 48, 31 - bounce)
            else:
                p.setPen(Qt.PenStyle.NoPen)
                p.drawEllipse(23, 29 - bounce, 6, 6)
                p.drawEllipse(42, 29 - bounce, 6, 6)

        # Cheeks
        p.setBrush(QBrush(QColor(244, 114, 182, 180)))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(16, 36 - bounce, 4, 3)
        p.drawEllipse(50, 36 - bounce, 4, 3)


class AmbientScaffy(QWidget):
    def __init__(self):
        super().__init__()

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.SubWindow
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.old_pos = None
        self.last_text = ""
        self.worker = None

        self.init_ui()

        # Position at bottom-right
        screen = QApplication.primaryScreen().geometry()
        self.move(screen.width() - 400, screen.height() - 420)

        # Safe background clipboard watcher (zero CPU overhead)
        self.poll_timer = QTimer(self)
        self.poll_timer.timeout.connect(self.check_clipboard)
        self.poll_timer.start(600)  # Check every 0.6s

    def init_ui(self):
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(12, 12, 12, 12)
        self.main_layout.setSpacing(10)

        # Sleek Dark Card
        self.card = QWidget(self)
        self.card.setStyleSheet("""
            QWidget {
                background-color: #0F172A;
                border: 1px solid #1E293B;
                border-left: 4px solid #6366F1;
                border-radius: 14px;
            }
        """)

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(20)
        shadow.setColor(QColor(0, 0, 0, 140))
        shadow.setOffset(0, 6)
        self.card.setGraphicsEffect(shadow)

        self.card_layout = QVBoxLayout(self.card)
        self.card_layout.setContentsMargins(16, 14, 16, 14)
        self.card_layout.setSpacing(10)

        # Concept Title
        self.title_label = QLabel("✨ Scaffy Companion")
        self.title_label.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        self.title_label.setStyleSheet("color: #F8FAFC; border: none;")

        # Analogy Section
        self.analogy_label = QLabel("Select or copy any text in your PDF or browser to explain.")
        self.analogy_label.setFont(QFont("Segoe UI", 9))
        self.analogy_label.setStyleSheet("color: #94A3B8; border: none;")
        self.analogy_label.setWordWrap(True)

        # Example Box
        self.example_box = QLabel("")
        self.example_box.setFont(QFont("Segoe UI", 8))
        self.example_box.setStyleSheet("""
            background-color: #1E293B;
            color: #38BDF8;
            padding: 8px 10px;
            border-radius: 8px;
            border: 1px solid #334155;
        """)
        self.example_box.setWordWrap(True)
        self.example_box.hide()

        # Code Box
        self.code_box = QLabel("")
        self.code_box.setFont(QFont("Consolas", 8))
        self.code_box.setStyleSheet("""
            background-color: #020617;
            color: #4ADE80;
            padding: 8px 10px;
            border-radius: 8px;
            border: 1px solid #1E293B;
        """)
        self.code_box.setWordWrap(True)
        self.code_box.hide()

        self.card_layout.addWidget(self.title_label)
        self.card_layout.addWidget(self.analogy_label)
        self.card_layout.addWidget(self.example_box)
        self.card_layout.addWidget(self.code_box)

        # Bottom Mascot Row
        bottom_row = QHBoxLayout()
        bottom_row.setAlignment(Qt.AlignmentFlag.AlignRight)

        self.status_pill = QLabel("Ready • Copy text")
        self.status_pill.setFont(QFont("Segoe UI", 8, QFont.Weight.Medium))
        self.status_pill.setStyleSheet("""
            background-color: #1E293B;
            color: #94A3B8;
            padding: 5px 12px;
            border-radius: 12px;
            border: 1px solid #334155;
        """)

        self.mascot = SleekMascot(self)

        bottom_row.addWidget(self.status_pill)
        bottom_row.addWidget(self.mascot)

        self.main_layout.addWidget(self.card)
        self.main_layout.addLayout(bottom_row)
        self.setFixedWidth(380)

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

    def check_clipboard(self):
        try:
            text = pyperclip.paste().strip()
            if text and text != self.last_text and len(text) > 10 and len(text) < 1500:
                self.last_text = text
                self.trigger_analysis(text)
        except Exception:
            pass

    def trigger_analysis(self, snippet: str):
        self.mascot.state = "thinking"
        self.status_pill.setText("Scaffy is thinking...")
        self.status_pill.setStyleSheet("background-color: #78350F; color: #FDE68A; padding: 5px 12px; border-radius: 12px; border: 1px solid #D97706;")

        self.title_label.setText("🧠 Analyzing Concept...")
        self.analogy_label.setText(f'"{snippet[:70]}..."')
        self.example_box.hide()
        self.code_box.hide()

        self.worker = BrainWorker(snippet)
        self.worker.finished.connect(self.on_analysis_finished)
        self.worker.start()

    def on_analysis_finished(self, data: dict):
        self.mascot.state = "alert"
        self.status_pill.setText("Explained!")
        self.status_pill.setStyleSheet("background-color: #064E3B; color: #6EE7B7; padding: 5px 12px; border-radius: 12px; border: 1px solid #059669;")

        self.title_label.setText(f"✨ {data.get('concept', 'Breakdown')}")
        self.analogy_label.setText(f"💡 {data.get('analogy', '')}")

        if data.get("example"):
            self.example_box.setText(f"🎯 Example: {data['example']}")
            self.example_box.show()

        if data.get("code"):
            self.code_box.setText(f"💻 Implementation:\n{data['code']}")
            self.code_box.show()

        self.adjustSize()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = AmbientScaffy()
    window.show()
    print("🚀 Scaffy is running ambiently!")
    sys.exit(app.exec())