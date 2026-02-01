import cv2

class Camera:
    """Simple camera wrapper using OpenCV VideoCapture with context manager.

    Ensures the camera is released cleanly.
    """
    def __init__(self, index=0, width=None, height=None):
        self.index = index
        self.cap = cv2.VideoCapture(index)
        if width:
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        if height:
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)

    def read(self):
        if not self.cap or not self.cap.isOpened():
            raise RuntimeError("Camera is not opened")
        ret, frame = self.cap.read()
        if not ret:
            raise RuntimeError("Failed to read frame from camera")
        return frame

    def release(self):
        try:
            if self.cap and self.cap.isOpened():
                self.cap.release()
        except Exception:
            pass

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.release()
