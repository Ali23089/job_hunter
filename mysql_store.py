"""MariaDB/MySQL storage for collected jobs."""

from datetime import datetime, timezone
import os
from pathlib import Path

import pymysql
from pymysql.cursors import DictCursor


CONFIG_FILE = Path(__file__).with_name("database.env")
COLUMNS = ("source", "title", "company", "location", "job_type", "category", "pub_date", "url")


def load_config():
    if not CONFIG_FILE.is_file():
        raise RuntimeError("MySQL is not configured. Run setup_mysql.py first.")
    values = {}
    for line in CONFIG_FILE.read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            key, separator, value = line.partition("=")
            if separator:
                values[key.strip()] = value.strip()
    for key in ("DB_HOST", "DB_PORT", "DB_USER", "DB_PASSWORD", "DB_NAME"):
        values[key] = os.environ.get(key, values.get(key, ""))
    return values


def open_db():
    config = load_config()
    return pymysql.connect(
        host=config["DB_HOST"], port=int(config["DB_PORT"]),
        user=config["DB_USER"], password=config["DB_PASSWORD"],
        database=config["DB_NAME"], charset="utf8mb4",
        cursorclass=DictCursor, connect_timeout=5, read_timeout=20,
        write_timeout=20, autocommit=False,
    )


def save_jobs(connection, jobs):
    now = datetime.now(timezone.utc).isoformat()
    new_jobs = []
    seen_new = set()
    try:
        with connection.cursor() as cursor:
            for job in jobs:
                cursor.execute("SELECT 1 FROM jobs WHERE job_id = %s", (job["job_id"],))
                if cursor.fetchone() is None and job["job_id"] not in seen_new:
                    new_jobs.append(job)
                    seen_new.add(job["job_id"])
                values = {**job, "first_seen": job.get("first_seen", now),
                          "last_seen": job.get("last_seen", now)}
                cursor.execute("""
                    INSERT INTO jobs (
                        job_id, source, title, company, location, job_type, category,
                        pub_date, description, url, first_seen, last_seen
                    ) VALUES (
                        %(job_id)s, %(source)s, %(title)s, %(company)s, %(location)s,
                        %(job_type)s, %(category)s, %(pub_date)s, %(description)s,
                        %(url)s, %(first_seen)s, %(last_seen)s
                    ) ON DUPLICATE KEY UPDATE
                        title=VALUES(title), company=VALUES(company),
                        location=VALUES(location), job_type=VALUES(job_type),
                        category=VALUES(category), pub_date=VALUES(pub_date),
                        description=VALUES(description), url=VALUES(url),
                        last_seen=VALUES(last_seen)
                """, values)
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    return new_jobs


def count_jobs(connection):
    with connection.cursor() as cursor:
        cursor.execute("SELECT COUNT(*) AS total FROM jobs")
        return cursor.fetchone()["total"]


def find_jobs(connection, keyword="", location="", limit=None):
    sql = "SELECT " + ", ".join(COLUMNS) + " FROM jobs WHERE 1=1"
    params = []
    if keyword:
        sql += " AND (title LIKE %s OR company LIKE %s OR description LIKE %s)"
        params.extend([f"%{keyword}%"] * 3)
    if location:
        sql += " AND location LIKE %s"
        params.append(f"%{location}%")
    sql += " ORDER BY pub_date DESC, job_id DESC"
    if limit is not None:
        sql += " LIMIT %s"
        params.append(limit)
    with connection.cursor() as cursor:
        cursor.execute(sql, params)
        return cursor.fetchall()


def list_jobs(connection, keyword="", location="", category="", limit=25, offset=0, sort="posted"):
    conditions = []
    params = []
    if keyword:
        conditions.append("(title LIKE %s OR company LIKE %s OR description LIKE %s)")
        params.extend([f"%{keyword}%"] * 3)
    if location:
        conditions.append("location LIKE %s")
        params.append(f"%{location}%")
    if category:
        conditions.append("category = %s")
        params.append(category)
    where = " WHERE " + " AND ".join(conditions) if conditions else ""
    order = "first_seen DESC, job_id DESC" if sort == "added" else "pub_date DESC, job_id DESC"
    with connection.cursor() as cursor:
        cursor.execute("SELECT COUNT(*) AS total FROM jobs" + where, params)
        total = cursor.fetchone()["total"]
        cursor.execute(
            "SELECT job_id, source, title, company, location, job_type, category, "
            "pub_date, description, url, first_seen, last_seen FROM jobs" + where + " ORDER BY " + order + " LIMIT %s OFFSET %s",
            [*params, limit, offset],
        )
        return cursor.fetchall(), total


def get_job(connection, job_id):
    with connection.cursor() as cursor:
        cursor.execute("SELECT * FROM jobs WHERE job_id = %s", (job_id,))
        return cursor.fetchone()


def get_summary(connection):
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT COUNT(*) AS total, COUNT(DISTINCT company) AS companies,
                   COUNT(DISTINCT location) AS locations, MAX(last_seen) AS last_sync
            FROM jobs
        """)
        summary = cursor.fetchone()
        cursor.execute("""
            SELECT category, COUNT(*) AS total FROM jobs
            WHERE category <> '' GROUP BY category ORDER BY total DESC, category LIMIT 6
        """)
        summary["categories"] = cursor.fetchall()
        return summary


def get_categories(connection):
    with connection.cursor() as cursor:
        cursor.execute("SELECT DISTINCT category FROM jobs WHERE category <> '' ORDER BY category")
        return [row["category"] for row in cursor.fetchall()]
