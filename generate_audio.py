"""Optional rebuild. pip install pyopenjtalk-plus scipy lameenc. Server runs without these packages."""

import hashlib, json, os, sqlite3
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from functools import lru_cache

ROOT = Path(__file__).resolve().parent
FOLDER = ROOT / "static" / "audio"
TEST = "こんにちは。日本語の音声テストです。よく聞こえますか。"


def key(text):
    return hashlib.sha256(text.encode()).hexdigest()[:20]


@lru_cache(maxsize=500)
def spoken(text, voice):
    import pyopenjtalk

    return pyopenjtalk.tts(
        text,
        speed=(0.96, 0.93, 0.98)[voice],
        half_tone=(-1.7, -0.4, -2.7)[voice],
        predict_nani=False,
    )[0]


def generate(pair):
    import numpy as np, lameenc, re
    from scipy.signal import resample_poly, butter, sosfilt

    text, voice = pair
    path = FOLDER / (key(text) + ".mp3")
    if path.exists() and path.stat().st_size > 1800:
        return
    parts = [s.strip() for s in re.split("(?<=[。？])", text) if s.strip()]
    raw = np.concatenate([spoken(x, voice) for x in parts])
    audio = resample_poly(raw, 1, 2)
    audio = sosfilt(butter(2, 80, fs=24000, btype="highpass", output="sos"), audio)
    # Trim long pauses only at the beginning and end, and level every track.
    active = np.where(abs(audio) > abs(audio).max() * 0.005)[0]
    audio = audio[max(0, active[0] - 3600) : active[-1] + 4500]
    rms = np.sqrt(np.mean(audio**2))
    audio = np.tanh(audio / (rms * 7.6)) * 0.92
    samples = (audio * 32767).astype("<i2")
    enc = lameenc.Encoder()
    enc.set_in_sample_rate(24000)
    enc.set_channels(1)
    enc.set_bit_rate(64)
    enc.set_quality(2)
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(enc.encode(samples.tobytes()) + enc.flush())
    tmp.replace(path)


if __name__ == "__main__":
    FOLDER.mkdir(exist_ok=True)
    qs = [
        q
        for pack in json.loads((ROOT / "bank.json").read_text(encoding="utf8"))
        for q in pack["questions"]
        if q.get("audio")
    ]
    words = json.loads((ROOT / "library.json").read_text(encoding="utf8"))
    items = {
        TEST: 0,
        **{q["audio"]: q["scene"] % 3 for q in qs},
        **{w["kana"]: 0 for group in ["words", "kanji"] for w in words[group]},
    }
    db_path = Path(os.environ.get("KOTOBA_DB", str(ROOT / "kotoba.db")))
    if db_path.is_file():
        with sqlite3.connect(db_path) as db:
            if db.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='overrides'"
            ).fetchone():
                for (edited,) in db.execute("SELECT data FROM overrides"):
                    question = json.loads(edited)
                    if question.get("audio"):
                        items[question["audio"]] = question.get("scene", 0) % 3
    with ProcessPoolExecutor(max_workers=min(os.cpu_count() or 1, 5)) as pool:
        for i, _ in enumerate(pool.map(generate, items.items(), chunksize=15), 1):
            if i % 30 == 0:
                print(i, "of", len(items), flush=True)
    print("Done", len(items))
