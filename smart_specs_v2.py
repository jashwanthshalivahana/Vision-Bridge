"""
Smart Specs v2.0 — Assistive Vision System for the Blind
=========================================================
Prototype mode: uses laptop's internal webcam (camera index 0)
Run in PyCharm — install dependencies first (see REQUIREMENTS below)

REQUIREMENTS (pip install):
    pip install opencv-python face_recognition pyttsx3 numpy ultralytics

KNOWN FACES SETUP:
    Create a folder called "known_faces" in the same directory as this script.
    Add one image per person, named as the person's name, e.g.:
        known_faces/steve.jpg
        known_faces/alice.jpg
    The system will auto-load all of them at startup.

FEATURES:
    ✔ Multi-face recognition (load as many people as you want)
    ✔ YOLOv8 object detection (80 everyday object classes)
    ✔ Spatial positioning (left / center / right + near / medium / far)
    ✔ Smart cooldown — avoids repeating the same announcement
    ✔ Priority speech queue — important events spoken first
    ✔ Distance estimation via face bounding-box size
    ✔ Obstacle warning (large objects flagged as obstacles)
    ✔ On-screen HUD for sighted developers/testers
    ✔ Press 'q' to quit, 's' to toggle speech on/off
"""

import cv2
import threading
import time
import queue
import subprocess
import sys
from pathlib import Path

import numpy as np
import face_recognition

# ── Optional: YOLOv8 object detection ─────────────────────────────────────────
try:
    from ultralytics import YOLO
    YOLO_AVAILABLE = True
except ImportError:
    YOLO_AVAILABLE = False
    print("[WARNING] ultralytics not installed — object detection disabled.")

# ══════════════════════════════════════════════════════════════════════════════
# CONFIGURATION
# ══════════════════════════════════════════════════════════════════════════════

KNOWN_FACES_DIR      = Path(__file__).parent / "known_faces"
CAMERA_INDEX         = 0
FRAME_WIDTH          = 640
FRAME_HEIGHT         = 480
FACE_PROCESS_EVERY   = 3       # process faces every N frames
OBJ_PROCESS_EVERY    = 5       # process objects every N frames
SPEECH_COOLDOWN      = 5.0     # seconds before repeating same announcement
UNKNOWN_COOLDOWN     = 7.0
OBSTACLE_THRESHOLD   = 0.25    # fraction of frame area → obstacle
CONFIDENCE_THRESHOLD = 0.45    # YOLO min confidence

PRIORITY_OBJECTS = {
    "person", "car", "truck", "bus", "motorcycle", "bicycle",
    "traffic light", "stop sign", "fire hydrant",
    "chair", "dining table", "bottle", "knife", "scissors"
}
IGNORED_OBJECTS = {"ceiling", "floor", "wall", "sky", "grass", "tree"}

# ══════════════════════════════════════════════════════════════════════════════
# SPEECH ENGINE — Windows PowerShell TTS (most reliable on Windows)
# Falls back to pyttsx3 if not on Windows
# ══════════════════════════════════════════════════════════════════════════════

class SpeechEngine(threading.Thread):
    """
    Speaks text using Windows built-in TTS (SAPI via PowerShell).
    This is the most reliable method on Windows — no extra libraries needed.
    Falls back to pyttsx3 on other platforms.
    """

    def __init__(self):
        super().__init__(daemon=True)
        self._queue   = queue.PriorityQueue()
        self._enabled = True
        self._running = True
        self._lock    = threading.Lock()

        # Detect platform and set up engine
        self._use_powershell = sys.platform == "win32"

        if not self._use_powershell:
            # macOS / Linux fallback
            try:
                import pyttsx3
                self._engine = pyttsx3.init()
                self._engine.setProperty("rate", 160)
                self._engine.setProperty("volume", 1.0)
                print("[TTS] Using pyttsx3 engine.")
            except Exception as e:
                print(f"[TTS] pyttsx3 failed: {e}")
                self._engine = None
        else:
            self._engine = None
            print("[TTS] Using Windows SAPI (PowerShell) engine.")

    def say(self, text: str, priority: int = 5):
        """
        Queue a message. Lower priority = spoken sooner.
          1 = obstacle/danger
          3 = known person greeting
          5 = unknown person / object
          9 = system status
        """
        if self._enabled:
            # Clear lower-priority items if queue is backing up
            self._queue.put((priority, time.time(), text))
            print(f"[TTS] Queued (p{priority}): {text}")

    def toggle(self):
        self._enabled = not self._enabled
        status = "ON" if self._enabled else "OFF"
        print(f"[TTS] Speech toggled {status}")

    def stop(self):
        self._running = False

    def _speak_windows(self, text: str):
        """Speak using Windows built-in SAPI via PowerShell — very reliable."""
        try:
            # Escape single quotes in text
            safe = text.replace("'", "")
            cmd = [
                "powershell", "-Command",
                f"Add-Type -AssemblyName System.Speech; "
                f"$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
                f"$s.Rate = 1; "
                f"$s.Volume = 100; "
                f"$s.Speak('{safe}');"
            ]
            subprocess.run(cmd, timeout=15,
                           creationflags=subprocess.CREATE_NO_WINDOW)
        except Exception as e:
            print(f"[TTS] Windows speech error: {e}")

    def _speak_pyttsx3(self, text: str):
        """Speak using pyttsx3 (macOS/Linux)."""
        try:
            if self._engine:
                self._engine.say(text)
                self._engine.runAndWait()
        except Exception as e:
            print(f"[TTS] pyttsx3 error: {e}")

    def run(self):
        while self._running:
            try:
                _, _, text = self._queue.get(timeout=0.3)
                if self._enabled:
                    if self._use_powershell:
                        self._speak_windows(text)
                    else:
                        self._speak_pyttsx3(text)
            except queue.Empty:
                pass


# ══════════════════════════════════════════════════════════════════════════════
# KNOWN FACES LOADER
# ══════════════════════════════════════════════════════════════════════════════

def load_known_faces(directory: Path):
    encodings, names = [], []
    if not directory.exists():
        directory.mkdir(parents=True)
        print(f"[INFO] Created known_faces folder: {directory}")
        print("[INFO] Add named photos (e.g. steve.jpg) and restart.")
        return encodings, names

    for img_path in sorted(directory.iterdir()):
        if img_path.suffix.lower() not in {".jpg", ".jpeg", ".png", ".bmp"}:
            continue
        img = cv2.imread(str(img_path))
        if img is None:
            print(f"[WARNING] Could not read: {img_path.name}")
            continue
        rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        face_encs = face_recognition.face_encodings(rgb)
        if face_encs:
            encodings.append(face_encs[0])
            name = img_path.stem.replace("_", " ").title()
            names.append(name)
            print(f"[INFO] Loaded face: {name}")
        else:
            print(f"[WARNING] No face found in {img_path.name} — skipped.")

    print(f"[INFO] {len(encodings)} known face(s) loaded.")
    return encodings, names


# ══════════════════════════════════════════════════════════════════════════════
# SPATIAL HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def horizontal_zone(cx: float, frame_w: int) -> str:
    ratio = cx / frame_w
    if ratio < 0.38:
        return "on your left"
    elif ratio > 0.62:
        return "on your right"
    return "in front of you"


def face_distance_label(box_height: int, frame_h: int) -> str:
    ratio = box_height / frame_h
    if ratio > 0.45:
        return "very close"
    elif ratio > 0.25:
        return "nearby"
    elif ratio > 0.12:
        return "a few steps away"
    return "far away"


def box_area_fraction(box, frame_w: int, frame_h: int) -> float:
    x1, y1, x2, y2 = box
    return ((x2 - x1) * (y2 - y1)) / (frame_w * frame_h)


# ══════════════════════════════════════════════════════════════════════════════
# HUD DRAWING
# ══════════════════════════════════════════════════════════════════════════════

def draw_face_box(frame, top, right, bottom, left, name: str, color):
    cv2.rectangle(frame, (left, top), (right, bottom), color, 2)
    label_y = bottom + 22
    cv2.rectangle(frame, (left, bottom), (right, label_y + 4), color, cv2.FILLED)
    cv2.putText(frame, name, (left + 6, label_y),
                cv2.FONT_HERSHEY_DUPLEX, 0.55, (0, 0, 0), 1, cv2.LINE_AA)


def draw_object_box(frame, x1, y1, x2, y2, label: str):
    color = (255, 160, 0)
    cv2.rectangle(frame, (x1, y1), (x2, y2), color, 1)
    cv2.putText(frame, label, (x1 + 4, max(y1 - 6, 12)),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1, cv2.LINE_AA)


def draw_hud(frame, speech_on: bool, fps: float):
    w = frame.shape[1]
    cv2.rectangle(frame, (0, 0), (w, 28), (0, 0, 0), cv2.FILLED)
    status = "SPEECH: ON" if speech_on else "SPEECH: OFF"
    cv2.putText(
        frame,
        f"Smart Specs v2  |  {status}  |  FPS:{fps:.1f}  |  [Q] Quit  [S] Toggle Speech",
        (8, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.44, (200, 200, 200), 1, cv2.LINE_AA
    )


# ══════════════════════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════════════════════

def main():
    print("=" * 60)
    print("  Smart Specs v2.0 — Assistive Vision System")
    print("=" * 60)

    known_encodings, known_names = load_known_faces(KNOWN_FACES_DIR)

    yolo_model = None
    if YOLO_AVAILABLE:
        print("[INFO] Loading YOLOv8 model…")
        yolo_model = YOLO("yolov8n.pt")
        print("[INFO] YOLOv8 ready.")

    # Start speech engine BEFORE camera so startup message plays
    tts = SpeechEngine()
    tts.start()
    time.sleep(0.5)  # give thread a moment to start
    tts.say("Smart specs activated. Camera is starting.", priority=9)

    cap = cv2.VideoCapture(CAMERA_INDEX)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH,  FRAME_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)

    if not cap.isOpened():
        print("[ERROR] Cannot open camera.")
        tts.say("Camera error. Please check connection.", priority=1)
        time.sleep(3)
        return

    actual_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    actual_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    print(f"[INFO] Camera open at {actual_w}×{actual_h}.")
    print("[INFO] Press Q to quit, S to toggle speech.")

    last_spoken   : dict = {}
    frame_count   = 0
    fps_counter   = 0
    fps_timer     = time.time()
    fps           = 0.0
    last_face_data = []
    last_obj_data  = []

    while True:
        ret, frame = cap.read()
        if not ret:
            time.sleep(0.05)
            continue

        frame_count += 1
        fps_counter += 1
        now = time.time()

        # FPS
        if now - fps_timer >= 1.0:
            fps = fps_counter / (now - fps_timer)
            fps_counter = 0
            fps_timer = now

        h, w = frame.shape[:2]

        # ── FACE RECOGNITION ──────────────────────────────────────
        if frame_count % FACE_PROCESS_EVERY == 0:
            small  = cv2.resize(frame, (0, 0), fx=0.5, fy=0.5)
            rgb_sm = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)

            face_locs = face_recognition.face_locations(rgb_sm, model="hog")
            face_encs = face_recognition.face_encodings(rgb_sm, face_locs)

            new_face_data = []
            for (t, r, b, l), enc in zip(face_locs, face_encs):
                top, right, bottom, left = t*2, r*2, b*2, l*2
                cx = (left + right) // 2

                name  = "Unknown person"
                color = (0, 80, 255)

                if known_encodings:
                    distances = face_recognition.face_distance(known_encodings, enc)
                    best_idx  = int(np.argmin(distances))
                    if distances[best_idx] < 0.50:
                        name  = known_names[best_idx]
                        color = (0, 220, 120)

                new_face_data.append((top, right, bottom, left, name, color))

                # Announce with cooldown
                cooldown = UNKNOWN_COOLDOWN if name == "Unknown person" else SPEECH_COOLDOWN
                if now - last_spoken.get(name, 0) > cooldown:
                    last_spoken[name] = now
                    zone = horizontal_zone(cx, w)
                    dist = face_distance_label(bottom - top, h)
                    if name == "Unknown person":
                        msg = f"Unknown person {zone}, {dist}."
                        tts.say(msg, priority=5)
                    else:
                        msg = f"Hello! {name} is {zone}, {dist}."
                        tts.say(msg, priority=3)

            last_face_data = new_face_data

        # ── OBJECT DETECTION ──────────────────────────────────────
        if yolo_model and frame_count % OBJ_PROCESS_EVERY == 0:
            results = yolo_model(frame, verbose=False)[0]
            new_obj_data = []

            for box in results.boxes:
                conf   = float(box.conf[0])
                if conf < CONFIDENCE_THRESHOLD:
                    continue
                cls_id = int(box.cls[0])
                label  = yolo_model.names[cls_id].lower()
                if label in IGNORED_OBJECTS:
                    continue

                x1, y1, x2, y2 = map(int, box.xyxy[0])
                cx   = (x1 + x2) // 2
                zone = horizontal_zone(cx, w)
                area = box_area_fraction((x1, y1, x2, y2), w, h)

                new_obj_data.append((x1, y1, x2, y2, f"{label} {conf:.0%}"))

                speech_key = f"obj_{label}"
                if area > OBSTACLE_THRESHOLD:
                    speech_key = f"obstacle_{label}"
                    if now - last_spoken.get(speech_key, 0) > SPEECH_COOLDOWN:
                        last_spoken[speech_key] = now
                        tts.say(f"Warning! {label} {zone}.", priority=1)
                elif label in PRIORITY_OBJECTS:
                    if now - last_spoken.get(speech_key, 0) > SPEECH_COOLDOWN:
                        last_spoken[speech_key] = now
                        tts.say(f"{label} detected {zone}.", priority=4)

            last_obj_data = new_obj_data

        # ── DRAW ──────────────────────────────────────────────────
        for (top, right, bottom, left, name, color) in last_face_data:
            draw_face_box(frame, top, right, bottom, left, name, color)

        for (x1, y1, x2, y2, lbl) in last_obj_data:
            draw_object_box(frame, x1, y1, x2, y2, lbl)

        draw_hud(frame, tts._enabled, fps)
        cv2.imshow("Smart Specs v2.0 — Press Q to quit", frame)

        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            tts.say("Shutting down. Goodbye.", priority=9)
            time.sleep(2)
            break
        elif key == ord('s'):
            tts.toggle()

    cap.release()
    cv2.destroyAllWindows()
    tts.stop()
    print("[INFO] Shutdown complete.")


if __name__ == "__main__":
    main()
