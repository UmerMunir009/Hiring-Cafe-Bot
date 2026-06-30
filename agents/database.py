import sqlite3
import os
from datetime import datetime
from typing import Optional

DB_PATH = "jobs.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS applications (
            id              TEXT PRIMARY KEY,
            profile_id      INTEGER,
            profile_label   TEXT,
            title           TEXT,
            company         TEXT,
            apply_url       TEXT,
            job_url         TEXT,
            salary          TEXT,
            job_description TEXT,
            cv_filename     TEXT,
            cv_path         TEXT,
            status          TEXT DEFAULT 'pending',
            fail_reason     TEXT,
            applied_at      TEXT,
            created_at      TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS seen_jobs (
            id         TEXT,
            profile_id INTEGER DEFAULT 1,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (id, profile_id)
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            key   TEXT PRIMARY KEY,
            value TEXT
        )
    """)
    # Default settings
    defaults = [
        ("hiringcafe_url", "https://hiring.cafe/?searchState=%7B%22locations%22%3A%5B%7B%22id%22%3A%22FxY1yZQBoEtHp_8UEq7V%22%2C%22types%22%3A%5B%22country%22%5D%2C%22address_components%22%3A%5B%7B%22long_name%22%3A%22United+States%22%2C%22short_name%22%3A%22US%22%2C%22types%22%3A%5B%22country%22%5D%7D%5D%2C%22formatted_address%22%3A%22United+States%22%2C%22population%22%3A327167434%2C%22workplace_types%22%3A%5B%22Remote%22%5D%2C%22options%22%3A%7B%22flexible_regions%22%3A%5B%22anywhere_in_continent%22%2C%22anywhere_in_world%22%5D%7D%7D%5D%2C%22searchQuery%22%3A%22Software%22%2C%22applicationFormEase%22%3A%5B%22Simple%22%5D%2C%22dateFetchedPastNDays%22%3A4%2C%22roleYoeRange%22%3A%5B3%2C5%5D%7D"),
        ("grok_api_key", ""),
        ("bot_running", "false"),
        ("delay_between_jobs", "30"),
        ("check_interval", "900"),
    ]
    for key, val in defaults:
        conn.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (key, val))
    _ensure_column(conn, "applications", "profile_id", "INTEGER")
    _ensure_column(conn, "applications", "profile_label", "TEXT")
    _migrate_seen_jobs(conn)
    conn.commit()
    conn.close()

def _ensure_column(conn, table: str, column: str, column_type: str):
    cols = [row[1] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()]
    if column not in cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {column_type}")

def _migrate_seen_jobs(conn):
    columns = conn.execute("PRAGMA table_info(seen_jobs)").fetchall()
    pk_cols = [row[1] for row in columns if row[5] > 0]
    if pk_cols == ["id"]:
        conn.execute("ALTER TABLE seen_jobs RENAME TO seen_jobs_old")
        conn.execute("""
            CREATE TABLE seen_jobs (
                id         TEXT,
                profile_id INTEGER DEFAULT 1,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (id, profile_id)
            )
        """)
        conn.execute("""
            INSERT OR IGNORE INTO seen_jobs (id, profile_id, created_at)
            SELECT id, 1, created_at FROM seen_jobs_old
        """)
        conn.execute("DROP TABLE seen_jobs_old")
    else:
        _ensure_column(conn, "seen_jobs", "profile_id", "INTEGER DEFAULT 1")

def get_setting(key: str) -> str:
    conn = sqlite3.connect(DB_PATH)
    row = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    conn.close()
    return row[0] if row else ""

def set_setting(key: str, value: str):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, value))
    conn.commit()
    conn.close()

def is_seen(job_id: str, profile_id: Optional[int] = None) -> bool:
    conn = sqlite3.connect(DB_PATH)
    row = conn.execute(
        "SELECT id FROM seen_jobs WHERE id=? AND COALESCE(profile_id, 1)=?",
        (job_id, profile_id or 1),
    ).fetchone()
    conn.close()
    return row is not None

def mark_seen(job_id: str, profile_id: Optional[int] = None):
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT OR IGNORE INTO seen_jobs (id, profile_id) VALUES (?, ?)",
        (job_id, profile_id or 1),
    )
    conn.commit()
    conn.close()

def log_application(
    job: dict,
    status: str,
    cv_path: str = "",
    fail_reason: str = "",
    profile_id: Optional[int] = None,
    profile_label: str = "",
):
    conn = sqlite3.connect(DB_PATH)
    cv_filename = os.path.basename(cv_path) if cv_path else ""
    effective_profile_id = profile_id or 1
    row_id = job["id"] if effective_profile_id == 1 else f"{effective_profile_id}:{job['id']}"
    conn.execute("""
        INSERT OR REPLACE INTO applications
            (id, profile_id, profile_label, title, company, apply_url, job_url, salary, job_description,
             cv_filename, cv_path, status, fail_reason, applied_at)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
    """, (
        row_id, effective_profile_id, profile_label, job["title"], job["company"],
        job.get("apply_url", ""), job.get("job_url", ""),
        job.get("salary", "N/A"), job.get("description", "")[:500],
        cv_filename, cv_path, status, fail_reason,
        datetime.now().isoformat() if status == "applied" else None,
    ))
    conn.commit()
    conn.close()

def get_all_applications(profile_id: Optional[int] = None):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    if profile_id:
        rows = conn.execute(
            "SELECT * FROM applications WHERE COALESCE(profile_id, 1)=? ORDER BY created_at DESC",
            (profile_id,),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM applications ORDER BY created_at DESC"
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_stats(profile_id: Optional[int] = None):
    conn = sqlite3.connect(DB_PATH)
    filter_sql = "WHERE COALESCE(profile_id, 1)=?" if profile_id else ""
    params = (profile_id,) if profile_id else ()
    total    = conn.execute(f"SELECT COUNT(*) FROM applications {filter_sql}", params).fetchone()[0]
    applied  = conn.execute(f"SELECT COUNT(*) FROM applications {filter_sql} {'AND' if profile_id else 'WHERE'} status='applied'", params).fetchone()[0]
    skipped  = conn.execute(f"SELECT COUNT(*) FROM applications {filter_sql} {'AND' if profile_id else 'WHERE'} status='skipped_login'", params).fetchone()[0]
    failed   = conn.execute(f"SELECT COUNT(*) FROM applications {filter_sql} {'AND' if profile_id else 'WHERE'} status='failed'", params).fetchone()[0]
    conn.close()
    return {"total": total, "applied": applied, "skipped": skipped, "failed": failed}
