import json
import os
import re
import requests
from datetime import datetime
from pathlib import Path

import sqlite3

DB_PATH = "manual_cv.db"
OUTPUT_DIR = Path("output/resumes")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

GROK_API_URL = "https://api.x.ai/v1/chat/completions"
GROK_MODEL   = "grok-4.3"


def _connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_manual_cv_db():
    conn = _connect()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS manual_cv_history (
            id                 INTEGER PRIMARY KEY AUTOINCREMENT,
            profile_id         INTEGER,
            profile_label      TEXT,
            job_title          TEXT,
            company            TEXT,
            job_requirements   TEXT,
            job_site           TEXT,
            cv_filename        TEXT,
            cv_path            TEXT,
            status             TEXT DEFAULT 'completed',
            created_at         TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()


def save_manual_cv_entry(
    profile_id: int,
    profile_label: str,
    job_title: str,
    company: str,
    job_requirements: str,
    job_site: str,
    cv_filename: str,
    cv_path: str,
):
    conn = _connect()
    conn.execute(
        """
        INSERT INTO manual_cv_history
            (profile_id, profile_label, job_title, company, job_requirements, job_site, cv_filename, cv_path, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            profile_id,
            profile_label,
            job_title,
            company,
            job_requirements,
            job_site,
            cv_filename,
            cv_path,
            datetime.now().isoformat(),
        ),
    )
    conn.commit()
    conn.close()


def get_manual_cv_history(profile_id=None):
    conn = _connect()
    conn.row_factory = sqlite3.Row
    if profile_id:
        rows = conn.execute(
            "SELECT * FROM manual_cv_history WHERE profile_id=? ORDER BY created_at DESC",
            (profile_id,),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM manual_cv_history ORDER BY created_at DESC"
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def parse_job_description(description: str, api_key: str) -> dict:
    cleaned = description.strip()
    if not cleaned:
        return {"title": "", "company": "", "job_site": "", "location": ""}

    prompt = f"""Extract structured job information from the following job description.
Return ONLY valid JSON with these exact keys:
- title
- company
- job_site (LinkedIn, Indeed, company careers page, etc.)
- location

If a field is not found, use an empty string.

JOB DESCRIPTION:
{cleaned[:4000]}"""

    try:
        r = requests.post(
            GROK_API_URL,
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={"model": GROK_MODEL, "max_tokens": 500,
                  "messages": [{"role": "user", "content": prompt}]},
            timeout=30,
        )
        r.raise_for_status()
        text = r.json()["choices"][0]["message"]["content"].strip()
        text = re.sub(r"^```json\s*|^```\s*|\s*```$", "", text, flags=re.MULTILINE).strip()
        data = json.loads(text)
        return {
            "title": data.get("title", "") or "",
            "company": data.get("company", "") or "",
            "job_site": data.get("job_site", "") or "",
            "location": data.get("location", "") or "",
        }
    except Exception:
        return {"title": "", "company": "", "job_site": "", "location": ""}
