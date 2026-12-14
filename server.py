"""Kotoba Studio, dependency-free Python 3.10+ HTTP backend. Run python server.py."""

import hashlib, hmac, json, os, secrets, sqlite3, time, uuid, re
from pathlib import Path
from domain import media, track, level, profile
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
from http.cookies import SimpleCookie

ROOT = Path(__file__).resolve().parent
DB = Path(os.environ.get("KOTOBA_DB", str(ROOT / "kotoba.db")))
PACKS = json.loads((ROOT / "bank.json").read_text(encoding="utf-8"))
LIB = json.loads((ROOT / "library.json").read_text(encoding="utf-8"))

for group in ["kanji", "words"]:
    for w in LIB[group]:
        w["clip"] = track(w["kana"])
SECTIONS = ["Moji・Goi", "Kaiwa・Hyougen", "Choukai", "Dokkai"]


def db():
    c = sqlite3.connect(DB, timeout=15)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    return c


def init():
    with db() as c:
        c.executescript(
            """CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,name TEXT NOT NULL,email TEXT UNIQUE NOT NULL,pw TEXT NOT NULL,role TEXT DEFAULT 'learner',created INTEGER);CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,uid INTEGER NOT NULL REFERENCES users(id),expires INTEGER);CREATE TABLE IF NOT EXISTS exams(id TEXT PRIMARY KEY,uid INTEGER NOT NULL REFERENCES users(id),pack INTEGER NOT NULL,started INTEGER NOT NULL,deadline INTEGER NOT NULL,answers TEXT NOT NULL DEFAULT '{}',flags TEXT NOT NULL DEFAULT '[]',result TEXT,questions TEXT);CREATE TABLE IF NOT EXISTS srs(uid INTEGER,key TEXT,due INTEGER,box INTEGER,PRIMARY KEY(uid,key));CREATE TABLE IF NOT EXISTS prefs(uid INTEGER PRIMARY KEY,data TEXT);CREATE TABLE IF NOT EXISTS overrides(id TEXT PRIMARY KEY,data TEXT);"""
        )
        if "participant" not in {
            row["name"] for row in c.execute("PRAGMA table_info(exams)")
        }:
            c.execute("ALTER TABLE exams ADD COLUMN participant TEXT")
        c.execute("CREATE INDEX IF NOT EXISTS exam_owner ON exams(uid,started)")
        purge(c)
        email = os.environ.get("KOTOBA_ADMIN_EMAIL", "").strip().lower()
        pw = os.environ.get("KOTOBA_ADMIN_PASSWORD", "")
        if (
            email
            and len(pw) >= 10
            and not c.execute("SELECT 1 FROM users WHERE email=?", (email,)).fetchone()
        ):
            c.execute(
                "INSERT INTO users(name,email,pw,role,created) VALUES(?,?,?,?,?)",
                ("Admin", email, hashpw(pw), "admin", int(time.time())),
            )


def drop_guest(c, uid):
    if not c.execute(
        "SELECT 1 FROM users WHERE id=? AND role='guest'", (uid,)
    ).fetchone():
        return
    for table in ("exams", "sessions", "prefs", "srs"):
        c.execute(f"DELETE FROM {table} WHERE uid=?", (uid,))
    c.execute("DELETE FROM users WHERE id=?", (uid,))


def purge(c):
    now = int(time.time())
    c.execute("DELETE FROM sessions WHERE expires<=?", (now,))
    for row in c.execute(
        "SELECT id FROM users WHERE role='guest' AND created<=?", (now - 86400,)
    ).fetchall():
        drop_guest(c, row["id"])


def hashpw(pw, salt=None):
    salt = salt or secrets.token_hex(16)
    return (
        salt
        + ":"
        + hashlib.scrypt(pw.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1).hex()
    )


def safe(q):
    return {k: v for k, v in media(q).items() if k not in ("answer", "why", "audio")}


def getpack(c, n):
    if not 1 <= n <= len(PACKS):
        raise ValueError("Paket tidak ditemukan.")
    changes = {
        r["id"]: json.loads(r["data"]) for r in c.execute("SELECT * FROM overrides")
    }
    return [
        {**q, **changes.get(q["id"], {}), "art": q["art"]}
        for q in PACKS[n - 1]["questions"]
    ]


def calc(c, e):
    qs = json.loads(e["questions"]) if e["questions"] else getpack(c, e["pack"])
    a = json.loads(e["answers"])
    f = json.loads(e["flags"])
    n = len(qs)
    correct = sum(a.get(q["id"]) == q["answer"] for q in qs)
    score = round(10 + 240 * correct / n)
    stats = []
    for si, name in enumerate(SECTIONS):
        items = [q for q in qs if q["section"] == si]
        ok = sum(a.get(q["id"]) == q["answer"] for q in items)
        stats.append(
            dict(
                name=name,
                correct=ok,
                total=len(items),
                pct=round(ok * 100 / len(items)) if items else 0,
            )
        )
    return dict(
        id=e["id"],
        pack=e["pack"],
        started=e["started"],
        level=level(score),
        score=score,
        passed=score >= 200,
        correct=correct,
        total=n,
        wrong=sum(q["id"] in a and a[q["id"]] != q["answer"] for q in qs),
        unanswered=n - len(a),
        flags=len(f),
        sections=stats,
        finished=min(int(time.time()), e["deadline"]),
        review=[dict(q, selected=a.get(q["id"])) for q in qs],
    )


def details(c, e):
    r = finish(c, e)
    r["started"] = e["started"]
    r["level"] = level(r["score"])
    r["profile"] = json.loads(e["participant"] or "null")
    r["review"] = [media(q) for q in r["review"]]
    return r


def finish(c, e):
    if e["result"]:
        return json.loads(e["result"])
    r = calc(c, e)
    c.execute(
        "UPDATE exams SET result=? WHERE id=?",
        (json.dumps(r, ensure_ascii=False), e["id"]),
    )
    return r


class HTTPError(Exception):
    def __init__(self, code, msg):
        self.code = code
        self.msg = msg


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(ROOT / "static"), **kw)

    def end_headers(self):
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; media-src 'self' blob:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'",
        )
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "same-origin")
        super().end_headers()

    def out(self, data, code=200, cookie=None):
        b = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(b)))
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        self.wfile.write(b)

    def payload(self):
        n = int(self.headers.get("Content-Length", "0"))
        if n < 0 or n > 380000:
            raise HTTPError(413, "Data terlalu besar.")
        try:
            d = json.loads(self.rfile.read(n) or b"{}")
            if not isinstance(d, dict):
                raise ValueError()
            return d
        except Exception:
            raise HTTPError(400, "JSON tidak valid.")

    def current(self, c):
        ck = SimpleCookie()
        ck.load(self.headers.get("Cookie", ""))
        token = ck["kotoba_session"].value if "kotoba_session" in ck else ""
        return (
            c.execute(
                "SELECT u.id,u.name,u.email,u.role FROM sessions s JOIN users u ON s.uid=u.id WHERE s.token=? AND s.expires>?",
                (token, int(time.time())),
            ).fetchone(),
            token,
        )

    def authenticate(self, c, user):
        ttl = 86400 if user["role"] == "guest" else 86400 * 14
        token = secrets.token_urlsafe(32)
        c.execute(
            "INSERT INTO sessions VALUES(?,?,?)",
            (token, user["id"], int(time.time()) + ttl),
        )
        c.commit()
        secure = "; Secure" if os.getenv("KOTOBA_SECURE_COOKIE") == "1" else ""
        self.out(
            {"user": dict(user)},
            cookie=f"kotoba_session={token}; HttpOnly; SameSite=Strict; Path=/; Max-Age={ttl}{secure}",
        )

    def list_directory(self, path):
        self.send_error(404)

    def serve_audio(self, head=False):
        # Mobile Safari and Android players can seek using HTTP byte ranges.
        match = re.fullmatch(r"/audio/([0-9a-f]{20})\.mp3", urlparse(self.path).path)
        if not match:
            return False
        path = ROOT / "static" / "audio" / (match[1] + ".mp3")
        if not path.is_file():
            self.send_error(404)
            return True
        total = path.stat().st_size
        start, end = 0, total - 1
        requested = self.headers.get("Range", "")
        if requested:
            r = re.fullmatch(r"bytes=(\d{0,18})-(\d{0,18})", requested)
            if r and r[1]:
                start = int(r[1])
                if r[2]:
                    end = min(end, int(r[2]))
            elif r and r[2]:
                start = max(0, total - int(r[2]))
            else:
                start = total
            if start > end:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{total}")
                self.end_headers()
                return True
        self.send_response(206 if requested else 200)
        if requested:
            self.send_header("Content-Range", f"bytes {start}-{end}/{total}")
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(end - start + 1))
        self.send_header("Content-Type", "audio/mpeg")
        self.send_header("Cache-Control", "public, max-age=86400")
        self.end_headers()
        if not head:
            with path.open("rb") as f:
                f.seek(start)
                try:
                    self.wfile.write(f.read(end - start + 1))
                except (ConnectionResetError, BrokenPipeError):
                    pass
        return True

    def do_HEAD(self):
        if not self.serve_audio(True):
            super().do_HEAD()

    def do_GET(self):
        if self.path.startswith("/api/"):
            self.dispatch("GET")
        elif not self.serve_audio():
            super().do_GET()

    def do_POST(self):
        self.dispatch("POST")

    def dispatch(self, method):
        path = urlparse(self.path).path
        parts = path.strip("/").split("/")
        d = {}
        try:
            if method == "POST":
                origin = self.headers.get("Origin")
                host = self.headers.get("Host")
                if origin and urlparse(origin).netloc != host:
                    raise HTTPError(403, "Origin tidak diizinkan.")
                d = self.payload()
            with db() as c:
                if (
                    method == "POST"
                    or path == "/api/history"
                    or path.startswith("/api/exam/")
                ):
                    c.execute("BEGIN IMMEDIATE")
                if path == "/api/me":
                    purge(c)
                    c.commit()
                user, token = self.current(c)
                if path == "/api/guest" and method == "POST":
                    if user:
                        return self.out({"user": dict(user)})
                    purge(c)
                    uid = c.execute(
                        "INSERT INTO users(name,email,pw,role,created) VALUES (?,?,?,'guest',?)",
                        (
                            "Tamu",
                            uuid.uuid4().hex + "@guest.invalid",
                            hashpw(secrets.token_urlsafe(32)),
                            int(time.time()),
                        ),
                    ).lastrowid
                    return self.authenticate(
                        c, {"id": uid, "name": "Tamu", "email": "", "role": "guest"}
                    )
                if user and user["role"] == "guest":
                    user = {**dict(user), "email": ""}
                if path == "/api/me" and method == "GET":
                    return self.out({"user": dict(user) if user else None})
                if path == "/api/register" and method == "POST":
                    name = str(d.get("name", "")).strip()
                    email = str(d.get("email", "")).strip().lower()
                    pw = str(d.get("password", ""))
                    if (
                        not 2 <= len(name) <= 60
                        or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email)
                        or len(email) > 160
                        or not 8 <= len(pw) <= 128
                    ):
                        raise HTTPError(
                            400,
                            "Nama 2–60 karakter, email valid, kata sandi 8–128 karakter.",
                        )
                    try:
                        if user and user["role"] == "guest":
                            uid = user["id"]
                            c.execute(
                                "UPDATE users SET name=?,email=?,pw=?,role='learner' WHERE id=?",
                                (name, email, hashpw(pw), uid),
                            )
                            c.execute("DELETE FROM sessions WHERE uid=?", (uid,))
                        else:
                            uid = c.execute(
                                "INSERT INTO users(name,email,pw,created) VALUES(?,?,?,?)",
                                (name, email, hashpw(pw), int(time.time())),
                            ).lastrowid
                    except sqlite3.IntegrityError:
                        raise HTTPError(409, "Email sudah terdaftar.")
                    return self.authenticate(
                        c,
                        c.execute(
                            "SELECT id,name,email,role FROM users WHERE id=?", (uid,)
                        ).fetchone(),
                    )
                if path == "/api/login" and method == "POST":
                    email = str(d.get("email", "")).strip().lower()
                    pw = str(d.get("password", ""))[:128]
                    r = c.execute(
                        "SELECT * FROM users WHERE email=?", (email,)
                    ).fetchone()
                    if not r or not hmac.compare_digest(
                        hashpw(pw, r["pw"].split(":")[0]), r["pw"]
                    ):
                        raise HTTPError(401, "Email atau kata sandi salah.")
                    return self.authenticate(
                        c, {k: r[k] for k in ("id", "name", "email", "role")}
                    )
                if path == "/api/logout" and method == "POST":
                    if user and user["role"] == "guest":
                        drop_guest(c, user["id"])
                    c.execute("DELETE FROM sessions WHERE token=?", (token,))
                    c.commit()
                    return self.out(
                        {"ok": True},
                        cookie="kotoba_session=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0",
                    )
                if path == "/api/packs":
                    return self.out(
                        [
                            dict(
                                id=p["id"],
                                total=len(p["questions"]),
                                premium=p["id"] > 1,
                            )
                            for p in PACKS
                        ]
                    )
                if path == "/api/library":
                    return self.out(LIB)
                if not user:
                    raise HTTPError(401, "Masuk terlebih dahulu.")
                uid = user["id"]
                if path == "/api/profile" and method == "GET":
                    row = c.execute(
                        "SELECT participant FROM exams WHERE uid=? AND participant IS NOT NULL ORDER BY started DESC,rowid DESC LIMIT 1",
                        (uid,),
                    ).fetchone()
                    return self.out({"profile": json.loads(row[0]) if row else None})
                if path == "/api/start" and method == "POST":
                    try:
                        participant = profile(d.get("profile"))
                    except ValueError as err:
                        raise HTTPError(400, str(err))
                    n = int(d.get("pack", 1))
                    qs = getpack(c, n)
                    secs = d.get("section")
                    count = d.get("count")
                    if secs is not None:
                        secs = int(secs)
                        qs = [q for q in qs if q["section"] == secs]
                        qs = qs[: max(1, min(15, int(count or 15)))]
                        if not qs:
                            raise HTTPError(400, "Sesi tidak valid.")
                    now = int(time.time())
                    eid = uuid.uuid4().hex
                    c.execute(
                        "INSERT INTO exams(id,uid,pack,started,deadline,questions,participant) VALUES(?,?,?,?,?,?,?)",
                        (
                            eid,
                            uid,
                            n,
                            now,
                            now + 3600,
                            json.dumps(qs, ensure_ascii=False),
                            json.dumps(participant, ensure_ascii=False),
                        ),
                    )
                    c.commit()
                    return self.out(
                        {
                            "id": eid,
                            "pack": n,
                            "serverTime": now,
                            "deadline": now + 3600,
                            "questions": [safe(q) for q in qs],
                            "answers": {},
                            "flags": [],
                        }
                    )
                if path == "/api/history":
                    rows = c.execute(
                        "SELECT * FROM exams WHERE uid=? ORDER BY started DESC,rowid DESC LIMIT 100",
                        (uid,),
                    ).fetchall()
                    results = []
                    active = []
                    for e in rows:
                        if e["result"] or e["deadline"] <= time.time():
                            r = finish(c, e)
                            results.append(
                                {
                                    k: v
                                    for k, v in r.items()
                                    if k not in ("review", "profile")
                                }
                            )
                        else:
                            active.append(
                                dict(
                                    id=e["id"],
                                    pack=e["pack"],
                                    deadline=e["deadline"],
                                    total=(
                                        len(json.loads(e["questions"]))
                                        if e["questions"]
                                        else 60
                                    ),
                                    answered=len(json.loads(e["answers"])),
                                )
                            )
                    c.commit()
                    return self.out({"results": results, "active": active})
                if path == "/api/wrong":
                    out = {}
                    for e in c.execute(
                        "SELECT result FROM exams WHERE uid=? AND result IS NOT NULL ORDER BY started",
                        (uid,),
                    ):
                        for q in json.loads(e["result"])["review"]:
                            if q["selected"] != q["answer"]:
                                out[q["id"]] = media(q)
                            else:
                                out.pop(q["id"], None)
                    return self.out(list(out.values()))
                if path == "/api/rank":
                    rows = c.execute(
                        "SELECT u.name,e.result FROM exams e JOIN users u ON e.uid=u.id WHERE u.role!='guest' AND e.result IS NOT NULL ORDER BY e.started DESC LIMIT 1000"
                    ).fetchall()
                    best = {}
                    for row in rows:
                        r = json.loads(row["result"])
                        if r["total"] == 60:
                            best[row["name"]] = max(
                                best.get(row["name"], 0), r["score"]
                            )
                    return self.out(
                        [
                            {"name": k, "score": v}
                            for k, v in sorted(best.items(), key=lambda x: -x[1])[:30]
                        ]
                    )
                if path == "/api/prefs":
                    if method == "POST":
                        c.execute(
                            "INSERT OR REPLACE INTO prefs VALUES(?,?)",
                            (uid, json.dumps(d, ensure_ascii=False)),
                        )
                        c.commit()
                        return self.out(d)
                    r = c.execute(
                        "SELECT data FROM prefs WHERE uid=?", (uid,)
                    ).fetchone()
                    return self.out(json.loads(r[0]) if r else {})
                if path == "/api/srs":
                    if method == "POST":
                        key = str(d.get("key", ""))[:100]
                        grade = int(d.get("grade", 0))
                        r = c.execute(
                            "SELECT box FROM srs WHERE uid=? AND key=?", (uid, key)
                        ).fetchone()
                        box = max(0, min(5, (r[0] if r else 0) + 1)) if grade else 0
                        due = (
                            int(time.time())
                            + [
                                600,
                                86400,
                                3 * 86400,
                                7 * 86400,
                                14 * 86400,
                                30 * 86400,
                            ][box]
                        )
                        c.execute(
                            "INSERT OR REPLACE INTO srs VALUES(?,?,?,?)",
                            (uid, key, due, box),
                        )
                        c.commit()
                        return self.out({"due": due, "box": box})
                    return self.out(
                        {
                            r["key"]: dict(due=r["due"], box=r["box"])
                            for r in c.execute("SELECT * FROM srs WHERE uid=?", (uid,))
                        }
                    )
                if len(parts) >= 3 and parts[1] == "exam":
                    e = c.execute(
                        "SELECT * FROM exams WHERE id=? AND uid=?", (parts[2], uid)
                    ).fetchone()
                    if not e:
                        raise HTTPError(404, "Ujian tidak ditemukan.")
                    action = parts[3] if len(parts) > 3 else ""
                    qs = (
                        json.loads(e["questions"])
                        if e["questions"]
                        else getpack(c, e["pack"])
                    )
                    ended = e["result"] or e["deadline"] <= time.time()
                    if (
                        action in ("save", "submit", "delete", "profile", "audio")
                        and method != "POST"
                    ):
                        raise HTTPError(405, "Gunakan POST.")
                    if action == "delete":
                        c.execute(
                            "DELETE FROM exams WHERE uid=? AND id=?", (uid, e["id"])
                        )
                        c.commit()
                        return self.out({"ok": True})
                    if not ended and not e["participant"]:
                        if action == "profile":
                            try:
                                participant = profile(d.get("profile"))
                            except ValueError as err:
                                raise HTTPError(400, str(err))
                            c.execute(
                                "UPDATE exams SET participant=? WHERE id=?",
                                (json.dumps(participant, ensure_ascii=False), e["id"]),
                            )
                            c.commit()
                        else:
                            return self.out(
                                {"needsProfile": True, "pack": e["pack"], "id": e["id"]}
                            )
                    if action == "submit" or ended:
                        r = details(c, e)
                        c.commit()
                        return self.out({"result": r})
                    if action == "audio":
                        q = next(
                            (q for q in qs if q["id"] == str(d.get("qid", ""))), None
                        )
                        if not q or not q.get("audio"):
                            raise HTTPError(404, "Audio tidak ditemukan.")
                        return self.out({"text": q["audio"]})
                    if action == "save" and method == "POST":
                        a = d.get("answers", {})
                        f = d.get("flags", [])
                        mapping = {q["id"]: q for q in qs}
                        if (
                            not isinstance(a, dict)
                            or not isinstance(f, list)
                            or any(
                                k not in mapping or v not in mapping[k]["options"]
                                for k, v in a.items()
                            )
                            or any(
                                not isinstance(k, str) or k not in mapping for k in f
                            )
                        ):
                            raise HTTPError(400, "Jawaban tidak valid.")
                        c.execute(
                            "UPDATE exams SET answers=?,flags=? WHERE id=?",
                            (
                                json.dumps(a, ensure_ascii=False),
                                json.dumps(list(dict.fromkeys(f))),
                                e["id"],
                            ),
                        )
                        c.commit()
                        return self.out({"ok": True})
                    return self.out(
                        {
                            "id": e["id"],
                            "pack": e["pack"],
                            "serverTime": int(time.time()),
                            "deadline": e["deadline"],
                            "questions": [safe(q) for q in qs],
                            "answers": json.loads(e["answers"]),
                            "flags": json.loads(e["flags"]),
                        }
                    )
                if path == "/api/admin/questions" and user["role"] == "admin":
                    if method == "POST":
                        q = d.get("question")
                        old = (
                            next(
                                (
                                    x
                                    for p in PACKS
                                    for x in p["questions"]
                                    if x["id"] == q.get("id")
                                ),
                                None,
                            )
                            if isinstance(q, dict)
                            else None
                        )
                        if (
                            not old
                            or not isinstance(q.get("options"), list)
                            or len(q["options"]) != 3
                            or not all(
                                isinstance(x, str) and x.strip() for x in q["options"]
                            )
                            or not all(
                                isinstance(q.get(k), str) and q[k].strip()
                                for k in (
                                    "text",
                                    "prompt",
                                    "why",
                                    *(["audio"] if old.get("audio") else []),
                                )
                            )
                            or q.get("answer") not in q.get("options", [])
                            or len(set(q.get("options", []))) != 3
                        ):
                            raise HTTPError(
                                400,
                                "Soal harus punya tiga pilihan unik dan jawaban valid.",
                            )
                        q = {
                            **old,
                            **{
                                k: q[k]
                                for k in (
                                    "text",
                                    "prompt",
                                    "options",
                                    "answer",
                                    "why",
                                    "audio",
                                    "passage",
                                )
                                if k in q
                            },
                        }
                        c.execute(
                            "INSERT OR REPLACE INTO overrides VALUES(?,?)",
                            (q["id"], json.dumps(q, ensure_ascii=False)),
                        )
                        c.commit()
                        return self.out({"ok": True})
                    n = int(parse_qs(urlparse(self.path).query).get("pack", ["1"])[0])
                    return self.out(getpack(c, n))
                raise HTTPError(404, "Endpoint tidak ditemukan.")
        except HTTPError as e:
            self.out({"error": e.msg}, e.code)
        except (ValueError, TypeError, KeyError, AssertionError) as e:
            self.out({"error": "Data tidak valid."}, 400)
        except Exception as e:
            print("ERROR", repr(e), flush=True)
            self.out({"error": "Terjadi kesalahan server."}, 500)


if __name__ == "__main__":
    init()
    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "8000"))
    print(f"Kotoba Studio: http://{host}:{port}", flush=True)
    ThreadingHTTPServer((host, port), Handler).serve_forever()
