import json
import sqlite3
from datetime import datetime
from typing import Optional

from config.profile import BASE_CV, BASE_CV_JAMES, PROFILE, PROFILE_JAMES

DB_PATH = "profiles.db"


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _default_label(profile: dict) -> str:
    return profile.get("full_name") or "Default Profile"


def init_profiles_db():
    conn = _connect()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS profiles (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            label           TEXT NOT NULL,
            profile_json    TEXT NOT NULL,
            base_cv_json    TEXT NOT NULL,
            created_at      TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at      TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    count = conn.execute("SELECT COUNT(*) FROM profiles").fetchone()[0]
    if count == 0:
        conn.execute(
            """
            INSERT INTO profiles (label, profile_json, base_cv_json, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                _default_label(PROFILE),
                json.dumps(PROFILE),
                json.dumps(BASE_CV),
                _now(),
                _now(),
            ),
        )
        conn.execute(
            """
            INSERT INTO profiles (label, profile_json, base_cv_json, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                _default_label(PROFILE_JAMES),
                json.dumps(PROFILE_JAMES),
                json.dumps(BASE_CV_JAMES),
                _now(),
                _now(),
            ),
        )
    else:
        for seed_profile, seed_cv in [(PROFILE, BASE_CV), (PROFILE_JAMES, BASE_CV_JAMES)]:
            label = _default_label(seed_profile)
            row = conn.execute("SELECT id FROM profiles WHERE label=?", (label,)).fetchone()
            if not row:
                conn.execute(
                    """
                    INSERT INTO profiles (label, profile_json, base_cv_json, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        label,
                        json.dumps(seed_profile),
                        json.dumps(seed_cv),
                        _now(),
                        _now(),
                    ),
                )
    # Sync: update existing profiles if linkedin is missing (seed fix)
    _sync_profile_fields(conn)

    conn.commit()
    conn.close()


def _sync_profile_fields(conn):
    """Patch existing seeded profiles if key fields like linkedin changed in config."""
    import json as _json
    from config.profile import PROFILE as _P, PROFILE_JAMES as _PJ
    for seed_profile in [_P, _PJ]:
        label = seed_profile.get("full_name", "")
        if not label:
            continue
        row = conn.execute(
            "SELECT id, profile_json FROM profiles WHERE label=?", (label,)
        ).fetchone()
        if not row:
            continue
        stored = _json.loads(row["profile_json"])
        changed = False
        for key in ("linkedin", "phone", "email", "address", "city", "state", "zip"):
            if seed_profile.get(key) and stored.get(key) != seed_profile[key]:
                stored[key] = seed_profile[key]
                changed = True
        if changed:
            conn.execute(
                "UPDATE profiles SET profile_json=?, updated_at=? WHERE id=?",
                (_json.dumps(stored), _now(), row["id"]),
            )


def _row_to_profile(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "label": row["label"],
        "profile": json.loads(row["profile_json"]),
        "base_cv": json.loads(row["base_cv_json"]),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def list_profiles() -> list[dict]:
    conn = _connect()
    rows = conn.execute(
        "SELECT id, label, profile_json, base_cv_json, created_at, updated_at FROM profiles ORDER BY id"
    ).fetchall()
    conn.close()
    return [_row_to_profile(row) for row in rows]


def get_profile(profile_id: Optional[int] = None) -> Optional[dict]:
    conn = _connect()
    if profile_id:
        row = conn.execute(
            "SELECT id, label, profile_json, base_cv_json, created_at, updated_at FROM profiles WHERE id=?",
            (profile_id,),
        ).fetchone()
    else:
        row = conn.execute(
            "SELECT id, label, profile_json, base_cv_json, created_at, updated_at FROM profiles ORDER BY id LIMIT 1"
        ).fetchone()
    conn.close()
    return _row_to_profile(row) if row else None


def save_profile(payload: dict, profile_id: Optional[int] = None) -> Optional[dict]:
    profile = payload["profile"]
    base_cv = payload["base_cv"]
    label = payload.get("label") or _default_label(profile)
    now = _now()

    conn = _connect()
    if profile_id:
        conn.execute(
            """
            UPDATE profiles
            SET label=?, profile_json=?, base_cv_json=?, updated_at=?
            WHERE id=?
            """,
            (label, json.dumps(profile), json.dumps(base_cv), now, profile_id),
        )
    else:
        cur = conn.execute(
            """
            INSERT INTO profiles (label, profile_json, base_cv_json, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (label, json.dumps(profile), json.dumps(base_cv), now, now),
        )
        profile_id = cur.lastrowid
    conn.commit()
    conn.close()
    return get_profile(profile_id)


def delete_profile(profile_id: int) -> bool:
    conn = _connect()
    count = conn.execute("SELECT COUNT(*) FROM profiles").fetchone()[0]
    if count <= 1:
        conn.close()
        return False
    cur = conn.execute("DELETE FROM profiles WHERE id=?", (profile_id,))
    conn.commit()
    conn.close()
    return cur.rowcount > 0


def profile_summary(profile_row: Optional[dict]) -> dict:
    if not profile_row:
        return {"id": None, "label": "Unknown Profile", "full_name": ""}
    profile = profile_row["profile"]
    return {
        "id": profile_row["id"],
        "label": profile_row["label"],
        "full_name": profile.get("full_name", ""),
    }