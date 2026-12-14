"""Exam profile, score bands, and local audio helpers."""

import hashlib, base64
from datetime import datetime, date, timedelta, timezone
from pathlib import Path

WIB = timezone(timedelta(hours=7))
SOUND_DIR = Path(__file__).resolve().parent / "static" / "audio"


def track(text):
    if not text:
        return None
    key = hashlib.sha256(text.encode()).hexdigest()[:20]
    return key if (SOUND_DIR / (key + ".mp3")).is_file() else None


def media(q):
    if q.get("audio"):
        return {**q, "clip": track(q["audio"])}
    return q


def level(score):
    if score >= 200:
        return "A2.2 (A2)"
    if score >= 175:
        return "A2.1"
    if score >= 145:
        return "A1"
    return "Di bawah A1"


def jpeg_ok(value):
    """Only the fixed-size JPEG produced by the in-browser cropper is accepted."""
    prefix = "data:image/jpeg;base64,"
    if (
        not isinstance(value, str)
        or len(value) > 340000
        or not value.startswith(prefix)
    ):
        return False
    try:
        b = base64.b64decode(value[len(prefix) :], validate=True)
        if len(b) < 600 or not b.startswith(b"\xff\xd8") or not b.endswith(b"\xff\xd9"):
            return False
        i = 2
        frame = False
        while i < len(b) - 3 and b[i] == 255:
            marker = b[i + 1]
            n = int.from_bytes(b[i + 2 : i + 4], "big")
            if n < 2 or i + n + 2 >= len(b):
                return False
            if marker in (192, 193, 194):
                frame = (
                    n >= 11
                    and int.from_bytes(b[i + 5 : i + 7], "big") == 480
                    and int.from_bytes(b[i + 7 : i + 9], "big") == 384
                )
            if marker == 218:
                return frame and len(b) > i + n + 20
            i += n + 2
    except (ValueError, IndexError):
        pass
    return False


def profile(data):
    if not isinstance(data, dict):
        raise ValueError("Lengkapi data peserta terlebih dahulu.")
    name = data.get("name", "")
    if (
        not isinstance(name, str)
        or not (1 <= len(name.strip()) <= 70)
        or not name.isprintable()
    ):
        raise ValueError("Periksa nama peserta.")
    dob = data.get("dob", "")
    try:
        birth = date.fromisoformat(dob)
        if (
            not (date(1900, 1, 1) <= birth < datetime.now(WIB).date())
            or dob != birth.isoformat()
        ):
            raise ValueError()
    except (ValueError, TypeError):
        raise ValueError("Tanggal lahir tidak valid.")
    if not jpeg_ok(data.get("photo")):
        raise ValueError("Pilih foto profil yang dapat dibaca.")
    sex = data.get("sex", "")
    if sex not in ["", "Laki-laki", "Perempuan"]:
        raise ValueError("Periksa jenis kelamin.")
    result = dict(name=name.strip(), dob=dob, photo=data["photo"], sex=sex)
    for key in ("nationality", "location"):
        v = data.get(key, "")
        if not isinstance(v, str) or len(v) > 40 or not v.isprintable():
            raise ValueError("Periksa data tambahan.")
        result[key] = v.strip()
    return result
