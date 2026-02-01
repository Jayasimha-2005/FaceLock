import time
import cv2
import os
import pickle
import logging
from pathlib import Path
from collections import deque, defaultdict

import numpy as np
import face_recognition
from cryptography.fernet import Fernet
import getpass

from config import *
from utils.camera import Camera
from utils.face_detector import find_faces
from utils.face_encoder import encode_face
from utils.spoof_detection import BlinkDetector
from utils.system_control import try_unlock, try_lock

# Configure logging
logging.basicConfig(level=logging.INFO, filename=str(LOG_FILE), filemode='a',
                    format='%(asctime)s %(levelname)s %(message)s')
log = logging.getLogger('facelock')


def _ensure_key_and_load():
    if not ENC_KEY_PATH.exists():
        raise RuntimeError('Encryption key missing. Register a face first to generate a key.')
    with open(ENC_KEY_PATH, 'rb') as f:
        key = f.read()
    fernet = Fernet(key)
    if not ENCODINGS_DB.exists():
        return {}
    with open(ENCODINGS_DB, 'rb') as fh:
        data = fernet.decrypt(fh.read())
        db = pickle.loads(data)
    # Convert numpy arrays back
    for user, arrs in db.items():
        db[user] = [np.array(a) for a in arrs]
    return db


def save_unknown_face(frame):
    os.makedirs(UNKNOWN_DIR, exist_ok=True)
    fname = UNKNOWN_DIR / f"unknown_{int(time.time())}.jpg"
    cv2.imwrite(str(fname), frame)


class FaceLockService:
    def __init__(self, camera_index=CAMERA_INDEX):
        self.camera_index = camera_index
        self.db = _ensure_key_and_load()
        self.known_encodings = []
        self.known_names = []
        for name, encs in self.db.items():
            for e in encs:
                self.known_encodings.append(e)
                self.known_names.append(name)

        self.blink_detector = BlinkDetector(ear_threshold=EAR_THRESHOLD,
                                            consec_frames=EAR_CONSEC_FRAMES,
                                            required_blinks=BLINKS_REQUIRED)

        self.locked = True
        self.failed_attempts = deque()  # timestamps

    def _check_failed_attempts(self):
        now = time.time()
        while self.failed_attempts and now - self.failed_attempts[0] > FAILED_ATTEMPTS_WINDOW_SEC:
            self.failed_attempts.popleft()
        return len(self.failed_attempts) >= FAILED_ATTEMPTS_LIMIT

    def _manual_unlock_prompt(self):
        """Prompt for a manual password when too many failed face attempts occur.

        The expected password is read from the environment variable defined
        by `PASSWORD_STORE_ENV` (default `FACELOCK_PASSWORD`). This is an
        intentionally simple fallback. For production use, store secrets in a
        secure credential store and avoid plaintext environment variables.
        """
        expected = os.environ.get(PASSWORD_STORE_ENV)
        if not expected:
            print("Manual password fallback not configured. Set the FACELOCK_PASSWORD environment variable to enable it.")
            log.warning("Manual unlock requested but no FACELOCK_PASSWORD is configured")
            return False

        try:
            pw = getpass.getpass(prompt='Too many failed recognition attempts. Enter password to unlock: ')
        except Exception:
            # In environments without stdin, getpass may fail
            print("Unable to prompt for password in this environment")
            return False

        if pw == expected:
            # successful manual unlock: clear failed attempts and return True
            self.failed_attempts.clear()
            self.blink_detector.reset()
            log.info('Manual password unlock successful')
            print('Manual password accepted. Unlocking...')
            return True
        else:
            log.warning('Manual password unlock failed')
            print('Password incorrect.')
            return False

    def run(self):
        print("Starting FaceLock service. Press Ctrl+C to stop.")
        try:
            with Camera(self.camera_index) as cam:
                last_frame_time = 0
                while True:
                    frame = cam.read()
                    # Throttle FPS
                    if (time.time() - last_frame_time) < (1.0 / MAX_FPS):
                        time.sleep(0.005)
                        continue
                    last_frame_time = time.time()

                    small = cv2.resize(frame, (0, 0), fx=FRAME_RESIZE_SCALE, fy=FRAME_RESIZE_SCALE)
                    rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)

                    locations = find_faces(rgb)
                    names_in_frame = []

                    if locations:
                        for loc in locations:
                            # note: locations are for the scaled frame
                            enc = encode_face(rgb, location=loc)
                            name = None
                            if enc is not None and self.known_encodings:
                                dists = face_recognition.face_distance(self.known_encodings, enc)
                                best_idx = np.argmin(dists)
                                if dists[best_idx] <= TOLERANCE:
                                    name = self.known_names[best_idx]

                            # Liveness check per face using landmarks
                            top, right, bottom, left = loc
                            # convert back to original frame coordinates
                            scale = 1.0 / FRAME_RESIZE_SCALE
                            r = (int(top * scale), int(right * scale), int(bottom * scale), int(left * scale))
                            face_img = frame[r[0]:r[2], r[3]:r[1]] if r[2] > r[0] and r[1] > r[3] else None

                            if name:
                                # simple blink-based liveness
                                # extract landmarks on the full frame for accuracy
                                try:
                                    full_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                                    landmarks = face_recognition.face_landmarks(full_rgb, [(r[0], r[1], r[2], r[3])])
                                    if landmarks:
                                        self.blink_detector.update(landmarks[0])
                                except Exception:
                                    pass

                                if self.blink_detector.is_live():
                                    # unlock if locked
                                    if self.locked and not self._check_failed_attempts():
                                        print(f"Authenticated {name}. Unlocking...")
                                        log.info(f"Authenticated {name} - unlocking")
                                        # Use configured unlock mode
                                        pw = os.environ.get(PASSWORD_STORE_ENV)
                                        ok = try_unlock(password=pw, mode=OS_UNLOCK_MODE)
                                        if ok:
                                            self.locked = False
                                        else:
                                            print("Unlock attempt failed; locking fallback remains")
                                    names_in_frame.append((name, True))
                                else:
                                    print(f"Face recognized as {name} but liveness not confirmed")
                                    names_in_frame.append((name, False))
                            else:
                                # Unknown
                                names_in_frame.append((None, False))
                                # save unknown face for review
                                if face_img is not None:
                                    save_unknown_face(face_img)
                                self.failed_attempts.append(time.time())
                                log.warning("Unknown face detected")
                                # If too many unknowns, require manual password fallback
                                if self._check_failed_attempts():
                                    print("Too many failed recognitions. Requiring manual password to unlock.")
                                    unlocked = self._manual_unlock_prompt()
                                    if unlocked:
                                        # perform the unlock operation and reset locked state
                                        pw = os.environ.get(PASSWORD_STORE_ENV)
                                        ok = try_unlock(password=pw, mode=OS_UNLOCK_MODE)
                                        if ok:
                                            self.locked = False
                                        else:
                                            print("Unlock mode failed even after password confirmation")

                    else:
                        # No faces: if previously unlocked, lock the system
                        if not self.locked:
                            print("No face detected. Locking...")
                            log.info('No face - locking')
                            try_lock()
                            self.locked = True
                            self.blink_detector.reset()

                    # Console status
                    if names_in_frame:
                        for n, live in names_in_frame:
                            if n:
                                print(f"Detected {n} | Liveness: {live}")
                            else:
                                print("Detected unknown face")

        except KeyboardInterrupt:
            print("Stopping FaceLock service")
        except Exception as e:
            log.exception("Service error: %s", e)
            raise


if __name__ == '__main__':
    svc = FaceLockService()
    svc.run()
