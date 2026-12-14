"""Kleine, vollständig lokale Quizstation. Start: python app.py."""

import argparse
import getpass
import json
import os
import secrets
import sys
import tempfile
import threading
from datetime import timedelta
from io import BytesIO
from pathlib import Path

from flask import Flask, jsonify, render_template, request, session
from PIL import Image, ImageOps
from werkzeug.exceptions import HTTPException
from werkzeug.security import check_password_hash, generate_password_hash

BUNDLED = getattr(sys, "frozen", False)
MAC_APP = BUNDLED and sys.platform == "darwin"
RESOURCES = Path(__file__).resolve().parent
if MAC_APP:
    BASE = Path.home() / "Library" / "Application Support" / "Bibelquiz"
else:
    BASE = Path(sys.executable).resolve().parent if BUNDLED else RESOURCES
CATEGORIES = [
    "Jesus",
    "Bibelgeschichten",
    "Menschen der Bibel",
    "Schätzfragen",
    "Wahr oder falsch?",
    "Überraschung",
]
LEVELS = ["Entdecker", "Kenner", "Experte"]
LOCK = threading.RLock()
MAX_LOGO_BYTES = 2 * 1024 * 1024


def validate_questions(data, categories=None):
    categories = CATEGORIES if categories is None else categories
    if not isinstance(data, list) or not 1 <= len(data) <= 2000:
        raise ValueError("Der Katalog muss eine Liste mit 1 bis 2000 Fragen sein.")
    ids = set()
    required = {
        "id",
        "category",
        "difficulty",
        "type",
        "question",
        "options",
        "correct",
        "explanation",
        "reference",
    }
    for n, q in enumerate(data, 1):
        if not isinstance(q, dict) or set(q) != required:
            raise ValueError(f"Frage {n}: Felder fehlen oder sind unbekannt.")
        for field in (
            "id",
            "category",
            "difficulty",
            "type",
            "question",
            "explanation",
            "reference",
        ):
            if (
                not isinstance(q[field], str)
                or not q[field].strip()
                or len(q[field]) > 2000
            ):
                raise ValueError(
                    f"Frage {n}: {field} muss ein nicht leerer Text sein (max. 2000 Zeichen)."
                )
        if q["id"] in ids:
            raise ValueError(f"Doppelte ID: {q['id']}")
        ids.add(q["id"])
        if q["category"] not in categories or q["difficulty"] not in LEVELS:
            raise ValueError(f"Frage {n}: unbekannte Kategorie oder Schwierigkeit.")
        if q["type"] not in ("multiple_choice", "true_false"):
            raise ValueError(f"Frage {n}: unbekannter Fragetyp.")
        options = q["options"]
        count = 4 if q["type"] == "multiple_choice" else 2
        if (
            not isinstance(options, list)
            or len(options) != count
            or any(
                not isinstance(o, str) or not o.strip() or len(o) > 300 for o in options
            )
        ):
            raise ValueError(
                f"Frage {n}: {count} nicht leere Antworten erforderlich (max. 300 Zeichen)."
            )
        if len({o.strip().casefold() for o in options}) != count:
            raise ValueError(f"Frage {n}: Antworten müssen unterschiedlich sein.")
        if q["type"] == "true_false" and options != ["Wahr", "Falsch"]:
            raise ValueError(f'Frage {n}: Wahr/Falsch benötigt ["Wahr", "Falsch"].')
        if type(q["correct"]) is not int or not 0 <= q["correct"] < count:
            raise ValueError(
                f"Frage {n}: correct muss ein gültiger Antwortindex sein (ab 0)."
            )
    for category in CATEGORIES:
        if not any(q["category"] == category for q in data):
            raise ValueError(f"Für das Glücksrad fehlt die Kategorie „{category}“.")
    for level in LEVELS:
        if sum(q["difficulty"] == level for q in data) < 5:
            raise ValueError(f"„{level}“ braucht mindestens fünf Fragen.")
    return data


def atomic_json(path, data):
    """Erst vollständige temporäre Datei schreiben, dann atomar ersetzen."""
    path = Path(path)
    temp = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", dir=path.parent, prefix="." + path.name, delete=False
        ) as f:
            temp = f.name
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp, path)
    finally:
        if temp and os.path.exists(temp):
            os.unlink(temp)


def load_categories(path):
    category_path = Path(path).with_name("categories.json")
    if not category_path.exists():
        return list(CATEGORIES)
    with category_path.open(encoding="utf-8") as f:
        categories = json.load(f)
    if (
        not isinstance(categories, list)
        or not all(
            isinstance(c, str) and c.strip() == c and 1 <= len(c) <= 60
            for c in categories
        )
        or len({c.casefold() for c in categories}) != len(categories)
        or not set(CATEGORIES).issubset(categories)
    ):
        raise ValueError("Ungültige Kategorienliste.")
    return categories


def load_questions(path):
    with open(path, encoding="utf-8") as f:
        return validate_questions(json.load(f), load_categories(path))


def save_questions(path, data):
    validate_questions(data, load_categories(path))
    atomic_json(path, data)


def evaluate_answer(question, answer):
    if type(answer) is not int or not 0 <= answer < len(question["options"]):
        raise ValueError("Bitte eine gültige Antwort wählen.")
    correct = answer == question["correct"]
    return {
        "correct": correct,
        "correct_index": question["correct"],
        "solution": question["options"][question["correct"]],
        "explanation": question["explanation"],
        "reference": question["reference"],
        "points": 100 if correct else 0,
    }


def create_app(test_config=None):
    app = Flask(__name__)
    config_path = BASE / "config.json"
    if test_config is None:
        if not config_path.exists():
            atomic_json(
                config_path,
                {"secret_key": secrets.token_hex(32), "admin_password_hash": ""},
            )
        with config_path.open(encoding="utf-8") as f:
            local = json.load(f)
    else:
        local = {"secret_key": "test-secret", "admin_password_hash": ""}
    app.config.update(
        SECRET_KEY=local["secret_key"],
        ADMIN_PASSWORD_HASH=local["admin_password_hash"],
        QUESTIONS_PATH=BASE / "questions.json",
        MAX_CONTENT_LENGTH=2 * 1024 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Strict",
        PERMANENT_SESSION_LIFETIME=timedelta(hours=2),
    )
    if test_config:
        app.config.update(test_config)
    load_questions(app.config["QUESTIONS_PATH"])

    @app.before_request
    def protect_writes():
        if "csrf" not in session:
            session["csrf"] = secrets.token_hex(24)
        if request.method in ("POST", "PUT", "DELETE") and not secrets.compare_digest(
            request.headers.get("X-CSRF-Token", ""), session["csrf"]
        ):
            return jsonify(
                error="Sitzung abgelaufen. Bitte erneut versuchen.", code="csrf_expired"
            ), 403
        if (
            request.path.startswith("/api/admin/")
            and request.path != "/api/admin/login"
            and not session.get("admin")
        ):
            return jsonify(error="Bitte als Administrator anmelden."), 401

    @app.after_request
    def headers(response):
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
        )
        return response

    @app.errorhandler(Exception)
    def error(exc):
        if isinstance(exc, HTTPException):
            return jsonify(error=exc.description), exc.code
        if isinstance(exc, (ValueError, KeyError)):
            return jsonify(error=str(exc)), 400
        app.logger.exception("Fehler beim Verarbeiten der Anfrage")
        return jsonify(
            error="Die Daten konnten nicht verarbeitet werden. Bitte erneut versuchen; der bisherige Katalog bleibt erhalten."
        ), 500

    @app.get("/")
    def index():
        return render_template(
            "index.html", csrf=session["csrf"], categories=playable_categories()
        )

    @app.get("/admin")
    def admin():
        return render_template(
            "admin.html",
            csrf=session["csrf"],
            configured=bool(app.config["ADMIN_PASSWORD_HASH"]),
            mac_app=MAC_APP,
        )

    def logo_path():
        return Path(app.config["QUESTIONS_PATH"]).with_name("logo.png")

    @app.get("/logo.png")
    def logo():
        with LOCK:
            try:
                return app.response_class(
                    logo_path().read_bytes(), mimetype="image/png"
                )
            except FileNotFoundError:
                return app.send_static_file("images/book-icon.png")

    @app.get("/api/csrf")
    def csrf_token():
        return jsonify(csrf=session["csrf"])

    @app.get("/api/health")
    def health():
        return jsonify(status="ok")

    def playable_categories():
        with LOCK:
            questions = load_questions(app.config["QUESTIONS_PATH"])
            return list(dict.fromkeys(q["category"] for q in questions))

    @app.get("/api/categories")
    def public_categories():
        return jsonify(playable_categories())

    def public_question(q):
        return {
            k: q[k]
            for k in ("id", "category", "difficulty", "type", "question", "options")
        }

    @app.post("/api/start")
    def start():
        body = request.get_json()
        mode = body.get("mode")
        questions = load_questions(app.config["QUESTIONS_PATH"])
        rng = secrets.SystemRandom()
        if mode == "wheel":
            categories = [
                c
                for c in load_categories(app.config["QUESTIONS_PATH"])
                if any(q["category"] == c for q in questions)
            ]
            category = rng.choice(categories)
            selected = [rng.choice([q for q in questions if q["category"] == category])]
        elif mode == "quiz" and body.get("difficulty") in LEVELS:
            selected = rng.sample(
                [q for q in questions if q["difficulty"] == body["difficulty"]], 5
            )
            category = None
        else:
            raise ValueError("Ungültiger Spielmodus oder Schwierigkeitsgrad.")
        # Frage-Snapshots schützen laufende Runden vor gleichzeitiger Katalogpflege.
        # Nur IDs/Ergebnisse im signierten Cookie; Antworten bleiben serverseitig.
        game_id = secrets.token_hex(16)
        with LOCK:
            games = app.extensions.setdefault("games", {})
            games.pop(session.get("game_id"), None)
            import time

            now = time.monotonic()
            for gid in list(games):
                if now - games[gid]["created"] > 7200:
                    del games[gid]
            if len(games) >= 200:
                del games[next(iter(games))]
            games[game_id] = {
                "questions": selected,
                "index": 0,
                "score": 0,
                "answered": False,
                "mode": mode,
                "created": now,
            }
        session["game_id"] = game_id
        return jsonify(
            categories=list(dict.fromkeys(q["category"] for q in questions)),
            game_id=game_id,
            category=category,
            question=public_question(selected[0]),
            number=1,
            total=len(selected),
            score=0,
        )

    def active_game(body):
        gid = session.get("game_id")
        if body.get("game_id") != gid or gid not in app.extensions.get("games", {}):
            raise ValueError("Diese Runde ist beendet. Bitte ein neues Spiel starten.")
        return app.extensions["games"][gid]

    @app.post("/api/answer")
    def answer():
        body = request.get_json()
        with LOCK:
            game = active_game(body)
            if game["answered"] or game["index"] >= len(game["questions"]):
                raise ValueError("Diese Frage wurde bereits beantwortet.")
            q = game["questions"][game["index"]]
            if body.get("question_id") != q["id"]:
                raise ValueError("Diese Frage gehört nicht zur aktuellen Runde.")
            result = evaluate_answer(q, body.get("answer"))
            game["answered"] = True
            game["score"] += result["points"]
            return jsonify(
                **result,
                score=game["score"],
                last=game["index"] + 1 == len(game["questions"]),
            )

    @app.post("/api/next")
    def next_question():
        with LOCK:
            game = active_game(request.get_json())
            if not game["answered"]:
                raise ValueError("Bitte zuerst die aktuelle Frage beantworten.")
            game["index"] += 1
            if game["index"] >= len(game["questions"]):
                result = {
                    "done": True,
                    "score": game["score"],
                    "total": len(game["questions"]),
                }
                del app.extensions["games"][session.pop("game_id")]
                return jsonify(**result)
            game["answered"] = False
            return jsonify(
                done=False,
                question=public_question(game["questions"][game["index"]]),
                number=game["index"] + 1,
                total=len(game["questions"]),
                score=game["score"],
            )

    @app.post("/api/reset")
    def reset():
        with LOCK:
            app.extensions.get("games", {}).pop(session.pop("game_id", None), None)
        return jsonify(ok=True)

    @app.post("/api/admin/login")
    def login():
        password = request.get_json().get("password", "")
        hashed = app.config["ADMIN_PASSWORD_HASH"]
        if (
            not hashed
            or not isinstance(password, str)
            or not check_password_hash(hashed, password)
        ):
            return jsonify(error="Anmeldung nicht möglich. Passwort prüfen."), 401
        session["admin"] = True
        session.permanent = True
        return jsonify(ok=True)

    @app.post("/api/admin/logout")
    def logout():
        session.pop("admin", None)
        return jsonify(ok=True)

    @app.put("/api/admin/logo")
    def upload_logo():
        data = request.get_data()
        if len(data) > MAX_LOGO_BYTES:
            return jsonify(error="Das Logo darf höchstens 2 MB groß sein."), 413
        try:
            with Image.open(BytesIO(data), formats=("PNG", "JPEG", "WEBP")) as image:
                if image.width * image.height > 16_000_000:
                    raise ValueError("Das Logo darf höchstens 16 Megapixel haben.")
                resized = ImageOps.exif_transpose(image).convert("RGBA")
                resized.thumbnail((512, 512))
                resized.info.clear()
        except Image.DecompressionBombError:
            return jsonify(error="Das Logo darf höchstens 16 Megapixel haben."), 400
        except (OSError, SyntaxError):
            return jsonify(
                error="Bitte ein gültiges PNG-, JPEG- oder WebP-Bild wählen."
            ), 400

        path = logo_path()
        with LOCK:
            with tempfile.NamedTemporaryFile(
                dir=path.parent, prefix=".logo-", delete=False
            ) as file:
                temp = Path(file.name)
            try:
                resized.save(temp, format="PNG")
                temp.replace(path)
            finally:
                temp.unlink(missing_ok=True)
        return jsonify(ok=True)

    @app.delete("/api/admin/logo")
    def reset_logo():
        with LOCK:
            logo_path().unlink(missing_ok=True)
        return jsonify(ok=True)

    @app.get("/api/admin/categories")
    def admin_categories():
        return jsonify(load_categories(app.config["QUESTIONS_PATH"]))

    @app.post("/api/admin/categories")
    def add_category():
        body = request.get_json()
        name = body.get("name") if isinstance(body, dict) else None
        if not isinstance(name, str) or not 1 <= len(name.strip()) <= 60:
            raise ValueError(
                "Bitte einen Kategorienamen mit 1 bis 60 Zeichen eingeben."
            )
        name = name.strip()
        with LOCK:
            categories = load_categories(app.config["QUESTIONS_PATH"])
            if name.casefold() in {c.casefold() for c in categories}:
                raise ValueError("Diese Kategorie ist bereits vorhanden.")
            categories.append(name)
            atomic_json(
                Path(app.config["QUESTIONS_PATH"]).with_name("categories.json"),
                categories,
            )
        return jsonify(categories=categories, name=name), 201

    @app.delete("/api/admin/categories")
    def delete_category():
        body = request.get_json()
        name = body.get("name") if isinstance(body, dict) else None
        if not isinstance(name, str):
            return jsonify(error="Bitte eine gültige Kategorie wählen."), 400
        with LOCK:
            categories = load_categories(app.config["QUESTIONS_PATH"])
            if name not in categories:
                raise ValueError("Kategorie nicht gefunden.")
            if name in CATEGORIES:
                raise ValueError(
                    "Die vorgegebenen Kategorien werden für den Grundkatalog benötigt und können nicht gelöscht werden."
                )
            questions = load_questions(app.config["QUESTIONS_PATH"])
            remaining = [q for q in questions if q["category"] != name]
            deleted_count = len(questions) - len(remaining)
            if deleted_count:
                if body.get("delete_questions") is not True:
                    raise ValueError(
                        "Diese Kategorie enthält noch Fragen. Bitte das Mitlöschen ausdrücklich bestätigen."
                    )
                # Mindestumfang prüfen, bevor eine Datei verändert wird.
                save_questions(app.config["QUESTIONS_PATH"], remaining)
            categories.remove(name)
            atomic_json(
                Path(app.config["QUESTIONS_PATH"]).with_name("categories.json"),
                categories,
            )
        return jsonify(categories=categories, deleted_questions=deleted_count)

    @app.get("/api/admin/questions")
    def admin_questions():
        return jsonify(load_questions(app.config["QUESTIONS_PATH"]))

    @app.get("/api/admin/export")
    def export():
        response = jsonify(load_questions(app.config["QUESTIONS_PATH"]))
        response.headers["Content-Disposition"] = (
            'attachment; filename="questions.json"'
        )
        return response

    @app.post("/api/admin/questions")
    def upsert():
        q = request.get_json()
        with LOCK:
            data = load_questions(app.config["QUESTIONS_PATH"])
            old_id = request.args.get("id")
            if old_id:
                indexes = [i for i, item in enumerate(data) if item["id"] == old_id]
                if not indexes:
                    raise ValueError("Frage nicht gefunden.")
                data[indexes[0]] = q
            else:
                data.append(q)
            save_questions(app.config["QUESTIONS_PATH"], data)
        return jsonify(ok=True)

    @app.delete("/api/admin/questions/<qid>")
    def delete(qid):
        with LOCK:
            data = load_questions(app.config["QUESTIONS_PATH"])
            new = [q for q in data if q["id"] != qid]
            if len(new) == len(data):
                raise ValueError("Frage nicht gefunden.")
            save_questions(app.config["QUESTIONS_PATH"], new)
        return jsonify(ok=True)

    @app.post("/api/admin/import")
    def import_questions():
        with LOCK:
            save_questions(app.config["QUESTIONS_PATH"], request.get_json())
        return jsonify(ok=True)

    return app


def set_admin_password(password):
    path = BASE / "config.json"
    local = (
        json.loads(path.read_text(encoding="utf-8"))
        if path.exists()
        else {"secret_key": secrets.token_hex(32)}
    )
    local["admin_password_hash"] = generate_password_hash(password)
    atomic_json(path, local)
    return local["admin_password_hash"]


def prepare_mac_catalog():
    BASE.mkdir(parents=True, exist_ok=True)
    if (BASE / "questions.json").exists():
        return
    for filename in ("categories.json", "questions.json"):
        source = RESOURCES / "catalog" / filename
        target = BASE / filename
        if source.is_file() and not target.exists():
            atomic_json(target, json.loads(source.read_text(encoding="utf-8")))


def open_mac_window():
    import tkinter as tk
    import webbrowser
    from tkinter import messagebox, simpledialog, ttk

    from werkzeug.serving import make_server

    root = tk.Tk()
    root.title("Bibelquiz")
    root.resizable(False, False)
    root.createcommand("::tk::mac::Quit", root.destroy)
    try:
        prepare_mac_catalog()
        quiz = create_app()
        server = make_server("127.0.0.1", 0, quiz, threaded=True)
    except (OSError, ValueError, KeyError) as error:
        messagebox.showerror(
            "Bibelquiz",
            f"Das Quiz konnte nicht gestartet werden.\n{error}",
            parent=root,
        )
        root.destroy()
        return

    def change_password():
        password = simpledialog.askstring(
            "Admin-Passwort",
            "Neues Passwort (mindestens 10 Zeichen)",
            show="*",
            parent=root,
        )
        if password is None:
            return
        repeated = simpledialog.askstring(
            "Admin-Passwort", "Passwort wiederholen", show="*", parent=root
        )
        if repeated is None:
            return
        if len(password) < 10 or password != repeated:
            messagebox.showerror(
                "Admin-Passwort",
                "Passwörter stimmen nicht überein oder sind zu kurz.",
                parent=root,
            )
            return
        try:
            quiz.config["ADMIN_PASSWORD_HASH"] = set_admin_password(password)
        except (OSError, ValueError, KeyError) as error:
            messagebox.showerror(
                "Admin-Passwort",
                f"Das Passwort konnte nicht gespeichert werden.\n{error}",
                parent=root,
            )
            return
        messagebox.showinfo("Admin-Passwort", "Passwort gespeichert.", parent=root)

    url = f"http://127.0.0.1:{server.server_port}/"

    def open_browser(path=""):
        threading.Thread(
            target=webbrowser.open, args=(url + path,), daemon=True
        ).start()

    panel = ttk.Frame(root, padding=24)
    panel.pack(fill="both", expand=True)
    ttk.Button(panel, text="Quiz öffnen", command=open_browser).pack(fill="x", pady=4)
    ttk.Button(
        panel, text="Verwaltung öffnen", command=lambda: open_browser("admin")
    ).pack(fill="x", pady=4)
    ttk.Button(panel, text="Admin-Passwort setzen", command=change_password).pack(
        fill="x", pady=4
    )
    ttk.Button(panel, text="Beenden", command=root.destroy).pack(fill="x", pady=4)
    worker = threading.Thread(target=server.serve_forever, daemon=True)
    worker.start()
    try:
        root.after(0, open_browser)
        root.mainloop()
    finally:
        server.shutdown()
        worker.join()
        server.server_close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--setup",
        action="store_true",
        help="Administratorpasswort einrichten oder ändern",
    )
    args = parser.parse_args()
    if MAC_APP:
        open_mac_window()
        raise SystemExit
    if args.setup:
        password = getpass.getpass(
            "Neues Administratorpasswort (mindestens 10 Zeichen): "
        )
        if len(password) < 10 or password != getpass.getpass("Passwort wiederholen: "):
            raise SystemExit("Passwörter stimmen nicht überein oder sind zu kurz.")
        set_admin_password(password)
        print("Passwort gespeichert. Einen laufenden Server bitte neu starten.")
    else:
        if BUNDLED:
            import webbrowser

            from werkzeug.serving import make_server

            with make_server("127.0.0.1", 0, create_app(), threaded=True) as server:
                url = f"http://127.0.0.1:{server.server_port}/"
                print(
                    f"Quiz: {url}\nVerwaltung: {url}admin\nZum Beenden dieses Fenster schließen.",
                    flush=True,
                )
                threading.Thread(
                    target=webbrowser.open, args=(url,), daemon=True
                ).start()
                server.serve_forever()
        else:
            create_app().run(
                host="127.0.0.1",
                port=5000,
                debug=False,
                threaded=True,
                use_reloader=False,
            )
