"""Build a standalone, in-memory preview of package 1."""

import json, base64
from pathlib import Path
from domain import media, track, SOUND_DIR

P = Path(__file__).resolve().parent
S = P / "static"


def uri(path, mime):
    return (
        "data:"
        + mime
        + ";base64,"
        + base64.b64encode(path.read_bytes()).decode("ascii")
    )


def js(x):
    return json.dumps(x, ensure_ascii=False, separators=(",", ":")).replace(
        "</", "<\\/"
    )


q = [
    media(x)
    for x in json.loads((P / "bank.json").read_text(encoding="utf8"))[0]["questions"]
]
lib = json.loads((P / "library.json").read_text(encoding="utf8"))
clips = {"aec673d441b07c7efa64"} | {x["clip"] for x in q if x.get("clip")}
for group in ["words", "kanji"]:
    for w in lib[group]:
        w["clip"] = track(w["kana"])
        clips.add(w["clip"])
sound = {k: uri(SOUND_DIR / (k + ".mp3"), "audio/mpeg") for k in sorted(clips) if k}
names = {"hero", "scenes/0-15"} | {x["art"] for x in q}
art = {k: uri(S / "art" / (k + ".webp"), "image/webp") for k in sorted(names)}
html = (S / "index.html").read_text(encoding="utf8")
css = (S / "style.css").read_text(encoding="utf8")
for path in (S / "fonts").glob("*.woff2"):
    css = css.replace("fonts/" + path.name, uri(path, "font/woff2"))
html = html.replace(
    '<link rel="stylesheet" href="style.css">', "<style>" + css + "</style>"
)
data = (
    "<script>window.DEMO_ART="
    + js(art)
    + ";window.DEMO_SOUND="
    + js(sound)
    + ";window.DEMO_QUESTIONS="
    + js(q)
    + ";window.DEMO_LIBRARY="
    + js(lib)
    + ";"
    + (P / "preview_adapter.js").read_text(encoding="utf8")
    + ";</script>"
)
for name in ["app", "media", "report", "main"]:
    script = (S / (name + ".js")).read_text(encoding="utf8")
    html = html.replace(
        '<script src="' + name + '.js"></script>',
        (data if name == "app" else "") + "<script>" + script + "</script>",
    )
(P.parent / "Kotoba-Preview.html").write_text(html, encoding="utf8")
