import numpy as np
from collections import deque
import time

# Use eye aspect ratio (EAR) based blink detector using landmarks from face_recognition

def _eye_aspect_ratio(eye):
    # eye is a list of (x, y) points
    A = np.linalg.norm(np.array(eye[1]) - np.array(eye[5]))
    B = np.linalg.norm(np.array(eye[2]) - np.array(eye[4]))
    C = np.linalg.norm(np.array(eye[0]) - np.array(eye[3]))
    if C == 0:
        return 0.0
    ear = (A + B) / (2.0 * C)
    return ear


class BlinkDetector:
    """Detect blinks using consecutive EAR thresholds.

    Usage:
        bd = BlinkDetector(ear_threshold=0.2, consec_frames=3, required_blinks=1)
        for each frame: bd.update(landmarks)
        call bd.is_live() to check if liveness condition met
    """

    def __init__(self, ear_threshold=0.20, consec_frames=3, required_blinks=1, timeout=10.0):
        self.ear_threshold = ear_threshold
        self.consec_frames = consec_frames
        self.required_blinks = required_blinks
        self.timeout = timeout

        self.counter = 0
        self.total_blinks = 0
        self.start_time = time.time()

    def reset(self):
        self.counter = 0
        self.total_blinks = 0
        self.start_time = time.time()

    def update(self, landmarks):
        """landmarks is a dictionary from face_recognition.face_landmarks()

        Example keys: 'left_eye', 'right_eye'
        """
        if landmarks is None:
            return
        left = landmarks.get('left_eye')
        right = landmarks.get('right_eye')
        if not left or not right:
            return
        leftEAR = _eye_aspect_ratio(left)
        rightEAR = _eye_aspect_ratio(right)
        ear = (leftEAR + rightEAR) / 2.0
        if ear < self.ear_threshold:
            self.counter += 1
        else:
            if self.counter >= self.consec_frames:
                self.total_blinks += 1
            self.counter = 0

    def is_live(self):
        if (time.time() - self.start_time) > self.timeout:
            return False
        return self.total_blinks >= self.required_blinks
