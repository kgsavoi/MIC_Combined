from __future__ import annotations

import os
from functools import wraps
from pathlib import Path
from zoneinfo import ZoneInfo
from uuid import uuid4

from flask import (
    Flask,
    abort,
    flash,
    Response,
    redirect,
    render_template,
    request,
    send_file,
    session,
    url_for,
)
from werkzeug.utils import secure_filename

from processor import combine_workbook, combined_filename
from storage import JobStore


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-secret-change-me"),
        APP_USERNAME=os.environ.get("APP_USERNAME", "admin"),
        APP_PASSWORD=os.environ.get("APP_PASSWORD", "password"),
        DATA_DIR=Path(os.environ.get("DATA_DIR", "data")),
        MAX_CONTENT_LENGTH=25 * 1024 * 1024,
    )
    if test_config:
        app.config.update(test_config)

    data_dir = Path(app.config["DATA_DIR"])
    upload_dir = data_dir / "uploads"
    output_dir = data_dir / "outputs"
    upload_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)

    store = JobStore(data_dir / "app.db")
    store.init_db()
    app.config["JOB_STORE"] = store
    app.config["UPLOAD_DIR"] = upload_dir
    app.config["OUTPUT_DIR"] = output_dir

    @app.get("/favicon.ico")
    def favicon():
        return Response(status=204)

    @app.get("/login")
    def login_form():
        if session.get("authenticated"):
            return redirect(url_for("index"))
        return render_template("login.html")

    @app.post("/login")
    def login():
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        if username == app.config["APP_USERNAME"] and password == app.config["APP_PASSWORD"]:
            session["authenticated"] = True
            return redirect(url_for("index"))
        flash("Invalid username or password.", "error")
        return render_template("login.html"), 401

    @app.post("/logout")
    def logout():
        session.clear()
        return redirect(url_for("login_form"))

    @app.get("/")
    @login_required
    def index():
        jobs = [
            {**job, "created_at_display": format_us_datetime(job["created_at"])}
            for job in store.list_jobs()
        ]
        return render_template("index.html", jobs=jobs)

    @app.post("/upload")
    @login_required
    def upload():
        uploaded = request.files.get("file")
        if not uploaded or not uploaded.filename:
            flash("Please choose a workbook to upload.", "error")
            return redirect(url_for("index"))

        original_filename = secure_filename(uploaded.filename)
        if not original_filename.lower().endswith(".xlsx"):
            flash("Please upload a .xlsx file.", "error")
            return redirect(url_for("index"))

        stored_original_name = f"{uuid4().hex}_{original_filename}"
        original_path = app.config["UPLOAD_DIR"] / stored_original_name
        uploaded.save(original_path)

        job_id = store.create_job(original_filename, str(original_path))
        output_filename = combined_filename(original_filename)
        output_path = app.config["OUTPUT_DIR"] / f"{job_id}_{output_filename}"

        try:
            result = combine_workbook(original_path, output_path)
        except Exception as exc:
            store.fail_job(job_id, str(exc))
            flash(f"Processing failed: {exc}", "error")
            return redirect(url_for("index"))

        store.complete_job(
            job_id,
            output_filename=output_filename,
            output_path=str(output_path),
            row_count=result.row_count,
            error_count=result.error_count,
        )
        if result.error_count:
            flash(
                f"Processed {original_filename} with {result.error_count} classification conflict(s).",
                "warning",
            )
        else:
            flash(f"Processed {original_filename}.", "success")
        return redirect(url_for("index"))

    @app.get("/download/<int:job_id>/<kind>")
    @login_required
    def download(job_id: int, kind: str):
        job = store.get_job(job_id)
        if not job or kind not in {"original", "output"}:
            abort(404)

        if kind == "original":
            file_path = job["original_path"]
            download_name = job["original_filename"]
        else:
            if job["status"] != "complete" or not job["output_path"]:
                abort(404)
            file_path = job["output_path"]
            download_name = job["output_filename"]

        if not file_path or not Path(file_path).exists():
            abort(404)
        return send_file(file_path, as_attachment=True, download_name=download_name)

    @app.post("/jobs/<int:job_id>/delete")
    @login_required
    def delete_job(job_id: int):
        job = store.get_job(job_id)
        if not job:
            abort(404)

        for path_key in ("original_path", "output_path"):
            if job.get(path_key):
                Path(job[path_key]).unlink(missing_ok=True)

        store.delete_job(job_id)
        flash(f"Deleted {job['original_filename']}.", "success")
        return redirect(url_for("index"))

    return app


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("authenticated"):
            return redirect(url_for("login_form"))
        return view(*args, **kwargs)

    return wrapped


def format_us_datetime(value: str) -> str:
    if not value:
        return ""
    parsed = datetime_from_iso(value)
    local = parsed.astimezone(ZoneInfo("America/New_York"))
    return local.strftime("%m/%d/%Y %I:%M %p")


def datetime_from_iso(value: str):
    from datetime import datetime, timezone

    normalized = value.replace("Z", "+00:00")
    parsed = datetime.fromisoformat(normalized)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


app = create_app()
