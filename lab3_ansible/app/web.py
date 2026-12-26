"""Веб-интерфейс для форм из настольной версии «Заметок»."""
import os
import secrets
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

from flask import Flask, abort, redirect, render_template, request, url_for
from store import CATEGORIES, PRIORITIES, STATUSES, Form, Store


def create_app(database: Path):
    app = Flask(__name__)
    app.config.update(MAX_CONTENT_LENGTH=2 * 1024 * 1024, TRUSTED_HOSTS=["127.0.0.1", "localhost"])
    token = secrets.token_urlsafe(32)
    app.jinja_env.globals.update(
        categories=CATEGORIES, statuses=STATUSES, priorities=PRIORITIES, csrf=token
    )
    app.jinja_env.filters["stamp"] = lambda value: datetime.fromisoformat(value).strftime("%d.%m.%Y, %H:%M")
    with closing(Store(database)):
        pass

    @app.before_request
    def check_form():
        if request.method == "POST" and request.form.get("csrf") != token:
            abort(403, "Обновите страницу и повторите действие.")

    @app.after_request
    def headers(response):
        response.headers["Cache-Control"] = "no-store"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
        )
        return response

    @app.get("/health")
    def health():
        with closing(sqlite3.connect(database)) as conn:
            conn.execute("SELECT id FROM forms LIMIT 1").fetchone()
        return {"app": "notes-forms", "status": "ok", "pid": os.getpid()}

    @app.get("/")
    def index():
        args = request.args
        with closing(Store(database)) as db:
            records = db.records()
        visible = [r for r in records if r.form.matches(
            args.get("q", ""), args.get("category", ""), args.get("status", ""), args.get("star") == "1"
        )]
        return render_template("list.html", notes=visible, total=len(records), filters=args)

    def lookup(db, key):
        note = next((r for r in db.records() if r.id == key), None)
        if note is None:
            abort(404, "Заметка не найдена.")
        return note

    @app.get("/notes/<int:key>")
    def view(key):
        with closing(Store(database)) as db:
            note = lookup(db, key)
        return render_template("view.html", note=note, data=note.form)

    @app.route("/new", methods=["GET", "POST"])
    @app.route("/notes/<int:key>/edit", methods=["GET", "POST"])
    def edit(key=None):
        with closing(Store(database)) as db:
            note = lookup(db, key) if key is not None else None
            data = note.form if note else Form()
            error = ""
            if request.method == "POST":
                fields = request.form
                if note and fields.get("version") != note.updated:
                    abort(409, "Заметка изменилась в другой вкладке. Откройте её заново.")
                data = Form(fields.get("title", ""), fields.get("body", ""), fields.get("tags", ""),
                            fields.get("category", ""), fields.get("status", ""),
                            fields.get("priority", ""), fields.get("favorite") == "1")
                try:
                    if len(data.title) > 250 or len(data.tags) > 500 or len(data.body) > 100000:
                        raise ValueError("Сократите заголовок, метки или текст заметки.")
                    db.save(data, note)
                except ValueError as exc:
                    error = str(exc)
                else:
                    return redirect(url_for("index"), code=303)
        return render_template("edit.html", note=note, data=data, error=error), 400 if error else 200

    @app.route("/notes/<int:key>/delete", methods=["GET", "POST"])
    def delete(key):
        with closing(Store(database)) as db:
            note = lookup(db, key)
            if request.method == "GET":
                return render_template("delete.html", note=note)
            if request.form.get("version") != note.updated:
                abort(409, "Запись изменилась. Сначала проверьте новую версию.")
            try:
                db.delete(note)
            except ValueError as exc:
                abort(409, str(exc))
        return redirect(url_for("index"), code=303)

    @app.errorhandler(403)
    @app.errorhandler(404)
    @app.errorhandler(409)
    def problem(error):
        return render_template("error.html", message=error.description), error.code

    return app


if __name__ == "__main__":
    import sys
    from waitress import serve
    serve(create_app(Path(sys.argv[1])), host="127.0.0.1", port=int(sys.argv[2]), threads=4)
