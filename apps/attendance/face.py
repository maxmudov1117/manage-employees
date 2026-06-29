"""Yuzni aniqlash va taqqoslash — OpenCV YuNet (detektor) + SFace (taniydi).

dlib/tensorflow shart emas. Modellar `models/face/` papkasida.
"""

import logging
from pathlib import Path

from django.conf import settings

logger = logging.getLogger(__name__)

# Modellar yo'li
_MODELS_DIR = Path(settings.BASE_DIR) / "models" / "face"
_YUNET = _MODELS_DIR / "face_detection_yunet_2023mar.onnx"
_SFACE = _MODELS_DIR / "face_recognition_sface_2021dec.onnx"

# SFace bir xil shaxs uchun kosinus chegarasi (OpenCV tavsiyasi: 0.363)
COSINE_THRESHOLD = getattr(settings, "FACE_MATCH_COSINE_THRESHOLD", 0.363)

_detector = None
_recognizer = None
_cv2 = None
_loaded = False


def _load():
    """Modellarni bir marta yuklaymiz (lazy, keshlanadi)."""
    global _detector, _recognizer, _cv2, _loaded
    if _loaded:
        return _cv2 is not None
    _loaded = True
    if not getattr(settings, "FACE_RECOGNITION_ENABLED", True):
        logger.info("Face recognition o'chirilgan (FACE_RECOGNITION_ENABLED=False)")
        return False
    if not _YUNET.exists() or not _SFACE.exists():
        logger.warning("Face modellari topilmadi: %s", _MODELS_DIR)
        return False
    try:
        import cv2

        _cv2 = cv2
        _detector = cv2.FaceDetectorYN.create(
            str(_YUNET), "", (320, 320),
            score_threshold=0.7, nms_threshold=0.3, top_k=5000,
        )
        _recognizer = cv2.FaceRecognizerSF.create(str(_SFACE), "")
        logger.info("Face modellari yuklandi")
        return True
    except Exception as exc:  # noqa: BLE001
        logger.exception("Face modellarini yuklashda xato: %s", exc)
        _cv2 = None
        return False


def is_available():
    return _load()


def _largest_face(faces):
    """Eng katta (eng yaqin) yuzni tanlaymiz: ustun 2 va 3 — kenglik/balandlik."""
    best, best_area = None, -1
    for f in faces:
        area = float(f[2]) * float(f[3])
        if area > best_area:
            best, best_area = f, area
    return best


def get_feature(image_bgr):
    """Rasmdan yuz xususiyat vektorini (embedding) qaytaradi. Yuz topilmasa None."""
    if not _load():
        return None
    h, w = image_bgr.shape[:2]
    _detector.setInputSize((w, h))
    _, faces = _detector.detect(image_bgr)
    if faces is None or len(faces) == 0:
        return None
    face = _largest_face(faces)
    aligned = _recognizer.alignCrop(image_bgr, face)
    return _recognizer.feature(aligned)


def _read_image(path_or_bytes):
    import numpy as np

    cv2 = _cv2
    if isinstance(path_or_bytes, (bytes, bytearray)):
        arr = np.frombuffer(path_or_bytes, dtype=np.uint8)
        return cv2.imdecode(arr, cv2.IMREAD_COLOR)
    return cv2.imread(str(path_or_bytes), cv2.IMREAD_COLOR)


def _cosine_to_percent(cos):
    """Kosinus o'xshashlikni intuitiv foizga aylantiramiz (chegara=50%)."""
    t = COSINE_THRESHOLD
    if cos >= t:
        pct = 50 + (cos - t) / (1 - t) * 50
    else:
        pct = max(0.0, cos / t * 50)
    return round(min(100.0, max(0.0, pct)), 1)


def compare_faces(submitted, reference):
    """Ikki rasm (yo'l yoki bytes) ni taqqoslaydi.

    Qaytaradi: dict(ok, reason, match, match_percentage, similarity)
    - ok: taqqoslash texnik jihatdan amalga oshdimi
    - match: bir xil shaxsmi (chegaradan yuqorimi)
    """
    if not _load():
        return {"ok": False, "reason": "models_unavailable", "match": None,
                "match_percentage": None, "similarity": None}

    img1 = _read_image(submitted)
    if img1 is None:
        return {"ok": False, "reason": "bad_submitted_image", "match": None,
                "match_percentage": None, "similarity": None}
    img2 = _read_image(reference)
    if img2 is None:
        return {"ok": False, "reason": "bad_reference_image", "match": None,
                "match_percentage": None, "similarity": None}

    f1 = get_feature(img1)
    if f1 is None:
        return {"ok": False, "reason": "no_face_in_submitted", "match": None,
                "match_percentage": None, "similarity": None}
    f2 = get_feature(img2)
    if f2 is None:
        return {"ok": False, "reason": "no_face_in_reference", "match": None,
                "match_percentage": None, "similarity": None}

    cos = float(_recognizer.match(f1, f2, _cv2.FaceRecognizerSF_FR_COSINE))
    return {
        "ok": True,
        "reason": "compared",
        "match": cos >= COSINE_THRESHOLD,
        "match_percentage": _cosine_to_percent(cos),
        "similarity": round(cos, 4),
    }
