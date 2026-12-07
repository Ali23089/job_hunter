"""Local Flask UI for the Job Hunter MySQL database."""

import argparse
from contextlib import closing
import csv
import hmac
from io import StringIO
import json
from pathlib import Path
import secrets
from urllib.error import URLError

from flask import Flask, Response, abort, flash, redirect, render_template, request, send_file, session, url_for
import pymysql

from feed import fetch_feed, parse_feed
from job_hunter import write_csv
from linkedin_links import extract_job_links
from mysql_store import get_categories, get_job, get_summary, list_jobs, open_db, save_jobs


PROJECT_DIR = Path(__file__).parent
NEW_JOBS_FILE = PROJECT_DIR / "new_jobs.csv"
JSON_FILE = PROJECT_DIR / "jobs.json"
LINKEDIN_FILE = PROJECT_DIR / "linkedin_links.csv"
PAGE_SIZE = 25
EXPORT_COLUMNS = ("job_id", "source", "title", "company", "location", "job_type",
                  "category", "pub_date", "description", "url", "first_seen", "last_seen")


def latest_new_jobs():
    if not NEW_JOBS_FILE.is_file():
        return []
    with NEW_JOBS_FILE.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def saved_linkedin_links():
    if not LINKEDIN_FILE.is_file():
        return []
    with LINKEDIN_FILE.open(encoding="utf-8-sig", newline="") as file:
        return [row["job_url"] for row in csv.DictReader(file)]


def current_filters():
    return {
        "keyword": request.args.get("keyword", "").strip()[:100],
        "location": request.args.get("location", "").strip()[:100],
        "category": request.args.get("category", "").strip()[:100],
        "sort": request.args.get("sort", "posted") if request.args.get("sort") in {"posted", "added"} else "posted",
    }


def create_app():
    app = Flask(__name__)
    app.secret_key = secrets.token_bytes(32)
    app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Strict")
    app.config["MAX_CONTENT_LENGTH"] = 6 * 1024 * 1024

    @app.context_processor
    def shared_template_data():
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_urlsafe(32)
        return {"csrf_token": session["csrf_token"], "new_jobs_count": len(latest_new_jobs())}

    @app.after_request
    def security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self'; img-src 'self' data:; "
            "form-action 'self'; frame-ancestors 'none'"
        )
        return response

    @app.errorhandler(pymysql.MySQLError)
    def database_error(_error):
        return render_template("error.html", title="Database unavailable",
                               message="Start the MySQL module in XAMPP, then reload this page."), 503

    @app.get("/")
    def overview():
        with closing(open_db()) as connection:
            summary = get_summary(connection)
            latest, _ = list_jobs(connection, limit=6, sort="added")
        return render_template("overview.html", active="overview", summary=summary,
                               latest=latest, new_jobs=latest_new_jobs()[:5])

    @app.get("/jobs")
    def jobs():
        filters = current_filters()
        try:
            page = max(1, int(request.args.get("page", 1)))
        except ValueError:
            page = 1
        page = min(page, 10000)
        with closing(open_db()) as connection:
            rows, total = list_jobs(connection, **filters, limit=PAGE_SIZE, offset=(page - 1) * PAGE_SIZE)
            categories = get_categories(connection)
            pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
            if page > pages:
                page = pages
                rows, _ = list_jobs(connection, **filters, limit=PAGE_SIZE, offset=(page - 1) * PAGE_SIZE)
        return render_template("jobs.html", active="jobs", rows=rows, total=total,
                               page=page, pages=pages, categories=categories, filters=filters)

    @app.get("/jobs/<int:job_id>")
    def job_detail(job_id):
        with closing(open_db()) as connection:
            job = get_job(connection, job_id)
        if job is None:
            abort(404)
        return render_template("detail.html", active="jobs", job=job)

    @app.get("/new-jobs")
    def new_jobs():
        return render_template("new_jobs.html", active="new", rows=latest_new_jobs())

    @app.route("/linkedin", methods=["GET", "POST"])
    def linkedin():
        if request.method == "POST":
            expected = session.get("csrf_token", "")
            provided = request.form.get("csrf_token", "")
            if not expected or not hmac.compare_digest(expected, provided):
                abort(403)
            uploaded = request.files.get("html_file")
            if not uploaded or not uploaded.filename.lower().endswith((".html", ".htm")):
                flash("Choose a saved HTML page from LinkedIn Jobs.", "error")
                return redirect(url_for("linkedin"))
            links = extract_job_links(uploaded.read().decode("utf-8-sig", errors="replace"))
            with LINKEDIN_FILE.open("w", encoding="utf-8-sig", newline="") as file:
                writer = csv.writer(file)
                writer.writerow(["job_url"])
                writer.writerows((link,) for link in links)
            flash(f"Found {len(links)} unique job links in the saved page.", "success")
            return redirect(url_for("linkedin"))
        return render_template("linkedin.html", active="linkedin", links=saved_linkedin_links())

    @app.get("/linkedin/download")
    def linkedin_download():
        if not LINKEDIN_FILE.is_file():
            abort(404)
        return send_file(LINKEDIN_FILE, as_attachment=True, download_name="linkedin_links.csv", mimetype="text/csv")

    @app.get("/download/<format>")
    def download(format):
        if format not in {"csv", "json"}:
            abort(404)
        filters = current_filters()
        with closing(open_db()) as connection:
            rows, _ = list_jobs(connection, **filters, limit=1000000)
        if format == "csv":
            output = StringIO()
            writer = csv.writer(output)
            writer.writerow(EXPORT_COLUMNS)
            writer.writerows(tuple(row[column] for column in EXPORT_COLUMNS) for row in rows)
            body = "\ufeff" + output.getvalue()
            mimetype = "text/csv"
        else:
            body = json.dumps(rows, ensure_ascii=False, indent=2)
            mimetype = "application/json"
        return Response(body, mimetype=mimetype, headers={
            "Content-Disposition": f'attachment; filename="job_hunter.{format}"'
        })

    @app.post("/collect")
    def collect():
        expected = session.get("csrf_token", "")
        provided = request.form.get("csrf_token", "")
        if not expected or not hmac.compare_digest(expected, provided):
            abort(403)
        try:
            fetched = parse_feed(fetch_feed())
            if not fetched:
                raise ValueError("The feed returned no valid jobs")
            with closing(open_db()) as connection:
                new = save_jobs(connection, fetched)
            write_csv(NEW_JOBS_FILE, new)
            JSON_FILE.write_text(json.dumps(fetched, ensure_ascii=False, indent=2), encoding="utf-8")
            flash(f"Feed refreshed: {len(fetched)} jobs checked, {len(new)} new.", "success")
        except (URLError, ValueError, OSError) as error:
            flash(f"Refresh failed: {error}", "error")
        return redirect(url_for("overview"))

    return app


app = create_app()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    app.run(host="127.0.0.1", port=args.port, debug=False)


if __name__ == "__main__":
    main()
