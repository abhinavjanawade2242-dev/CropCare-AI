from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image

from app.main import app


client = TestClient(app)


def create_test_image(format_type: str = "PNG") -> bytes:
    image = Image.new("RGB", (224, 224), color=(34, 139, 34))
    buffer = BytesIO()
    image.save(buffer, format=format_type)
    return buffer.getvalue()


def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["message"] == "Crop Disease Diagnosis API is running."


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_model_status_endpoint():
    response = client.get("/model-status")
    assert response.status_code == 200

    data = response.json()
    assert data["prediction_mode"] == "real"
    assert data["model_loaded"] is True
    assert data["model_name"] == "ResNet18"


def test_supported_classes_endpoint():
    response = client.get("/supported-classes")
    assert response.status_code == 200

    data = response.json()
    assert data["total_supported_classes"] == 38
    assert len(data["classes"]) == 38

    # Verify schema of class items
    first_class = data["classes"][0]
    assert "disease_id" in first_class
    assert "class_key" in first_class
    assert "disease_name" in first_class
    assert "crop" in first_class
    assert "disease" in first_class


def test_existing_treatment_endpoint():
    response = client.get("/treatments/Tomato___Early_blight")
    assert response.status_code == 200

    data = response.json()
    assert data["class_key"] == "Tomato___Early_blight"
    assert data["treatment"]["cause"] == "Fungal"
    assert len(data["treatment"]["summary"]) > 10
    assert len(data["treatment"]["sources"]) >= 1
    assert data["treatment"]["last_reviewed"] == "2026-12-03"
    assert "cultural" in data["treatment"]
    assert len(data["treatment"]["cultural"]) > 0
    assert "chemical" in data["treatment"]
    assert "prevention" in data["treatment"]


def test_coastal_crop_treatment_endpoint():
    response = client.get("/treatments/Paddy_Blast")
    assert response.status_code == 200

    data = response.json()
    assert data["class_key"] == "Paddy_Blast"
    assert "cultural" in data["treatment"]
    assert len(data["treatment"]["cultural"]) > 0


def test_missing_treatment_endpoint():
    response = client.get("/treatments/NonExistent_Unknown_Disease")
    assert response.status_code == 404


def test_predict_with_valid_image():
    image_bytes = create_test_image("PNG")

    response = client.post(
        "/predict",
        files={
            "file": (
                "test_leaf.png",
                image_bytes,
                "image/png"
            )
        }
    )

    assert response.status_code == 200
    data = response.json()

    assert "disease_id" in data
    assert isinstance(data["disease_id"], int)
    assert 0 <= data["disease_id"] < 38
    assert "class_key" in data
    assert "disease_name" in data
    assert "crop" in data
    assert "disease" in data
    assert len(data["cause_type"]) > 0
    assert len(data["condition_summary"]) > 10
    assert data["confidence"] > 0
    assert data["raw_confidence"] > 0
    assert data["temperature"] >= 0.5
    assert data["severity_level"] in {"None (Healthy)", "Mild", "Moderate", "Severe", "Unknown"}
    assert isinstance(data["severity_percent"], float)
    assert isinstance(data["is_out_of_distribution"], bool)
    assert data["inference_backend"] in {"pytorch", "onnx"}
    assert data["latency_ms"] > 0
    assert isinstance(data["top_predictions"], list)
    assert len(data["top_predictions"]) == 3
    assert data["top_predictions"][0]["class_key"] == data["class_key"]
    assert data["top_predictions"][0]["confidence"] >= data["top_predictions"][1]["confidence"]
    assert data["prediction_mode"] == "real"
    assert data["heatmap_url"] is not None
    assert data["heatmap_url"].startswith("/static/heatmaps/")
    assert data["heatmap_base64"] is not None
    assert len(data["heatmap_base64"]) > 0
    assert "treatment" in data
    assert "cultural" in data["treatment"]


def test_predict_oversized_image():
    oversized_bytes = b"0" * (10 * 1024 * 1024 + 1)

    response = client.post(
        "/predict",
        files={
            "file": (
                "large_leaf.jpg",
                oversized_bytes,
                "image/jpeg"
            )
        }
    )

    assert response.status_code == 413
    assert "10 MB" in response.json()["detail"]


def test_predict_heatmap_static_access():
    image_bytes = create_test_image("JPEG")

    response = client.post(
        "/predict",
        files={
            "file": (
                "test_leaf.jpg",
                image_bytes,
                "image/jpeg"
            )
        }
    )

    assert response.status_code == 200
    heatmap_url = response.json().get("heatmap_url")
    assert heatmap_url is not None

    # Test that the static heatmap file is accessible via GET
    static_response = client.get(heatmap_url)
    assert static_response.status_code == 200
    assert static_response.headers.get("content-type") == "image/png"


def test_predict_with_fake_image():
    response = client.post(
        "/predict",
        files={
            "file": (
                "fake.jpg",
                b"This is completely corrupt text not an image.",
                "image/jpeg"
            )
        }
    )

    assert response.status_code == 400
    assert "Invalid image" in response.json()["detail"]


def test_predict_with_unsupported_mime():
    response = client.post(
        "/predict",
        files={
            "file": (
                "notes.txt",
                b"Hello world",
                "text/plain"
            )
        }
    )

    assert response.status_code == 415
    assert "Upload a leaf image" in response.json()["detail"]


def test_multilingual_endpoints_kn_and_hi():
    for lang_code, expected_tomato in [("kn", "ಟೊಮೇಟೊ"), ("hi", "टमाटर")]:
        classes_res = client.get(f"/supported-classes?lang={lang_code}")
        assert classes_res.status_code == 200
        tomato_items = [
            c for c in classes_res.json()["classes"]
            if c["class_key"] == "Tomato___Early_blight"
        ]
        assert len(tomato_items) == 1
        assert tomato_items[0]["crop"] == expected_tomato

        treat_res = client.get(f"/treatments/Tomato___Early_blight?lang={lang_code}")
        assert treat_res.status_code == 200
        treat = treat_res.json()["treatment"]
        assert len(treat["summary"]) > 10
        assert len(treat["cultural"]) > 0

        img_bytes = create_test_image("PNG")
        pred_res = client.post(
            f"/predict?lang={lang_code}",
            files={"file": ("leaf.png", img_bytes, "image/png")},
        )
        assert pred_res.status_code == 200
        pred = pred_res.json()
        assert len(pred["condition_summary"]) > 10
        assert len(pred["cause_type"]) > 0


def test_sample_leaves_endpoint():
    res = client.get("/sample-leaves?lang=en")
    assert res.status_code == 200
    samples = res.json().get("samples", [])
    assert len(samples) >= 4
    first = samples[0]
    assert first["image_url"].startswith("/static/samples/")
    img_res = client.get(first["image_url"])
    assert img_res.status_code == 200


def test_predict_non_leaf_laptop_image():
    import numpy as np

    # Create synthetic laptop-like dark chassis + bright bluish screen
    arr = np.full((240, 320, 3), [42, 46, 54], dtype=np.uint8)
    arr[25:145, 35:285] = [205, 222, 245]
    laptop_img = Image.fromarray(arr, mode="RGB")
    buf = BytesIO()
    laptop_img.save(buf, format="JPEG")

    response = client.post(
        "/predict",
        files={"file": ("laptop.jpg", buf.getvalue(), "image/jpeg")},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["is_out_of_distribution"] is True
    assert len(data["ood_reason"]) > 10


def test_predict_batch_and_scans_analytics():
    from pathlib import Path

    sample_path = Path("static/samples/sample_01.jpg")
    sample_bytes = sample_path.read_bytes()

    batch_res = client.post(
        "/predict-batch?lang=en",
        files=[
            ("files", ("leaf1.jpg", sample_bytes, "image/jpeg")),
            ("files", ("leaf2.jpg", sample_bytes, "image/jpeg")),
        ],
        data={"crop_hint": "Corn", "humid_weather": "true"},
    )
    assert batch_res.status_code == 200
    bdata = batch_res.json()
    assert bdata["total_images"] == 2
    assert bdata["valid_leaf_images"] == 2
    assert bdata["consensus_result"]["scan_id"] is not None
    scan_id = bdata["consensus_result"]["scan_id"]

    scans_res = client.get("/scans?limit=10")
    assert scans_res.status_code == 200
    assert any(s["id"] == scan_id for s in scans_res.json()["scans"])

    patch_res = client.patch(f"/scans/{scan_id}", json={"notes": "Plot A check"})
    assert patch_res.status_code == 200
    assert patch_res.json()["scan"]["notes"] == "Plot A check"

    analytics_res = client.get("/analytics/summary")
    assert analytics_res.status_code == 200
    assert analytics_res.json()["total_scans"] >= 1

    del_res = client.delete(f"/scans/{scan_id}")
    assert del_res.status_code == 200


def test_weather_advisory_endpoint():
    res_safe = client.get(
        "/weather-advisory",
        params={
            "lat": 12.9716,
            "lon": 77.5946,
            "class_key": "Tomato___Early_blight",
            "lang": "en",
            "temp_c_override": 25.0,
            "humidity_override": 55.0,
            "rain_prob_override": 10.0,
            "rain_mm_override": 0.0,
            "wind_kmh_override": 6.0,
        },
    )
    assert res_safe.status_code == 200
    assert res_safe.json()["spray_window"] == "safe"
    assert res_safe.json()["source"] == "manual"

    res_avoid = client.get(
        "/weather-advisory",
        params={
            "lat": 12.9716,
            "lon": 77.5946,
            "class_key": "Potato___Late_blight",
            "lang": "kn",
            "temp_c_override": 22.0,
            "humidity_override": 90.0,
            "rain_prob_override": 80.0,
            "rain_mm_override": 4.5,
            "wind_kmh_override": 12.0,
        },
    )
    assert res_avoid.status_code == 200
    assert res_avoid.json()["spray_window"] == "avoid"
    assert res_avoid.json()["outbreak_risk"] == "high"


def test_plot_timeline_radar_and_regional_crops():
    from pathlib import Path

    sample_bytes = Path("static/samples/sample_01.jpg").read_bytes()
    plot_name = "TEST-PLOT-QR-99"

    p1 = client.post(
        "/predict?lang=en",
        files={"file": ("leaf_a.jpg", sample_bytes, "image/jpeg")},
        data={
            "plot_tag": plot_name,
            "latitude": "12.9716",
            "longitude": "77.5946",
            "leaf_quality_score": "88.5",
        },
    )
    assert p1.status_code == 200
    d1 = p1.json()
    assert d1["plot_tag"] == plot_name
    assert d1["diagnostic_triage"] is not None
    assert len(d1["diagnostic_triage"]["nutrient_lookalikes"]) >= 1
    sid = d1["scan_id"]

    plots_res = client.get("/scans/plots")
    assert plots_res.status_code == 200
    assert any(p["plot_tag"] == plot_name for p in plots_res.json()["plots"])

    tl_res = client.get(f"/scans/timeline/{plot_name}")
    assert tl_res.status_code == 200
    assert tl_res.json()["scan_count"] >= 1

    radar_res = client.get("/analytics/radar")
    assert radar_res.status_code == 200
    assert radar_res.json()["total_geotagged"] >= 1
    assert len(radar_res.json()["clusters"]) >= 1

    reg_res = client.get("/regional-crops?lang=kn")
    assert reg_res.status_code == 200
    reg_payload = reg_res.json()
    assert reg_payload["total"] >= 3
    expected_supported = bool(reg_payload.get("regional_model_loaded"))
    assert all(c["is_ai_model_supported"] is expected_supported for c in reg_payload["crops"])

    if sid:
        client.delete(f"/scans/{sid}")


def test_telegram_and_whatsapp_webhooks():
    import base64
    from pathlib import Path

    sample_bytes = Path("static/samples/sample_01.jpg").read_bytes()
    b64_str = base64.b64encode(sample_bytes).decode("ascii")

    tg_res = client.post(
        "/integrations/telegram/webhook",
        json={"image_base64": b64_str, "lang": "en", "plot_tag": "TG-PLOT"},
    )
    assert tg_res.status_code == 200
    tg_data = tg_res.json()
    assert tg_data["ok"] is True
    assert "CropCare AI" in tg_data["reply_text"]
    assert tg_data["diagnosis"]["scan_id"] is not None
    client.delete(f"/scans/{tg_data['diagnosis']['scan_id']}")

    wa_res = client.post(
        "/integrations/whatsapp/webhook",
        data={"From": "whatsapp:+919999999999", "image_base64": b64_str, "lang": "en"},
    )
    assert wa_res.status_code == 200
    assert "application/xml" in wa_res.headers.get("content-type", "")
    assert "<Message>" in wa_res.text
    assert "CropCare AI" in wa_res.text


def test_tiny_image_rejected_and_feedback_loop():
    from pathlib import Path

    # Minimum 32x32 resolution guard
    tiny = Image.new("RGB", (16, 16), color=(60, 140, 60))
    tiny_buf = BytesIO()
    tiny.save(tiny_buf, format="PNG")
    tiny_res = client.post(
        "/predict",
        files={"file": ("tiny.png", tiny_buf.getvalue(), "image/png")},
    )
    assert tiny_res.status_code == 400
    assert "too small" in tiny_res.json()["detail"].lower()

    # Feedback submission & cleanup
    sample_bytes = Path("static/samples/sample_01.jpg").read_bytes()
    pred_res = client.post(
        "/predict",
        files={"file": ("leaf.jpg", sample_bytes, "image/jpeg")},
    )
    assert pred_res.status_code == 200
    scan_id = pred_res.json()["scan_id"]
    assert scan_id is not None

    fb_res = client.post(
        f"/scans/{scan_id}/feedback",
        json={"user_feedback": "accurate", "corrected_label": ""},
    )
    assert fb_res.status_code == 200
    assert fb_res.json()["scan"]["user_feedback"] == "accurate"

    summary = client.get("/analytics/summary").json()
    assert summary["feedback_total"] >= 1
    assert summary["confirmed_accurate"] >= 1

    client.delete(f"/scans/{scan_id}")


def test_regional_model_predictions_on_real_crops():
    from pathlib import Path

    status = client.get("/model-status").json()
    assert status["regional_model_loaded"] is True
    assert status["plantvillage_classes_count"] == 38
    assert status["regional_classes_count"] == 12
    assert status["total_classes_count"] == 50

    sup_all = client.get("/supported-classes?include_regional=true").json()
    assert sup_all["total_supported_classes"] == 50

    # Strictly leaf-only regional images must succeed
    datasets_dir = Path("..") / "crop-disease-data model traning" / "data"
    samples_to_check = [
        (datasets_dir / "Paddy" / "train_images" / "blast", "paddy", "Paddy___"),
        (datasets_dir / "Coconut Tree Disease Dataset" / "Gray Leaf Spot", "coconut", "Coconut___"),
        (datasets_dir / "Arecanut" / "train" / "2", "arecanut", "Arecanut___"),
    ]
    for folder, hint, expected_prefix in samples_to_check:
        if not folder.exists():
            continue
        img_path = next(folder.iterdir())
        res = client.post(
            "/predict?lang=en",
            files={"file": (img_path.name, img_path.read_bytes(), "image/jpeg")},
            data={"crop_scope": "regional", "crop_hint": hint},
        )
        assert res.status_code == 200
        data = res.json()
        assert data["crop_scope"] == "regional"
        assert data["plant_part"] == "leaf"
        assert data["is_out_of_distribution"] is False
        assert data["class_key"].startswith(expected_prefix)
        if data.get("scan_id"):
            client.delete(f"/scans/{data['scan_id']}")

    # Strictly reject non-leaf brown bark/nut synthetic image even in regional scope
    import numpy as np

    bark_arr = np.full((224, 224, 3), [110, 80, 62], dtype=np.uint8)
    bark_img = Image.fromarray(bark_arr, mode="RGB")
    buf = BytesIO()
    bark_img.save(buf, format="JPEG")
    nonleaf_res = client.post(
        "/predict?lang=en",
        files={"file": ("bark.jpg", buf.getvalue(), "image/jpeg")},
        data={"crop_scope": "regional", "crop_hint": "arecanut"},
    )
    assert nonleaf_res.status_code == 200
    assert nonleaf_res.json()["is_out_of_distribution"] is True


def test_farms_spray_rotation_consultations_soil_and_krishi_directory():
    from pathlib import Path

    # 1. Farm Profile creation & listing
    farm_res = client.post(
        "/farms",
        json={"name": "Cauvery Test Farm", "owner_name": "Abhi", "location": "Mandya", "role": "farmer", "area_acres": 4.5},
    )
    assert farm_res.status_code == 200
    assert farm_res.json()["farm"]["name"] == "Cauvery Test Farm"

    farms_list = client.get("/farms").json()["farms"]
    assert any(f["name"] == "Cauvery Test Farm" for f in farms_list)

    # 2. Predict with growth_stage + farm_name returns yield_risk + frac_candidates
    sample_bytes = Path("static/samples/sample_01.jpg").read_bytes()
    pred = client.post(
        "/predict?lang=en",
        files={"file": ("leaf.jpg", sample_bytes, "image/jpeg")},
        data={"farm_name": "Cauvery Test Farm", "growth_stage": "flowering", "plot_tag": "Plot-ROT-1"},
    )
    assert pred.status_code == 200
    pdata = pred.json()
    assert pdata["farm_name"] == "Cauvery Test Farm"
    assert pdata["growth_stage"] == "flowering"
    assert pdata["yield_risk"] is not None
    assert pdata["yield_risk"]["risk_level"] in ("Low", "Mild", "Moderate", "High")
    assert "estimated_unmanaged_loss_band" in pdata["yield_risk"]
    assert isinstance(pdata["frac_candidates"], list)
    if pdata.get("scan_id"):
        client.delete(f"/scans/{pdata['scan_id']}")

    # 3. FRAC spray log consecutive repeat detection
    s1 = client.post(
        "/spray-logs",
        json={"farm_name": "Cauvery Test Farm", "plot_tag": "Plot-ROT-1", "product_name": "Amistar", "frac_code": "FRAC 11"},
    )
    assert s1.status_code == 200
    s2 = client.post(
        "/spray-logs",
        json={"farm_name": "Cauvery Test Farm", "plot_tag": "Plot-ROT-1", "product_name": "Quadris", "frac_code": "FRAC 11"},
    )
    assert s2.status_code == 200
    assert s2.json()["rotation_warning"] is not None
    assert "FRAC 11" in s2.json()["rotation_warning"]

    # 4. Consultation queue create & officer reply lifecycle
    c_create = client.post(
        "/consultations",
        json={
            "farm_name": "Cauvery Test Farm",
            "location": "Mandya Plot-ROT-1",
            "crop": "Corn",
            "disease_name": "Northern Leaf Blight",
            "confidence": 82.5,
            "severity_percent": 22.0,
            "question": "Confirm Azoxystrobin spray timing?",
        },
    )
    assert c_create.status_code == 200
    tid = c_create.json()["ticket"]["id"]
    c_reply = client.patch(
        f"/consultations/{tid}",
        json={"officer_reply": "Spray Azoxystrobin in morning wind-calm window.", "status": "resolved"},
    )
    assert c_reply.status_code == 200
    assert c_reply.json()["ticket"]["status"] == "resolved"

    # 5. Soil NPK/pH advisory & Haversine KVK directory
    soil_res = client.post(
        "/soil-advisory?lang=en",
        json={"crop": "Tomato", "n_level": "high", "p_level": "optimal", "k_level": "low", "ph": 5.1},
    )
    assert soil_res.status_code == 200
    sdata = soil_res.json()
    assert len(sdata["recommendations"]) >= 2
    assert len(sdata["disease_interaction_warnings"]) >= 1

    kvk_res = client.get("/krishi-directory?lat=12.97&lon=77.59")
    assert kvk_res.status_code == 200
    kdata = kvk_res.json()
    assert len(kdata["centers"]) >= 4
    assert kdata["centers"][0]["distance_km"] is not None
    assert len(kdata["official_portals"]) >= 3


def test_auth_rbac_reminders_triage_and_feedback_export(monkeypatch):
    from pathlib import Path
    import re
    import smtplib
    import sqlite3
    import uuid
    import app.auth_service as auth_service
    import app.main as main_module
    from app.database import DB_PATH, _get_connection

    client.cookies.clear()
    # 1. Unauthenticated /auth/me fails with 401
    assert client.get("/auth/me").status_code == 401

    farmer_email = f"farmer_{uuid.uuid4().hex[:6]}@example.com"
    officer_email = f"officer_{uuid.uuid4().hex[:6]}@example.com"
    test_lic = f"TEST-ICAR-{uuid.uuid4().hex[:6].upper()}"
    with _get_connection() as conn:
        conn.execute(
            """
            INSERT INTO agronomist_registry (license_id, dob, qualification, issuing_body, full_name, is_active)
            VALUES (?, ?, ?, ?, ?, 1)
            """,
            (test_lic, "1990-07-15", "M.Sc. (Plant Pathology)", "UAS Test Board", "Dr. Test Officer"),
        )
        conn.commit()

    # Isolate from live .env during automated test run
    monkeypatch.setattr(auth_service, "_load_dotenv_file", lambda: None)
    main_module._RATE_BUCKETS.clear()
    with sqlite3.connect(str(DB_PATH)) as _conn:
        _conn.execute("DELETE FROM auth_rate_limits")
        _conn.commit()
    auth_service._OTP_REQUESTS.clear()
    auth_service._LOGIN_FAILURES.clear()
    monkeypatch.delenv("SMTP_HOST", raising=False)
    monkeypatch.delenv("SMTP_USER", raising=False)
    monkeypatch.delenv("SMTP_PASSWORD", raising=False)

    # SMS channel must always be rejected (WhatsApp or Email only)
    sms_reject = client.post(
        "/auth/request-otp",
        json={"identifier": "+919876543210", "channel": "sms", "purpose": "register"},
    )
    assert sms_reject.status_code == 400
    assert "SMS" in sms_reject.json()["detail"]

    # Unconfigured WhatsApp returns 503 cleanly (never falls back to SMS or exposes OTP)
    monkeypatch.delenv("WHAPI_API_TOKEN", raising=False)
    monkeypatch.delenv("WHATSAPP_PHONE_NUMBER_ID", raising=False)
    monkeypatch.delenv("WHATSAPP_ACCESS_TOKEN", raising=False)
    monkeypatch.delenv("TWILIO_ACCOUNT_SID", raising=False)
    monkeypatch.delenv("TWILIO_AUTH_TOKEN", raising=False)
    monkeypatch.delenv("TWILIO_WHATSAPP_FROM", raising=False)
    wa_unconfigured = client.post(
        "/auth/request-otp",
        json={"identifier": "+919876543210", "channel": "whatsapp", "purpose": "register"},
    )
    assert wa_unconfigured.status_code == 503

    # Without SMTP configured, OTP endpoint returns HTTP 503 cleanly (never exposes OTP!)
    unconfigured = client.post(
        "/auth/request-otp",
        json={"identifier": farmer_email, "purpose": "register"},
    )
    assert unconfigured.status_code == 503

    # Configure SMTP via monkeypatch and capture outbound delivered emails exclusively
    sent_emails: dict[str, str] = {}

    class _FakeSMTP:
        def __init__(self, host, port, timeout=10):
            self.host = host
            self.port = port

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def starttls(self):
            return None

        def login(self, user, password):
            return None

        def send_message(self, msg):
            sent_emails[str(msg["To"])] = msg.get_content()

    monkeypatch.setenv("SMTP_HOST", "smtp.example.local")
    monkeypatch.setenv("SMTP_PORT", "587")
    monkeypatch.setenv("SMTP_USER", "noreply@example.local")
    monkeypatch.setenv("SMTP_PASSWORD", "test-app-pass")
    monkeypatch.setattr(smtplib, "SMTP", _FakeSMTP)

    # Reject registration without prior Email OTP verification token
    no_otp_reg = client.post(
        "/auth/register",
        data={
            "email": farmer_email,
            "verification_token": "invalid.token",
            "username": f"kisan_{uuid.uuid4().hex[:6]}",
            "password": "pass1234",
            "role": "farmer",
        },
    )
    assert no_otp_reg.status_code == 403

    # Step 1 & 2 Registration: Request Email OTP (never leaked) -> Verify Email OTP -> Get verification_token
    otp_req_f = client.post(
        "/auth/request-otp",
        json={"identifier": farmer_email, "purpose": "register"},
    )
    assert otp_req_f.status_code == 200
    f_ch = otp_req_f.json()
    assert f_ch["channel"] == "email"
    assert f_ch["delivery_mode"] == "smtp_email"
    assert "dev_otp_preview" not in f_ch
    f_otp = re.search(r"(\d{6})", sent_emails[farmer_email]).group(1)

    v_f = client.post(
        "/auth/verify-email-otp",
        json={"challenge_id": f_ch["challenge_id"], "identifier": farmer_email, "otp_code": f_otp, "purpose": "register"},
    )
    assert v_f.status_code == 200
    f_stage_tok = v_f.json()["verification_token"]

    # Enforce strict username regex (alphanumeric + '_' ONLY)
    bad_user = client.post(
        "/auth/register",
        data={
            "email": farmer_email,
            "verification_token": f_stage_tok,
            "username": "bad-name!",
            "password": "pass1234",
            "role": "farmer",
        },
    )
    assert bad_user.status_code == 400

    farmer_username = f"kisan_{uuid.uuid4().hex[:6]}"
    reg_f = client.post(
        "/auth/register",
        data={
            "email": farmer_email,
            "verification_token": f_stage_tok,
            "username": farmer_username,
            "display_name": "Kisan Demo",
            "password": "pass1234",
            "role": "farmer",
        },
    )
    assert reg_f.status_code == 200
    f_token = reg_f.json()["access_token"]
    f_headers = {"Authorization": f"Bearer {f_token}"}
    assert reg_f.json()["user"]["username"] == farmer_username

    # Verify Hash Table stores metadata cleanly without any password fields
    ht_entry = auth_service.USER_HASH_TABLE.get(farmer_username)
    assert ht_entry is not None
    assert ht_entry["identifier"] == farmer_email
    assert "password" not in ht_entry
    assert "password_hash" not in ht_entry
    client.cookies.clear()
    assert client.get("/auth/hash-table-stats").status_code == 401
    assert client.get("/auth/hash-table-stats", headers=f_headers).status_code == 403
    adm_ht_login = client.post("/auth/login", json={"identifier": "Admin", "password": "Admi3877"})
    assert adm_ht_login.status_code == 200
    adm_ht_headers = {"Authorization": f"Bearer {adm_ht_login.json()['access_token']}"}
    stats = client.get("/auth/hash-table-stats", headers=adm_ht_headers).json()
    assert stats["stores_passwords"] is False
    assert stats["entries"] >= 2
    client.cookies.clear()

    # Expert (Agronomist) Registration: Email OTP -> Credential Check + Proof Document Upload
    otp_req_o = client.post(
        "/auth/request-otp",
        json={"identifier": officer_email, "purpose": "register"},
    )
    assert otp_req_o.status_code == 200
    o_otp = re.search(r"(\d{6})", sent_emails[officer_email]).group(1)
    v_o = client.post(
        "/auth/verify-email-otp",
        json={
            "challenge_id": otp_req_o.json()["challenge_id"],
            "identifier": officer_email,
            "otp_code": o_otp,
            "purpose": "register",
        },
    )
    assert v_o.status_code == 200
    o_stage_tok = v_o.json()["verification_token"]

    officer_username = f"expert_{uuid.uuid4().hex[:6]}"
    pdf_bytes = b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\n%%EOF"

    missing_doc_reg = client.post(
        "/auth/register",
        data={
            "email": officer_email,
            "verification_token": o_stage_tok,
            "username": officer_username,
            "password": "pass1234",
            "role": "agronomist",
            "license_id": test_lic,
            "dob": "1990-07-15",
            "qualification": "M.Sc. (Plant Pathology)",
        },
    )
    assert missing_doc_reg.status_code == 400

    reg_o = client.post(
        "/auth/register",
        data={
            "email": officer_email,
            "verification_token": o_stage_tok,
            "username": officer_username,
            "display_name": "Dr. Test Officer",
            "password": "pass1234",
            "role": "agronomist",
            "license_id": test_lic,
            "dob": "1990-07-15",
            "qualification": "M.Sc. (Plant Pathology)",
            "issuing_body": "ICAR Test Board",
        },
        files={"document": ("degree.pdf", pdf_bytes, "application/pdf")},
    )
    assert reg_o.status_code == 200
    o_id = reg_o.json()["user"]["id"]
    o_token = reg_o.json()["access_token"]
    o_headers = {"Authorization": f"Bearer {o_token}"}
    assert reg_o.json()["user"]["is_verified"] is False
    assert reg_o.json()["user"]["license_id"] == test_lic
    assert reg_o.json()["user"]["document_url"].startswith("/admin/agronomists/credential/cred_")

    # Admin confirms registered agronomist before officer actions unlock
    adm_verify_login = client.post(
        "/auth/login",
        json={"identifier": "Admin", "password": "Admi3877"},
    )
    assert adm_verify_login.status_code == 200
    adm_v_headers = {"Authorization": f"Bearer {adm_verify_login.json()['access_token']}"}
    confirm_o = client.post(f"/admin/agronomists/{o_id}/verify", headers=adm_v_headers)
    assert confirm_o.status_code == 200
    assert confirm_o.json()["agronomist"]["is_verified"] is True

    # Direct login by EITHER username+password OR email+password (NO OTP needed on login!)
    login_by_username = client.post(
        "/auth/login",
        json={"identifier": officer_username, "password": "pass1234"},
    )
    assert login_by_username.status_code == 200
    assert login_by_username.json()["user"]["role"] == "agronomist"

    login_by_email = client.post(
        "/auth/login",
        json={"identifier": farmer_email, "password": "pass1234"},
    )
    assert login_by_email.status_code == 200
    assert login_by_email.json()["user"]["username"] == farmer_username

    # Forgot Password flow via Email OTP
    forgot_req = client.post(
        "/auth/request-otp",
        json={"identifier": farmer_email, "purpose": "reset"},
    )
    assert forgot_req.status_code == 200
    r_otp = re.search(r"(\d{6})", sent_emails[farmer_email]).group(1)
    v_reset = client.post(
        "/auth/verify-email-otp",
        json={
            "challenge_id": forgot_req.json()["challenge_id"],
            "identifier": farmer_email,
            "otp_code": r_otp,
            "purpose": "reset",
        },
    )
    assert v_reset.status_code == 200
    reset_res = client.post(
        "/auth/reset-password",
        json={
            "email": farmer_email,
            "reset_token": v_reset.json()["verification_token"],
            "new_password": "newpass99",
        },
    )
    assert reset_res.status_code == 200
    client.cookies.clear()
    assert client.post("/auth/login", json={"identifier": farmer_username, "password": "pass1234"}).status_code == 401
    # Session issued before password reset is immediately invalidated (401)
    assert client.get("/auth/me", headers=f_headers).status_code == 401
    new_login = client.post("/auth/login", json={"identifier": farmer_username, "password": "newpass99"})
    assert new_login.status_code == 200
    f_headers = {"Authorization": f"Bearer {new_login.json()['access_token']}"}

    me_res = client.get("/auth/me", headers=f_headers)
    assert me_res.status_code == 200
    assert me_res.json()["user"]["role"] == "farmer"

    # 2. Persistent scan image_url snapshot & auto-inheritance on consultation ticket
    sample_bytes = Path("static/samples/sample_01.jpg").read_bytes()
    pred = client.post(
        "/predict?lang=en",
        files={"file": ("leaf.jpg", sample_bytes, "image/jpeg")},
        data={"farm_name": "Auth Farm", "plot_tag": "Plot-AUTH-1"},
        headers=f_headers,
    )
    assert pred.status_code == 200
    pdata = pred.json()
    assert pdata["image_url"].startswith("/static/uploads/scan_")
    assert client.get(pdata["image_url"]).status_code == 200

    ticket_res = client.post(
        "/consultations",
        json={
            "scan_id": pdata["scan_id"],
            "farm_name": "Auth Farm",
            "crop": pdata["crop"],
            "disease_name": pdata["disease_name"],
            "confidence": pdata["confidence"],
            "question": "Check leaf thumbnail please",
        },
        headers=f_headers,
    )
    assert ticket_res.status_code == 200
    tid = ticket_res.json()["ticket"]["id"]
    assert ticket_res.json()["ticket"]["image_url"] == pdata["image_url"]

    # 3. RBAC enforcement: Farmer token blocked (403) from replying or exporting feedback; Agronomist allowed (200)
    forbidden_reply = client.patch(
        f"/consultations/{tid}",
        json={"officer_reply": "Unauthorized reply", "status": "resolved"},
        headers=f_headers,
    )
    assert forbidden_reply.status_code == 403
    assert client.get("/admin/feedback-export", headers=f_headers).status_code == 403

    ok_reply = client.patch(
        f"/consultations/{tid}",
        json={"officer_reply": "Verified by extension officer", "status": "resolved"},
        headers=o_headers,
    )
    assert ok_reply.status_code == 200
    assert ok_reply.json()["ticket"]["status"] == "resolved"

    exp_res = client.get("/admin/feedback-export", headers=o_headers)
    assert exp_res.status_code == 200
    assert "records" in exp_res.json()

    # 4. Due reminders, symptom triage & honest Agmarknet reference mode
    rem_res = client.get("/reminders/due?farm_name=Auth%20Farm&lang=en")
    assert rem_res.status_code == 200
    assert "reminders" in rem_res.json()

    triage_res = client.post(
        "/symptom-triage?lang=en",
        json={"crop": "Rice (Paddy)", "chlorosis_pattern": "interveinal", "pest_sign": "honeydew_curling", "plant_part": "leaf"},
    )
    assert triage_res.status_code == 200
    assert triage_res.json()["source"] == "agronomic_visual_key"
    assert len(triage_res.json()["matches"]) >= 2

    ag_res = client.get("/agmarket-reference?commodity=Tomato")
    assert ag_res.status_code == 200
    assert ag_res.json()["mode"] == "portal_links_only"

    if pdata.get("scan_id"):
        client.delete(f"/scans/{pdata['scan_id']}")

    from app.database import DB_PATH
    import sqlite3
    with sqlite3.connect(str(DB_PATH)) as _conn:
        _conn.execute(
            "DELETE FROM users WHERE LOWER(identifier) IN (?, ?)",
            (farmer_email.lower(), officer_email.lower()),
        )
        _conn.commit()


def test_admin_agronomist_management_strict_rbac(monkeypatch):
    import re
    import smtplib
    import sqlite3
    import uuid
    from app import auth_service, main as main_module
    from app.database import DB_PATH, get_user_by_identifier

    client.cookies.clear()

    monkeypatch.setattr(auth_service, "_load_dotenv_file", lambda: None)
    main_module._RATE_BUCKETS.clear()
    with sqlite3.connect(str(DB_PATH)) as _conn:
        _conn.execute("DELETE FROM auth_rate_limits")
        _conn.commit()
    auth_service._OTP_REQUESTS.clear()
    auth_service._LOGIN_FAILURES.clear()

    sent_emails = {}

    class _FakeSMTP:
        def __init__(self, host, port, timeout=15):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def starttls(self):
            pass

        def login(self, user, password):
            pass

        def send_message(self, msg):
            sent_emails[str(msg["To"])] = msg.get_content()

    monkeypatch.setenv("SMTP_HOST", "smtp.example.local")
    monkeypatch.setenv("SMTP_PORT", "587")
    monkeypatch.setenv("SMTP_USER", "noreply@example.local")
    monkeypatch.setenv("SMTP_PASSWORD", "test-app-pass")
    monkeypatch.setattr(smtplib, "SMTP", _FakeSMTP)

    def _verify_email(email: str) -> str:
        req = client.post("/auth/request-otp", json={"identifier": email, "purpose": "register"})
        assert req.status_code == 200
        otp = re.search(r"(\d{6})", sent_emails[email]).group(1)
        ver = client.post(
            "/auth/verify-email-otp",
            json={
                "challenge_id": req.json()["challenge_id"],
                "identifier": email,
                "otp_code": otp,
                "purpose": "register",
            },
        )
        assert ver.status_code == 200
        return ver.json()["verification_token"]

    # 1. Self-registration as admin is strictly rejected (403)
    sneaky_email = f"sneaky_{uuid.uuid4().hex[:8]}@example.com"
    sneaky_tok = _verify_email(sneaky_email)
    self_admin = client.post(
        "/auth/register",
        data={
            "email": sneaky_email,
            "verification_token": sneaky_tok,
            "username": f"sneaky_{uuid.uuid4().hex[:6]}",
            "password": "pass1234",
            "role": "admin",
        },
    )
    assert self_admin.status_code == 403

    # 2. Register a normal farmer; verify farmer is blocked (403) from /admin/agronomists
    farmer_email = f"f_adm_{uuid.uuid4().hex[:8]}@example.com"
    f_tok = _verify_email(farmer_email)
    reg_f = client.post(
        "/auth/register",
        data={
            "email": farmer_email,
            "verification_token": f_tok,
            "username": f"fadm_{uuid.uuid4().hex[:6]}",
            "password": "pass1234",
            "role": "farmer",
        },
    )
    assert reg_f.status_code == 200
    f_headers = {"Authorization": f"Bearer {reg_f.json()['access_token']}"}
    client.cookies.clear()
    assert client.get("/admin/agronomists").status_code == 401
    assert client.get("/admin/agronomists", headers=f_headers).status_code == 403

    # 3. Verify default Admin login (Admin / cropcareai2242@gmail.com) and custom env bootstrap
    default_adm = client.post(
        "/auth/login",
        json={"identifier": "Admin", "password": "Admi3877"},
    )
    assert default_adm.status_code == 200
    assert default_adm.json()["user"]["role"] == "admin"
    assert default_adm.json()["user"]["identifier"] == "cropcareai2242@gmail.com"
    default_adm_email = client.post(
        "/auth/login",
        json={"identifier": "cropcareai2242@gmail.com", "password": "Admi3877"},
    )
    assert default_adm_email.status_code == 200
    assert default_adm_email.json()["user"]["role"] == "admin"

    admin_email = f"admin_{uuid.uuid4().hex[:6]}@cropcare.local"
    admin_user = f"adm_{uuid.uuid4().hex[:6]}"
    monkeypatch.setenv("ADMIN_EMAIL", admin_email)
    monkeypatch.setenv("ADMIN_USERNAME", admin_user)
    monkeypatch.setenv("ADMIN_PASSWORD", "AdminPass!99")
    main_module._bootstrap_admin_from_env()

    adm_login = client.post(
        "/auth/login",
        json={"identifier": admin_user, "password": "AdminPass!99"},
    )
    assert adm_login.status_code == 200
    assert adm_login.json()["user"]["role"] == "admin"
    adm_headers = {"Authorization": f"Bearer {adm_login.json()['access_token']}"}

    # 4. Registered Agronomist starts as Pending until Admin verifies & confirms
    new_lic = f"AGR-OPEN-{uuid.uuid4().hex[:6].upper()}"
    exp_email = f"exp_adm_{uuid.uuid4().hex[:8]}@example.com"
    exp_stage = _verify_email(exp_email)
    exp_username = f"exp_{uuid.uuid4().hex[:6]}"
    pdf_bytes = b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\n%%EOF"
    reg_exp = client.post(
        "/auth/register",
        data={
            "email": exp_email,
            "verification_token": exp_stage,
            "username": exp_username,
            "display_name": "Dr. Pending Officer",
            "password": "pass1234",
            "role": "agronomist",
            "license_id": new_lic,
            "dob": "1988-05-20",
            "qualification": "Ph.D. (Agronomy)",
            "issuing_body": "ICAR Test Board",
        },
        files={"document": ("degree.pdf", pdf_bytes, "application/pdf")},
    )
    assert reg_exp.status_code == 200
    exp_user = reg_exp.json()["user"]
    exp_id = exp_user["id"]
    assert exp_user["role"] == "agronomist"
    assert exp_user["is_verified"] is False
    exp_headers = {"Authorization": f"Bearer {reg_exp.json()['access_token']}"}
    client.cookies.clear()
    assert client.get("/admin/agronomists", headers=exp_headers).status_code == 403

    # Manual add route is not exposed (Admin only verifies registered agronomists)
    assert client.post("/admin/agronomists", json={}, headers=adm_headers).status_code == 405

    t_res = client.post(
        "/consultations",
        json={
            "farm_name": "Admin Scope Farm",
            "crop": "Tomato",
            "disease_name": "Early Blight",
            "confidence": 81.0,
            "question": "Scope check",
        },
        headers=f_headers,
    )
    assert t_res.status_code == 200
    tid = t_res.json()["ticket"]["id"]

    # Unconfirmed Agronomist is blocked (403) until Admin confirms
    assert (
        client.patch(
            f"/consultations/{tid}",
            json={"officer_reply": "Pending officer cannot reply", "status": "resolved"},
            headers=exp_headers,
        ).status_code
        == 403
    )
    assert client.get("/admin/feedback-export", headers=exp_headers).status_code == 403

    # Admin inspects registered agronomists and sees the pending applicant + proof document URL
    list_res = client.get("/admin/agronomists", headers=adm_headers)
    assert list_res.status_code == 200
    matched = [item for item in list_res.json()["agronomists"] if item["id"] == exp_id]
    assert len(matched) == 1
    assert matched[0]["is_verified"] is False
    assert matched[0]["document_url"].startswith("/admin/agronomists/credential/cred_")

    # 5. Admin confirms the registered Agronomist -> officer endpoints unlock immediately
    verify_res = client.post(f"/admin/agronomists/{exp_id}/verify", headers=adm_headers)
    assert verify_res.status_code == 200
    assert verify_res.json()["agronomist"]["is_verified"] is True
    assert (
        client.patch(
            f"/consultations/{tid}",
            json={"officer_reply": "Verified by confirmed Agronomist", "status": "resolved"},
            headers=exp_headers,
        ).status_code
        == 200
    )

    # 6. Admin is strictly scoped to verify/reject agronomists ONLY (403 on consultation reply & feedback-export)
    assert (
        client.patch(
            f"/consultations/{tid}",
            json={"officer_reply": "Admin must not reply", "status": "resolved"},
            headers=adm_headers,
        ).status_code
        == 403
    )
    assert client.get("/admin/feedback-export", headers=adm_headers).status_code == 403

    # 7. Admin rejects/removes the agronomist -> permanently deleted from users & USER_HASH_TABLE
    del_res = client.delete(f"/admin/agronomists/{exp_id}", headers=adm_headers)
    assert del_res.status_code == 200
    assert del_res.json()["removed"] is True
    assert del_res.json()["deleted_email"] == exp_email

    assert get_user_by_identifier(exp_email) is None
    assert auth_service.USER_HASH_TABLE.get(exp_username) is None
    assert auth_service.USER_HASH_TABLE.get(exp_email) is None
    assert client.post("/auth/login", json={"identifier": exp_username, "password": "pass1234"}).status_code == 401
    assert client.get("/auth/me", headers=exp_headers).status_code == 401
    assert (
        client.patch(
            f"/consultations/{tid}",
            json={"officer_reply": "Removed officer blocked", "status": "resolved"},
            headers=exp_headers,
        ).status_code
        in (401, 403)
    )

    # Deleting already-removed agronomist returns 404
    assert client.delete(f"/admin/agronomists/{exp_id}", headers=adm_headers).status_code == 404

    from app.database import DB_PATH
    import sqlite3
    with sqlite3.connect(str(DB_PATH)) as _conn:
        _conn.execute(
            "DELETE FROM users WHERE LOWER(identifier) IN (?, ?)",
            (farmer_email.lower(), admin_email.lower()),
        )
        _conn.commit()


def test_security_hardening_controls(monkeypatch):
    import re
    import smtplib
    import sqlite3
    import uuid
    from pathlib import Path
    from app import auth_service, main as main_module
    from app.database import DB_PATH

    monkeypatch.setattr(auth_service, "_load_dotenv_file", lambda: None)
    main_module._RATE_BUCKETS.clear()
    with sqlite3.connect(str(DB_PATH)) as _conn:
        _conn.execute("DELETE FROM auth_rate_limits")
        _conn.commit()
    auth_service._OTP_REQUESTS.clear()
    auth_service._LOGIN_FAILURES.clear()

    # 1. OWASP security headers & static credential block
    health = client.get("/health")
    assert health.status_code == 200
    assert health.headers.get("x-content-type-options") == "nosniff"
    assert health.headers.get("x-frame-options") == "DENY"
    assert health.headers.get("referrer-policy") == "strict-origin-when-cross-origin"
    assert client.get("/static/credentials/cred_test.pdf").status_code == 403

    sent_emails = {}

    class _FakeSMTP:
        def __init__(self, host, port, timeout=15):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def starttls(self):
            pass

        def login(self, user, password):
            pass

        def send_message(self, msg):
            sent_emails[str(msg["To"])] = msg.get_content()

    monkeypatch.setenv("SMTP_HOST", "smtp.example.local")
    monkeypatch.setenv("SMTP_PORT", "587")
    monkeypatch.setenv("SMTP_USER", "noreply@example.local")
    monkeypatch.setenv("SMTP_PASSWORD", "test-app-pass")
    monkeypatch.setattr(smtplib, "SMTP", _FakeSMTP)

    def _verify_email(email: str) -> str:
        req = client.post("/auth/request-otp", json={"identifier": email, "purpose": "register"})
        assert req.status_code == 200
        otp = re.search(r"(\d{6})", sent_emails[email]).group(1)
        ver = client.post(
            "/auth/verify-email-otp",
            json={
                "challenge_id": req.json()["challenge_id"],
                "identifier": email,
                "otp_code": otp,
                "purpose": "register",
            },
        )
        assert ver.status_code == 200
        return ver.json()["verification_token"]

    # 2. Password strength enforcement (rejects <8 chars or missing digit)
    e1 = f"sec1_{uuid.uuid4().hex[:6]}@example.com"
    t1 = _verify_email(e1)
    assert (
        client.post(
            "/auth/register",
            data={
                "email": e1,
                "verification_token": t1,
                "username": f"sec1_{uuid.uuid4().hex[:6]}",
                "password": "short",
                "role": "farmer",
            },
        ).status_code
        == 400
    )
    assert (
        client.post(
            "/auth/register",
            data={
                "email": e1,
                "verification_token": t1,
                "username": f"sec1_{uuid.uuid4().hex[:6]}",
                "password": "onlyletters",
                "role": "farmer",
            },
        ).status_code
        == 400
    )

    u1_name = f"sec1_{uuid.uuid4().hex[:6]}"
    r1 = client.post(
        "/auth/register",
        data={
            "email": e1,
            "verification_token": t1,
            "username": u1_name,
            "password": "ValidPass123",
            "role": "farmer",
        },
    )
    assert r1.status_code == 200
    assert "no-store" in r1.headers.get("cache-control", "")
    u1_headers = {"Authorization": f"Bearer {r1.json()['access_token']}"}

    # 3. Private Agronomist credential document download requires Admin token ONLY
    e2 = f"sec_exp_{uuid.uuid4().hex[:6]}@example.com"
    t2 = _verify_email(e2)
    pdf_bytes = b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\n%%EOF"
    r2 = client.post(
        "/auth/register",
        data={
            "email": e2,
            "verification_token": t2,
            "username": f"secexp_{uuid.uuid4().hex[:6]}",
            "display_name": "Dr. Secure Expert",
            "password": "ValidPass123",
            "role": "agronomist",
            "license_id": f"SEC-{uuid.uuid4().hex[:6].upper()}",
            "dob": "1989-02-14",
            "qualification": "M.Sc. (Plant Pathology)",
        },
        files={"document": ("proof.pdf", pdf_bytes, "application/pdf")},
    )
    assert r2.status_code == 200
    exp_id = r2.json()["user"]["id"]
    client.cookies.clear()
    assert client.get(f"/admin/agronomists/{exp_id}/document").status_code == 401
    assert client.get(f"/admin/agronomists/{exp_id}/document", headers=u1_headers).status_code == 403

    adm = client.post("/auth/login", json={"identifier": "Admin", "password": "Admi3877"})
    assert adm.status_code == 200
    adm_headers = {"Authorization": f"Bearer {adm.json()['access_token']}"}
    doc_resp = client.get(f"/admin/agronomists/{exp_id}/document", headers=adm_headers)
    assert doc_resp.status_code == 200
    assert doc_resp.content.startswith(b"%PDF")
    assert doc_resp.headers.get("x-content-type-options") == "nosniff"
    assert client.delete(f"/admin/agronomists/{exp_id}", headers=adm_headers).status_code == 200
    client.cookies.clear()

    # 4. Scan ownership enforcement (User B cannot delete User A's scan)
    sample_bytes = Path("static/samples/sample_01.jpg").read_bytes()
    pred = client.post(
        "/predict?lang=en",
        files={"file": ("leaf.jpg", sample_bytes, "image/jpeg")},
        headers=u1_headers,
    )
    assert pred.status_code == 200
    sid = pred.json()["scan_id"]
    assert client.delete(f"/scans/{sid}", headers=adm_headers).status_code == 403
    assert client.delete(f"/scans/{sid}", headers=u1_headers).status_code == 200

    # 5. SSRF protection blocks loopback & metadata URLs on webhook remote fetch
    ssrf_local = client.post(
        "/integrations/whatsapp/webhook",
        data={"MediaUrl0": "http://127.0.0.1:8000/health"},
    )
    assert ssrf_local.status_code == 400
    ssrf_meta = client.post(
        "/integrations/whatsapp/webhook",
        data={"MediaUrl0": "http://169.254.169.254/latest/meta-data/"},
    )
    assert ssrf_meta.status_code == 400

    # 6. Brute-force login lockout returns 429 after repeated failed attempts
    for _ in range(5):
        bad = client.post("/auth/login", json={"identifier": u1_name, "password": "WrongPassword1"})
        assert bad.status_code == 401
    locked = client.post("/auth/login", json={"identifier": u1_name, "password": "ValidPass123"})
    assert locked.status_code == 429

    auth_service.clear_login_failures(u1_name, "testclient")

    # 7. Reset OTP clearly rejects unregistered email/username (404), while duplicate register avoids enumeration
    before_count = len(sent_emails)
    enum_reset = client.post(
        "/auth/request-otp",
        json={"identifier": f"nonexistent_{uuid.uuid4().hex[:6]}@example.com", "purpose": "reset"},
    )
    assert enum_reset.status_code == 404
    assert "no registered user found" in enum_reset.json()["detail"].lower()
    unknown_user_reset = client.post(
        "/auth/request-otp",
        json={"identifier": f"nouser_{uuid.uuid4().hex[:6]}", "purpose": "reset"},
    )
    assert unknown_user_reset.status_code == 404
    assert "no registered user found" in unknown_user_reset.json()["detail"].lower()

    # Admin accounts must never receive Forgot Password OTPs (appear as non-existent 404)
    for admin_probe in ("admin", "Admin"):
        admin_reset = client.post(
            "/auth/request-otp",
            json={"identifier": admin_probe, "purpose": "reset"},
        )
        assert admin_reset.status_code == 404
        assert "no registered user found" in admin_reset.json()["detail"].lower()
    assert len(sent_emails) == before_count
    enum_reg = client.post(
        "/auth/request-otp",
        json={"identifier": e1, "purpose": "register"},
    )
    assert enum_reg.status_code == 200
    assert len(sent_emails) == before_count

    # 8. Oversized pixel dimensions rejected cleanly (anti-decompression-bomb)
    from io import BytesIO
    from PIL import Image
    from app.utils import validate_image
    from fastapi import HTTPException as FastHttpError

    wide_buf = BytesIO()
    Image.new("RGB", (4100, 40), color=(0, 128, 0)).save(wide_buf, format="PNG")
    wide_err = None
    try:
        validate_image(wide_buf.getvalue())
    except FastHttpError as exc:
        wide_err = exc
    assert wide_err is not None and wide_err.status_code == 400

    # 9. HttpOnly cookie + CSRF double-submit + /auth/logout server-side revocation
    cookie_client = TestClient(main_module.app)
    c_login = cookie_client.post("/auth/login", json={"identifier": u1_name, "password": "ValidPass123"})
    assert c_login.status_code == 200
    c_token = c_login.json()["access_token"]
    assert "cropcare_session" in cookie_client.cookies
    assert "cropcare_csrf" in cookie_client.cookies
    csrf_val = cookie_client.cookies.get("cropcare_csrf")

    # Cookie mutation without X-CSRF-Token blocked (403); with X-CSRF-Token allowed (200)
    assert (
        cookie_client.post(
            "/farms",
            json={"name": f"CSRF Farm {uuid.uuid4().hex[:5]}", "area_acres": 1.5},
        ).status_code
        == 403
    )
    assert (
        cookie_client.post(
            "/farms",
            json={"name": f"CSRF Farm OK {uuid.uuid4().hex[:5]}", "area_acres": 1.5},
            headers={"X-CSRF-Token": csrf_val},
        ).status_code
        == 200
    )

    logout_res = cookie_client.post("/auth/logout", headers={"X-CSRF-Token": csrf_val})
    assert logout_res.status_code == 200
    assert client.get("/auth/me", headers={"Authorization": f"Bearer {c_token}"}).status_code == 401

    # 10. REQUIRE_AUTH=1 blocks unauthenticated scans/consultations reads & replies
    client.cookies.clear()
    monkeypatch.setenv("REQUIRE_AUTH", "1")
    assert client.get("/scans").status_code == 401
    assert client.patch("/consultations/1", json={"officer_reply": "nope"}).status_code == 401
    monkeypatch.setenv("REQUIRE_AUTH", "0")

    # 11. Audit logs recorded security events cleanly
    from app.database import list_audit_logs
    events = {row["event_type"] for row in list_audit_logs(limit=40)}
    assert "login_success" in events
    assert "login_failed" in events
    assert "logout" in events

    client.cookies.clear()
    with sqlite3.connect(str(DB_PATH)) as _conn:
        _conn.execute("DELETE FROM users WHERE LOWER(identifier) IN (?, ?)", (e1.lower(), e2.lower()))
        _conn.execute("DELETE FROM auth_rate_limits")
        _conn.commit()


def test_https_email_otp_delivery_brevo_and_resend(monkeypatch):
    import httpx
    import app.auth_service as auth_service

    monkeypatch.setattr(auth_service, "_load_dotenv_file", lambda: None)
    monkeypatch.setenv("SMTP_FROM", "cropcare@example.com")
    monkeypatch.delenv("BREVO_API_KEY", raising=False)
    monkeypatch.delenv("RESEND_API_KEY", raising=False)

    calls = []

    class _FakeResp:
        status_code = 201
        text = '{"messageId":"ok"}'

    def _fake_post(url, headers=None, json=None, timeout=10.0):
        calls.append({"url": url, "headers": headers, "json": json})
        return _FakeResp()

    monkeypatch.setattr(httpx, "post", _fake_post)

    monkeypatch.setenv("BREVO_API_KEY", "xkeysib-test")
    res_brevo = auth_service.deliver_otp("farmer@example.com", "email", "123456", "register")
    assert res_brevo == {"delivery_mode": "brevo_https"}
    assert calls[-1]["url"] == "https://api.brevo.com/v3/smtp/email"
    assert "123456" in calls[-1]["json"]["textContent"]

    monkeypatch.delenv("BREVO_API_KEY", raising=False)
    monkeypatch.setenv("RESEND_API_KEY", "re_test")
    res_resend = auth_service.deliver_otp("farmer@example.com", "email", "654321", "reset")
    assert res_resend == {"delivery_mode": "resend_https"}
    assert calls[-1]["url"] == "https://api.resend.com/emails"
    assert "654321" in calls[-1]["json"]["text"]


def test_postgres_database_url_sql_adapter(monkeypatch):
    import sys
    import types
    import app.database as db

    monkeypatch.setenv("DATABASE_URL", "postgres://user:pass@ep-demo.neon.tech/neondb?sslmode=require")
    assert db._resolve_postgres_dsn().startswith("postgresql://user:pass@")

    ddl_sql, wants_id = db._adapt_sql_for_pg(
        "CREATE TABLE IF NOT EXISTS scans (id INTEGER PRIMARY KEY AUTOINCREMENT, score REAL)"
    )
    assert "BIGSERIAL PRIMARY KEY" in ddl_sql
    assert "DOUBLE PRECISION" in ddl_sql
    assert wants_id is False

    pragma_sql, wants_id = db._adapt_sql_for_pg("PRAGMA table_info(users)")
    assert "information_schema.columns" in pragma_sql
    assert "table_name = 'users'" in pragma_sql
    assert wants_id is False

    ins_sql, wants_id = db._adapt_sql_for_pg(
        "INSERT INTO users (identifier, notes) VALUES (?, '?')"
    )
    assert ins_sql.endswith("RETURNING id")
    assert "VALUES (%s, '?')" in ins_sql
    assert wants_id is True

    ignore_sql, wants_id = db._adapt_sql_for_pg(
        "INSERT OR IGNORE INTO agronomist_registry (license_id) VALUES (?)"
    )
    assert "ON CONFLICT DO NOTHING" in ignore_sql
    assert "INSERT OR IGNORE" not in ignore_sql
    assert wants_id is False

    row = db._PgRow({"total": 7, "crop": "Tomato"})
    assert row["total"] == 7
    assert row[0] == 7
    assert dict(row) == {"total": 7, "crop": "Tomato"}

    executed = []

    class _FakeCur:
        rowcount = 1

        def fetchone(self):
            return {"id": 42}

        def fetchall(self):
            return [{"id": 42}]

    class _FakePgConn:
        def execute(self, sql, params):
            executed.append((sql, params))
            return _FakeCur()

        def commit(self):
            pass

        def rollback(self):
            pass

        def close(self):
            pass

    fake_psycopg = types.ModuleType("psycopg")
    fake_psycopg.connect = lambda dsn, row_factory=None: _FakePgConn()
    fake_rows = types.ModuleType("psycopg.rows")
    fake_rows.dict_row = object()
    monkeypatch.setitem(sys.modules, "psycopg", fake_psycopg)
    monkeypatch.setitem(sys.modules, "psycopg.rows", fake_rows)

    with db._get_connection() as conn:
        cur = conn.execute("INSERT INTO scans (class_key, is_ood) VALUES (?, ?)", ("Tomato___Early_blight", False))
        assert cur.lastrowid == 42
    assert executed[-1][1] == ("Tomato___Early_blight", 0)


def test_mobile_whatsapp_otp_registration_login_and_reset(monkeypatch):
    import re
    import sqlite3
    import uuid
    from app import auth_service, main as main_module
    from app.database import DB_PATH

    monkeypatch.setattr(auth_service, "_load_dotenv_file", lambda: None)
    main_module._RATE_BUCKETS.clear()
    with sqlite3.connect(str(DB_PATH)) as _conn:
        _conn.execute("DELETE FROM auth_rate_limits")
        _conn.commit()
    auth_service._OTP_REQUESTS.clear()
    auth_service._LOGIN_FAILURES.clear()

    # Ensure SMS channel is explicitly rejected even with valid mobile
    sms_resp = client.post(
        "/auth/request-otp",
        json={"identifier": "9876543210", "channel": "sms", "purpose": "register"},
    )
    assert sms_resp.status_code == 400

    # Unique 10-digit Indian mobile number starting with 9
    suffix = f"{int(uuid.uuid4().hex[:8], 16) % 100000000:08d}"
    bare_mobile = f"98{suffix}"
    e164_mobile = f"+91{bare_mobile}"
    wa_username = f"wa_farmer_{uuid.uuid4().hex[:6]}"

    captured_calls = []

    class _FakeHttpResp:
        status_code = 200
        text = '{"messages":[{"id":"wamid.test"}]}'

    def fake_httpx_post(url, **kwargs):
        captured_calls.append({"url": url, **kwargs})
        return _FakeHttpResp()

    monkeypatch.setattr(auth_service.httpx, "post", fake_httpx_post)

    # 1. Meta WhatsApp Cloud API registration flow
    monkeypatch.setenv("WHATSAPP_PHONE_NUMBER_ID", "123456789012345")
    monkeypatch.setenv("WHATSAPP_ACCESS_TOKEN", "meta-test-token")
    monkeypatch.setenv("WHATSAPP_TEMPLATE_NAME", "cropcare_otp")

    req_otp = client.post(
        "/auth/request-otp",
        json={"identifier": bare_mobile, "channel": "whatsapp", "purpose": "register"},
    )
    assert req_otp.status_code == 200
    req_data = req_otp.json()
    assert req_data["channel"] == "whatsapp"
    assert req_data["delivery_mode"] == "whatsapp_meta"
    assert req_data["masked_target"].startswith("+91")
    assert len(captured_calls) == 1
    assert "graph.facebook.com" in captured_calls[0]["url"]
    meta_payload = captured_calls[0]["json"]
    assert meta_payload["messaging_product"] == "whatsapp"
    assert meta_payload["to"] == e164_mobile.lstrip("+")
    otp_code = meta_payload["template"]["components"][0]["parameters"][0]["text"]
    assert len(otp_code) == 6 and otp_code.isdigit()

    verify_resp = client.post(
        "/auth/verify-email-otp",
        json={
            "challenge_id": req_data["challenge_id"],
            "identifier": bare_mobile,
            "otp_code": otp_code,
            "purpose": "register",
        },
    )
    assert verify_resp.status_code == 200
    assert verify_resp.json()["identifier"] == e164_mobile
    assert verify_resp.json()["channel"] == "whatsapp"
    stage_token = verify_resp.json()["verification_token"]

    reg_resp = client.post(
        "/auth/register",
        data={
            "email": e164_mobile,
            "verification_token": stage_token,
            "username": wa_username,
            "password": "PassWord123!",
            "display_name": "WhatsApp Farmer",
            "role": "farmer",
        },
    )
    assert reg_resp.status_code == 200
    assert reg_resp.json()["user"]["identifier"] == e164_mobile

    # Login with bare 10-digit mobile and with +91 E.164 mobile
    login_bare = client.post(
        "/auth/login",
        json={"identifier": bare_mobile, "password": "PassWord123!"},
    )
    assert login_bare.status_code == 200

    # 2. Password reset via Twilio WhatsApp fallback
    monkeypatch.delenv("WHAPI_API_TOKEN", raising=False)
    monkeypatch.delenv("WHATSAPP_PHONE_NUMBER_ID", raising=False)
    monkeypatch.delenv("WHATSAPP_ACCESS_TOKEN", raising=False)
    monkeypatch.delenv("WHATSAPP_TEMPLATE_NAME", raising=False)
    monkeypatch.setenv("TWILIO_ACCOUNT_SID", "ACtest00000000000000000000000000")
    monkeypatch.setenv("TWILIO_AUTH_TOKEN", "twilio-test-token")
    monkeypatch.setenv("TWILIO_WHATSAPP_FROM", "+14155238886")

    reset_req = client.post(
        "/auth/request-otp",
        json={"identifier": bare_mobile, "purpose": "reset"},
    )
    assert reset_req.status_code == 200
    reset_data = reset_req.json()
    assert reset_data["channel"] == "whatsapp"
    assert reset_data["delivery_mode"] == "whatsapp_twilio"
    assert reset_data["resolved_identifier"] == e164_mobile
    assert "api.twilio.com" in captured_calls[1]["url"]
    tw_data = captured_calls[1]["data"]
    assert tw_data["From"] == "whatsapp:+14155238886"
    assert tw_data["To"] == f"whatsapp:{e164_mobile}"
    m = re.search(r"\b(\d{6})\b", tw_data["Body"])
    assert m is not None
    reset_otp = m.group(1)

    verify_reset = client.post(
        "/auth/verify-email-otp",
        json={
            "challenge_id": reset_data["challenge_id"],
            "identifier": reset_data["resolved_identifier"],
            "otp_code": reset_otp,
            "purpose": "reset",
        },
    )
    assert verify_reset.status_code == 200
    reset_token = verify_reset.json()["verification_token"]

    reset_done = client.post(
        "/auth/reset-password",
        json={
            "email": e164_mobile,
            "reset_token": reset_token,
            "new_password": "NewPassWord456!",
        },
    )
    assert reset_done.status_code == 200

    login_new = client.post(
        "/auth/login",
        json={"identifier": e164_mobile, "password": "NewPassWord456!"},
    )
    assert login_new.status_code == 200

    # 3. Whapi.Cloud QR-linked WhatsApp gateway fallback
    monkeypatch.delenv("TWILIO_ACCOUNT_SID", raising=False)
    monkeypatch.delenv("TWILIO_AUTH_TOKEN", raising=False)
    monkeypatch.delenv("TWILIO_WHATSAPP_FROM", raising=False)
    monkeypatch.setenv("WHAPI_API_TOKEN", "whapi-test-token")

    whapi_mobile = f"97{suffix}"
    whapi_req = client.post(
        "/auth/request-otp",
        json={"identifier": whapi_mobile, "channel": "whatsapp", "purpose": "register"},
    )
    assert whapi_req.status_code == 200
    whapi_data = whapi_req.json()
    assert whapi_data["channel"] == "whatsapp"
    assert whapi_data["delivery_mode"] == "whatsapp_whapi"
    assert "gate.whapi.cloud/messages/text" in captured_calls[2]["url"]
    assert captured_calls[2]["headers"]["Authorization"] == "Bearer whapi-test-token"
    assert captured_calls[2]["json"]["to"] == f"91{whapi_mobile}"
    m_whapi = re.search(r"\b(\d{6})\b", captured_calls[2]["json"]["body"])
    assert m_whapi is not None


def test_credential_document_stego_and_pdf_sanitization(tmp_path):
    from fastapi import HTTPException
    from PIL.PngImagePlugin import PngInfo
    import pytest
    from app.auth_service import verify_and_save_expert_document

    # 1. PNG with hidden text chunk metadata + EOF trailing stego payload
    img = Image.new("RGB", (120, 80), color=(40, 120, 60))
    png_meta = PngInfo()
    png_meta.add_text("Comment", "HIDDEN_STEGO_CHUNK")
    buf = BytesIO()
    img.save(buf, format="PNG", pnginfo=png_meta)
    stego_png = buf.getvalue() + b"STEGO_SECRET_PAYLOAD_EOF"

    saved_name, _ = verify_and_save_expert_document(
        stego_png,
        "degree.png",
        "image/png",
        tmp_path,
    )
    assert saved_name.endswith(".jpg")
    persisted = (tmp_path / saved_name).read_bytes()
    assert persisted.startswith(b"\xff\xd8\xff")
    assert b"STEGO_SECRET_PAYLOAD_EOF" not in persisted
    assert b"HIDDEN_STEGO_CHUNK" not in persisted

    # 2. PDF with embedded JavaScript / attachment must be rejected
    bad_pdf = b"%PDF-1.4\n1 0 obj\n<< /JavaScript (alert(1)) >>\nendobj\n%%EOF"
    with pytest.raises(HTTPException) as exc_js:
        verify_and_save_expert_document(bad_pdf, "evil.pdf", "application/pdf", tmp_path)
    assert exc_js.value.status_code == 400

    # 3. MIME / magic-byte mismatch rejected
    with pytest.raises(HTTPException) as exc_mime:
        verify_and_save_expert_document(stego_png, "fake.jpg", "image/jpeg", tmp_path)
    assert exc_mime.value.status_code == 400
