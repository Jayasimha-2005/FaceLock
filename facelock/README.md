# FaceLock

FaceLock is an AI-based facial recognition service that can automatically unlock a laptop (or application overlay) when an authorized user's face is detected with liveness confirmation.

**Tech stack**: Python 3.10+, OpenCV, face_recognition (dlib), NumPy, cryptography, optional pyautogui for insecure unlocking.

**Repository layout**:
```
facelock/
  data/
    authorized_faces/
    unknown_faces/
  models/
  utils/
    camera.py
    face_detector.py
    face_encoder.py
    spoof_detection.py
    system_control.py
  register_face.py
  facelock.py
  config.py
  requirements.txt
  README.md
```

**Features**
- Register multiple images per authorized user
- Securely store face encodings encrypted with `cryptography.Fernet`
- Real-time detection and recognition using `face_recognition`
- Liveness detection via blink detection (EAR)
- Saves unknown faces for auditing
- Logging of access attempts
- Auto-lock when face disappears
- Cross-platform overlay unlock; optional insecure OS-level unlock (documented)

Architecture (text diagram):
```
[Webcam] -> [Camera wrapper] -> [Face Detector] -> [Face Encoder] -> [Compare w/ DB]
                                                 -> [Liveness Check]
                                                 -> [System Control (lock/unlock)]
                                                 -> [Logging / Unknown storage]
```

Installation
------------
1. Create and activate a Python 3.10+ virtual environment.

On Windows PowerShell:
```powershell
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.txt
```

2. Notes:
- `face_recognition` depends on `dlib`. On Windows, install Visual Studio Build Tools and CMake before installing.
- If installation of `dlib` fails, see project docs for prebuilt wheels or use WSL/conda.

Usage
-----
1. Register a user (capture samples):
```powershell
python register_face.py Alice --samples 5
```
This creates encrypted encodings in `models/encodings.enc` and sample images in `data/authorized_faces/Alice/`.

2. Run the service:
```powershell
python facelock.py
```
Console messages show detection status. The service logs events to `access.log`.

Security notes
--------------
- Encodings are encrypted with Fernet. The key is stored in `models/enc_key.key`. Secure this file appropriately.
- Automatic OS unlock at login screen is intentionally not implemented by default because unlocking the OS programmatically without proper secure mechanisms is unsafe and often blocked by the OS.
- An optional insecure mode (`insecure-typed-password`) attempts to type a stored password into the session; this is insecure and unreliable. Use only for experimental setups.
- For production-grade OS unlock, integrate with platform-specific secure auth (Windows Hello, TPM, or OS credential providers).

- Manual password fallback: if an unknown face is detected repeatedly (configurable via `FAILED_ATTEMPTS_LIMIT` in `config.py`, default 3), the service will require a manual password entry to unlock.
  - The expected password is read from the environment variable `FACELOCK_PASSWORD`.
  - If `FACELOCK_PASSWORD` is not configured, the manual fallback will be disabled and the service will refuse to unlock automatically; set the env var or use a secure unlock method instead.

Future improvements
-------------------
- Replace `face_recognition`/dlib with MediaPipe + a fast embedding model to reduce dependency pain.
- Add a proper GUI for registration and admin controls (Tkinter or PyQt).
- Use OS-level secure credential storage (Windows Credential Manager / DPAPI) to protect unlock secrets.
- Add model versioning and confidence calibration UI.

License & Disclaimer
--------------------
This is a demo-level project. Do not use password-typing unlocking in environments requiring high security. Review local laws and privacy policies before capturing and storing biometric data.
