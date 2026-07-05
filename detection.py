"""
detection.py — two jobs only:

1. Confirm the person in frame is YOU (so the system never reacts to anyone
   else who wanders into the webcam's view — it just ignores other faces).
2. Run a general object detector (YOLOv8n, pretrained on COCO) and flag
   frames where a "possibly relevant" object (bottle, food item, cup, etc.)
   is visible. This is NOT a real "littering detector" — it can't reliably
   tell intent from a picture. It just raises a candidate for YOU to look
   at and confirm or dismiss with a keypress.
"""

import cv2
import numpy as np
from pathlib import Path

from offense_config import FLAGGED_OBJECT_CLASSES

FACE_MODEL_DIR = Path(__file__).parent / "face_model"
FACE_MODEL_DIR.mkdir(exist_ok=True)
FACE_MODEL_PATH = FACE_MODEL_DIR / "lbph_model.yml"

_face_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
)


class FaceGate:
    """Wraps an OpenCV LBPH recognizer trained on ~20-30 selfies of you.

    LBPH is not state-of-the-art face recognition, but it is good enough
    for "is this the one registered person or not" on a single-user local
    tool, and it avoids pulling in a heavy dlib/face_recognition build.
    """

    def __init__(self, threshold=70.0):
        self.recognizer = cv2.face.LBPHFaceRecognizer_create()
        self.threshold = threshold
        self.trained = False
        if FACE_MODEL_PATH.exists():
            self.recognizer.read(str(FACE_MODEL_PATH))
            self.trained = True

    @staticmethod
    def detect_faces(gray_frame):
        return _face_cascade.detectMultiScale(gray_frame, scaleFactor=1.1, minNeighbors=5, minSize=(80, 80))

    def train(self, face_images):
        """face_images: list of grayscale numpy arrays, all cropped to just the face."""
        labels = [1] * len(face_images)
        self.recognizer.train(face_images, np.array(labels))
        self.recognizer.write(str(FACE_MODEL_PATH))
        self.trained = True

    def is_you(self, gray_frame):
        """Returns True if the largest detected face matches the trained model."""
        if not self.trained:
            return False
        faces = self.detect_faces(gray_frame)
        if len(faces) == 0:
            return False
        x, y, w, h = max(faces, key=lambda b: b[2] * b[3])
        face_roi = cv2.resize(gray_frame[y:y + h, x:x + w], (200, 200))
        label, confidence = self.recognizer.predict(face_roi)
        # LBPH: LOWER confidence value = better match
        return confidence <= self.threshold


class ObjectFlagger:
    """Thin wrapper around a pretrained YOLOv8n model to flag candidate frames."""

    def __init__(self):
        try:
            from ultralytics import YOLO
            self.model = YOLO("yolov8n.pt")  # auto-downloads on first run
            self.available = True
        except Exception as e:
            print(f"[ObjectFlagger] Could not load YOLO model ({e}); "
                  f"semi-auto flagging disabled, manual logging still works.")
            self.model = None
            self.available = False

    def flag(self, frame):
        """Returns a list of (label, confidence, box) for objects worth a second look."""
        if not self.available:
            return []
        results = self.model.predict(frame, verbose=False, conf=0.5)
        flags = []
        for r in results:
            for box in r.boxes:
                cls_id = int(box.cls[0])
                label = self.model.names.get(cls_id, str(cls_id))
                if label in FLAGGED_OBJECT_CLASSES:
                    conf = float(box.conf[0])
                    xyxy = box.xyxy[0].tolist()
                    flags.append((label, conf, xyxy))
        return flags


def capture_face_samples(num_samples=25):
    """Used during setup: opens the webcam and collects face crops for training.

    Returns a list of grayscale face-crop images.
    """
    cap = cv2.VideoCapture(0)
    samples = []
    print("Look at the camera. Collecting samples — press SPACE repeatedly, "
          "or hold it, until enough angles are captured. Press 'q' to stop early.")

    while len(samples) < num_samples:
        ret, frame = cap.read()
        if not ret:
            break
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = FaceGate.detect_faces(gray)
        display = frame.copy()
        for (x, y, w, h) in faces:
            cv2.rectangle(display, (x, y), (x + w, y + h), (0, 255, 0), 2)
        cv2.putText(display, f"Samples: {len(samples)}/{num_samples}", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
        cv2.imshow("Setup - Face Capture (SPACE to capture, q to stop)", display)

        key = cv2.waitKey(1) & 0xFF
        if key == ord(' ') and len(faces) == 1:
            x, y, w, h = faces[0]
            face_roi = cv2.resize(gray[y:y + h, x:x + w], (200, 200))
            samples.append(face_roi)
        elif key == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()
    return samples
