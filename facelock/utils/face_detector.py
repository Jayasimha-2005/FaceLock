import face_recognition


def find_faces(frame_rgb):
    """Return face locations (top, right, bottom, left) in the image.

    Expects RGB image (as face_recognition uses RGB).
    """
    locations = face_recognition.face_locations(frame_rgb, model='hog')
    return locations
