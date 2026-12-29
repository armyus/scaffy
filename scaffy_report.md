# 🐾 Scaffy — Technical Project Report

> **A proactive, local AI desktop reading companion that sits beside you while you read technical papers, PDFs, and documentation — and quietly helps you understand everything, without ever sending your data to the cloud.**

---

## 1. What is Scaffy?

Scaffy is a **frameless, always-on-top desktop pet** written in Python. It lives in the corner of your screen and watches you read. When it detects that you're stuck — hovering over an unknown word, staring at a dense paragraph, or manually highlighting something confusing — it automatically generates a plain-English explanation using a **100% offline, CPU-only AI model**.

It is not a chatbot. You don't type into it. It silently observes your reading behavior and intervenes only when you seem to need help. In between, it just sits there holding an open book and reading along with you — like a cozy, studious cat companion.

---

## 2. The Single File: `scaffy_pet.py`

The entire project is self-contained in one file: **1,623 lines, ~70 KB**.

There are no external asset files (no WAV files, no images, no JSON configs). Everything — the AI pipeline, the sound engine, the vector graphics, the sensor system, and the GUI — lives in `scaffy_pet.py`.

### File Structure at a Glance

| Line Range | Section | What it Does |
|------------|---------|--------------|
| 1–70 | **Imports & Setup** | Standard library, third-party libs, UTF-8 console fix, PyAutoGUI config |
| 77–103 | **Constants** | Model path, context window (2048), token limits, temperature |
| 105–130 | **Encouragement Tips** | 20 rotating inspirational reading quotes for double-click celebrations |
| 133–236 | **Cat Sound Synthesizers** | 4 pure-Python PCM WAV generators (meow, purr, mrrp, chirp) |
| 239–288 | **SoundManager** | Thread-safe audio queue using `winsound.PlaySound` |
| 291–333 | **Session Cache** | In-memory 50-item explanation cache with substring overlap matching |
| 336–348 | **LLM Engine Init** | Loads GGUF model on CPU at startup |
| 351–468 | **Prompt & Inference** | ChatML prompt builder, JSON parser with 4-tier fallback, `generate_scaffold()` |
| 471–501 | **BrainWorker** | QThread that runs inference off the main thread so the GUI never freezes |
| 504–822 | **ProactiveSensorThread** | The mouse/highlight sensor brain — 8-stage detection pipeline |
| 825–1623 | **ScaffyPet (GUI Widget)** | The full desktop pet: UI, painter, animations, interactions, slots |

---

## 3. How It Works — End to End

### 3.1 Startup Sequence

```
python scaffy_pet.py
    │
    ├─ Loads qwen2.5-0.5b-instruct-q4_k_m.gguf into RAM (~500 MB)
    │   via llama-cpp-python, CPU only, n_gpu_layers=0
    │
    ├─ Pre-synthesizes 4 cat sounds into in-memory WAV bytes
    │
    ├─ Creates the ScaffyPet QWidget (360×420px, frameless, always-on-top)
    │
    ├─ Positions itself at bottom-right corner of the primary screen
    │
    └─ Starts 3 background timers / threads:
        ├─ QTimer (600ms) — clipboard poller (manual Ctrl+C backup)
        ├─ QTimer (80ms)  — animation frame ticker (idle bounce, blink)
        └─ ProactiveSensorThread — mouse tracking sensor (runs forever)
```

---

### 3.2 The 4 Ways Scaffy Gets Text

#### Method 1 — Instant Mouse Highlight (Primary, Recommended)
When you click and drag to select text in any app:
```
Mouse LButton Down  →  drag tracked, dwell timers paused
Mouse LButton Up    →  if drag distance ≥ 12px:
    keybd_event(VK_CONTROL + KEY_C)   ← synthesized in Win32, no mouse click
    pyperclip.paste()                  ← reads new clipboard
    → emit text for analysis
```
Your highlight stays visible. Scaffy never clicks on it.

#### Method 2 — Word Hover Dwell (5 seconds)
```
Mouse stays within 4px radius for 5.0 seconds
    → try _grab_current_selection_without_clicking()  (non-destructive first)
    → if empty: pyautogui.doubleClick(x, y)           (selects the word)
    → read clipboard → emit text for analysis
```

#### Method 3 — Paragraph Reading Friction (15 seconds)
```
Mouse Y-coordinate stays within ±95px vertical band for 15.0 seconds
    → try _grab_current_selection_without_clicking()  (non-destructive first)
    → if empty: pyautogui.tripleClick(x, y)           (selects paragraph)
    → if still empty: doubleClick fallback
    → read clipboard → emit text for analysis
```

#### Method 4 — Manual Ctrl+C (Backup)
```
QTimer fires every 600ms → pyperclip.paste()
    → if clipboard changed and len ≥ 3 → emit text for analysis
```

---

### 3.3 Smart Suppression — When Scaffy Stays Silent

The sensor runs guard checks every 80ms before any trigger:

| Guard | What it blocks |
|-------|---------------|
| **Typing Detection** | `GetAsyncKeyState` on A–Z, 0–9, Backspace, Enter — suppresses for 2.2s after last keystroke |
| **Window Switch Detection** | `GetForegroundWindow` — resets all dwell timers, 1.2s grace period after switching |
| **Browser Chrome Exclusion** | Ignores Y < 110px (tab bar / address bar) and Y > screen_height − 45px (taskbar) |
| **Screen Edge Exclusion** | Ignores X < 15px and X > screen_width − 15px |
| **Self-Window Exclusion** | Ignores the Scaffy widget's own coordinate rectangle |
| **Drag Suppression** | Resets dwell timers while left mouse button is held |
| **Right-Click Suppression** | Resets dwell timers on right click |
| **Busy Guard** | Refuses to trigger a new analysis if inference is already running |

---

### 3.4 The AI Pipeline

```
snippet (≤ 1,200 chars)
    │
    ├─ Session Cache check (50-item in-memory store)
    │   └─ Hit? → return instantly, no inference
    │
    └─ Build ChatML prompt:
        <|im_start|>system
        You are Scaffy... [one-shot JSON example with real content]
        <|im_end|>
        <|im_start|>user
        Explain this snippet: """...snippet..."""
        <|im_end|>
        <|im_start|>assistant
            │
            ▼
        llama-cpp-python  (CPU, 6 threads, n_ctx=2048)
        qwen2.5-0.5b-instruct-q4_k_m.gguf
        max_tokens=300, temperature=0.3
            │
            ▼
        Raw text output
            │
        _parse_llm_json() — 4-tier fallback parser:
            1. json.loads()                    ← clean fast path
            2. Regex {…} block extraction
            3. Regex key:"value" field scraping
            4. Raw text stuffed into analogy   ← never crashes
            │
            ▼
        dict: { concept, analogy, example, code }
            │
        → _cache_result()
        → BrainWorker.finished.emit(dict)
        → ScaffyPet._on_finished() updates bubble UI
```

**Example output for input `"gradient descent"`:**
```json
{
  "concept": "Gradient Descent",
  "analogy": "Like rolling a ball downhill to find the lowest valley — each step moves in the steepest downward direction.",
  "example": "weights -= learning_rate * gradient",
  "code": "w = w - lr * dL_dw"
}
```

---

### 3.5 The Cat Sound Engine

No external `.wav` files. All 4 sounds are synthesized in-memory at startup using Python's standard `wave` + `struct` modules, played via `winsound.PlaySound(bytes, SND_MEMORY)` through a background daemon queue thread so the GUI never stutters.

| Sound | Trigger | Duration | Physics |
|-------|---------|----------|---------|
| **chirp** | Thinking starts | 0.12s | Rising 560→760 Hz sine, bell amplitude envelope |
| **mrrp** | Explanation ready | 0.25s | Rising 440→760 Hz trill with 26 Hz purr vibrato + 2nd harmonic |
| **purr** | Petted | 0.60s | 92 Hz + 184 Hz tones, 26 Hz amplitude modulation (authentic cat purr physics) |
| **meow** | Celebration | 0.45s | 460→680→500 Hz vocal contour, 6 Hz vibrato, 3 harmonics |

---

### 3.6 The Visual Pet — Drawn Entirely in Code

The mascot is drawn every frame inside `paintEvent()` using Qt's `QPainter`. No image files exist anywhere. Every shape is a `QPainterPath`, ellipse, or line computed with math per frame.

**Emotional States:**

| State | Eyes | Cheeks | Extras |
|-------|------|--------|--------|
| `idle` | Round, blinks every 30 frames | Soft pink (α=160) | Gentle vertical bounce |
| `thinking` | Wide surprised arcs | Soft pink | Bobbing yellow `?` above head |
| `alert` | Happy curved upward arcs | Brighter pink (α=230) | Pulsing green sparkle diamonds |
| `petted` | Happy closed `^ ^` | Intense maximum pink (α=255) | Floating `♥` hearts |

**Book (Reading Pose):**
- Royal blue (`#3B82F6`) hardcover open book held in both paws
- Pages slope upward toward Scaffy's face (correct reading perspective — pages face Scaffy, not the viewer)
- Faux text lines on both pages in slate grey
- Golden amber ribbon bookmark (`#F59E0B`) hanging from the spine
- Lavender cat paws (`#A5B4FC`) resting on the outer page edges

**Backflip Animation:**
- `_flip_frame` counter runs 0 → 23 when triggered
- `QPainter.translate()` + `rotate()` rotates the full mascot 360° around its own center
- A parabolic `sin()` Y-offset makes it arc up then land back down

---

### 3.7 Pet Interactivity

| Interaction | Trigger | Response |
|-------------|---------|---------|
| **Rapid mouse stroking** | ≥3 fast moves across mascot bounds within 1.5s | `petted` state, purr sound, floating hearts |
| **Double-click** | `mouseDoubleClickEvent` | 360° backflip, meow sound, next unique encouragement quote |
| **Right-click** | `contextMenuEvent` | Context menu: mute toggle + dismiss bubble |
| **Click and drag** | `mousePressEvent` + `mouseMoveEvent` | Drags the Scaffy window around the screen |

**Quote Deck Rotation:**
20 quotes are shuffled into a deck. `_get_next_encouragement_tip()` pops one at a time. When the deck empties it reshuffles, with a guard preventing the same quote from appearing twice in a row across reshuffles.

---

## 4. Project Files

```
c:\scaffy\  (github.com/armyus/scaffy)
├── scaffy_pet.py          ← The entire application (1,623 lines, ~70 KB)
├── test_scaffy_pet.py     ← 12 unit tests for JSON parser and session cache
├── requirements.txt       ← PyQt6, pyautogui, pyperclip, llama-cpp-python
├── README.md              ← Setup guide and feature overview
├── .gitignore             ← Excludes venv/, *.gguf, __pycache__/
└── qwen2.5-0.5b-instruct-q4_k_m.gguf   (not in git — 491 MB, download separately)
```

---

## 5. Hardware & Dependencies

| Requirement | Value |
|-------------|-------|
| **OS** | Windows 10 / 11 |
| **CPU** | Any modern x86-64 (tested: 12th Gen Intel Core i5) |
| **RAM** | 8 GB minimum (model uses ~500 MB) |
| **GPU** | Not required — strictly CPU-only (`n_gpu_layers=0`) |
| **Python** | 3.10+ |
| **PyQt6** | GUI framework, painter, threading primitives |
| **llama-cpp-python** | GGUF model loading and CPU inference |
| **pyautogui** | Mouse position polling, simulated clicks |
| **pyperclip** | Clipboard read/write |
| **winsound** | PCM WAV audio playback (Windows standard library) |
| **ctypes** | Win32 API calls (`GetAsyncKeyState`, `GetForegroundWindow`, `keybd_event`) |

---

## 6. What Makes It Different

- **Zero cloud.** Your text never leaves your machine. No API keys, no subscriptions, no internet.
- **Zero assets.** No image files, no WAV files, no config files. One `.py` file runs the whole thing.
- **Non-destructive reading.** Uses Win32 keyboard synthesis (`keybd_event`) to copy selected text — never clicks your mouse — so your highlights never disappear.
- **Context-aware.** Knows when you're typing code, switching tabs, or scrolling. Stays silent in those moments.
- **Session memory.** Explains the same concept twice? Second answer is instant — cached with substring overlap matching (≥60% overlap counts as a hit).
- **Runs on any laptop.** The 0.5B Q4 quantized model inference takes ~3–8 seconds on a basic laptop CPU with no GPU needed.

---

## 7. Quickstart

```powershell
git clone https://github.com/armyus/scaffy.git
cd scaffy
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Download the model into the scaffy/ folder:
# qwen2.5-0.5b-instruct-q4_k_m.gguf  (~491 MB)
# Available at: https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF

python scaffy_pet.py
```

> **Tests:**
> ```powershell
> python test_scaffy_pet.py   # → 12/12 passed
> ```
