"""Yuzni aniqlash va taqqoslash — OpenCV YuNet (detektor) + SFace (taniydi).

dlib/tensorflow shart emas. Modellar `models/face/` papkasida.
Aniqlikni oshirish: rasm o'lchamini moslash, past detection chegarasi,
bir nechta namuna rasm bilan taqqoslab eng yaxshisini olish.
"""

import logging
from pathlib import Path

from django.conf import settings

logger = logging.getLogger(__name__)

_MODELS_DIR = Path(settings.BASE_DIR) / "models" / "face"
_YUNET = _MODELS_DIR / "face_detection_yunet_2023mar.onnx"
_SFACE = _MODELS_DIR / "face_recognition_sface_2021dec.onnx"

# SFace bir xil shaxs uchun kosinus chegarasi (OpenCV standarti 0.363).
COSINE_THRESHOLD = float(getattr(settings, "FACE_MATCH_COSINE_THRESHOLD", 0.363))
# YuNet aniqlash ishonchliligi (past = ko'proq yuz topadi)
DETECT_SCORE = float(getattr(settings, "FACE_DETECT_SCORE", 0.6))
# Aniqlash uchun rasmning maksimal tomoni (px) — katta rasm kichiklashtiriladi
MAX_SIDE = int(getattr(settings, "FACE_MAX_SIDE", 1024))

_detector = None
_recognizer = None
_cv2 = None
_loaded = False


def _load():
    global _detector, _recognizer, _cv2, _loaded
    if _loaded:
        return _cv2 is not None
    _loaded = True
    if not getattr(settings, "FACE_RECOGNITION_ENABLED", True):
        logger.info("Face recognition o'chirilgan")
        return False
    if not _YUNET.exists() or not _SFACE.exists():
        logger.warning("Face modellari topilmadi: %s", _MODELS_DIR)
        return False
    try:
        import cv2

        _cv2 = cv2
        _detector = cv2.FaceDetectorYN.create(
            str(_YUNET), "", (320, 320),
            score_threshold=DETECT_SCORE, nms_threshold=0.3, top_k=5000,
        )
        _recognizer = cv2.FaceRecognizerSF.create(str(_SFACE), "")
        logger.info("Face modellari yuklandi (chegara=%.3f)", COSINE_THRESHOLD)
        return True
    except Exception as exc:  # noqa: BLE001
        logger.exception("Face modellarini yuklashda xato: %s", exc)
        _cv2 = None
        return False


def is_available():
    return _load()


def _read_image(path_or_bytes):
    """Rasmni o'qiydi va EXIF aylanishini to'g'rilaydi (telefon rasmlari uchun muhim)."""
    import io

    import numpy as np
    from PIL import Image, ImageOps

    cv2 = _cv2
    try:
        if isinstance(path_or_bytes, (bytes, bytearray)):
            pil = Image.open(io.BytesIO(bytes(path_or_bytes)))
        else:
            pil = Image.open(str(path_or_bytes))
        pil = ImageOps.exif_transpose(pil)  # EXIF aylanishini qo'llaymiz
        pil = pil.convert("RGB")
        return cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)
    except Exception:  # noqa: BLE001
        # zaxira: to'g'ridan-to'g'ri cv2
        if isinstance(path_or_bytes, (bytes, bytearray)):
            arr = np.frombuffer(path_or_bytes, dtype=np.uint8)
            return cv2.imdecode(arr, cv2.IMREAD_COLOR)
        return cv2.imread(str(path_or_bytes), cv2.IMREAD_COLOR)


def _detect_faces(image_bgr):
    """Yuzlarni aniqlaydi; topilmasa rasmni aylantirib qayta urinadi (zaxira)."""
    h, w = image_bgr.shape[:2]
    _detector.setInputSize((w, h))
    _, faces = _detector.detect(image_bgr)
    if faces is not None and len(faces):
        return image_bgr, faces
    # Zaxira: 90/270/180 gradus aylantirib ko'ramiz (EXIF bo'lmasa)
    for rot in (_cv2.ROTATE_90_CLOCKWISE, _cv2.ROTATE_90_COUNTERCLOCKWISE, _cv2.ROTATE_180):
        rimg = _cv2.rotate(image_bgr, rot)
        rh, rw = rimg.shape[:2]
        _detector.setInputSize((rw, rh))
        _, f = _detector.detect(rimg)
        if f is not None and len(f):
            return rimg, f
    return image_bgr, None


def _resize_for_detect(img):
    """Juda katta rasmni kichiklashtiramiz (tezlik + xotira + barqarorlik)."""
    h, w = img.shape[:2]
    m = max(h, w)
    if m > MAX_SIDE:
        scale = MAX_SIDE / m
        img = _cv2.resize(img, (int(w * scale), int(h * scale)))
    return img


def _largest_face(faces):
    best, best_area = None, -1
    for f in faces:
        area = float(f[2]) * float(f[3])
        if area > best_area:
            best, best_area = f, area
    return best


def get_feature(image_bgr):
    """Rasmdan yuz embeddingini qaytaradi. Yuz topilmasa None."""
    if not _load() or image_bgr is None:
        return None
    image_bgr = _resize_for_detect(image_bgr)
    used_img, faces = _detect_faces(image_bgr)
    if faces is None or len(faces) == 0:
        return None
    face = _largest_face(faces)
    aligned = _recognizer.alignCrop(used_img, face)
    return _recognizer.feature(aligned)


def _feature_from(source):
    img = _read_image(source)
    if img is None:
        return None, "bad_image"
    feat = get_feature(img)
    if feat is None:
        return None, "no_face"
    return feat, "ok"


def _cosine(f1, f2):
    return float(_recognizer.match(f1, f2, _cv2.FaceRecognizerSF_FR_COSINE))


def _cosine_to_percent(cos):
    """Kosinus o'xshashlikni intuitiv foizga aylantiramiz (chegara=50%)."""
    t = COSINE_THRESHOLD
    if cos >= t:
        pct = 50 + (cos - t) / (1 - t) * 50
    else:
        pct = max(0.0, cos / t * 50)
    return round(min(100.0, max(0.0, pct)), 1)


def compare_best(submitted, references):
    """Yuborilgan rasmni bir nechta namuna bilan taqqoslab ENG YAXSHISINI oladi.

    references — yo'l/bytes/ImageField ro'yxati.
    Qaytaradi: dict(ok, reason, match, match_percentage, similarity)
    """
    if not _load():
        return {"ok": False, "reason": "models_unavailable", "match": None,
                "match_percentage": None, "similarity": None}

    f_sub, st = _feature_from(submitted)
    if f_sub is None:
        return {"ok": False, "reason": "no_face_in_submitted" if st == "no_face"
                else "bad_submitted_image", "match": None,
                "match_percentage": None, "similarity": None}

    best_cos = None
    any_ref = False
    for ref in references:
        if not ref:
            continue
        f_ref, st = _feature_from(ref)
        if f_ref is None:
            continue  # bu namuna yaroqsiz — keyingisiga o'tamiz
        any_ref = True
        cos = _cosine(f_sub, f_ref)
        if best_cos is None or cos > best_cos:
            best_cos = cos

    if not any_ref:
        return {"ok": False, "reason": "no_valid_reference", "match": None,
                "match_percentage": None, "similarity": None}

    return {
        "ok": True,
        "reason": "compared",
        "match": best_cos >= COSINE_THRESHOLD,
        "match_percentage": _cosine_to_percent(best_cos),
        "similarity": round(best_cos, 4),
    }


def compare_faces(submitted, reference):
    """Bitta namuna bilan taqqoslash (eski moslik uchun)."""
    return compare_best(submitted, [reference])
