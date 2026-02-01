import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
AUTHORIZED_DIR = DATA_DIR / "authorized_faces"
UNKNOWN_DIR = DATA_DIR / "unknown_faces"
MODELS_DIR = BASE_DIR / "models"

# Encryption key path for storing encodings securely
ENC_KEY_PATH = MODELS_DIR / "enc_key.key"
ENCODINGS_DB = MODELS_DIR / "encodings.enc"

# Face recognition settings
TOLERANCE = 0.45  # face_recognition distance threshold (lower -> stricter)
FRAME_RESIZE_SCALE = 0.5  # scale frames for faster processing
CAMERA_INDEX = 0  # default webcam

# Liveness / anti-spoofing settings
EAR_THRESHOLD = 0.20  # eye aspect ratio threshold for blink detection
EAR_CONSEC_FRAMES = 3  # consecutive frames for blink
BLINKS_REQUIRED = 1  # number of blinks required to confirm liveness

# Access control
# Number of consecutive/near-consecutive unknown detections before
# requiring a manual password entry fallback.
FAILED_ATTEMPTS_LIMIT = 3
FAILED_ATTEMPTS_WINDOW_SEC = 300  # window to count failed attempts

# Logging & storage
LOG_FILE = BASE_DIR / "access.log"
UNKNOWN_SAVE_LIMIT = 1000  # max unknown faces to keep

# System control
OS_UNLOCK_MODE = "overlay"  # 'overlay' or 'insecure-typed-password' (see README)
PASSWORD_STORE_ENV = "FACELOCK_PASSWORD"  # optionally provide plain password via env (insecure)

# Performance
MAX_FPS = 15

# Misc
SAVE_ENCODING_IMAGES = True  # when registering, save sample images to `authorized_faces/<user>/`

# Ensure required directories exist
for p in [DATA_DIR, AUTHORIZED_DIR, UNKNOWN_DIR, MODELS_DIR]:
    os.makedirs(p, exist_ok=True)
