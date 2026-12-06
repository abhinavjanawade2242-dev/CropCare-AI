import os
import re
import sqlite3
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from typing import Optional

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BASE_DIR / "data" / "scans.db"
DB_PATH = Path(os.getenv("SCAN_DB_PATH", str(DEFAULT_DB_PATH)))

_DB_LOCK = Lock()
_PG_AUTOINC_TABLES = {
    "users",
    "agronomist_registry",
    "audit_logs",
    "auth_rate_limits",
    "scans",
    "farms",
    "spray_logs",
    "consultations",
}


def _resolve_postgres_dsn() -> str:
    raw = (os.getenv("DATABASE_URL") or "").strip()
    if raw.startswith("postgres://"):
        return "postgresql://" + raw[len("postgres://") :]
    if raw.startswith("postgresql://"):
        return raw
    return ""


class _PgRow(dict):
    """Dict-like row also supporting integer positional access (`row[0]`) like sqlite3.Row."""

    def __getitem__(self, key):
        if isinstance(key, int):
            return list(self.values())[key]
        return super().__getitem__(key)


def _replace_qmarks_with_percent_s(sql: str) -> str:
    out: list[str] = []
    in_single = False
    i = 0
    n = len(sql)
    while i < n:
        ch = sql[i]
        if ch == "'":
            out.append(ch)
            if in_single and i + 1 < n and sql[i + 1] == "'":
                out.append("'")
                i += 2
                continue
            in_single = not in_single
        elif ch == "?" and not in_single:
            out.append("%s")
        elif ch == "%" and not in_single:
            out.append("%%")
        else:
            out.append(ch)
        i += 1
    return "".join(out)


def _adapt_sql_for_pg(sql: str) -> tuple[str, bool]:
    """Translate sqlite3-style SQL/DDL statements cleanly for PostgreSQL."""
    stripped = sql.strip()
    pragma_match = re.match(r"^PRAGMA\s+table_info\(\s*([A-Za-z0-9_]+)\s*\)$", stripped, re.IGNORECASE)
    if pragma_match:
        tbl = pragma_match.group(1).lower()
        return (
            "SELECT column_name AS name FROM information_schema.columns "
            f"WHERE table_schema = current_schema() AND table_name = '{tbl}'",
            False,
        )

    adapted = re.sub(
        r"\bINTEGER\s+PRIMARY\s+KEY\s+AUTOINCREMENT\b",
        "BIGSERIAL PRIMARY KEY",
        sql,
        flags=re.IGNORECASE,
    )
    adapted = re.sub(r"\bREAL\b", "DOUBLE PRECISION", adapted, flags=re.IGNORECASE)
    adapted = re.sub(
        r"INSERT\s+OR\s+IGNORE\s+INTO\s+([A-Za-z0-9_]+)",
        r"INSERT INTO \1",
        adapted,
        flags=re.IGNORECASE,
    )
    if re.search(r"\bINSERT\s+OR\s+IGNORE\b", sql, flags=re.IGNORECASE):
        adapted = adapted.rstrip().rstrip(";") + " ON CONFLICT DO NOTHING"

    adapted = _replace_qmarks_with_percent_s(adapted)

    wants_lastrowid = False
    ins_match = re.match(r"^\s*INSERT\s+INTO\s+([A-Za-z0-9_]+)\b", adapted, re.IGNORECASE)
    if ins_match:
        tbl = ins_match.group(1).lower()
        if (
            tbl in _PG_AUTOINC_TABLES
            and "ON CONFLICT" not in adapted.upper()
            and "RETURNING" not in adapted.upper()
        ):
            adapted = adapted.rstrip().rstrip(";") + " RETURNING id"
            wants_lastrowid = True

    return adapted, wants_lastrowid


class _PgCursorWrapper:
    def __init__(self, cur, wants_lastrowid: bool = False):
        self._cur = cur
        self.lastrowid = None
        if wants_lastrowid:
            row = self._cur.fetchone()
            if row:
                self.lastrowid = row["id"] if isinstance(row, dict) else row[0]

    @property
    def rowcount(self) -> int:
        return self._cur.rowcount

    def fetchone(self):
        row = self._cur.fetchone()
        return _PgRow(row) if row is not None and not isinstance(row, _PgRow) else row

    def fetchall(self):
        return [_PgRow(r) if not isinstance(r, _PgRow) else r for r in self._cur.fetchall()]


class _PgConnectionWrapper:
    def __init__(self, dsn: str):
        import psycopg
        from psycopg.rows import dict_row

        self._conn = psycopg.connect(dsn, row_factory=dict_row)

    def execute(self, sql: str, params=()):
        adapted, wants_lastrowid = _adapt_sql_for_pg(sql)
        safe_params = tuple(
            int(p) if isinstance(p, bool) else p
            for p in (params if params is not None else ())
        )
        cur = self._conn.execute(adapted, safe_params)
        return _PgCursorWrapper(cur, wants_lastrowid=wants_lastrowid)

    def commit(self):
        self._conn.commit()

    def rollback(self):
        self._conn.rollback()

    def close(self):
        self._conn.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        try:
            if exc_type is not None:
                self._conn.rollback()
            else:
                self._conn.commit()
        finally:
            self._conn.close()
        return False


def _get_connection():
    dsn = _resolve_postgres_dsn()
    if dsn:
        return _PgConnectionWrapper(dsn)
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def _ensure_column(conn, table: str, column: str, ddl: str) -> None:
    cols = {row["name"] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()}
    if column not in cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}")


def create_user(
    *,
    identifier: str,
    username: str = "",
    display_name: str,
    password_hash: str,
    role: str = "farmer",
    license_id: str = "",
    dob: str = "",
    qualification: str = "",
    issuing_body: str = "",
    document_url: str = "",
    document_sha256: str = "",
    is_verified: int = 1,
) -> Optional[dict]:
    clean_id = (identifier or "").strip().lower()
    clean_username = (username or "").strip().lower()
    if not clean_id:
        return None
    raw_role = (role or "").strip().lower()
    clean_role = raw_role if raw_role in ("farmer", "agronomist", "admin") else "farmer"
    clean_license = (license_id or "").strip().upper()
    created_at = datetime.now(timezone.utc).isoformat()
    with _DB_LOCK:
        with _get_connection() as conn:
            existing = conn.execute(
                "SELECT id FROM users WHERE LOWER(identifier) = LOWER(?)",
                (clean_id,),
            ).fetchone()
            if existing:
                return None
            if clean_username:
                taken_u = conn.execute(
                    "SELECT id FROM users WHERE LOWER(username) = LOWER(?)",
                    (clean_username,),
                ).fetchone()
                if taken_u:
                    return None
            if clean_role == "agronomist" and clean_license:
                claimed = conn.execute(
                    "SELECT id FROM users WHERE UPPER(license_id) = UPPER(?) AND TRIM(COALESCE(license_id, '')) != ''",
                    (clean_license,),
                ).fetchone()
                if claimed:
                    return None
            cur = conn.execute(
                """
                INSERT INTO users (
                    created_at, identifier, username, display_name, password_hash, role,
                    license_id, dob, qualification, issuing_body, document_url, document_sha256, is_verified
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    created_at,
                    clean_id,
                    clean_username,
                    (display_name or clean_username or clean_id).strip(),
                    password_hash,
                    clean_role,
                    clean_license,
                    (dob or "").strip(),
                    (qualification or "").strip(),
                    (issuing_body or "").strip(),
                    (document_url or "").strip(),
                    (document_sha256 or "").strip(),
                    1 if is_verified else 0,
                ),
            )
            conn.commit()
            row = conn.execute(
                """
                SELECT id, created_at, identifier, username, display_name, role,
                       license_id, qualification, issuing_body, document_url, is_verified,
                       COALESCE(token_version, 1) AS token_version
                FROM users WHERE id = ?
                """,
                (cur.lastrowid,),
            ).fetchone()
            if not row:
                return None
            res = dict(row)
            res["is_verified"] = bool(res.get("is_verified", 0))
            return res


def get_user_by_identifier(identifier: str) -> Optional[dict]:
    clean_id = (identifier or "").strip().lower()
    with _DB_LOCK:
        with _get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE LOWER(identifier) = LOWER(?)",
                (clean_id,),
            ).fetchone()
            return dict(row) if row else None


def get_user_by_login_key(login_key: str) -> Optional[dict]:
    clean_key = (login_key or "").strip().lower()
    if not clean_key:
        return None
    with _DB_LOCK:
        with _get_connection() as conn:
            row = conn.execute(
                """
                SELECT * FROM users
                WHERE LOWER(identifier) = LOWER(?)
                   OR (TRIM(COALESCE(username, '')) != '' AND LOWER(username) = LOWER(?))
                """,
                (clean_key, clean_key),
            ).fetchone()
            return dict(row) if row else None


def is_username_taken(username: str) -> bool:
    clean_u = (username or "").strip().lower()
    if not clean_u:
        return False
    with _DB_LOCK:
        with _get_connection() as conn:
            row = conn.execute(
                "SELECT id FROM users WHERE LOWER(username) = LOWER(?)",
                (clean_u,),
            ).fetchone()
            return row is not None


def update_user_password_by_email(email: str, new_password_hash: str) -> Optional[dict]:
    clean_email = (email or "").strip().lower()
    with _DB_LOCK:
        with _get_connection() as conn:
            cur = conn.execute(
                """
                UPDATE users
                SET password_hash = ?, token_version = COALESCE(token_version, 1) + 1
                WHERE LOWER(identifier) = LOWER(?)
                """,
                (new_password_hash, clean_email),
            )
            conn.commit()
            if cur.rowcount <= 0:
                return None
            row = conn.execute(
                """
                SELECT id, created_at, identifier, username, display_name, role,
                       license_id, qualification, issuing_body, document_url, is_verified,
                       COALESCE(token_version, 1) AS token_version
                FROM users WHERE LOWER(identifier) = LOWER(?)
                """,
                (clean_email,),
            ).fetchone()
            if not row:
                return None
            res = dict(row)
            res["is_verified"] = bool(res.get("is_verified", 0))
            return res


def bump_user_token_version(user_id: int) -> Optional[dict]:
    with _DB_LOCK:
        with _get_connection() as conn:
            cur = conn.execute(
                "UPDATE users SET token_version = COALESCE(token_version, 1) + 1 WHERE id = ?",
                (user_id,),
            )
            conn.commit()
            if cur.rowcount <= 0:
                return None
            row = conn.execute(
                """
                SELECT id, created_at, identifier, username, display_name, role,
                       license_id, qualification, issuing_body, document_url, is_verified,
                       COALESCE(token_version, 1) AS token_version
                FROM users WHERE id = ?
                """,
                (user_id,),
            ).fetchone()
            if not row:
                return None
            res = dict(row)
            res["is_verified"] = bool(res.get("is_verified", 0))
            return res


def record_audit_log(
    *,
    event_type: str,
    actor_id: Optional[int] = None,
    actor_identifier: str = "",
    target_identifier: str = "",
    ip_address: str = "",
    detail: str = "",
) -> None:
    created_at = datetime.now(timezone.utc).isoformat()
    with _DB_LOCK:
        with _get_connection() as conn:
            conn.execute(
                """
                INSERT INTO audit_logs (
                    created_at, event_type, actor_id, actor_identifier,
                    target_identifier, ip_address, detail
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    created_at,
                    event_type.strip(),
                    actor_id,
                    (actor_identifier or "").strip().lower(),
                    (target_identifier or "").strip().lower(),
                    (ip_address or "").strip(),
                    (detail or "").strip()[:300],
                ),
            )
            conn.commit()


def list_audit_logs(limit: int = 100) -> list[dict]:
    with _DB_LOCK:
        with _get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM audit_logs ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [dict(r) for r in rows]


def count_rate_limit_hits(bucket_key: str, window_seconds: int, now_ts: float) -> int:
    cutoff = now_ts - window_seconds
    with _DB_LOCK:
        with _get_connection() as conn:
            conn.execute(
                "DELETE FROM auth_rate_limits WHERE bucket_key = ? AND created_at < ?",
                (bucket_key, cutoff),
            )
            row = conn.execute(
                "SELECT COUNT(*) FROM auth_rate_limits WHERE bucket_key = ? AND created_at >= ?",
                (bucket_key, cutoff),
            ).fetchone()
            conn.commit()
            return int(row[0]) if row else 0


def record_rate_limit_hit(bucket_key: str, now_ts: float) -> None:
    with _DB_LOCK:
        with _get_connection() as conn:
            conn.execute(
                "INSERT INTO auth_rate_limits (bucket_key, created_at) VALUES (?, ?)",
                (bucket_key, now_ts),
            )
            conn.commit()


def clear_rate_limit_bucket(bucket_key: str) -> None:
    with _DB_LOCK:
        with _get_connection() as conn:
            conn.execute(
                "DELETE FROM auth_rate_limits WHERE bucket_key = ?",
                (bucket_key,),
            )
            conn.commit()


def list_public_users() -> list[dict]:
    """Return non-password user metadata records cleanly for UserHashTable hydration."""
    with _DB_LOCK:
        with _get_connection() as conn:
            rows = conn.execute(
                """
                SELECT id, created_at, identifier, username, display_name, role,
                       license_id, qualification, issuing_body, document_url, is_verified,
                       COALESCE(token_version, 1) AS token_version
                FROM users
                """
            ).fetchall()
            return [{**dict(r), "is_verified": bool(r["is_verified"])} for r in rows]


def get_user_by_id(user_id: int) -> Optional[dict]:
    with _DB_LOCK:
        with _get_connection() as conn:
            row = conn.execute(
                """
                SELECT id, created_at, identifier, username, display_name, role,
                       license_id, qualification, issuing_body, document_url, is_verified,
                       COALESCE(token_version, 1) AS token_version
                FROM users WHERE id = ?
                """,
                (user_id,),
            ).fetchone()
            if not row:
                return None
            res = dict(row)
            res["is_verified"] = bool(res.get("is_verified", 0))
            return res


def _norm_qual(text: str) -> str:
    return "".join(ch for ch in (text or "").lower() if ch.isalnum())


def verify_agronomist_credentials(
    *,
    license_id: str,
    dob: str,
    qualification: str = "",
) -> Optional[dict]:
    """
    Verify Agronomist qualification against agronomist_registry using exact Registration ID,
    exact Date of Birth (YYYY-MM-DD), and matching normalized qualification degree.
    """
    clean_lic = (license_id or "").strip().upper()
    clean_dob = (dob or "").strip()
    norm_req_qual = _norm_qual(qualification)
    if not clean_lic or not clean_dob:
        return None
    with _DB_LOCK:
        with _get_connection() as conn:
            row = conn.execute(
                """
                SELECT * FROM agronomist_registry
                WHERE UPPER(license_id) = UPPER(?) AND dob = ? AND is_active = 1
                """,
                (clean_lic, clean_dob),
            ).fetchone()
            if not row:
                return None
            rec = dict(row)
            if norm_req_qual and norm_req_qual != _norm_qual(rec.get("qualification", "")):
                return None
            return rec


def list_registered_agronomists() -> list[dict]:
    """List all users who registered as Agriculture Field Experts (pending first, then newest)."""
    with _DB_LOCK:
        with _get_connection() as conn:
            rows = conn.execute(
                """
                SELECT id, created_at, identifier, username, display_name, role,
                       license_id, dob, qualification, issuing_body, document_url, is_verified
                FROM users
                WHERE role = 'agronomist'
                ORDER BY is_verified ASC, id DESC
                """
            ).fetchall()
            out = []
            for r in rows:
                item = dict(r)
                item["is_verified"] = bool(item.get("is_verified", 0))
                out.append(item)
            return out


def confirm_registered_agronomist(user_id: int) -> Optional[dict]:
    """Admin-only confirmation: mark a registered Agronomist account as verified."""
    with _DB_LOCK:
        with _get_connection() as conn:
            existing = conn.execute(
                "SELECT id FROM users WHERE id = ? AND role = 'agronomist'",
                (user_id,),
            ).fetchone()
            if not existing:
                return None
            conn.execute(
                "UPDATE users SET is_verified = 1 WHERE id = ? AND role = 'agronomist'",
                (user_id,),
            )
            conn.commit()
            row = conn.execute(
                """
                SELECT id, created_at, identifier, username, display_name, role,
                       license_id, qualification, issuing_body, document_url, is_verified,
                       COALESCE(token_version, 1) AS token_version
                FROM users WHERE id = ?
                """,
                (user_id,),
            ).fetchone()
            if not row:
                return None
            res = dict(row)
            res["is_verified"] = bool(res.get("is_verified", 0))
            return res


def reject_or_remove_registered_agronomist(user_id: int) -> Optional[dict]:
    """
    Admin-only rejection/removal: permanently remove the rejected or revoked
    Agronomist account from the users table so they can no longer sign in.
    """
    with _DB_LOCK:
        with _get_connection() as conn:
            row = conn.execute(
                """
                SELECT id, created_at, identifier, username, display_name, role,
                       license_id, qualification, issuing_body, document_url, is_verified
                FROM users WHERE id = ? AND role = 'agronomist'
                """,
                (user_id,),
            ).fetchone()
            if not row:
                return None
            deleted = dict(row)
            deleted["is_verified"] = bool(deleted.get("is_verified", 0))
            cur = conn.execute(
                "DELETE FROM users WHERE id = ? AND role = 'agronomist'",
                (user_id,),
            )
            conn.commit()
            if cur.rowcount <= 0:
                return None
            return deleted


def upsert_admin_account(
    *,
    email: str,
    username: str,
    password_hash: str,
    display_name: str = "System Admin",
) -> Optional[dict]:
    clean_email = (email or "").strip().lower()
    clean_user = (username or "").strip().lower()
    if not clean_email or not clean_user:
        return None
    created_at = datetime.now(timezone.utc).isoformat()
    with _DB_LOCK:
        with _get_connection() as conn:
            existing = conn.execute(
                "SELECT id, role FROM users WHERE LOWER(identifier) = LOWER(?) OR LOWER(username) = LOWER(?)",
                (clean_email, clean_user),
            ).fetchone()
            if existing:
                if existing["role"] != "admin":
                    return None
                conn.execute(
                    "UPDATE users SET password_hash = ?, display_name = ? WHERE id = ?",
                    (password_hash, display_name, existing["id"]),
                )
                conn.commit()
                row = conn.execute(
                    """
                    SELECT id, created_at, identifier, username, display_name, role,
                           license_id, qualification, issuing_body, document_url, is_verified,
                           COALESCE(token_version, 1) AS token_version
                    FROM users WHERE id = ?
                    """,
                    (existing["id"],),
                ).fetchone()
                if not row:
                    return None
                res = dict(row)
                res["is_verified"] = bool(res.get("is_verified", 0))
                return res
            cur = conn.execute(
                """
                INSERT INTO users (
                    created_at, identifier, username, display_name, password_hash, role, is_verified, token_version
                ) VALUES (?, ?, ?, ?, ?, 'admin', 1, 1)
                """,
                (created_at, clean_email, clean_user, display_name, password_hash),
            )
            conn.commit()
            row = conn.execute(
                """
                SELECT id, created_at, identifier, username, display_name, role,
                       license_id, qualification, issuing_body, document_url, is_verified,
                       COALESCE(token_version, 1) AS token_version
                FROM users WHERE id = ?
                """,
                (cur.lastrowid,),
            ).fetchone()
            if not row:
                return None
            res = dict(row)
            res["is_verified"] = bool(res.get("is_verified", 0))
            return res


def is_license_claimed(license_id: str, exclude_user_id: Optional[int] = None) -> bool:
    clean_lic = (license_id or "").strip().upper()
    if not clean_lic:
        return False
    with _DB_LOCK:
        with _get_connection() as conn:
            if exclude_user_id is not None:
                row = conn.execute(
                    "SELECT id FROM users WHERE UPPER(license_id) = UPPER(?) AND id != ?",
                    (clean_lic, exclude_user_id),
                ).fetchone()
            else:
                row = conn.execute(
                    "SELECT id FROM users WHERE UPPER(license_id) = UPPER(?)",
                    (clean_lic,),
                ).fetchone()
            return row is not None


def create_otp_challenge(
    *,
    challenge_id: str,
    identifier: str,
    channel: str,
    purpose: str,
    otp_hash: str,
    expires_at: str,
) -> None:
    created_at = datetime.now(timezone.utc).isoformat()
    clean_id = (identifier or "").strip().lower()
    with _DB_LOCK:
        with _get_connection() as conn:
            conn.execute(
                """
                INSERT INTO otp_challenges (
                    id, created_at, expires_at, identifier, channel, purpose, otp_hash, attempts, used
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 0, 0)
                """,
                (challenge_id, created_at, expires_at, clean_id, channel, purpose, otp_hash),
            )
            conn.commit()


def verify_and_consume_otp_challenge(
    *,
    challenge_id: str,
    identifier: str,
    purpose: str,
    candidate_hash: str,
) -> tuple[bool, str]:
    clean_id = (identifier or "").strip().lower()
    now_dt = datetime.now(timezone.utc)
    with _DB_LOCK:
        with _get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM otp_challenges WHERE id = ?",
                (challenge_id.strip(),),
            ).fetchone()
            if not row:
                return False, "OTP challenge not found. Request a new OTP."
            rec = dict(row)
            if rec["identifier"] != clean_id or rec["purpose"] != purpose:
                return False, "OTP challenge does not match this account or action."
            if rec["used"]:
                return False, "OTP has already been used. Request a fresh OTP."
            if int(rec["attempts"]) >= 5:
                return False, "Too many wrong OTP attempts. Request a new OTP."
            try:
                exp_dt = datetime.fromisoformat(str(rec["expires_at"]).replace("Z", "+00:00"))
            except Exception:
                return False, "Invalid OTP expiry."
            if now_dt > exp_dt:
                return False, "OTP has expired. Request a new OTP."

            import hmac as _hmac

            if not _hmac.compare_digest(rec["otp_hash"], candidate_hash):
                conn.execute(
                    "UPDATE otp_challenges SET attempts = attempts + 1 WHERE id = ?",
                    (rec["id"],),
                )
                conn.commit()
                return False, "Incorrect OTP code. Please check and try again."

            conn.execute(
                "UPDATE otp_challenges SET used = 1 WHERE id = ?",
                (rec["id"],),
            )
            conn.commit()
            return True, "Verified"


def list_farms(owner_id: Optional[int] = None) -> list[dict]:
    with _DB_LOCK:
        with _get_connection() as conn:
            if owner_id is not None:
                rows = conn.execute(
                    "SELECT * FROM farms WHERE owner_id = ? OR owner_id IS NULL ORDER BY id ASC",
                    (owner_id,),
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM farms ORDER BY id ASC").fetchall()
            return [dict(r) for r in rows]


def create_farm(
    *,
    name: str,
    owner_name: str = "",
    location: str = "",
    role: str = "farmer",
    area_acres: float = 1.0,
    owner_id: Optional[int] = None,
) -> dict:
    clean_name = (name or "").strip() or "Default Farm"
    created_at = datetime.now(timezone.utc).isoformat()
    with _DB_LOCK:
        with _get_connection() as conn:
            conn.execute(
                """
                INSERT INTO farms (created_at, name, owner_name, location, role, area_acres, owner_id)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(name) DO UPDATE SET
                    owner_name = excluded.owner_name,
                    location = excluded.location,
                    role = excluded.role,
                    area_acres = excluded.area_acres
                """,
                (
                    created_at,
                    clean_name,
                    owner_name.strip(),
                    location.strip(),
                    role.strip() or "farmer",
                    float(area_acres or 1.0),
                    owner_id,
                ),
            )
            conn.commit()
            row = conn.execute("SELECT * FROM farms WHERE name = ?", (clean_name,)).fetchone()
            return dict(row)


def record_spray_log(
    *,
    farm_name: str = "Default Farm",
    plot_tag: str = "",
    product_name: str,
    frac_code: str,
    notes: str = "",
    owner_id: Optional[int] = None,
) -> dict:
    created_at = datetime.now(timezone.utc).isoformat()
    clean_plot = (plot_tag or "").strip()
    clean_farm = (farm_name or "").strip() or "Default Farm"
    clean_frac = frac_code.strip()

    with _DB_LOCK:
        with _get_connection() as conn:
            # Check previous spray on same plot/farm for consecutive FRAC repeat
            prev = conn.execute(
                """
                SELECT frac_code, product_name, created_at FROM spray_logs
                WHERE LOWER(farm_name) = LOWER(?) AND LOWER(plot_tag) = LOWER(?)
                ORDER BY id DESC LIMIT 1
                """,
                (clean_farm, clean_plot),
            ).fetchone()
            rotation_warning = ""
            if prev and prev["frac_code"].lower() == clean_frac.lower() and "bm" not in clean_frac.lower():
                rotation_warning = (
                    f"Resistance Alert: Consecutive {clean_frac} application on '{clean_plot or clean_farm}'. "
                    f"Rotate to a different FRAC/IRAC group next time."
                )

            cur = conn.execute(
                """
                INSERT INTO spray_logs (created_at, farm_name, plot_tag, product_name, frac_code, notes, owner_id)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (created_at, clean_farm, clean_plot, product_name.strip(), clean_frac, notes.strip(), owner_id),
            )
            conn.commit()
            row = conn.execute("SELECT * FROM spray_logs WHERE id = ?", (cur.lastrowid,)).fetchone()
            return {"log": dict(row), "rotation_warning": rotation_warning}


def list_spray_logs(plot_tag: str = "", farm_name: str = "", limit: int = 40) -> list[dict]:
    with _DB_LOCK:
        with _get_connection() as conn:
            clauses, params = [], []
            if plot_tag.strip():
                clauses.append("LOWER(plot_tag) = LOWER(?)")
                params.append(plot_tag.strip())
            if farm_name.strip():
                clauses.append("LOWER(farm_name) = LOWER(?)")
                params.append(farm_name.strip())
            where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
            params.append(limit)
            rows = conn.execute(
                f"SELECT * FROM spray_logs {where} ORDER BY id DESC LIMIT ?",
                tuple(params),
            ).fetchall()
            return [dict(r) for r in rows]


def create_consultation(
    *,
    scan_id: Optional[int] = None,
    farm_name: str = "Default Farm",
    farmer_name: str = "",
    location: str = "",
    crop: str = "",
    disease_name: str = "",
    confidence: float = 0.0,
    severity_percent: float = 0.0,
    question: str = "",
    image_url: str = "",
    heatmap_url: str = "",
    owner_id: Optional[int] = None,
) -> dict:
    created_at = datetime.now(timezone.utc).isoformat()
    with _DB_LOCK:
        with _get_connection() as conn:
            eff_img = (image_url or "").strip()
            eff_hm = (heatmap_url or "").strip()
            if scan_id is not None and (not eff_img or not eff_hm):
                scan_row = conn.execute(
                    "SELECT image_url, heatmap_url FROM scans WHERE id = ?",
                    (scan_id,),
                ).fetchone()
                if scan_row:
                    eff_img = eff_img or (scan_row["image_url"] or "")
                    eff_hm = eff_hm or (scan_row["heatmap_url"] or "")

            cur = conn.execute(
                """
                INSERT INTO consultations (
                    created_at, scan_id, farm_name, farmer_name, location, crop,
                    disease_name, confidence, severity_percent, question, status,
                    image_url, heatmap_url, owner_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'open', ?, ?, ?)
                """,
                (
                    created_at,
                    scan_id,
                    (farm_name or "").strip() or "Default Farm",
                    farmer_name.strip(),
                    location.strip(),
                    crop.strip(),
                    disease_name.strip(),
                    float(confidence or 0.0),
                    float(severity_percent or 0.0),
                    question.strip(),
                    eff_img,
                    eff_hm,
                    owner_id,
                ),
            )
            conn.commit()
            row = conn.execute("SELECT * FROM consultations WHERE id = ?", (cur.lastrowid,)).fetchone()
            return dict(row)


def list_consultations(status: Optional[str] = None, limit: int = 50) -> list[dict]:
    with _DB_LOCK:
        with _get_connection() as conn:
            if status:
                rows = conn.execute(
                    "SELECT * FROM consultations WHERE LOWER(status) = LOWER(?) ORDER BY id DESC LIMIT ?",
                    (status.strip(), limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM consultations ORDER BY id DESC LIMIT ?",
                    (limit,),
                ).fetchall()
            return [dict(r) for r in rows]


def reply_consultation(ticket_id: int, officer_reply: str, status: str = "resolved") -> Optional[dict]:
    resolved_at = datetime.now(timezone.utc).isoformat()
    with _DB_LOCK:
        with _get_connection() as conn:
            cur = conn.execute(
                """
                UPDATE consultations
                SET officer_reply = ?, status = ?, resolved_at = ?
                WHERE id = ?
                """,
                (officer_reply.strip(), status.strip() or "resolved", resolved_at, ticket_id),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
            row = conn.execute("SELECT * FROM consultations WHERE id = ?", (ticket_id,)).fetchone()
            return dict(row) if row else None


def init_db() -> None:
    with _DB_LOCK:
        with _get_connection() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    identifier TEXT NOT NULL UNIQUE,
                    username TEXT DEFAULT '',
                    display_name TEXT DEFAULT '',
                    password_hash TEXT NOT NULL,
                    role TEXT DEFAULT 'farmer',
                    license_id TEXT DEFAULT '',
                    dob TEXT DEFAULT '',
                    qualification TEXT DEFAULT '',
                    issuing_body TEXT DEFAULT '',
                    document_url TEXT DEFAULT '',
                    document_sha256 TEXT DEFAULT '',
                    is_verified INTEGER DEFAULT 0,
                    token_version INTEGER DEFAULT 1
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS agronomist_registry (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    license_id TEXT NOT NULL UNIQUE,
                    dob TEXT NOT NULL,
                    qualification TEXT NOT NULL,
                    issuing_body TEXT NOT NULL,
                    full_name TEXT NOT NULL,
                    is_active INTEGER DEFAULT 1
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS otp_challenges (
                    id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    identifier TEXT NOT NULL,
                    channel TEXT NOT NULL,
                    purpose TEXT NOT NULL,
                    otp_hash TEXT NOT NULL,
                    attempts INTEGER DEFAULT 0,
                    used INTEGER DEFAULT 0
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS audit_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    actor_id INTEGER,
                    actor_identifier TEXT DEFAULT '',
                    target_identifier TEXT DEFAULT '',
                    ip_address TEXT DEFAULT '',
                    detail TEXT DEFAULT ''
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS auth_rate_limits (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    bucket_key TEXT NOT NULL,
                    created_at REAL NOT NULL
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_auth_rate_limits_bucket ON auth_rate_limits (bucket_key, created_at)"
            )
            seeded_officers = [
                ("ICAR-KAR-2021-4092", "1988-05-14", "M.Sc. (Plant Pathology)", "UAS Bengaluru", "Dr. Kavitha Rao"),
                ("KVK-MND-2019-1184", "1985-11-22", "Ph.D. (Agronomy)", "ICAR-KVK Mandya", "Dr. Rajesh Gowda"),
                ("CPCRI-KAS-2020-3310", "1991-03-08", "B.Sc. (Agriculture)", "ICAR-CPCRI Kasaragod", "Arjun Nair"),
            ]
            for lic, dob, qual, body, fname in seeded_officers:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO agronomist_registry
                    (license_id, dob, qualification, issuing_body, full_name, is_active)
                    VALUES (?, ?, ?, ?, ?, 1)
                    """,
                    (lic, dob, qual, body, fname),
                )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS scans (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    class_key TEXT NOT NULL,
                    crop TEXT NOT NULL,
                    disease_name TEXT NOT NULL,
                    cause_type TEXT DEFAULT '',
                    confidence REAL NOT NULL,
                    severity_level TEXT DEFAULT 'Unknown',
                    severity_percent REAL DEFAULT 0.0,
                    latency_ms REAL DEFAULT 0.0,
                    is_ood INTEGER DEFAULT 0,
                    notes TEXT DEFAULT '',
                    plot_tag TEXT DEFAULT '',
                    latitude REAL,
                    longitude REAL,
                    leaf_quality_score REAL DEFAULT 0.0,
                    user_feedback TEXT DEFAULT '',
                    corrected_label TEXT DEFAULT '',
                    farm_name TEXT DEFAULT 'Default Farm',
                    growth_stage TEXT DEFAULT '',
                    image_url TEXT DEFAULT '',
                    heatmap_url TEXT DEFAULT '',
                    owner_id INTEGER
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS farms (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    name TEXT NOT NULL UNIQUE,
                    owner_name TEXT DEFAULT '',
                    location TEXT DEFAULT '',
                    role TEXT DEFAULT 'farmer',
                    area_acres REAL DEFAULT 1.0,
                    owner_id INTEGER
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS spray_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    farm_name TEXT DEFAULT 'Default Farm',
                    plot_tag TEXT DEFAULT '',
                    product_name TEXT NOT NULL,
                    frac_code TEXT NOT NULL,
                    notes TEXT DEFAULT '',
                    owner_id INTEGER
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS consultations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    scan_id INTEGER,
                    farm_name TEXT DEFAULT 'Default Farm',
                    farmer_name TEXT DEFAULT '',
                    location TEXT DEFAULT '',
                    crop TEXT DEFAULT '',
                    disease_name TEXT DEFAULT '',
                    confidence REAL DEFAULT 0.0,
                    severity_percent REAL DEFAULT 0.0,
                    question TEXT DEFAULT '',
                    status TEXT DEFAULT 'open',
                    officer_reply TEXT DEFAULT '',
                    resolved_at TEXT DEFAULT '',
                    image_url TEXT DEFAULT '',
                    heatmap_url TEXT DEFAULT '',
                    owner_id INTEGER
                )
                """
            )
            # Safe forward-migrations for existing databases
            _ensure_column(conn, "scans", "plot_tag", "TEXT DEFAULT ''")
            _ensure_column(conn, "scans", "latitude", "REAL")
            _ensure_column(conn, "scans", "longitude", "REAL")
            _ensure_column(conn, "scans", "leaf_quality_score", "REAL DEFAULT 0.0")
            _ensure_column(conn, "scans", "user_feedback", "TEXT DEFAULT ''")
            _ensure_column(conn, "scans", "corrected_label", "TEXT DEFAULT ''")
            _ensure_column(conn, "scans", "farm_name", "TEXT DEFAULT 'Default Farm'")
            _ensure_column(conn, "scans", "growth_stage", "TEXT DEFAULT ''")
            _ensure_column(conn, "scans", "image_url", "TEXT DEFAULT ''")
            _ensure_column(conn, "scans", "heatmap_url", "TEXT DEFAULT ''")
            _ensure_column(conn, "scans", "owner_id", "INTEGER")
            _ensure_column(conn, "farms", "owner_id", "INTEGER")
            _ensure_column(conn, "spray_logs", "owner_id", "INTEGER")
            _ensure_column(conn, "consultations", "image_url", "TEXT DEFAULT ''")
            _ensure_column(conn, "consultations", "heatmap_url", "TEXT DEFAULT ''")
            _ensure_column(conn, "consultations", "owner_id", "INTEGER")
            _ensure_column(conn, "users", "username", "TEXT DEFAULT ''")
            _ensure_column(conn, "users", "license_id", "TEXT DEFAULT ''")
            _ensure_column(conn, "users", "dob", "TEXT DEFAULT ''")
            _ensure_column(conn, "users", "qualification", "TEXT DEFAULT ''")
            _ensure_column(conn, "users", "issuing_body", "TEXT DEFAULT ''")
            _ensure_column(conn, "users", "document_url", "TEXT DEFAULT ''")
            _ensure_column(conn, "users", "document_sha256", "TEXT DEFAULT ''")
            _ensure_column(conn, "users", "is_verified", "INTEGER DEFAULT 0")
            _ensure_column(conn, "users", "token_version", "INTEGER DEFAULT 1")
            conn.execute(
                """
                CREATE UNIQUE INDEX IF NOT EXISTS idx_users_username_unique
                ON users (LOWER(username))
                WHERE TRIM(COALESCE(username, '')) != ''
                """
            )
            conn.commit()


def record_scan(
    *,
    class_key: str,
    crop: str,
    disease_name: str,
    cause_type: str,
    confidence: float,
    severity_level: str,
    severity_percent: float,
    latency_ms: float,
    is_ood: bool,
    notes: str = "",
    plot_tag: str = "",
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    leaf_quality_score: float = 0.0,
    farm_name: str = "Default Farm",
    growth_stage: str = "",
    image_url: str = "",
    heatmap_url: str = "",
    owner_id: Optional[int] = None,
) -> int:
    created_at = datetime.now(timezone.utc).isoformat()
    clean_plot = (plot_tag or "").strip()
    clean_farm = (farm_name or "").strip() or "Default Farm"
    with _DB_LOCK:
        with _get_connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO scans (
                    created_at, class_key, crop, disease_name, cause_type,
                    confidence, severity_level, severity_percent, latency_ms,
                    is_ood, notes, plot_tag, latitude, longitude, leaf_quality_score,
                    farm_name, growth_stage, image_url, heatmap_url, owner_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    created_at,
                    class_key,
                    crop,
                    disease_name,
                    cause_type,
                    float(confidence),
                    severity_level,
                    float(severity_percent),
                    float(latency_ms),
                    1 if is_ood else 0,
                    notes,
                    clean_plot,
                    float(latitude) if latitude is not None else None,
                    float(longitude) if longitude is not None else None,
                    float(leaf_quality_score or 0.0),
                    clean_farm,
                    (growth_stage or "").strip(),
                    (image_url or "").strip(),
                    (heatmap_url or "").strip(),
                    owner_id,
                ),
            )
            conn.commit()
            return int(cur.lastrowid)


def list_scans(
    limit: int = 50,
    crop: Optional[str] = None,
    plot_tag: Optional[str] = None,
    farm_name: Optional[str] = None,
    owner_id: Optional[int] = None,
) -> list[dict]:
    with _DB_LOCK:
        with _get_connection() as conn:
            clauses = []
            params: list = []
            if crop:
                clauses.append("LOWER(crop) = LOWER(?)")
                params.append(crop)
            if plot_tag:
                clauses.append("LOWER(plot_tag) = LOWER(?)")
                params.append(plot_tag.strip())
            if farm_name:
                clauses.append("LOWER(COALESCE(farm_name, 'Default Farm')) = LOWER(?)")
                params.append(farm_name.strip())
            if owner_id is not None:
                clauses.append("(owner_id = ? OR owner_id IS NULL)")
                params.append(owner_id)

            where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
            params.append(limit)
            rows = conn.execute(
                f"SELECT * FROM scans {where} ORDER BY id DESC LIMIT ?",
                tuple(params),
            ).fetchall()
            return [dict(r) for r in rows]


def get_scan_by_id(scan_id: int) -> Optional[dict]:
    with _DB_LOCK:
        with _get_connection() as conn:
            row = conn.execute("SELECT * FROM scans WHERE id = ?", (scan_id,)).fetchone()
            return dict(row) if row else None


def update_scan_notes(scan_id: int, notes: str) -> Optional[dict]:
    with _DB_LOCK:
        with _get_connection() as conn:
            cur = conn.execute(
                "UPDATE scans SET notes = ? WHERE id = ?",
                (notes, scan_id),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
            row = conn.execute("SELECT * FROM scans WHERE id = ?", (scan_id,)).fetchone()
            return dict(row) if row else None


def update_scan_feedback(
    scan_id: int, user_feedback: str, corrected_label: str = ""
) -> Optional[dict]:
    clean_fb = (user_feedback or "").strip().lower()
    clean_corr = (corrected_label or "").strip()
    with _DB_LOCK:
        with _get_connection() as conn:
            cur = conn.execute(
                "UPDATE scans SET user_feedback = ?, corrected_label = ? WHERE id = ?",
                (clean_fb, clean_corr, scan_id),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
            row = conn.execute("SELECT * FROM scans WHERE id = ?", (scan_id,)).fetchone()
            return dict(row) if row else None


def delete_scan(scan_id: int) -> bool:
    with _DB_LOCK:
        with _get_connection() as conn:
            cur = conn.execute("DELETE FROM scans WHERE id = ?", (scan_id,))
            conn.commit()
            return cur.rowcount > 0


def export_feedback_records(limit: int = 500) -> list[dict]:
    with _DB_LOCK:
        with _get_connection() as conn:
            rows = conn.execute(
                """
                SELECT id, created_at, class_key, crop, disease_name, confidence,
                       severity_percent, user_feedback, corrected_label, farm_name,
                       plot_tag, image_url
                FROM scans
                WHERE TRIM(COALESCE(user_feedback, '')) != ''
                   OR TRIM(COALESCE(corrected_label, '')) != ''
                ORDER BY id DESC LIMIT ?
                """,
                (limit,),
            ).fetchall()
            return [dict(r) for r in rows]


def _compute_trend(first_sev: float, latest_sev: float, count: int) -> tuple[float, str]:
    delta = round(latest_sev - first_sev, 1)
    if count < 2:
        return 0.0, "baseline"
    if delta <= -3.0:
        return delta, "improving"
    if delta >= 3.0:
        return delta, "worsening"
    return delta, "stable"


def list_plots() -> list[dict]:
    with _DB_LOCK:
        with _get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM scans
                WHERE is_ood = 0 AND TRIM(COALESCE(plot_tag, '')) != ''
                ORDER BY id ASC
                """
            ).fetchall()

    grouped: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        grouped[r["plot_tag"].strip()].append(dict(r))

    plots = []
    for tag, entries in grouped.items():
        first = entries[0]
        latest = entries[-1]
        delta, trend = _compute_trend(
            float(first.get("severity_percent") or 0.0),
            float(latest.get("severity_percent") or 0.0),
            len(entries),
        )
        plots.append(
            {
                "plot_tag": tag,
                "scan_count": len(entries),
                "latest_crop": latest["crop"],
                "latest_disease": latest["disease_name"],
                "first_severity_percent": round(float(first.get("severity_percent") or 0.0), 1),
                "latest_severity_percent": round(float(latest.get("severity_percent") or 0.0), 1),
                "severity_delta": delta,
                "trend": trend,
                "last_scan_at": latest["created_at"],
            }
        )

    plots.sort(key=lambda item: item["last_scan_at"], reverse=True)
    return plots


def get_plot_timeline(plot_tag: str) -> dict:
    clean_tag = (plot_tag or "").strip()
    with _DB_LOCK:
        with _get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM scans
                WHERE is_ood = 0 AND LOWER(TRIM(COALESCE(plot_tag, ''))) = LOWER(?)
                ORDER BY id ASC
                """,
                (clean_tag,),
            ).fetchall()

    scans = [dict(r) for r in rows]
    if not scans:
        return {
            "plot_tag": clean_tag,
            "scans": [],
            "scan_count": 0,
            "first_severity_percent": 0.0,
            "latest_severity_percent": 0.0,
            "severity_delta": 0.0,
            "trend": "none",
        }

    first_sev = round(float(scans[0].get("severity_percent") or 0.0), 1)
    latest_sev = round(float(scans[-1].get("severity_percent") or 0.0), 1)
    delta, trend = _compute_trend(first_sev, latest_sev, len(scans))

    return {
        "plot_tag": clean_tag,
        "scans": scans,
        "scan_count": len(scans),
        "first_severity_percent": first_sev,
        "latest_severity_percent": latest_sev,
        "severity_delta": delta,
        "trend": trend,
    }


def get_radar_clusters() -> dict:
    """Aggregate geo-tagged scans into ~1km cells for the regional outbreak radar."""
    with _DB_LOCK:
        with _get_connection() as conn:
            rows = conn.execute(
                """
                SELECT id, created_at, class_key, crop, disease_name, severity_level,
                       severity_percent, confidence, plot_tag, latitude, longitude
                FROM scans
                WHERE is_ood = 0 AND latitude IS NOT NULL AND longitude IS NOT NULL
                ORDER BY id DESC
                LIMIT 250
                """
            ).fetchall()

    points = [dict(r) for r in rows]
    cells: dict[tuple[float, float], list[dict]] = defaultdict(list)
    for p in points:
        cell_key = (round(float(p["latitude"]), 2), round(float(p["longitude"]), 2))
        cells[cell_key].append(p)

    clusters = []
    for (clat, clon), group in cells.items():
        diseased = [g for g in group if "healthy" not in (g.get("class_key") or "").lower()]
        disease_counts = Counter(g["disease_name"] for g in (diseased or group))
        top_disease, _ = disease_counts.most_common(1)[0]
        avg_sev = round(
            sum(float(g.get("severity_percent") or 0.0) for g in group) / len(group), 1
        )
        if avg_sev >= 35 or len(diseased) >= 3:
            alert_level = "high"
        elif diseased:
            alert_level = "moderate"
        else:
            alert_level = "healthy"

        clusters.append(
            {
                "lat": clat,
                "lon": clon,
                "total_scans": len(group),
                "diseased_scans": len(diseased),
                "avg_severity": avg_sev,
                "top_disease": top_disease,
                "crops": sorted({g["crop"] for g in group}),
                "alert_level": alert_level,
                "latest_at": group[0]["created_at"],
            }
        )

    clusters.sort(key=lambda c: (c["diseased_scans"], c["avg_severity"]), reverse=True)
    return {
        "total_geotagged": len(points),
        "cluster_count": len(clusters),
        "clusters": clusters,
        "points": points[:80],
    }


def get_analytics_summary() -> dict:
    with _DB_LOCK:
        with _get_connection() as conn:
            total = conn.execute("SELECT COUNT(*) FROM scans WHERE is_ood = 0").fetchone()[0]
            avg_conf_row = conn.execute(
                "SELECT AVG(confidence), AVG(latency_ms) FROM scans WHERE is_ood = 0"
            ).fetchone()
            severe_count = conn.execute(
                "SELECT COUNT(*) FROM scans WHERE is_ood = 0 AND severity_percent > 40"
            ).fetchone()[0]
            geotagged_count = conn.execute(
                "SELECT COUNT(*) FROM scans WHERE is_ood = 0 AND latitude IS NOT NULL AND longitude IS NOT NULL"
            ).fetchone()[0]
            plots_count = conn.execute(
                "SELECT COUNT(DISTINCT TRIM(plot_tag)) FROM scans WHERE is_ood = 0 AND TRIM(COALESCE(plot_tag, '')) != ''"
            ).fetchone()[0]
            feedback_total = conn.execute(
                "SELECT COUNT(*) FROM scans WHERE is_ood = 0 AND TRIM(COALESCE(user_feedback, '')) != ''"
            ).fetchone()[0]
            accurate_count = conn.execute(
                "SELECT COUNT(*) FROM scans WHERE is_ood = 0 AND LOWER(TRIM(COALESCE(user_feedback, ''))) = 'accurate'"
            ).fetchone()[0]
            top_diseases = conn.execute(
                """
                SELECT class_key, disease_name, COUNT(*) AS count
                FROM scans
                WHERE is_ood = 0
                GROUP BY class_key, disease_name
                ORDER BY count DESC
                LIMIT 5
                """
            ).fetchall()
            by_crop = conn.execute(
                """
                SELECT crop, COUNT(*) AS count
                FROM scans
                WHERE is_ood = 0
                GROUP BY crop
                ORDER BY count DESC
                LIMIT 6
                """
            ).fetchall()

    return {
        "total_scans": int(total),
        "avg_confidence": round(float(avg_conf_row[0] or 0.0), 2),
        "avg_latency_ms": round(float(avg_conf_row[1] or 0.0), 2),
        "severe_cases": int(severe_count),
        "geotagged_scans": int(geotagged_count),
        "tracked_plots": int(plots_count),
        "feedback_total": int(feedback_total),
        "confirmed_accurate": int(accurate_count),
        "top_diseases": [dict(r) for r in top_diseases],
        "by_crop": [dict(r) for r in by_crop],
    }


init_db()
