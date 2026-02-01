import face_recognition


def encode_face(frame_rgb, location=None):
    """Return face encodings for faces in an RGB image.

    If `location` is provided (single face), returns first encoding or None.
    """
    if location:
        encs = face_recognition.face_encodings(frame_rgb, known_face_locations=[location])
        return encs[0] if encs else None
    else:
        return face_recognition.face_encodings(frame_rgb)
