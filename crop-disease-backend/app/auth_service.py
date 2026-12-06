import base64
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import json
import logging
import os
from pathlib import Path
import re
import secrets
import smtplib
from email.message import EmailMessage
import threading
import time
from typing import Optional
import uuid

from fastapi import Header, HTTPException, Request, Response
import httpx

from app.database import (
    clear_rate_limit_bucket,
    count_rate_limit_hits,
    record_rate_limit_hit,
)

logger = logging.getLogger("cropcare.auth")

def _load_dotenv_file() -> None:
    env_path = Path(__file__).resolve().parents[1] / ".env"
    if not env_path.exists():
        return
    try:
        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = val
    except Exception as exc:
        logger.warning("Failed parsing .env file: %s", exc)


_load_dotenv_file()

AUTH_SECRET_FILE = Path(__file__).resolve().parents[1] / "data" / ".auth_secret"


def _resolve_auth_secret() -> str:
    env_secret = os.getenv("AUTH_SECRET_KEY", "").strip()
    if env_secret:
        return env_secret
    try:
        AUTH_SECRET_FILE.parent.mkdir(parents=True, exist_ok=True)
        if AUTH_SECRET_FILE.is_file():
            existing = AUTH_SECRET_FILE.read_text(encoding="utf-8").strip()
            if len(existing) >= 32:
                return existing
        generated = secrets.token_hex(32)
        AUTH_SECRET_FILE.write_text(generated, encoding="utf-8")
        return generated
    except OSError:
        return secrets.token_hex(32)


AUTH_SECRET_KEY = _resolve_auth_secret()
TOKEN_TTL_SECONDS = int(os.getenv("AUTH_TOKEN_TTL_SECONDS", "86400"))  # 24 hours default


def _b64u_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64u_decode(text: str) -> bytes:
    padding = "=" * ((4 - len(text) % 4) % 4)
    return base64.urlsafe_b64decode(text + padding)


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        120_000,
    ).hex()
    return f"pbkdf2_sha256${salt}${dk}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        scheme, salt, expected = stored_hash.split("$", 2)
        if scheme != "pbkdf2_sha256":
            return False
        actual = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            120_000,
        ).hex()
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


def create_access_token(user: dict) -> str:
    header = _b64u_encode(
        json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode("utf-8")
    )
    now = int(time.time())
    payload_dict = {
        "sub": str(user["id"]),
        "identifier": user["identifier"],
        "username": user.get("username", ""),
        "display_name": user["display_name"],
        "role": user["role"],
        "license_id": user.get("license_id", ""),
        "qualification": user.get("qualification", ""),
        "issuing_body": user.get("issuing_body", ""),
        "document_url": user.get("document_url", ""),
        "is_verified": bool(user.get("is_verified", False)),
        "token_version": int(user.get("token_version", 1)),
        "iat": now,
        "exp": now + TOKEN_TTL_SECONDS,
    }
    payload = _b64u_encode(
        json.dumps(payload_dict, separators=(",", ":")).encode("utf-8")
    )
    signing_input = f"{header}.{payload}".encode("ascii")
    sig = hmac.new(
        AUTH_SECRET_KEY.encode("utf-8"), signing_input, hashlib.sha256
    ).digest()
    return f"{header}.{payload}.{_b64u_encode(sig)}"


def decode_access_token(token: str) -> Optional[dict]:
    try:
        parts = token.strip().split(".")
        if len(parts) != 3:
            return None
        header_b64, payload_b64, sig_b64 = parts
        signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
        expected_sig = hmac.new(
            AUTH_SECRET_KEY.encode("utf-8"), signing_input, hashlib.sha256
        ).digest()
        actual_sig = _b64u_decode(sig_b64)
        if not hmac.compare_digest(expected_sig, actual_sig):
            return None
        payload = json.loads(_b64u_decode(payload_b64).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        return {
            "id": int(payload["sub"]),
            "identifier": payload["identifier"],
            "username": payload.get("username", ""),
            "display_name": payload.get("display_name", ""),
            "role": payload.get("role", "farmer"),
            "license_id": payload.get("license_id", ""),
            "qualification": payload.get("qualification", ""),
            "issuing_body": payload.get("issuing_body", ""),
            "document_url": payload.get("document_url", ""),
            "is_verified": bool(payload.get("is_verified", False)),
            "token_version": int(payload.get("token_version", 1)),
        }
    except Exception:
        return None


SESSION_COOKIE_NAME = "cropcare_session"
CSRF_COOKIE_NAME = "cropcare_csrf"


def is_production_mode() -> bool:
    return os.getenv("ENVIRONMENT", "development").strip().lower() == "production"


def is_strict_auth_required() -> bool:
    default_flag = "1" if is_production_mode() else "0"
    return os.getenv("REQUIRE_AUTH", default_flag).strip() == "1"


def get_client_ip(request: Optional[Request]) -> str:
    if request is None:
        return "unknown"
    if os.getenv("TRUST_PROXY_HEADERS", "0").strip() == "1":
        xff = request.headers.get("X-Forwarded-For", "")
        if xff:
            first_ip = xff.split(",")[0].strip()
            if first_ip:
                return first_ip
    return request.client.host if request.client else "unknown"


def set_auth_cookies(response: Response, access_token: str, request: Optional[Request] = None) -> None:
    is_https = (request is not None and request.url.scheme == "https") or is_production_mode()
    csrf_token = secrets.token_urlsafe(24)
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=access_token,
        httponly=True,
        samesite="lax",
        secure=is_https,
        max_age=TOKEN_TTL_SECONDS,
        path="/",
    )
    response.set_cookie(
        key=CSRF_COOKIE_NAME,
        value=csrf_token,
        httponly=False,
        samesite="lax",
        secure=is_https,
        max_age=TOKEN_TTL_SECONDS,
        path="/",
    )


def clear_auth_cookies(response: Response) -> None:
    response.delete_cookie(key=SESSION_COOKIE_NAME, path="/")
    response.delete_cookie(key=CSRF_COOKIE_NAME, path="/")


def extract_bearer_token(authorization: Optional[str]) -> Optional[str]:
    if not authorization:
        return None
    parts = authorization.strip().split(None, 1)
    if len(parts) == 2 and parts[0].lower() == "bearer":
        return parts[1].strip()
    return None


def _extract_token_with_csrf(
    request: Request,
    authorization: Optional[str],
) -> Optional[str]:
    bearer = extract_bearer_token(authorization)
    if bearer:
        return bearer
    cookie_token = (request.cookies.get(SESSION_COOKIE_NAME) or "").strip()
    if not cookie_token:
        return None
    if request.method in ("POST", "PUT", "PATCH", "DELETE"):
        csrf_cookie = request.cookies.get(CSRF_COOKIE_NAME) or ""
        csrf_header = request.headers.get("X-CSRF-Token") or ""
        if not csrf_cookie or not csrf_header or not hmac.compare_digest(csrf_cookie, csrf_header):
            raise HTTPException(status_code=403, detail="Invalid or missing CSRF token.")
    return cookie_token


def get_optional_user(
    request: Request,
    authorization: Optional[str] = Header(default=None),
) -> Optional[dict]:
    token = _extract_token_with_csrf(request, authorization)
    if not token:
        return None
    user = decode_access_token(token)
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid or expired access token.")
    live = USER_HASH_TABLE.get(user.get("identifier", ""))
    if live is None:
        raise HTTPException(status_code=401, detail="Account session is no longer active.")
    if int(live.get("token_version", 1)) != int(user.get("token_version", 1)):
        raise HTTPException(status_code=401, detail="Session invalidated after sign-out or password change.")
    return live


def require_user(
    request: Request,
    authorization: Optional[str] = Header(default=None),
) -> dict:
    user = get_optional_user(request, authorization)
    if user is None:
        raise HTTPException(status_code=401, detail="Authentication token required.")
    return user


def require_auth_in_strict_mode(
    request: Request,
    authorization: Optional[str] = Header(default=None),
) -> Optional[dict]:
    user = get_optional_user(request, authorization)
    if user is None and is_strict_auth_required():
        raise HTTPException(status_code=401, detail="Authentication is required in strict mode.")
    return user


def enforce_agronomist_if_authenticated(
    request: Request,
    authorization: Optional[str] = Header(default=None),
) -> Optional[dict]:
    """
    Preserve unauthenticated local single-grower mode when REQUIRE_AUTH=0, while
    enforcing Admin-confirmed Agronomist RBAC whenever authenticated or in strict mode.
    """
    user = get_optional_user(request, authorization)
    if user is None:
        if is_strict_auth_required():
            raise HTTPException(status_code=401, detail="Verified Agronomist authentication required.")
        return None
    latest = USER_HASH_TABLE.get(user.get("identifier", ""))
    if latest is None or latest.get("role") != "agronomist" or not bool(latest.get("is_verified", False)):
        raise HTTPException(
            status_code=403,
            detail="Verified Agronomist role (confirmed by Admin) is required to perform this action.",
        )
    return latest


def require_admin(
    request: Request,
    authorization: Optional[str] = Header(default=None),
) -> dict:
    """Strictly allow only authenticated users with role == 'admin'."""
    user = require_user(request, authorization)
    if user.get("role") != "admin":
        raise HTTPException(
            status_code=403,
            detail="Admin role required. This action is strictly limited to Agronomist verification.",
        )
    return user


_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_E164_PHONE_RE = re.compile(r"^\+[1-9]\d{7,14}$")
_USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,30}$")


def normalize_phone_number(raw: str) -> Optional[str]:
    """
    Normalize mobile phone inputs into strict E.164 format (e.g. +919876543210).
    Supports explicit +<country><digits> (8-15 digits) as well as 10-digit / 0-prefixed /
    91-prefixed Indian mobile numbers. Returns None if not a valid mobile number.
    """
    cleaned = re.sub(r"[\s\-().]+", "", (raw or "").strip())
    if not cleaned:
        return None
    if cleaned.startswith("00"):
        cleaned = "+" + cleaned[2:]
    if cleaned.startswith("+"):
        return cleaned if _E164_PHONE_RE.match(cleaned) else None
    if not cleaned.isdigit():
        return None
    if len(cleaned) == 10 and cleaned[0] in "6789":
        return f"+91{cleaned}"
    if len(cleaned) == 11 and cleaned.startswith("0") and cleaned[1] in "6789":
        return f"+91{cleaned[1:]}"
    if len(cleaned) == 12 and cleaned.startswith("91") and cleaned[2] in "6789":
        return f"+{cleaned}"
    return None


def validate_username(username: str) -> str:
    clean = (username or "").strip()
    if not _USERNAME_RE.match(clean):
        raise HTTPException(
            status_code=400,
            detail="Username must be 3–30 alphanumeric characters and may contain only '_' as special character.",
        )
    return clean.lower()


def validate_password_strength(password: str) -> None:
    pw = password or ""
    if len(pw) < 8 or len(pw) > 128:
        raise HTTPException(
            status_code=400,
            detail="Password must be between 8 and 128 characters.",
        )
    if not any(ch.isalpha() for ch in pw) or not any(ch.isdigit() for ch in pw):
        raise HTTPException(
            status_code=400,
            detail="Password must include at least one letter and one number.",
        )


_AUTH_RATE_LOCK = threading.RLock()
_LOGIN_FAILURES: dict[str, list[float]] = {}
_OTP_REQUESTS: dict[str, list[float]] = {}
LOGIN_MAX_FAILURES = int(os.getenv("AUTH_LOGIN_MAX_FAILURES", "5"))
LOGIN_WINDOW_SECONDS = 300
OTP_MAX_REQUESTS = int(os.getenv("AUTH_OTP_MAX_REQUESTS", "5"))
OTP_IP_MAX_REQUESTS = int(os.getenv("AUTH_OTP_IP_MAX_REQUESTS", "30"))
OTP_WINDOW_SECONDS = 600


def _prune_and_check(store: dict[str, list[float]], key: str, window_sec: int, limit: int) -> bool:
    now = time.time()
    recent = [ts for ts in store.get(key, []) if now - ts <= window_sec]
    store[key] = recent
    return len(recent) >= limit


def check_login_rate_limit(login_key: str, client_ip: str) -> None:
    now = time.time()
    with _AUTH_RATE_LOCK:
        for bucket_key in (f"login_k:{login_key.strip().lower()}", f"login_ip:{client_ip}"):
            if count_rate_limit_hits(bucket_key, LOGIN_WINDOW_SECONDS, now) >= LOGIN_MAX_FAILURES:
                raise HTTPException(
                    status_code=429,
                    detail="Too many failed sign-in attempts. Please wait a few minutes and try again.",
                )


def record_login_failure(login_key: str, client_ip: str) -> None:
    now = time.time()
    with _AUTH_RATE_LOCK:
        for bucket_key in (f"login_k:{login_key.strip().lower()}", f"login_ip:{client_ip}"):
            record_rate_limit_hit(bucket_key, now)


def clear_login_failures(login_key: str, client_ip: str) -> None:
    with _AUTH_RATE_LOCK:
        clear_rate_limit_bucket(f"login_k:{login_key.strip().lower()}")
        clear_rate_limit_bucket(f"login_ip:{client_ip}")


def check_otp_rate_limit(identifier: str, client_ip: str) -> None:
    now = time.time()
    email_key = f"otp_e:{identifier.strip().lower()}"
    ip_key = f"otp_ip:{client_ip}"
    with _AUTH_RATE_LOCK:
        if count_rate_limit_hits(email_key, OTP_WINDOW_SECONDS, now) >= OTP_MAX_REQUESTS:
            raise HTTPException(
                status_code=429,
                detail="Too many OTP requests for this email. Please wait before requesting another code.",
            )
        if count_rate_limit_hits(ip_key, OTP_WINDOW_SECONDS, now) >= OTP_IP_MAX_REQUESTS:
            raise HTTPException(
                status_code=429,
                detail="Too many OTP requests from this network. Please wait before retrying.",
            )
        record_rate_limit_hit(email_key, now)
        record_rate_limit_hit(ip_key, now)


def create_otp_stage_token(email: str, purpose: str, ttl_seconds: int = 900) -> str:
    now = int(time.time())
    payload_dict = {
        "email": email.strip().lower(),
        "purpose": purpose.strip().lower(),
        "iat": now,
        "exp": now + ttl_seconds,
    }
    payload = _b64u_encode(json.dumps(payload_dict, separators=(",", ":")).encode("utf-8"))
    sig = hmac.new(AUTH_SECRET_KEY.encode("utf-8"), payload.encode("ascii"), hashlib.sha256).digest()
    return f"{payload}.{_b64u_encode(sig)}"


def verify_otp_stage_token(token: str, expected_email: str, expected_purpose: str) -> bool:
    try:
        payload_b64, sig_b64 = (token or "").strip().split(".", 1)
        expected_sig = hmac.new(
            AUTH_SECRET_KEY.encode("utf-8"), payload_b64.encode("ascii"), hashlib.sha256
        ).digest()
        if not hmac.compare_digest(expected_sig, _b64u_decode(sig_b64)):
            return False
        data = json.loads(_b64u_decode(payload_b64).decode("utf-8"))
        if int(data.get("exp", 0)) < int(time.time()):
            return False
        return (
            data.get("email") == expected_email.strip().lower()
            and data.get("purpose") == expected_purpose.strip().lower()
        )
    except Exception:
        return False


class UserHashTable:
    """
    Thread-safe chained-bucket hash table maintaining non-secret user profile records
    indexed by normalized email and username. Never stores password or password_hash.
    """

    def __init__(self, initial_capacity: int = 64) -> None:
        self._lock = threading.RLock()
        self._capacity = max(16, initial_capacity)
        self._buckets: list[list[tuple[str, dict]]] = [[] for _ in range(self._capacity)]
        self._count = 0

    @staticmethod
    def _hash_key(key: str, capacity: int) -> int:
        digest = hashlib.sha256(key.strip().lower().encode("utf-8")).digest()
        return int.from_bytes(digest[:8], "big") % capacity

    @staticmethod
    def _sanitize_profile(user: dict) -> dict:
        sanitized = {
            k: v
            for k, v in user.items()
            if k not in ("password", "password_hash", "dob")
        }
        if "is_verified" in sanitized:
            sanitized["is_verified"] = bool(sanitized["is_verified"])
        return sanitized

    def _resize_if_needed(self) -> None:
        if (self._count + 1) / self._capacity <= 0.75:
            return
        new_cap = self._capacity * 2
        new_buckets: list[list[tuple[str, dict]]] = [[] for _ in range(new_cap)]
        for bucket in self._buckets:
            for k, val in bucket:
                idx = self._hash_key(k, new_cap)
                new_buckets[idx].append((k, val))
        self._capacity = new_cap
        self._buckets = new_buckets

    def _put_raw(self, key: str, profile: dict) -> None:
        clean_key = (key or "").strip().lower()
        if not clean_key:
            return
        self._resize_if_needed()
        idx = self._hash_key(clean_key, self._capacity)
        bucket = self._buckets[idx]
        for i, (existing_k, _) in enumerate(bucket):
            if existing_k == clean_key:
                bucket[i] = (clean_key, profile)
                return
        bucket.append((clean_key, profile))
        self._count += 1

    def _delete_raw(self, key: str) -> None:
        clean_key = (key or "").strip().lower()
        if not clean_key:
            return
        idx = self._hash_key(clean_key, self._capacity)
        bucket = self._buckets[idx]
        for i, (existing_k, _) in enumerate(bucket):
            if existing_k == clean_key:
                bucket.pop(i)
                self._count = max(0, self._count - 1)
                return

    def remove_user(self, user: dict) -> None:
        with self._lock:
            if user.get("identifier"):
                self._delete_raw(str(user["identifier"]))
            if user.get("username"):
                self._delete_raw(str(user["username"]))

    def upsert_user(self, user: dict) -> None:
        profile = self._sanitize_profile(user)
        with self._lock:
            if profile.get("identifier"):
                self._put_raw(str(profile["identifier"]), profile)
            if profile.get("username"):
                self._put_raw(str(profile["username"]), profile)

    def get(self, key: str) -> Optional[dict]:
        clean_key = (key or "").strip().lower()
        if not clean_key:
            return None
        with self._lock:
            idx = self._hash_key(clean_key, self._capacity)
            for existing_k, val in self._buckets[idx]:
                if existing_k == clean_key:
                    return dict(val)
            return None

    def hydrate(self, users: list[dict]) -> None:
        with self._lock:
            self._buckets = [[] for _ in range(self._capacity)]
            self._count = 0
            for u in users:
                self.upsert_user(u)

    def stats(self) -> dict:
        with self._lock:
            return {
                "entries": self._count,
                "capacity": self._capacity,
                "stores_passwords": False,
            }


USER_HASH_TABLE = UserHashTable()


def verify_and_save_expert_document(
    file_bytes: bytes,
    filename: str,
    content_type: str,
    credentials_dir: Path,
) -> tuple[str, str]:
    """
    Validate magic bytes (PDF / JPEG / PNG) and size <= 5 MB for Agriculture Field Expert
    qualification proof documents before persisting under static/credentials/.
    """
    if not file_bytes:
        raise HTTPException(status_code=400, detail="Uploaded credential document is empty.")
    if len(file_bytes) > 5 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Credential document exceeds 5 MB limit.")

    allowed_mime = {"application/pdf", "image/jpeg", "image/png"}
    clean_mime = (content_type or "").lower()
    if clean_mime not in allowed_mime:
        raise HTTPException(
            status_code=415,
            detail="Upload credential proof in PDF, JPG, or PNG format.",
        )

    is_pdf = file_bytes.startswith(b"%PDF") and clean_mime == "application/pdf"
    is_jpg = file_bytes.startswith(b"\xff\xd8\xff") and clean_mime == "image/jpeg"
    is_png = file_bytes.startswith(b"\x89PNG\r\n\x1a\n") and clean_mime == "image/png"
    if not (is_pdf or is_jpg or is_png):
        raise HTTPException(
            status_code=400,
            detail="Invalid credential document signature; must match declared PDF, JPG, or PNG format.",
        )

    if is_pdf:
        if re.search(rb"/(JavaScript|JS|Launch|EmbeddedFile|OpenAction)\b", file_bytes):
            raise HTTPException(
                status_code=400,
                detail="Credential PDF contains disallowed embedded scripts or attachments.",
            )
        persist_bytes = file_bytes
        ext = ".pdf"
    else:
        from io import BytesIO
        from PIL import Image, ImageOps, UnidentifiedImageError

        try:
            Image.MAX_IMAGE_PIXELS = 25_000_000
            probe = Image.open(BytesIO(file_bytes))
            probe.verify()
            opened = ImageOps.exif_transpose(Image.open(BytesIO(file_bytes))).convert("RGB")
            clean_img = Image.new("RGB", opened.size)
            clean_img.paste(opened)
            clean_img.thumbnail((2048, 2048))
            buf = BytesIO()
            clean_img.save(buf, format="JPEG", quality=90, exif=b"")
            persist_bytes = buf.getvalue()
        except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
            raise HTTPException(
                status_code=400,
                detail="Uploaded credential image is corrupt or exceeds pixel limits.",
            )
        ext = ".jpg"

    credentials_dir.mkdir(parents=True, exist_ok=True)
    safe_name = f"cred_{uuid.uuid4().hex[:12]}{ext}"
    (credentials_dir / safe_name).write_bytes(persist_bytes)
    sha = hashlib.sha256(persist_bytes).hexdigest()
    return safe_name, sha


def detect_and_normalize_identifier(identifier: str, channel: str = "auto") -> tuple[str, str]:
    raw = (identifier or "").strip()
    req_chan = (channel or "auto").strip().lower()
    if req_chan == "sms":
        raise HTTPException(
            status_code=400,
            detail="SMS OTP is disabled. Use WhatsApp OTP for mobile numbers or Email OTP.",
        )
    if req_chan not in ("auto", "email", "whatsapp"):
        raise HTTPException(
            status_code=400,
            detail="Unsupported OTP channel. Only Email and WhatsApp OTP are supported (SMS is disabled).",
        )

    if req_chan == "email" or (req_chan == "auto" and "@" in raw):
        if not _EMAIL_RE.match(raw):
            msg = (
                "Enter a valid email address."
                if req_chan == "email"
                else "Enter a valid email address or mobile number (+919876543210)."
            )
            raise HTTPException(status_code=400, detail=msg)
        return raw.lower(), "email"

    phone = normalize_phone_number(raw)
    if not phone:
        msg = (
            "Enter a valid mobile number (e.g. +919876543210 or 10-digit number) for WhatsApp OTP."
            if req_chan == "whatsapp"
            else "Enter a valid email address or mobile number (e.g. +919876543210)."
        )
        raise HTTPException(status_code=400, detail=msg)
    return phone, "whatsapp"


def mask_contact(identifier: str, channel: str = "email") -> str:
    if "@" in identifier:
        local, dom = identifier.split("@", 1)
        head = local[:2] if len(local) >= 2 else local[:1]
        return f"{head}***@{dom}"
    if identifier.startswith("+") and len(identifier) >= 6:
        stars = "*" * max(3, len(identifier) - 7)
        return f"{identifier[:3]}{stars}{identifier[-4:]}"
    return "****"


def generate_otp_code() -> str:
    return f"{secrets.randbelow(900000) + 100000}"


def hash_otp(challenge_id: str, otp_code: str) -> str:
    msg = f"{challenge_id.strip()}:{otp_code.strip()}".encode("utf-8")
    return hmac.new(AUTH_SECRET_KEY.encode("utf-8"), msg, hashlib.sha256).hexdigest()


def otp_expiry_iso(ttl_minutes: int = 5) -> str:
    return (datetime.now(timezone.utc) + timedelta(minutes=ttl_minutes)).isoformat()


def _deliver_whatsapp_otp(phone_e164: str, otp_code: str, purpose: str) -> dict:
    """
    Dispatches a 6-digit OTP strictly via WhatsApp (Meta WhatsApp Cloud API,
    Twilio WhatsApp, or Whapi.Cloud). SMS is intentionally not supported.
    """
    message_text = (
        f"Your CropCare AI verification OTP ({purpose}) is: {otp_code}\n\n"
        f"Valid for 5 minutes. Do not share this code with anyone."
    )

    wa_phone_id = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "").strip()
    wa_token = os.getenv("WHATSAPP_ACCESS_TOKEN", "").strip()
    if wa_phone_id and wa_token:
        api_version = os.getenv("WHATSAPP_API_VERSION", "v21.0").strip() or "v21.0"
        template_name = os.getenv("WHATSAPP_TEMPLATE_NAME", "").strip()
        template_lang = os.getenv("WHATSAPP_TEMPLATE_LANG", "en_US").strip() or "en_US"
        include_copy_btn = os.getenv("WHATSAPP_TEMPLATE_COPY_BUTTON", "false").strip().lower() in (
            "1",
            "true",
            "yes",
        )
        to_digits = phone_e164.lstrip("+")

        if template_name:
            components = [
                {
                    "type": "body",
                    "parameters": [{"type": "text", "text": otp_code}],
                }
            ]
            if include_copy_btn:
                components.append(
                    {
                        "type": "button",
                        "sub_type": "url",
                        "index": "0",
                        "parameters": [{"type": "text", "text": otp_code}],
                    }
                )
            payload = {
                "messaging_product": "whatsapp",
                "recipient_type": "individual",
                "to": to_digits,
                "type": "template",
                "template": {
                    "name": template_name,
                    "language": {"code": template_lang},
                    "components": components,
                },
            }
        else:
            payload = {
                "messaging_product": "whatsapp",
                "recipient_type": "individual",
                "to": to_digits,
                "type": "text",
                "text": {"preview_url": False, "body": message_text},
            }

        try:
            resp = httpx.post(
                f"https://graph.facebook.com/{api_version}/{wa_phone_id}/messages",
                headers={
                    "Authorization": f"Bearer {wa_token}",
                    "Content-Type": "application/json",
                },
                json=payload,
                timeout=12.0,
            )
            if resp.status_code >= 400:
                raise RuntimeError(f"HTTP {resp.status_code}: {resp.text[:250]}")
            logger.info(
                "OTP dispatched via Meta WhatsApp Cloud API to %s",
                mask_contact(phone_e164, "whatsapp"),
            )
            return {"delivery_mode": "whatsapp_meta"}
        except Exception as exc:
            logger.error("Meta WhatsApp OTP delivery failed: %s", exc)
            raise HTTPException(
                status_code=502,
                detail=(
                    f"Meta WhatsApp delivery failed ({exc}). "
                    "Check WHATSAPP_PHONE_NUMBER_ID, WHATSAPP_ACCESS_TOKEN, and template/recipient settings."
                ),
            )

    tw_sid = os.getenv("TWILIO_ACCOUNT_SID", "").strip()
    tw_token = os.getenv("TWILIO_AUTH_TOKEN", "").strip()
    tw_from = os.getenv("TWILIO_WHATSAPP_FROM", "").strip()
    if tw_sid and tw_token and tw_from:
        from_wa = tw_from if tw_from.startswith("whatsapp:") else f"whatsapp:{tw_from}"
        to_wa = phone_e164 if phone_e164.startswith("whatsapp:") else f"whatsapp:{phone_e164}"
        try:
            resp = httpx.post(
                f"https://api.twilio.com/2010-04-01/Accounts/{tw_sid}/Messages.json",
                auth=(tw_sid, tw_token),
                data={"From": from_wa, "To": to_wa, "Body": message_text},
                timeout=12.0,
            )
            if resp.status_code >= 400:
                raise RuntimeError(f"HTTP {resp.status_code}: {resp.text[:250]}")
            logger.info(
                "OTP dispatched via Twilio WhatsApp to %s",
                mask_contact(phone_e164, "whatsapp"),
            )
            return {"delivery_mode": "whatsapp_twilio"}
        except Exception as exc:
            logger.error("Twilio WhatsApp OTP delivery failed: %s", exc)
            raise HTTPException(
                status_code=502,
                detail=(
                    f"Twilio WhatsApp delivery failed ({exc}). "
                    "Check TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_WHATSAPP_FROM, and sandbox join."
                ),
            )

    raw_whapi_token = os.getenv("WHAPI_API_TOKEN", "").strip().strip('"').strip("'")
    whapi_token = re.sub(r"^Bearer\s+", "", raw_whapi_token, flags=re.IGNORECASE).strip()
    if whapi_token:
        whapi_base = (os.getenv("WHAPI_BASE_URL", "https://gate.whapi.cloud").strip() or "https://gate.whapi.cloud").rstrip("/")
        to_digits = phone_e164.lstrip("+")
        try:
            resp = httpx.post(
                f"{whapi_base}/messages/text",
                headers={
                    "Authorization": f"Bearer {whapi_token}",
                    "Content-Type": "application/json",
                },
                json={
                    "to": to_digits,
                    "body": message_text,
                },
                timeout=httpx.Timeout(55.0, connect=10.0),
            )
            if resp.status_code >= 400:
                raise RuntimeError(f"HTTP {resp.status_code}: {resp.text[:250]}")
            logger.info(
                "OTP dispatched via Whapi.Cloud to %s",
                mask_contact(phone_e164, "whatsapp"),
            )
            return {"delivery_mode": "whatsapp_whapi"}
        except httpx.TimeoutException as exc:
            logger.error("Whapi.Cloud WhatsApp OTP timed out: %s", exc)
            raise HTTPException(
                status_code=504,
                detail=(
                    "Whapi.Cloud timed out waiting for WhatsApp. Check your Whapi Dashboard channel status "
                    "(must be AUTH / Connected, re-scan QR if INIT or SYNC_ERROR), keep internet active on the linked phone, and retry."
                ),
            )
        except Exception as exc:
            logger.error("Whapi.Cloud WhatsApp OTP delivery failed: %s", exc)
            raise HTTPException(
                status_code=502,
                detail=(
                    f"Whapi.Cloud WhatsApp delivery failed ({exc}). "
                    "Check WHAPI_API_TOKEN and ensure your WhatsApp channel QR is connected (AUTH status)."
                ),
            )

    raise HTTPException(
        status_code=503,
        detail=(
            "WhatsApp OTP service is not configured. Set WHAPI_API_TOKEN (Whapi.Cloud), "
            "Meta Cloud API (WHATSAPP_PHONE_NUMBER_ID + WHATSAPP_ACCESS_TOKEN), or Twilio WhatsApp "
            "(TWILIO_ACCOUNT_SID + TWILIO_AUTH_TOKEN + TWILIO_WHATSAPP_FROM). SMS is disabled."
        ),
    )


def deliver_otp(identifier: str, channel: str, otp_code: str, purpose: str) -> dict:
    """
    Dispatches 6-digit OTP to the user's configured Email address or WhatsApp number.
    Uses HTTPS APIs (Brevo/Resend for Email; Meta WhatsApp Cloud API / Twilio WhatsApp for Mobile).
    SMS is explicitly disabled. Never exposes raw OTP in responses.
    """
    _load_dotenv_file()

    clean_chan = (channel or "").strip().lower()
    if clean_chan == "sms":
        raise HTTPException(
            status_code=400,
            detail="SMS OTP is disabled. Use WhatsApp OTP for mobile numbers or Email OTP.",
        )
    if clean_chan == "whatsapp":
        return _deliver_whatsapp_otp(identifier, otp_code, purpose)
    if clean_chan != "email":
        raise HTTPException(
            status_code=400,
            detail="Unsupported OTP channel. Only Email and WhatsApp OTP verification are supported.",
        )

    subject = f"CropCare AI Verification OTP ({purpose.title()})"
    body_text = (
        f"Your CropCare AI 6-digit verification OTP is: {otp_code}\n\n"
        f"Valid for 5 minutes. Do not share this code with anyone."
    )
    sender_email = (
        os.getenv("SMTP_FROM", "").strip()
        or os.getenv("SMTP_USER", "").strip()
        or "onboarding@resend.dev"
    )

    brevo_key = os.getenv("BREVO_API_KEY", "").strip()
    if brevo_key:
        try:
            resp = httpx.post(
                "https://api.brevo.com/v3/smtp/email",
                headers={"api-key": brevo_key, "Content-Type": "application/json"},
                json={
                    "sender": {"name": "CropCare AI", "email": sender_email},
                    "to": [{"email": identifier}],
                    "subject": subject,
                    "textContent": body_text,
                },
                timeout=12.0,
            )
            if resp.status_code >= 400:
                raise RuntimeError(f"HTTP {resp.status_code}: {resp.text[:200]}")
            logger.info("OTP email dispatched via Brevo API to %s", mask_contact(identifier, "email"))
            return {"delivery_mode": "brevo_https"}
        except Exception as exc:
            logger.error("Brevo HTTPS email delivery failed: %s", exc)
            raise HTTPException(
                status_code=502,
                detail=f"Brevo email delivery failed ({exc}). Check BREVO_API_KEY and verified sender SMTP_FROM.",
            )

    resend_key = os.getenv("RESEND_API_KEY", "").strip()
    if resend_key:
        try:
            resend_from = os.getenv("RESEND_FROM", "").strip() or sender_email
            resp = httpx.post(
                "https://api.resend.com/emails",
                headers={"Authorization": f"Bearer {resend_key}", "Content-Type": "application/json"},
                json={
                    "from": resend_from,
                    "to": [identifier],
                    "subject": subject,
                    "text": body_text,
                },
                timeout=12.0,
            )
            if resp.status_code >= 400:
                raise RuntimeError(f"HTTP {resp.status_code}: {resp.text[:200]}")
            logger.info("OTP email dispatched via Resend API to %s", mask_contact(identifier, "email"))
            return {"delivery_mode": "resend_https"}
        except Exception as exc:
            logger.error("Resend HTTPS email delivery failed: %s", exc)
            raise HTTPException(
                status_code=502,
                detail=f"Resend email delivery failed ({exc}). Check RESEND_API_KEY and RESEND_FROM.",
            )

    smtp_host = os.getenv("SMTP_HOST", "").strip()
    smtp_user = os.getenv("SMTP_USER", "").strip()
    smtp_pass = os.getenv("SMTP_PASSWORD", "").strip()
    if not (smtp_host and smtp_user and smtp_pass):
        raise HTTPException(
            status_code=503,
            detail=(
                "Email OTP service is not configured. Add BREVO_API_KEY / RESEND_API_KEY "
                "(recommended for Render Free) or SMTP_HOST/SMTP_PORT/SMTP_USER/SMTP_PASSWORD."
            ),
        )
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = os.getenv("SMTP_FROM", "").strip() or smtp_user
    msg["To"] = identifier
    msg.set_content(body_text)
    try:
        if smtp_port == 465:
            with smtplib.SMTP_SSL(smtp_host, smtp_port, timeout=10) as server:
                server.login(smtp_user, smtp_pass)
                server.send_message(msg)
        else:
            with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as server:
                server.starttls()
                server.login(smtp_user, smtp_pass)
                server.send_message(msg)
        logger.info("OTP email dispatched via %s to %s", smtp_host, mask_contact(identifier, "email"))
        return {"delivery_mode": "smtp_email"}
    except Exception as exc:
        logger.error("SMTP email delivery failed (%s:%s): %s", smtp_host, smtp_port, exc)
        raise HTTPException(
            status_code=502,
            detail=(
                f"SMTP email delivery failed ({exc}). Note: Render Free tier blocks outbound "
                "SMTP ports 25/465/587 — set BREVO_API_KEY or RESEND_API_KEY instead."
            ),
        )
