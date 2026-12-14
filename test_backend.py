import tempfile, threading, json, urllib.request, urllib.error, http.cookiejar, os, sys
from pathlib import Path

with tempfile.TemporaryDirectory() as tmp:
    os.environ["KOTOBA_DB"] = str(Path(tmp) / "test.db")
    os.environ["KOTOBA_ADMIN_EMAIL"] = "admin@test.invalid"
    os.environ["KOTOBA_ADMIN_PASSWORD"] = "AdminPass12345"
    import server, base64, hashlib
    from domain import level, track

    photo = (
        "data:image/jpeg;base64,"
        + base64.b64encode(
            (server.ROOT / "tests" / "fixture.jpg").read_bytes()
        ).decode()
    )
    prof = {"name": "Peserta Contoh", "dob": "2000-02-29", "photo": photo}
    assert list(map(level, [10, 144, 145, 174, 175, 199, 200, 250])) == [
        "Di bawah A1",
        "Di bawah A1",
        "A1",
        "A1",
        "A2.1",
        "A2.1",
        "A2.2 (A2)",
        "A2.2 (A2)",
    ]
    server.Handler.log_message = lambda *args: None

    server.init()
    srv = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:" + str(srv.server_port)

    def client():
        return urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
        )

    a = client()
    b = client()

    def req(path, data=None, cl=a, expected=200):
        r = urllib.request.Request(
            base + "/api/" + path,
            data=None if data is None else json.dumps(data).encode(),
            headers={"Content-Type": "application/json"} if data is not None else {},
        )
        try:
            with cl.open(r, timeout=10) as f:
                status = f.status
                out = json.load(f)
        except urllib.error.HTTPError as e:
            status = e.code
            out = json.load(e)
        assert status == expected, (path, status, out)
        return out

    assert len(req("packs")) == 42
    assert req("me")["user"] is None
    req("start", {"pack": 1}, expected=401)
    req(
        "register",
        {"name": "Tester", "email": "test@example.invalid", "password": "password123"},
    )
    assert req("me")["user"]["name"] == "Tester"
    req("start", {"pack": 1}, expected=400)
    for invalid in [
        {"name": "  "},
        {"dob": "2025-02-29"},
        {"dob": "2200-12-12"},
        {"photo": "bad data"},
        {"photo": ""},
    ]:
        req("start", {"pack": 1, "profile": {**prof, **invalid}}, expected=400)
    e = req("start", {"pack": 1, "profile": prof})
    assert len(e["questions"]) == 60 and all(
        "answer" not in q and "audio" not in q for q in e["questions"]
    )
    eid = e["id"]
    q = e["questions"][0]
    audio = next(q for q in e["questions"] if q["section"] == 2)
    assert req("exam/" + eid + "/audio", {"qid": audio["id"]})["text"]
    with a.open(
        urllib.request.Request(
            base + "/audio/" + audio["clip"] + ".mp3", headers={"Range": "bytes=50-149"}
        )
    ) as f:
        assert (
            f.status == 206
            and len(f.read()) == 100
            and f.headers["Content-Type"] == "audio/mpeg"
        )
    req("exam/" + eid + "/submit", expected=405)
    req("exam/" + eid + "/save", {"answers": {q["id"]: "invalid"}}, expected=400)
    correct = {q["id"]: q["answer"] for q in server.PACKS[0]["questions"]}
    req("exam/" + eid + "/save", {"answers": correct, "flags": [q["id"]]})
    assert req("exam/" + eid)["answers"] == correct
    req(
        "register",
        {"name": "Other", "email": "other@example.invalid", "password": "otherpass123"},
        cl=b,
    )
    req("exam/" + eid, cl=b, expected=404)
    r = req("exam/" + eid + "/submit", {})["result"]
    assert r["score"] == 250 and r["correct"] == 60 and r["flags"] == 1
    assert req("exam/" + eid + "/submit", {})["result"]["score"] == 250
    assert req("history")["results"][0]["score"] == 250
    assert r["profile"]["photo"] == photo and r["level"] == "A2.2 (A2)"
    assert req("profile", cl=b)["profile"] is None
    assert req("profile")["profile"]["name"] == prof["name"]
    assert "profile" not in req("history")["results"][0]
    assert "photo" not in str(req("rank"))
    req("exam/" + eid + "/delete", {}, cl=b, expected=404)
    e2 = req(
        "start",
        {
            "pack": 2,
            "section": 2,
            "count": 5,
            "profile": {**prof, "name": "Nama Kedua"},
        },
    )
    assert len(e2["questions"]) == 5
    r2 = req("exam/" + e2["id"] + "/submit", {})["result"]
    assert r2["score"] == 10 and r2["unanswered"] == 5
    assert len(req("wrong")) == 5
    assert req("exam/" + eid)["result"]["profile"]["name"] == prof["name"]
    assert req("profile")["profile"]["name"] == "Nama Kedua"
    assert [s["total"] for s in r2["sections"]] == [0, 0, 5, 0]
    assert req("exam/" + e2["id"] + "/delete", {})["ok"]
    assert req("profile")["profile"]["name"] == prof["name"]
    g = client()
    assert req("guest", {}, g)["user"]["role"] == "guest"
    z = req("start", {"pack": 42, "profile": prof}, g)
    with server.db() as c:
        c.execute("UPDATE exams SET deadline=1 WHERE id=?", (z["id"],))
    assert req("exam/" + z["id"], cl=g)["result"]["unanswered"] == 60
    assert not any(row["name"] == "Tamu" for row in req("rank"))
    req("logout", {}, g)
    with server.db() as c:
        assert (
            c.execute("SELECT 1 FROM exams WHERE id=?", (z["id"],)).fetchone() is None
        )
    req("guest", {}, g)
    t = req("start", {"pack": 3, "profile": prof}, g)
    req(
        "register",
        {
            "name": "Upgrade",
            "email": "upgrade@example.invalid",
            "password": "PassUpgrade123",
        },
        g,
    )
    assert req("exam/" + t["id"], cl=g)["id"] == t["id"]
    assert req("srs", {"key": "w1", "grade": 1})["box"] == 1
    assert req("srs")["w1"]["box"] == 1
    assert req("prefs", {"theme": "dark"})["theme"] == "dark"
    assert req("rank")[0]["score"] == 250
    req("admin/questions?pack=1", expected=404)
    req("logout", {})
    req("login", {"email": "admin@test.invalid", "password": "AdminPass12345"})
    assert len(req("admin/questions?pack=1")) == 60
    qs = req("admin/questions?pack=1")
    qs[0]["why"] = "edited"
    req("admin/questions", {"question": qs[0]})
    assert req("admin/questions?pack=1")[0]["why"] == "edited"
    assert all(
        len(p["questions"]) == 60 and len({q["id"] for q in p["questions"]}) == 60
        for p in server.PACKS
    )
    arts = set()
    clips = set()
    previous = set()
    for pack in server.PACKS:
        hashes = set()
        for question in pack["questions"]:
            art = question["art"]
            hashes.add(
                hashlib.sha256(
                    (server.ROOT / "static" / "art" / (art + ".webp")).read_bytes()
                ).digest()
            )
            arts.add(art)
            assert (
                question["answer"] in question["options"]
                and len(set(question["options"])) == 3
            )
            if question["section"] == 2:
                key = track(question["audio"])
                assert (
                    key
                    and (server.ROOT / "static" / "audio" / (key + ".mp3"))
                    .stat()
                    .st_size
                    > 20000
                )
                clips.add(key)
        assert len(hashes) == 60
        assert not previous.intersection(hashes)
        previous = hashes
    assert len(clips) == 630
    assert all(w["clip"] for w in req("library")["words"])
    print(
        "PASS: profiles, ownership, deletion, guests, timer, scoring, save, resume, audio ranges, admin, SRS."
    )
    print(
        "42 packs / 60 distinct pictures each /",
        len(arts),
        "illustrations /",
        len(clips),
        "listening MP3s",
    )
    srv.shutdown()
    srv.server_close()
