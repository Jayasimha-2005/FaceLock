import cv2
import os
import time
import pickle
import face_recognition
from pathlib import Path
from cryptography.fernet import Fernet
import numpy as np

from config import AUTHORIZED_DIR, MODELS_DIR, ENC_KEY_PATH, ENCODINGS_DB, SAVE_ENCODING_IMAGES
from utils.camera import Camera


def _ensure_key():
    if not ENC_KEY_PATH.exists():
        key = Fernet.generate_key()
        with open(ENC_KEY_PATH, 'wb') as f:
            f.write(key)
    else:
        with open(ENC_KEY_PATH, 'rb') as f:
            key = f.read()
    return key


def _load_db():
    if not ENCODINGS_DB.exists():
        return {}
    key = _ensure_key()
    f = Fernet(key)
    with open(ENCODINGS_DB, 'rb') as fh:
        enc = fh.read()
    data = f.decrypt(enc)
    return pickle.loads(data)


def _save_db(db: dict):
    key = _ensure_key()
    f = Fernet(key)
    data = pickle.dumps(db)
    enc = f.encrypt(data)
    with open(ENCODINGS_DB, 'wb') as fh:
        fh.write(enc)


def capture_and_register(username: str, samples: int = 5, wait_between=0.5):
    """Capture multiple images and store encodings for the username.

    Prevents duplicates by comparing against existing encodings.
    """
    username = username.strip()
    if not username:
        raise ValueError("username must be non-empty")

    user_dir = AUTHORIZED_DIR / username
    os.makedirs(user_dir, exist_ok=True)

    db = _load_db()

    # Capture frames and compute encodings
    encodings = []
    with Camera() as cam:
        print(f"Look at the camera. Capturing {samples} samples for '{username}'...")
        captured = 0
        attempts = 0
        while captured < samples and attempts < samples * 10:
            frame = cam.read()
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            locs = face_recognition.face_locations(rgb, model='hog')
            if len(locs) == 1:
                enc = face_recognition.face_encodings(rgb, known_face_locations=locs)[0]
                encodings.append(enc)
                if SAVE_ENCODING_IMAGES:
                    filepath = user_dir / f"sample_{captured}_{int(time.time())}.jpg"
                    cv2.imwrite(str(filepath), frame)
                captured += 1
                print(f"Captured sample {captured}/{samples}")
                time.sleep(wait_between)
            else:
                attempts += 1
                print("No clear single face detected, please center your face...")
                time.sleep(0.3)

    if not encodings:
        raise RuntimeError("No face captured for registration")

    # Prevent duplicate: compare with existing db
    existing = []
    for user, user_encs in db.items():
        existing.extend(user_encs)
    for e in encodings:
        if existing:
            dists = face_recognition.face_distance(existing, e)
            if (dists <= 0.4).any():
                raise RuntimeError("This face appears to be already registered")

    # Save encodings to db
    db.setdefault(username, [])
    for e in encodings:
        db[username].append(np.array(e))

    _save_db(db)
    print(f"Registered {username} with {len(encodings)} samples")


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description='Register a new authorized face')
    parser.add_argument('username')
    parser.add_argument('--samples', type=int, default=5)
    args = parser.parse_args()
    capture_and_register(args.username, samples=args.samples)
