import base64
from collections import defaultdict, deque
import hmac
from io import BytesIO
import ipaddress
import logging
import os
from pathlib import Path
import socket
import time
from typing import List, Optional
from urllib.parse import urlparse
import uuid
from xml.sax.saxutils import escape as xml_escape

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles
import httpx
from PIL import Image, ImageOps

from app.agronomy_service import (
    compute_due_reminders,
    evaluate_growth_stage_risk,
    evaluate_soil_advisory,
    evaluate_symptom_triage,
    extract_frac_candidates,
    fetch_optional_agmarket_reference,
    get_krishi_directory,
)
from app.auth_service import (
    USER_HASH_TABLE,
    check_login_rate_limit,
    check_otp_rate_limit,
    clear_auth_cookies,
    clear_login_failures,
    create_access_token,
    create_otp_stage_token,
    deliver_otp,
    detect_and_normalize_identifier,
    enforce_agronomist_if_authenticated,
    generate_otp_code,
    get_client_ip,
    get_optional_user,
    hash_otp,
    hash_password,
    is_production_mode,
    is_strict_auth_required,
    mask_contact,
    normalize_phone_number,
    otp_expiry_iso,
    record_login_failure,
    require_admin,
    require_auth_in_strict_mode,
    require_user,
    set_auth_cookies,
    validate_password_strength,
    validate_username,
    verify_and_save_expert_document,
    verify_otp_stage_token,
    verify_password,
)
from app.database import (
    bump_user_token_version,
    confirm_registered_agronomist,
    create_consultation,
    create_farm,
    create_otp_challenge,
    create_user,
    delete_scan,
    export_feedback_records,
    get_analytics_summary,
    get_plot_timeline,
    get_radar_clusters,
    get_scan_by_id,
    get_user_by_id,
    get_user_by_identifier,
    get_user_by_login_key,
    is_license_claimed,
    is_username_taken,
    list_consultations,
    list_farms,
    list_plots,
    list_public_users,
    list_registered_agronomists,
    list_scans,
    list_spray_logs,
    record_audit_log,
    record_scan,
    record_spray_log,
    reject_or_remove_registered_agronomist,
    reply_consultation,
    update_scan_feedback,
    update_scan_notes,
    update_user_password_by_email,
    upsert_admin_account,
    verify_and_consume_otp_challenge,
)
from app.inference import (
    BASE_DIR,
    format_class_name,
    get_model_status,
    get_regional_supported_classes,
    get_supported_classes,
    predict_image,
)
from app.schemas import (
    BatchPredictionResponse,
    ConsultationCreate,
    ConsultationReply,
    FarmCreate,
    OtpRequestPayload,
    OtpVerifyPayload,
    PasswordResetPayload,
    PredictionResponse,
    ScanFeedbackUpdate,
    ScanNoteUpdate,
    SoilAdvisoryRequest,
    SprayLogCreate,
    SymptomTriageRequest,
    TelegramWebhookUpdate,
    UserLogin,
)
from app.treatment_service import (
    get_diagnostic_triage,
    get_localized_warning,
    get_regional_advisory_classes,
    get_treatment,
    localize_class_details,
    localize_severity,
    normalize_lang,
    treatment_exists,
)
from app.utils import validate_image
from app.weather_service import evaluate_weather_advisory


# ============================================================
# LOGGING & CONFIGURATION
# ============================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("cropcare.api")

DEFAULT_ORIGINS = (
    "http://localhost:5173,"
    "http://127.0.0.1:5173,"
    "http://localhost:5174,"
    "http://127.0.0.1:5174,"
    "http://localhost:3000,"
    "http://127.0.0.1:3000"
)
ALLOWED_ORIGINS = [
    origin.strip().rstrip("/")
    for origin in os.getenv("ALLOWED_ORIGINS", DEFAULT_ORIGINS).split(",")
    if origin.strip()
]

RATE_LIMIT_PER_MIN = int(os.getenv("RATE_LIMIT_PER_MIN", "120"))
_RATE_BUCKETS: dict[str, deque[float]] = defaultdict(deque)


# ============================================================
# FASTAPI APPLICATION & MIDDLEWARE
# ============================================================

app = FastAPI(
    title="Crop Disease Diagnosis API",
    version="1.1.0",
    description="Backend API for multi-crop leaf disease diagnosis, Grad-CAM explainability, batch analysis, scan history, and agronomic guidance.",
    docs_url=None if is_production_mode() else "/docs",
    redoc_url=None if is_production_mode() else "/redoc",
    openapi_url=None if is_production_mode() else "/openapi.json",
)

STATIC_DIR = BASE_DIR / "static"
STATIC_HEATMAPS_DIR = STATIC_DIR / "heatmaps"
STATIC_HEATMAPS_DIR.mkdir(parents=True, exist_ok=True)
STATIC_UPLOADS_DIR = STATIC_DIR / "uploads"
STATIC_UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
STATIC_CREDENTIALS_DIR = STATIC_DIR / "credentials"
PRIVATE_CREDENTIALS_DIR = BASE_DIR / "data" / "credentials"
PRIVATE_CREDENTIALS_DIR.mkdir(parents=True, exist_ok=True)


def _bootstrap_admin_from_env() -> None:
    env_email = (os.getenv("ADMIN_EMAIL") or "").strip().lower()
    env_password = os.getenv("ADMIN_PASSWORD") or ""
    env_username = (os.getenv("ADMIN_USERNAME") or "").strip().lower()
    if is_production_mode():
        if not env_email or not env_password or env_password == "Admi3877":
            raise RuntimeError(
                "ENVIRONMENT=production requires explicit non-default ADMIN_EMAIL and ADMIN_PASSWORD."
            )
    admin_email = env_email or "cropcareai2242@gmail.com"
    admin_password = env_password or "Admi3877"
    admin_username = env_username or "admin"
    account = upsert_admin_account(
        email=admin_email,
        username=admin_username,
        password_hash=hash_password(admin_password),
        display_name="System Admin",
    )
    if account is not None:
        USER_HASH_TABLE.upsert_user(account)


_bootstrap_admin_from_env()
USER_HASH_TABLE.hydrate(list_public_users())

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=[
        "Authorization",
        "Content-Type",
        "X-CSRF-Token",
        "X-Telegram-Bot-Api-Secret-Token",
        "X-WhatsApp-Webhook-Secret",
    ],
)


@app.exception_handler(Exception)
async def _unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred."},
    )


@app.middleware("http")
async def rate_limit_and_log(request: Request, call_next):
    path = request.url.path
    if path.startswith("/static/credentials"):
        return JSONResponse(
            status_code=403,
            content={"detail": "Access to credential documents requires Admin authentication."},
        )
    if path.startswith("/static/uploads") and is_strict_auth_required():
        return JSONResponse(
            status_code=403,
            content={"detail": "Direct unauthenticated access to scan uploads is disabled in strict mode."},
        )

    if not path.startswith("/static") and path != "/health":
        client_ip = get_client_ip(request)
        now = time.time()
        bucket = _RATE_BUCKETS[client_ip]
        while bucket and now - bucket[0] > 60.0:
            bucket.popleft()
        if len(bucket) >= RATE_LIMIT_PER_MIN:
            logger.warning("Rate limit exceeded for IP=%s path=%s", client_ip, path)
            return JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded. Please wait a minute before retrying."},
            )
        bucket.append(now)

    t0 = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")
    response.headers.setdefault(
        "Permissions-Policy",
        "geolocation=(self), camera=(self), microphone=(self), interest-cohort=()",
    )
    if path.startswith("/auth/") or path.startswith("/admin/"):
        response.headers["Cache-Control"] = "no-store"
    logger.info("%s %s -> %s (%.1f ms)", request.method, path, response.status_code, elapsed_ms)
    return response


# ============================================================
# ALLOWED IMAGE TYPES & LIMITS
# ============================================================

ALLOWED_TYPES = {
    "image/jpeg",
    "image/png",
    "image/webp",
}
MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB


# ============================================================
# CORE HEALTH & METADATA ROUTES
# ============================================================

@app.get("/")
def root():
    return {"message": "Crop Disease Diagnosis API is running."}


@app.get("/health")
def health_check():
    return {"status": "ok", "message": "Backend is healthy."}


@app.get("/model-status")
def model_status():
    return get_model_status()


@app.get("/supported-classes")
def supported_classes(lang: str = "en", include_regional: bool = False):
    lang_code = normalize_lang(lang)
    base_list = get_supported_classes()
    if include_regional:
        base_list = base_list + get_regional_supported_classes()
    classes = [
        {
            **item,
            **localize_class_details(item["crop"], item["disease"], lang_code),
        }
        for item in base_list
    ]
    return {
        "total_supported_classes": len(classes),
        "classes": classes,
    }


SAMPLE_LEAVES_MANIFEST = [
    ("sample_01.jpg", "Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot"),
    ("sample_02.jpg", "Apple___Black_rot"),
    ("sample_05.jpg", "Grape___healthy"),
    ("sample_06.jpg", "Corn_(maize)___Common_rust_"),
    ("sample_08.jpg", "Potato___Late_blight"),
    ("sample_10.jpg", "Tomato___Bacterial_spot"),
]


@app.get("/sample-leaves")
def sample_leaves(lang: str = "en"):
    lang_code = normalize_lang(lang)
    samples_dir = STATIC_DIR / "samples"
    items = []
    for filename, class_key in SAMPLE_LEAVES_MANIFEST:
        if not (samples_dir / filename).exists():
            continue
        details = format_class_name(class_key)
        localized = localize_class_details(details["crop"], details["disease"], lang_code)
        items.append({
            "filename": filename,
            "class_key": class_key,
            "image_url": f"/static/samples/{filename}",
            **localized,
        })
    return {"samples": items}


@app.get("/treatments/{class_key}")
def get_treatment_by_class(class_key: str, lang: str = "en"):
    if not treatment_exists(class_key):
        raise HTTPException(
            status_code=404,
            detail=f"No treatment record exists for class_key: {class_key}",
        )

    return {
        "class_key": class_key,
        "treatment": get_treatment(class_key, lang=lang),
    }


@app.get("/regional-crops")
def regional_crops(lang: str = "en"):
    status = get_model_status()
    items = get_regional_advisory_classes(
        lang=lang,
        regional_classes=get_regional_supported_classes(),
        regional_model_loaded=bool(status.get("regional_model_loaded")),
    )
    return {
        "total": len(items),
        "regional_model_loaded": bool(status.get("regional_model_loaded")),
        "crops": items,
    }


@app.get("/weather-advisory")
async def weather_advisory(
    lat: float = 12.9716,
    lon: float = 77.5946,
    class_key: str = "",
    lang: str = "en",
    temp_c_override: Optional[float] = None,
    humidity_override: Optional[float] = None,
    rain_prob_override: Optional[float] = None,
    rain_mm_override: Optional[float] = None,
    wind_kmh_override: Optional[float] = None,
):
    return await evaluate_weather_advisory(
        lat=lat,
        lon=lon,
        class_key=class_key,
        lang=lang,
        temp_c_override=temp_c_override,
        humidity_override=humidity_override,
        rain_prob_override=rain_prob_override,
        rain_mm_override=rain_mm_override,
        wind_kmh_override=wind_kmh_override,
    )


# ============================================================
# PREDICTION HELPERS
# ============================================================

def _save_thumbnail_snapshot(image_bytes: Optional[bytes]) -> str:
    if not image_bytes:
        return ""
    try:
        # EXIF transpose & explicit empty exif strips smartphone GPS/camera metadata
        img = ImageOps.exif_transpose(Image.open(BytesIO(image_bytes))).convert("RGB")
        clean_img = Image.new("RGB", img.size)
        clean_img.paste(img)
        clean_img.thumbnail((280, 280))
        filename = f"scan_{uuid.uuid4().hex[:12]}.jpg"
        out_path = STATIC_UPLOADS_DIR / filename
        clean_img.save(out_path, format="JPEG", quality=82, exif=b"")
        return f"/static/uploads/{filename}"
    except Exception:
        return ""


def _format_and_persist_prediction(
    prediction: dict,
    *,
    lang: str,
    status: dict,
    persist: bool = True,
    context_note: str = "",
    plot_tag: str = "",
    farm_name: str = "Default Farm",
    growth_stage: str = "",
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    leaf_quality_score: float = 0.0,
    source_image_bytes: Optional[bytes] = None,
    owner_id: Optional[int] = None,
) -> dict:
    lang_code = normalize_lang(lang)
    treatment = get_treatment(prediction["class_key"], lang=lang_code)
    localized_primary = localize_class_details(
        prediction["crop"], prediction["disease"], lang_code
    )
    localized_top = [
        {
            **item,
            **localize_class_details(item["crop"], item["disease"], lang_code),
        }
        for item in prediction.get("top_predictions", [])
    ]
    localized_severity = localize_severity(
        prediction.get("severity_level", "Unknown"), lang_code
    )

    is_ood = bool(prediction.get("is_out_of_distribution"))
    ood_reason = (
        get_localized_warning(
            is_ood,
            prediction.get("confidence", 100),
            prediction.get("ood_reason", ""),
            lang_code,
        )
        if is_ood
        else ""
    )
    warning_msg = get_localized_warning(
        is_ood,
        prediction.get("confidence", 100),
        prediction.get("ood_reason", ""),
        lang_code,
    )
    triage = (
        None
        if is_ood
        else get_diagnostic_triage(
            prediction["class_key"], treatment.get("cause", ""), lang=lang_code
        )
    )

    scan_id = None
    image_url = ""
    if persist and not is_ood:
        image_url = _save_thumbnail_snapshot(source_image_bytes)
        scan_id = record_scan(
            class_key=prediction["class_key"],
            crop=localized_primary["crop"],
            disease_name=localized_primary["disease_name"],
            cause_type=treatment.get("cause", ""),
            confidence=prediction["confidence"],
            severity_level=localized_severity,
            severity_percent=prediction.get("severity_percent", 0.0),
            latency_ms=prediction.get("latency_ms", 0.0),
            is_ood=is_ood,
            notes=context_note,
            plot_tag=plot_tag,
            farm_name=farm_name or "Default Farm",
            growth_stage=growth_stage or "",
            latitude=latitude,
            longitude=longitude,
            leaf_quality_score=leaf_quality_score,
            image_url=image_url,
            heatmap_url=prediction.get("heatmap_url") or "",
            owner_id=owner_id,
        )

    yield_risk = evaluate_growth_stage_risk(
        prediction["class_key"],
        growth_stage=growth_stage,
        severity_percent=prediction.get("severity_percent", 0.0),
        lang=lang_code,
    ) if not is_ood else None
    frac_candidates = extract_frac_candidates(treatment) if not is_ood else []

    return {
        **prediction,
        "scan_id": scan_id,
        **localized_primary,
        "top_predictions": localized_top,
        "severity_level": localized_severity,
        "ood_reason": ood_reason,
        "cause_type": treatment.get("cause", ""),
        "condition_summary": treatment.get("summary", ""),
        "prediction_mode": status["prediction_mode"],
        "treatment": treatment,
        "warning": warning_msg,
        "plot_tag": (plot_tag or "").strip(),
        "farm_name": (farm_name or "Default Farm").strip() or "Default Farm",
        "growth_stage": (growth_stage or "").strip(),
        "image_url": image_url,
        "latitude": latitude,
        "longitude": longitude,
        "leaf_quality_score": float(leaf_quality_score or 0.0),
        "diagnostic_triage": triage,
        "yield_risk": yield_risk,
        "frac_candidates": frac_candidates,
    }


async def _validate_upload_bytes(file: UploadFile) -> bytes:
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=415,
            detail="Upload a leaf image in JPG, PNG, or WEBP format.",
        )

    image_bytes = await file.read()
    if not image_bytes:
        raise HTTPException(status_code=400, detail="The uploaded image is empty.")

    if len(image_bytes) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail="Uploaded image exceeds the 10 MB size limit.",
        )

    try:
        validate_image(image_bytes)
    except Exception as error:
        raise HTTPException(status_code=400, detail=f"Invalid image: {str(error)}")

    return image_bytes


# ============================================================
# SINGLE & MULTI-LEAF PREDICTION ENDPOINTS
# ============================================================

@app.post("/predict", response_model=PredictionResponse)
async def predict(
    file: UploadFile = File(...),
    lang: str = "en",
    crop_hint: str = Form(""),
    crop_scope: str = Form("auto"),
    humid_weather: bool = Form(False),
    plot_tag: str = Form(""),
    farm_name: str = Form("Default Farm"),
    growth_stage: str = Form(""),
    latitude: Optional[float] = Form(None),
    longitude: Optional[float] = Form(None),
    leaf_quality_score: float = Form(0.0),
    current_user: Optional[dict] = Depends(get_optional_user),
):
    image_bytes = await _validate_upload_bytes(file)

    status = get_model_status()
    if not status.get("model_loaded", False):
        raise HTTPException(
            status_code=500,
            detail=f"The trained model is not loaded. {status.get('message', '')}",
        )

    try:
        prediction = predict_image(
            image_bytes,
            crop_scope=crop_scope,
            crop_hint=crop_hint,
        )
    except FileNotFoundError as error:
        raise HTTPException(status_code=500, detail=f"Model file error: {str(error)}")
    except RuntimeError as error:
        raise HTTPException(status_code=500, detail=f"Model inference error: {str(error)}")
    except Exception as error:
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(error)}")

    note_parts = []
    if crop_hint.strip():
        note_parts.append(f"Crop hint: {crop_hint.strip()}")
    if humid_weather:
        note_parts.append("Humid/rainy conditions reported")
    if growth_stage.strip():
        note_parts.append(f"Stage: {growth_stage.strip()}")

    return _format_and_persist_prediction(
        prediction,
        lang=lang,
        status=status,
        persist=True,
        context_note=" | ".join(note_parts),
        plot_tag=plot_tag,
        farm_name=farm_name,
        growth_stage=growth_stage,
        latitude=latitude,
        longitude=longitude,
        leaf_quality_score=leaf_quality_score,
        source_image_bytes=image_bytes,
        owner_id=current_user["id"] if current_user else None,
    )


@app.post("/predict-batch", response_model=BatchPredictionResponse)
async def predict_batch(
    files: List[UploadFile] = File(...),
    lang: str = "en",
    crop_hint: str = Form(""),
    crop_scope: str = Form("auto"),
    humid_weather: bool = Form(False),
    plot_tag: str = Form(""),
    farm_name: str = Form("Default Farm"),
    growth_stage: str = Form(""),
    latitude: Optional[float] = Form(None),
    longitude: Optional[float] = Form(None),
    leaf_quality_score: float = Form(0.0),
    current_user: Optional[dict] = Depends(get_optional_user),
):
    """
    Analyze 1 to 5 leaf images from the same plant and compute a consensus diagnosis.
    """
    if not files:
        raise HTTPException(status_code=400, detail="Upload at least one leaf image.")
    if len(files) > 5:
        raise HTTPException(status_code=400, detail="Maximum 5 leaf images per batch scan.")

    status = get_model_status()
    if not status.get("model_loaded", False):
        raise HTTPException(
            status_code=500,
            detail=f"The trained model is not loaded. {status.get('message', '')}",
        )

    raw_results = []
    first_valid_bytes = None
    for f in files:
        img_bytes = await _validate_upload_bytes(f)
        pred = predict_image(
            img_bytes,
            crop_scope=crop_scope,
            crop_hint=crop_hint,
        )
        if not pred.get("is_out_of_distribution") and first_valid_bytes is None:
            first_valid_bytes = img_bytes
        raw_results.append((f.filename or "leaf.jpg", pred))

    valid = [(name, p) for name, p in raw_results if not p.get("is_out_of_distribution")]
    rejected_count = len(raw_results) - len(valid)

    # Pick consensus among valid leaf predictions by summed confidence per class_key
    pool = valid if valid else raw_results
    class_scores: dict[str, float] = defaultdict(float)
    best_by_class: dict[str, dict] = {}
    for _, p in pool:
        key = p["class_key"]
        class_scores[key] += float(p["confidence"])
        if key not in best_by_class or p["confidence"] > best_by_class[key]["confidence"]:
            best_by_class[key] = p

    consensus_key = max(class_scores.keys(), key=lambda k: class_scores[k])
    consensus_raw = dict(best_by_class[consensus_key])

    matching = [p for _, p in pool if p["class_key"] == consensus_key]
    avg_conf = round(sum(p["confidence"] for p in matching) / len(matching), 2)
    max_sev_pct = max(float(p.get("severity_percent", 0.0)) for p in matching)
    consensus_raw["confidence"] = avg_conf
    consensus_raw["severity_percent"] = max_sev_pct
    consensus_raw["latency_ms"] = round(sum(p["latency_ms"] for _, p in raw_results), 2)

    note_parts = [f"Multi-leaf batch ({len(valid)}/{len(raw_results)} valid)"]
    if crop_hint.strip():
        note_parts.append(f"Crop hint: {crop_hint.strip()}")
    if humid_weather:
        note_parts.append("Humid/rainy conditions reported")
    if growth_stage.strip():
        note_parts.append(f"Stage: {growth_stage.strip()}")

    formatted_consensus = _format_and_persist_prediction(
        consensus_raw,
        lang=lang,
        status=status,
        persist=bool(valid),
        context_note=" | ".join(note_parts),
        plot_tag=plot_tag,
        farm_name=farm_name,
        growth_stage=growth_stage,
        latitude=latitude,
        longitude=longitude,
        leaf_quality_score=leaf_quality_score,
        source_image_bytes=first_valid_bytes,
        owner_id=current_user["id"] if current_user else None,
    )

    lang_code = normalize_lang(lang)
    per_image = []
    for fname, p in raw_results:
        loc = localize_class_details(p["crop"], p["disease"], lang_code)
        per_image.append({
            "filename": fname,
            "disease_name": loc["disease_name"],
            "confidence": p["confidence"],
            "severity_level": localize_severity(p.get("severity_level", "Unknown"), lang_code),
            "is_out_of_distribution": bool(p.get("is_out_of_distribution")),
        })

    return {
        "total_images": len(raw_results),
        "valid_leaf_images": len(valid),
        "rejected_non_leaf": rejected_count,
        "consensus_result": formatted_consensus,
        "per_image_results": per_image,
    }


# ============================================================
# SCAN HISTORY & ANALYTICS ENDPOINTS
# ============================================================

@app.get("/scans")
def get_scans(
    limit: int = 50,
    crop: Optional[str] = None,
    plot_tag: Optional[str] = None,
    farm_name: Optional[str] = None,
    current_user: Optional[dict] = Depends(require_auth_in_strict_mode),
):
    return {
        "scans": list_scans(
            limit=min(limit, 200),
            crop=crop,
            plot_tag=plot_tag,
            farm_name=farm_name,
            owner_id=current_user["id"] if current_user else None,
        )
    }


@app.get("/scans/plots")
def scan_plots(_user: Optional[dict] = Depends(require_auth_in_strict_mode)):
    return {"plots": list_plots()}


@app.get("/scans/timeline/{plot_tag}")
def scan_timeline(
    plot_tag: str,
    _user: Optional[dict] = Depends(require_auth_in_strict_mode),
):
    return get_plot_timeline(plot_tag)


@app.patch("/scans/{scan_id}")
def patch_scan_notes(
    scan_id: int,
    payload: ScanNoteUpdate,
    current_user: Optional[dict] = Depends(require_auth_in_strict_mode),
):
    existing = get_scan_by_id(scan_id)
    if existing is None:
        raise HTTPException(status_code=404, detail=f"Scan #{scan_id} not found.")
    if (
        current_user is not None
        and existing.get("owner_id") is not None
        and int(existing["owner_id"]) != int(current_user["id"])
    ):
        raise HTTPException(status_code=403, detail="You can only update your own scan notes.")
    updated = update_scan_notes(scan_id, payload.notes)
    return {"scan": updated}


@app.post("/scans/{scan_id}/feedback")
def post_scan_feedback(
    scan_id: int,
    payload: ScanFeedbackUpdate,
    current_user: Optional[dict] = Depends(require_auth_in_strict_mode),
):
    existing = get_scan_by_id(scan_id)
    if existing is None:
        raise HTTPException(status_code=404, detail=f"Scan #{scan_id} not found.")
    if (
        current_user is not None
        and existing.get("owner_id") is not None
        and int(existing["owner_id"]) != int(current_user["id"])
    ):
        raise HTTPException(status_code=403, detail="You can only submit feedback for your own scans.")
    if payload.user_feedback.strip().lower() not in ("accurate", "inaccurate", ""):
        raise HTTPException(
            status_code=400,
            detail="user_feedback must be 'accurate' or 'inaccurate'.",
        )
    updated = update_scan_feedback(
        scan_id, payload.user_feedback, payload.corrected_label
    )
    return {"scan": updated}


@app.delete("/scans/{scan_id}")
def remove_scan(
    scan_id: int,
    current_user: Optional[dict] = Depends(require_auth_in_strict_mode),
):
    existing = get_scan_by_id(scan_id)
    if existing is None:
        raise HTTPException(status_code=404, detail=f"Scan #{scan_id} not found.")
    if (
        current_user is not None
        and existing.get("owner_id") is not None
        and int(existing["owner_id"]) != int(current_user["id"])
    ):
        raise HTTPException(status_code=403, detail="You can only delete your own scans.")
    delete_scan(scan_id)
    return {"deleted": True, "scan_id": scan_id}


@app.get("/analytics/summary")
def analytics_summary(_user: Optional[dict] = Depends(require_auth_in_strict_mode)):
    return get_analytics_summary()


@app.get("/analytics/radar")
def analytics_radar(_user: Optional[dict] = Depends(require_auth_in_strict_mode)):
    return get_radar_clusters()


# ============================================================
# AUTHENTICATION: HASH TABLE, EMAIL OTP REGISTER, PASSWORD RESET & DIRECT LOGIN
# ============================================================

@app.post("/auth/request-otp")
def request_auth_otp(payload: OtpRequestPayload, request: Request):
    purpose = (payload.purpose or "register").strip().lower()
    if purpose not in ("register", "reset"):
        raise HTTPException(
            status_code=400,
            detail="OTP is used only for 'register' or 'reset' (login uses username/email + password directly).",
        )

    raw_ident = (payload.identifier or "").strip().lower()
    client_ip = get_client_ip(request)
    if (payload.channel or "").strip().lower() == "sms":
        raise HTTPException(
            status_code=400,
            detail="SMS OTP is disabled. Use WhatsApp OTP for mobile numbers or Email OTP.",
        )

    if purpose == "reset":
        if not raw_ident:
            raise HTTPException(
                status_code=400,
                detail="Please enter your registered email, mobile number, or username.",
            )
        phone_cand = normalize_phone_number(payload.identifier)
        rate_key = phone_cand or raw_ident
        check_otp_rate_limit(rate_key, client_ip)
        record_audit_log(
            event_type="otp_requested",
            target_identifier=rate_key,
            ip_address=client_ip,
            detail=f"purpose={purpose}",
        )
        existing_profile = get_user_by_login_key(raw_ident)
        if existing_profile is None and phone_cand:
            existing_profile = get_user_by_login_key(phone_cand)
        if existing_profile is None or (existing_profile.get("role") or "").strip().lower() == "admin":
            raise HTTPException(
                status_code=404,
                detail="No registered user found with this email, mobile number, or username.",
            )
        ident = existing_profile["identifier"]
        channel = "whatsapp" if ident.startswith("+") else "email"
    else:
        ident, channel = detect_and_normalize_identifier(payload.identifier, payload.channel)
        check_otp_rate_limit(ident, client_ip)
        record_audit_log(
            event_type="otp_requested",
            target_identifier=ident,
            ip_address=client_ip,
            detail=f"purpose={purpose}",
        )
        existing_profile = USER_HASH_TABLE.get(ident) or get_user_by_identifier(ident)
        if existing_profile is not None:
            return {
                "challenge_id": uuid.uuid4().hex,
                "channel": channel,
                "masked_target": mask_contact(ident, channel),
                "expires_in_seconds": 300,
                "delivery_mode": "whatsapp_meta" if channel == "whatsapp" else "smtp_email",
            }

    challenge_id = uuid.uuid4().hex
    otp_code = generate_otp_code()
    delivery = deliver_otp(ident, channel, otp_code, purpose)
    create_otp_challenge(
        challenge_id=challenge_id,
        identifier=ident,
        channel=channel,
        purpose=purpose,
        otp_hash=hash_otp(challenge_id, otp_code),
        expires_at=otp_expiry_iso(ttl_minutes=5),
    )
    resp = {
        "challenge_id": challenge_id,
        "channel": channel,
        "masked_target": mask_contact(ident, channel),
        "expires_in_seconds": 300,
        **delivery,
    }
    if purpose == "reset":
        resp["resolved_email"] = ident
        resp["resolved_identifier"] = ident
    return resp


@app.post("/auth/verify-email-otp")
def verify_email_otp(payload: OtpVerifyPayload):
    ident, channel = detect_and_normalize_identifier(payload.identifier, "auto")
    purpose = (payload.purpose or "register").strip().lower()
    if purpose not in ("register", "reset"):
        raise HTTPException(status_code=400, detail="Invalid verification purpose.")
    if purpose == "reset":
        target = get_user_by_identifier(ident)
        if target is None or (target.get("role") or "").strip().lower() == "admin":
            raise HTTPException(
                status_code=404,
                detail="No registered user found with this email, mobile number, or username.",
            )

    ok, otp_msg = verify_and_consume_otp_challenge(
        challenge_id=payload.challenge_id,
        identifier=ident,
        purpose=purpose,
        candidate_hash=hash_otp(payload.challenge_id, payload.otp_code),
    )
    if not ok:
        raise HTTPException(status_code=401, detail=otp_msg)

    stage_token = create_otp_stage_token(ident, purpose)
    return {
        "verified": True,
        "email": ident,
        "identifier": ident,
        "channel": channel,
        "purpose": purpose,
        "verification_token": stage_token,
    }


@app.post("/auth/register")
async def register_account(
    request: Request,
    response: Response,
    email: str = Form(...),
    verification_token: str = Form(...),
    username: str = Form(...),
    password: str = Form(...),
    display_name: str = Form(""),
    role: str = Form("farmer"),
    license_id: str = Form(""),
    dob: str = Form(""),
    qualification: str = Form(""),
    issuing_body: str = Form(""),
    document: Optional[UploadFile] = File(None),
):
    ident, _ = detect_and_normalize_identifier(email, "auto")
    if not verify_otp_stage_token(verification_token, ident, "register"):
        raise HTTPException(
            status_code=403,
            detail="Email or WhatsApp OTP verification is required before setting username and password.",
        )

    clean_username = validate_username(username)
    validate_password_strength(password)

    if USER_HASH_TABLE.get(ident) is not None or get_user_by_identifier(ident) is not None:
        raise HTTPException(status_code=409, detail="Email is already registered.")
    if USER_HASH_TABLE.get(clean_username) is not None or is_username_taken(clean_username):
        raise HTTPException(status_code=409, detail="Username is already taken. Choose another one.")

    req_role = (role or "farmer").strip().lower()
    if req_role == "admin":
        raise HTTPException(
            status_code=403,
            detail="Admin accounts cannot be self-registered.",
        )
    if req_role not in ("farmer", "agronomist"):
        raise HTTPException(
            status_code=400,
            detail="Invalid role. Choose Farmer or Agriculture Field Expert.",
        )
    clean_license = license_id.strip().upper()
    clean_dob = dob.strip()
    clean_qual = qualification.strip()
    clean_body = issuing_body.strip()
    doc_url = ""
    doc_sha256 = ""
    if req_role == "agronomist":
        if not clean_license or not clean_dob or not clean_qual:
            raise HTTPException(
                status_code=400,
                detail="Agriculture Field Expert registration requires Registration ID, Date of Birth, Qualification, and credential document.",
            )
        if is_license_claimed(clean_license):
            raise HTTPException(
                status_code=409,
                detail="This Expert Registration ID is already linked to an existing account.",
            )
        if document is None:
            raise HTTPException(
                status_code=400,
                detail="Please upload your credential proof document (PDF, JPG, or PNG).",
            )
        doc_bytes = await document.read()
        cred_filename, doc_sha256 = verify_and_save_expert_document(
            doc_bytes,
            document.filename or "credential.pdf",
            document.content_type or "",
            PRIVATE_CREDENTIALS_DIR,
        )
        doc_url = f"/admin/agronomists/credential/{cred_filename}"

    user = create_user(
        identifier=ident,
        username=clean_username,
        display_name=(display_name.strip() or clean_username),
        password_hash=hash_password(password),
        role="agronomist" if req_role == "agronomist" else "farmer",
        license_id=clean_license if req_role == "agronomist" else "",
        dob=clean_dob if req_role == "agronomist" else "",
        qualification=clean_qual if req_role == "agronomist" else "",
        issuing_body=clean_body if req_role == "agronomist" else "",
        document_url=doc_url,
        document_sha256=doc_sha256,
        is_verified=0 if req_role == "agronomist" else 1,
    )
    if user is None:
        raise HTTPException(status_code=409, detail="Email, username, or license ID already exists.")

    USER_HASH_TABLE.upsert_user(user)
    token = create_access_token(user)
    set_auth_cookies(response, token, request)
    record_audit_log(
        event_type="register_success",
        actor_id=user["id"],
        actor_identifier=user["identifier"],
        target_identifier=user["identifier"],
        ip_address=get_client_ip(request),
        detail=f"role={user['role']}",
    )
    return {"access_token": token, "token_type": "bearer", "user": user}


@app.post("/auth/login")
def login_account(payload: UserLogin, request: Request, response: Response):
    clean_key = (payload.identifier or "").strip().lower()
    if not clean_key or not payload.password:
        raise HTTPException(status_code=400, detail="Enter your username, email, or mobile number and password.")

    phone_cand = normalize_phone_number(payload.identifier)
    rate_key = phone_cand or clean_key
    client_ip = get_client_ip(request)
    try:
        check_login_rate_limit(rate_key, client_ip)
    except HTTPException:
        record_audit_log(
            event_type="login_locked",
            target_identifier=rate_key,
            ip_address=client_ip,
            detail="Too many failed login attempts",
        )
        raise

    record = get_user_by_login_key(clean_key)
    if record is None and phone_cand:
        record = get_user_by_login_key(phone_cand)
    if record is None or not verify_password(payload.password, record["password_hash"]):
        record_login_failure(rate_key, client_ip)
        record_audit_log(
            event_type="login_failed",
            target_identifier=rate_key,
            ip_address=client_ip,
            detail="Invalid credentials",
        )
        raise HTTPException(status_code=401, detail="Invalid username/email/mobile or password.")

    clear_login_failures(rate_key, client_ip)
    user = {
        "id": record["id"],
        "created_at": record["created_at"],
        "identifier": record["identifier"],
        "username": record.get("username", ""),
        "display_name": record["display_name"],
        "role": record["role"],
        "license_id": record.get("license_id", ""),
        "qualification": record.get("qualification", ""),
        "issuing_body": record.get("issuing_body", ""),
        "document_url": record.get("document_url", ""),
        "is_verified": bool(record.get("is_verified", 0)),
        "token_version": int(record.get("token_version", 1)),
    }
    USER_HASH_TABLE.upsert_user(user)
    token = create_access_token(user)
    set_auth_cookies(response, token, request)
    record_audit_log(
        event_type="login_success",
        actor_id=user["id"],
        actor_identifier=user["identifier"],
        ip_address=client_ip,
        detail=f"role={user['role']}",
    )
    return {"access_token": token, "token_type": "bearer", "user": user}


@app.post("/auth/logout")
def logout_account(
    request: Request,
    response: Response,
    current_user: Optional[dict] = Depends(get_optional_user),
):
    if current_user is not None:
        updated = bump_user_token_version(current_user["id"])
        if updated is not None:
            USER_HASH_TABLE.upsert_user(updated)
        record_audit_log(
            event_type="logout",
            actor_id=current_user["id"],
            actor_identifier=current_user["identifier"],
            ip_address=get_client_ip(request),
        )
    clear_auth_cookies(response)
    return {"logged_out": True}


@app.post("/auth/reset-password")
def reset_password(payload: PasswordResetPayload, request: Request, response: Response):
    ident, _ = detect_and_normalize_identifier(payload.email, "auto")
    target = get_user_by_identifier(ident)
    if target is None or (target.get("role") or "").strip().lower() == "admin":
        raise HTTPException(status_code=404, detail="Registered account not found.")
    if not verify_otp_stage_token(payload.reset_token, ident, "reset"):
        raise HTTPException(
            status_code=403,
            detail="Email or WhatsApp OTP verification is required before resetting your password.",
        )
    validate_password_strength(payload.new_password)

    updated_user = update_user_password_by_email(ident, hash_password(payload.new_password))
    if not updated_user:
        raise HTTPException(status_code=404, detail="Registered account not found.")
    USER_HASH_TABLE.upsert_user(updated_user)
    clear_auth_cookies(response)
    record_audit_log(
        event_type="password_reset",
        actor_id=updated_user["id"],
        actor_identifier=ident,
        target_identifier=ident,
        ip_address=get_client_ip(request),
    )
    return {"reset": True, "email": ident}


@app.get("/auth/hash-table-stats")
def auth_hash_table_stats(_admin: dict = Depends(require_admin)):
    return USER_HASH_TABLE.stats()


@app.get("/auth/me")
def get_me(current_user: dict = Depends(require_user)):
    fresh = USER_HASH_TABLE.get(current_user.get("identifier", "")) or get_user_by_id(current_user["id"])
    if fresh is None:
        raise HTTPException(status_code=401, detail="Account no longer exists.")
    return {"user": fresh}


# ============================================================
# FARM PROFILES, SPRAY ROTATION, CONSULTATIONS & AGRONOMY
# ============================================================

@app.get("/farms")
def get_farms(current_user: Optional[dict] = Depends(require_auth_in_strict_mode)):
    return {"farms": list_farms(owner_id=current_user["id"] if current_user else None)}


@app.post("/farms")
def post_farm(
    payload: FarmCreate,
    current_user: Optional[dict] = Depends(require_auth_in_strict_mode),
):
    if not payload.name.strip():
        raise HTTPException(status_code=400, detail="Farm name is required.")
    farm = create_farm(
        name=payload.name.strip(),
        owner_name=payload.owner_name.strip(),
        location=payload.location.strip(),
        role=payload.role.strip().lower() or "farmer",
        area_acres=payload.area_acres,
        owner_id=current_user["id"] if current_user else None,
    )
    return {"farm": farm}


@app.get("/spray-logs")
def get_spray_logs(
    plot_tag: str = "",
    farm_name: str = "",
    limit: int = 40,
    _user: Optional[dict] = Depends(require_auth_in_strict_mode),
):
    return {"logs": list_spray_logs(plot_tag=plot_tag, farm_name=farm_name, limit=min(limit, 100))}


@app.post("/spray-logs")
def post_spray_log(
    payload: SprayLogCreate,
    current_user: Optional[dict] = Depends(require_auth_in_strict_mode),
):
    if not payload.product_name.strip():
        raise HTTPException(status_code=400, detail="Product name is required.")
    result = record_spray_log(
        farm_name=payload.farm_name,
        plot_tag=payload.plot_tag,
        product_name=payload.product_name,
        frac_code=payload.frac_code,
        notes=payload.notes,
        owner_id=current_user["id"] if current_user else None,
    )
    return result


@app.get("/consultations")
def get_consultations(
    status: Optional[str] = None,
    limit: int = 50,
    _user: Optional[dict] = Depends(require_auth_in_strict_mode),
):
    return {"consultations": list_consultations(status=status, limit=min(limit, 100))}


@app.post("/consultations")
def post_consultation(
    payload: ConsultationCreate,
    current_user: Optional[dict] = Depends(require_auth_in_strict_mode),
):
    if not payload.disease_name.strip():
        raise HTTPException(status_code=400, detail="disease_name is required.")
    ticket = create_consultation(
        scan_id=payload.scan_id,
        farm_name=payload.farm_name,
        farmer_name=payload.farmer_name or (current_user["display_name"] if current_user else ""),
        location=payload.location,
        crop=payload.crop,
        disease_name=payload.disease_name,
        confidence=payload.confidence,
        severity_percent=payload.severity_percent,
        question=payload.question,
        image_url=payload.image_url,
        heatmap_url=payload.heatmap_url,
        owner_id=current_user["id"] if current_user else None,
    )
    return {"ticket": ticket}


@app.patch("/consultations/{ticket_id}")
def patch_consultation(
    ticket_id: int,
    payload: ConsultationReply,
    _officer: Optional[dict] = Depends(enforce_agronomist_if_authenticated),
):
    if not payload.officer_reply.strip():
        raise HTTPException(status_code=400, detail="officer_reply cannot be empty.")
    updated = reply_consultation(
        ticket_id=ticket_id,
        officer_reply=payload.officer_reply,
        status=payload.status,
    )
    if updated is None:
        raise HTTPException(status_code=404, detail=f"Consultation ticket #{ticket_id} not found.")
    return {"ticket": updated}


@app.post("/soil-advisory")
def post_soil_advisory(payload: SoilAdvisoryRequest, lang: str = "en"):
    return evaluate_soil_advisory(
        crop=payload.crop,
        n_level=payload.n_level,
        p_level=payload.p_level,
        k_level=payload.k_level,
        ph=payload.ph,
        lang=normalize_lang(lang),
    )


@app.post("/symptom-triage")
def post_symptom_triage(payload: SymptomTriageRequest, lang: str = "en"):
    return evaluate_symptom_triage(
        crop=payload.crop,
        chlorosis_pattern=payload.chlorosis_pattern,
        pest_sign=payload.pest_sign,
        plant_part=payload.plant_part,
        lang=normalize_lang(lang),
    )


@app.get("/krishi-directory")
def get_krishi_centers(lat: Optional[float] = None, lon: Optional[float] = None):
    return get_krishi_directory(lat=lat, lon=lon)


@app.get("/agmarket-reference")
def get_agmarket_reference(commodity: str = ""):
    return fetch_optional_agmarket_reference(commodity=commodity)


@app.get("/reminders/due")
async def get_due_reminders(
    farm_name: Optional[str] = None,
    lat: float = 12.9716,
    lon: float = 77.5946,
    lang: str = "en",
    _user: Optional[dict] = Depends(require_auth_in_strict_mode),
):
    scans = list_scans(limit=80, farm_name=farm_name)
    spray_logs = list_spray_logs(farm_name=farm_name or "", limit=40)
    reminders = compute_due_reminders(scans, spray_logs)
    weather = await evaluate_weather_advisory(lat=lat, lon=lon, class_key="", lang=normalize_lang(lang))
    return {
        "reminders": reminders,
        "due_count": sum(1 for r in reminders if r.get("due_now")),
        "weather_window": weather.get("spray_window"),
        "weather_advice": weather.get("advisory_message") or weather.get("summary") or "",
    }


@app.get("/admin/agronomists")
def admin_list_agronomists(_admin: dict = Depends(require_admin)):
    return {"agronomists": list_registered_agronomists()}


@app.post("/admin/agronomists/{user_id}/verify")
def admin_verify_agronomist(
    user_id: int,
    request: Request,
    admin_user: dict = Depends(require_admin),
):
    updated = confirm_registered_agronomist(user_id)
    if updated is None:
        raise HTTPException(
            status_code=404,
            detail=f"Registered Agronomist account #{user_id} was not found.",
        )
    USER_HASH_TABLE.upsert_user(updated)
    record_audit_log(
        event_type="admin_verify_agronomist",
        actor_id=admin_user["id"],
        actor_identifier=admin_user["identifier"],
        target_identifier=updated["identifier"],
        ip_address=get_client_ip(request),
        detail=f"user_id={user_id}",
    )
    return {"agronomist": updated}


@app.get("/admin/agronomists/{user_id}/document")
def admin_get_agronomist_document(
    user_id: int,
    _admin: dict = Depends(require_admin),
):
    applicant = get_user_by_id(user_id)
    if applicant is None or applicant.get("role") != "agronomist":
        raise HTTPException(status_code=404, detail="Registered Agronomist account not found.")
    doc_ref = str(applicant.get("document_url") or "")
    if not doc_ref:
        raise HTTPException(status_code=404, detail="No credential document uploaded for this applicant.")
    safe_name = Path(doc_ref).name
    if not safe_name.startswith("cred_"):
        raise HTTPException(status_code=404, detail="Credential document not found.")

    target_path = None
    for base_dir in (PRIVATE_CREDENTIALS_DIR, STATIC_CREDENTIALS_DIR):
        candidate = (base_dir / safe_name).resolve()
        if base_dir.resolve() in candidate.parents and candidate.is_file():
            target_path = candidate
            break
    if target_path is None:
        raise HTTPException(status_code=404, detail="Credential file not found on server.")

    ext = target_path.suffix.lower()
    media_type = (
        "application/pdf"
        if ext == ".pdf"
        else "image/png"
        if ext == ".png"
        else "image/jpeg"
    )
    return Response(
        content=target_path.read_bytes(),
        media_type=media_type,
        headers={
            "Content-Disposition": f'inline; filename="{safe_name}"',
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "no-store",
        },
    )


@app.delete("/admin/agronomists/{user_id}")
def admin_remove_agronomist(
    user_id: int,
    request: Request,
    admin_user: dict = Depends(require_admin),
):
    deleted = reject_or_remove_registered_agronomist(user_id)
    if deleted is None:
        raise HTTPException(
            status_code=404,
            detail=f"Registered Agronomist account #{user_id} was not found.",
        )
    USER_HASH_TABLE.remove_user(deleted)
    record_audit_log(
        event_type="admin_reject_agronomist",
        actor_id=admin_user["id"],
        actor_identifier=admin_user["identifier"],
        target_identifier=deleted["identifier"],
        ip_address=get_client_ip(request),
        detail=f"user_id={user_id}",
    )
    doc_url = str(deleted.get("document_url") or "")
    if doc_url:
        cred_name = Path(doc_url).name
        for base_dir in (PRIVATE_CREDENTIALS_DIR, STATIC_CREDENTIALS_DIR):
            cred_path = (base_dir / cred_name).resolve()
            if base_dir.resolve() in cred_path.parents and cred_path.is_file():
                try:
                    cred_path.unlink()
                except OSError:
                    pass
    return {
        "removed": True,
        "user_id": user_id,
        "deleted_email": deleted["identifier"],
        "deleted_username": deleted.get("username", ""),
    }


@app.get("/admin/feedback-export")
def admin_feedback_export(
    _officer: Optional[dict] = Depends(enforce_agronomist_if_authenticated),
):
    records = export_feedback_records(limit=500)
    return {
        "total_records": len(records),
        "records": records,
    }


# ============================================================
# MESSAGING BOT WEBHOOK INTEGRATIONS (TELEGRAM & WHATSAPP)
# ============================================================

def _decode_base64_image(raw_b64: str) -> bytes:
    cleaned = raw_b64.split(",", 1)[-1].strip()
    data = base64.b64decode(cleaned, validate=True)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Image exceeds 10 MB limit.")
    validate_image(data)
    return data


def _validate_public_remote_url(url: str) -> None:
    parsed = urlparse((url or "").strip())
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise HTTPException(status_code=400, detail="Only public http/https URLs are permitted.")
    host = parsed.hostname.strip().lower()
    if host in ("localhost", "ip6-localhost"):
        raise HTTPException(status_code=400, detail="Access to local network URLs is blocked.")
    try:
        infos = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80))
    except socket.gaierror as exc:
        raise HTTPException(status_code=400, detail=f"Could not resolve remote host: {exc}")
    for info in infos:
        ip_str = info[4][0]
        ip_obj = ipaddress.ip_address(ip_str)
        if (
            ip_obj.is_private
            or ip_obj.is_loopback
            or ip_obj.is_link_local
            or ip_obj.is_multicast
            or ip_obj.is_reserved
            or ip_obj.is_unspecified
        ):
            raise HTTPException(status_code=400, detail="Access to private/internal network addresses is blocked.")


async def _fetch_remote_image(url: str) -> bytes:
    _validate_public_remote_url(url)
    async with httpx.AsyncClient(timeout=8.0, follow_redirects=False) as client:
        resp = await client.get(url)
        if 300 <= resp.status_code < 400:
            raise HTTPException(status_code=400, detail="Redirects are blocked for remote webhook image URLs.")
        resp.raise_for_status()
        data = resp.content
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Downloaded image exceeds 10 MB limit.")
    validate_image(data)
    return data


def _format_bot_reply_text(res: dict) -> str:
    if res.get("is_out_of_distribution"):
        return f"CropCare AI: {res.get('ood_reason') or res.get('warning')}"
    treatment = res.get("treatment") or {}
    first_cultural = (treatment.get("cultural") or ["Inspect nearby plants closely."])[0]
    first_chem = (treatment.get("chemical") or [])[:1]
    chem_line = f"\nChemical: {first_chem[0]}" if first_chem else ""
    return (
        f"CropCare AI Diagnosis\n"
        f"Condition: {res.get('disease_name')}\n"
        f"Confidence: {res.get('confidence')}%\n"
        f"Severity: {res.get('severity_level')} ({res.get('severity_percent')}%)\n"
        f"Summary: {res.get('condition_summary')}\n"
        f"Action: {first_cultural}{chem_line}"
    )


@app.post("/integrations/telegram/webhook")
async def telegram_webhook(payload: TelegramWebhookUpdate, request: Request):
    """
    Telegram Bot webhook endpoint.
    Accepts `image_base64`, `photo_url`, or Telegram `message.photo` (requires TELEGRAM_BOT_TOKEN).
    """
    expected_secret = os.getenv("TELEGRAM_SECRET_TOKEN", "").strip()
    if expected_secret:
        received_secret = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
        if not received_secret or not hmac.compare_digest(received_secret, expected_secret):
            raise HTTPException(status_code=403, detail="Invalid Telegram webhook secret.")
    status = get_model_status()
    if not status.get("model_loaded", False):
        raise HTTPException(status_code=500, detail="Model not loaded.")

    image_bytes: Optional[bytes] = None
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = (payload.message or {}).get("chat", {}).get("id")

    if payload.image_base64:
        try:
            image_bytes = _decode_base64_image(payload.image_base64)
        except Exception as err:
            raise HTTPException(status_code=400, detail=f"Invalid base64 image: {err}")
    elif payload.photo_url:
        try:
            image_bytes = await _fetch_remote_image(payload.photo_url)
        except Exception as err:
            raise HTTPException(status_code=400, detail=f"Unable to download photo_url: {err}")
    elif payload.message and payload.message.get("photo"):
        if not bot_token:
            return {
                "ok": True,
                "status": "bot_token_missing",
                "reply_text": "Set TELEGRAM_BOT_TOKEN on the server to fetch Telegram photo files automatically, or pass image_base64/photo_url.",
            }
        photos = payload.message["photo"]
        file_id = photos[-1].get("file_id")
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                file_meta = await client.get(
                    f"https://api.telegram.org/bot{bot_token}/getFile",
                    params={"file_id": file_id},
                )
                file_meta.raise_for_status()
                file_path = file_meta.json()["result"]["file_path"]
            image_bytes = await _fetch_remote_image(
                f"https://api.telegram.org/file/bot{bot_token}/{file_path}"
            )
        except Exception as err:
            raise HTTPException(status_code=400, detail=f"Telegram file download failed: {err}")
    else:
        return {
            "ok": True,
            "status": "awaiting_photo",
            "reply_text": "Please send a clear leaf photo to CropCare AI for diagnosis.",
        }

    prediction = predict_image(image_bytes)
    formatted = _format_and_persist_prediction(
        prediction,
        lang=payload.lang,
        status=status,
        persist=True,
        context_note="Telegram Bot Webhook",
        plot_tag=payload.plot_tag,
    )
    reply_text = _format_bot_reply_text(formatted)

    if bot_token and chat_id is not None:
        try:
            async with httpx.AsyncClient(timeout=6.0) as client:
                await client.post(
                    f"https://api.telegram.org/bot{bot_token}/sendMessage",
                    json={"chat_id": chat_id, "text": reply_text},
                )
        except Exception as err:
            logger.warning("Telegram sendMessage failed: %s", err)

    return {
        "ok": True,
        "reply_text": reply_text,
        "diagnosis": formatted,
    }


@app.post("/integrations/whatsapp/webhook")
async def whatsapp_webhook(
    request: Request,
    From: str = Form(""),
    Body: str = Form(""),
    MediaUrl0: str = Form(""),
    image_base64: str = Form(""),
    lang: str = Form("en"),
):
    """
    Twilio-compatible WhatsApp webhook endpoint.
    Accepts `MediaUrl0` or `image_base64` and returns TwiML XML response.
    """
    expected_wa_secret = os.getenv("WHATSAPP_WEBHOOK_SECRET", "").strip()
    if expected_wa_secret:
        received_wa_secret = request.headers.get("X-WhatsApp-Webhook-Secret", "")
        if not received_wa_secret or not hmac.compare_digest(received_wa_secret, expected_wa_secret):
            raise HTTPException(status_code=403, detail="Invalid WhatsApp webhook secret.")
    status = get_model_status()
    if not status.get("model_loaded", False):
        raise HTTPException(status_code=500, detail="Model not loaded.")

    if image_base64.strip():
        try:
            image_bytes = _decode_base64_image(image_base64)
        except Exception as err:
            raise HTTPException(status_code=400, detail=f"Invalid base64 image: {err}")
    elif MediaUrl0.strip():
        try:
            image_bytes = await _fetch_remote_image(MediaUrl0.strip())
        except Exception as err:
            raise HTTPException(status_code=400, detail=f"Unable to fetch MediaUrl0: {err}")
    else:
        twiml = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            "<Response><Message>Please attach a clear leaf image so CropCare AI can diagnose your crop.</Message></Response>"
        )
        return Response(content=twiml, media_type="application/xml")

    prediction = predict_image(image_bytes)
    note = f"WhatsApp ({From})" if From else "WhatsApp Webhook"
    if Body.strip():
        note = f"{note} | {Body.strip()[:80]}"

    formatted = _format_and_persist_prediction(
        prediction,
        lang=lang,
        status=status,
        persist=True,
        context_note=note,
    )
    reply_text = _format_bot_reply_text(formatted)
    twiml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        f"<Response><Message>{xml_escape(reply_text)}</Message></Response>"
    )
    return Response(content=twiml, media_type="application/xml")
