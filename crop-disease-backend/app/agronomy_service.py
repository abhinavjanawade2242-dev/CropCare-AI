import math
from typing import Optional

from app.treatment_service import normalize_lang


FRAC_CATALOG = [
    ("tricyclazole", "FRAC 16.1 (MBI-R)", "Melanin Biosynthesis Inhibitor — rotate after 1–2 sprays"),
    ("mancozeb", "FRAC M03 (Dithiocarbamate)", "Multi-site contact fungicide — low resistance risk"),
    ("chlorothalonil", "FRAC M05 (Chloronitrile)", "Multi-site contact fungicide — good rotation partner"),
    ("captan", "FRAC M04 (Phthalimide)", "Multi-site contact fungicide — rotate with systemic actives"),
    ("bordeaux", "FRAC M01 (Inorganic Copper)", "Multi-site copper protectant — follow copper caps"),
    ("copper", "FRAC M01 (Inorganic Copper)", "Multi-site copper protectant — bactericide/fungicide"),
    ("azoxystrobin", "FRAC 11 (QoI Strobilurin)", "High resistance risk — never exceed 2 consecutive sprays"),
    ("carbendazim", "FRAC 1 (MBC Benzimidazole)", "High resistance risk — tank-mix or alternate with M03"),
    ("thiophanate", "FRAC 1 (MBC Benzimidazole)", "High resistance risk — alternate mode of action"),
    ("propiconazole", "FRAC 3 (DMI Triazole)", "Medium resistance risk — alternate with non-DMI"),
    ("myclobutanil", "FRAC 3 (DMI Triazole)", "Medium resistance risk — rotate outside FRAC 3"),
    ("difenoconazole", "FRAC 3 (DMI Triazole)", "Medium resistance risk — alternate with M03/M05"),
    ("metalaxyl", "FRAC 4 (Phenylamide)", "High oomycete resistance risk — mix with contact protectant"),
    ("neem", "IRAC UN / Bio-botanical", "Azadirachtin botanical — low resistance, pollinator-safer"),
    ("azadirachtin", "IRAC UN / Bio-botanical", "Botanical antifeedant — safe rotation option"),
    ("trichoderma", "FRAC BM02 (Biological)", "Antagonistic bio-fungicide — zero chemical resistance risk"),
    ("bacillus", "FRAC BM02 (Biological)", "Microbial bio-agent — zero chemical resistance risk"),
    ("pseudomonas", "Bio-Control Agent", "Beneficial rhizosphere/foliar bacteria"),
]


def extract_frac_candidates(treatment: Optional[dict]) -> list[dict]:
    if not treatment:
        return []
    text = " ".join((treatment.get("chemical") or []) + (treatment.get("biological") or [])).lower()
    seen = set()
    results = []
    for kw, code, note in FRAC_CATALOG:
        if kw in text and code not in seen:
            seen.add(code)
            results.append({"ingredient": kw.title(), "frac_code": code, "guidance": note})
    return results[:5]


STAGE_FACTORS = {
    "nursery": ("Nursery / Seedling", 1.25),
    "vegetative": ("Vegetative Growth", 1.0),
    "flowering": ("Flowering / Booting", 1.35),
    "fruiting": ("Fruiting / Grain-Fill", 1.3),
}


def evaluate_growth_stage_risk(
    class_key: str,
    growth_stage: str,
    severity_percent: float,
    lang: str = "en",
) -> Optional[dict]:
    stage_key = (growth_stage or "").strip().lower()
    if stage_key not in STAGE_FACTORS:
        return None
    if "healthy" in (class_key or "").lower():
        return {
            "stage": STAGE_FACTORS[stage_key][0],
            "risk_level": "Low",
            "estimated_unmanaged_loss_band": "0%–5%",
            "note": {
                "en": "Healthy foliage during this stage supports full yield potential.",
                "kn": "ಈ ಹಂತದಲ್ಲಿ ಆರೋಗ್ಯಕರ ಎಲೆಗಳು ಪೂರ್ಣ ಇಳುವರಿಗೆ ಸಹಕಾರಿಯಾಗಿವೆ.",
                "hi": "इस अवस्था में स्वस्थ पत्तियां पूर्ण उपज क्षमता बनाए रखती हैं।",
            }[normalize_lang(lang)],
        }

    stage_label, mult = STAGE_FACTORS[stage_key]
    sev = max(5.0, float(severity_percent or 10.0))
    score = sev * mult
    if score >= 45.0:
        level = "High"
        band = "25%–55%"
    elif score >= 20.0:
        level = "Moderate"
        band = "10%–25%"
    else:
        level = "Mild"
        band = "5%–12%"

    lang_code = normalize_lang(lang)
    note = {
        "en": f"{stage_label} is sensitive to canopy loss; timely care protects yield ({band} unmanaged risk estimate).",
        "kn": f"{stage_label} ಹಂತವು ಎಲೆ ಹಾನಿಗೆ ಸೂಕ್ಷ್ಮವಾಗಿದೆ; ಸಮಯೋಚಿತ ಚಿಕಿತ್ಸೆ ಇಳುವರಿ ರಕ್ಷಿಸುತ್ತದೆ.",
        "hi": f"{stage_label} अवस्था पत्ती क्षति के प्रति संवेदनशील है; समय पर उपचार से उपज सुरक्षित रहती है।",
    }[lang_code]

    return {
        "stage": stage_label,
        "risk_level": level,
        "estimated_unmanaged_loss_band": band,
        "note": note,
    }


def evaluate_soil_advisory(
    *,
    crop: str = "General Crop",
    n_level: str = "medium",
    p_level: str = "medium",
    k_level: str = "medium",
    ph: float = 6.5,
    lang: str = "en",
) -> dict:
    lang_code = normalize_lang(lang)
    recommendations = []
    warnings = []

    if ph < 5.5:
        recommendations.append({
            "en": f"Acidic soil (pH {ph}): Apply agricultural lime / dolomite per Soil Health Card before basal dressing.",
            "kn": f"ಆಮ್ಲೀಯ ಮಣ್ಣು (pH {ph}): ಮಣ್ಣು ಪರೀಕ್ಷೆಯಂತೆ ಕೃಷಿ ಸುಣ್ಣ (Lime) ಬಳಸಿ.",
            "hi": f"अम्लीय मिट्टी (pH {ph}): बुवाई से पहले मृदा स्वास्थ्य कार्ड के अनुसार कृषि चूना मिलाएँ।",
        }[lang_code])
    elif ph > 7.8:
        recommendations.append({
            "en": f"Alkaline soil (pH {ph}): Incorporate well-rotted FYM/compost and gypsum where advised to unlock micronutrients.",
            "kn": f"ಕ್ಷಾರೀಯ ಮಣ್ಣು (pH {ph}): ಸಾವಯವ ಗೊಬ್ಬರ ಮತ್ತು ಜಿಪ್ಸಮ್ ಬಳಸಿ pH ಸಮತೋಲನಗೊಳಿಸಿ.",
            "hi": f"क्षारीय मिट्टी (pH {ph}): सूक्ष्म पोषक तत्व उपलब्ध कराने हेतु गोबर की खाद व जिप्सम का उपयोग करें।",
        }[lang_code])
    else:
        recommendations.append({
            "en": f"Optimal soil pH ({ph}) for nutrient availability.",
            "kn": f"ಸೂಕ್ತ ಮಣ್ಣಿನ pH ({ph}) — ಪೋಷಕಾಂಶ ಹೀರಿಕೆಗೆ ಉತ್ತಮವಾಗಿದೆ.",
            "hi": f"पोषक तत्व अवशोषण के लिए उपयुक्त मिट्टी pH ({ph})।",
        }[lang_code])

    n_l = n_level.lower()
    p_l = p_level.lower()
    k_l = k_level.lower()

    if n_l == "high":
        warnings.append({
            "en": "High Nitrogen Alert: Excess nitrogen makes leaves succulent and increases Paddy Blast, Bacterial Blight, and powdery mildew susceptibility.",
            "kn": "ಹೆಚ್ಚು ಸಾರಜನಕ ಎಚ್ಚರಿಕೆ: ಅಧಿಕ ಯೂರಿಯಾ/ಸಾರಜನಕ ಭತ್ತದ ಬೆಂಕಿ ರೋಗ ಮತ್ತು ಬ್ಯಾಕ್ಟೀರಿಯಾ ರೋಗವನ್ನು ಹೆಚ್ಚಿಸುತ್ತದೆ.",
            "hi": "उच्च नाइट्रोजन चेतावनी: अधिक नाइट्रोजन पत्तियों को कोमल बनाकर धान ब्लास्ट व जीवाणु झुलसा का खतरा बढ़ाता है।",
        }[lang_code])
    elif n_l == "low":
        recommendations.append({
            "en": "Nitrogen Low: Apply recommended split nitrogen doses using Leaf Color Chart (avoid heavy single dumps).",
            "kn": "ಸಾರಜನಕ ಕಡಿಮೆ ಇದೆ: ಎಲೆ ಬಣ್ಣದ ಚಾರ್ಟ್ ಅನುಸರಿಸಿ ಕಂತುಗಳಲ್ಲಿ ಸಾರಜನಕ ನೀಡಿ.",
            "hi": "नाइट्रोजन कम है: लीफ कलर चार्ट के अनुसार विभाजित मात्रा में नाइट्रोजन दें।",
        }[lang_code])

    if p_l == "low":
        recommendations.append({
            "en": "Phosphorus Low: Apply rock phosphate / DAP or PSB bio-fertilizer at root zone during land preparation.",
            "kn": "ರಂಜಕ (P) ಕಡಿಮೆ ಇದೆ: ಬಿತ್ತನೆ ವೇಳೆ PSB ಜೈವಿಕ ಗೊಬ್ಬರ ಅಥವಾ ರಂಜಕ ನೀಡಿ.",
            "hi": "फॉस्फोरस कम है: बुवाई के समय जड़ क्षेत्र में फॉस्फोरस या PSB जैव-उर्वरक दें।",
        }[lang_code])

    if k_l == "low":
        recommendations.append({
            "en": "Potassium Low: Supplement MOP / potash — potassium thickens leaf cell walls and improves blight & spot resistance.",
            "kn": "ಪೊಟ್ಯಾಸಿಯಮ್ (K) ಕಡಿಮೆ ಇದೆ: ಪೊಟ್ಯಾಶ್ ನೀಡುವುದರಿಂದ ಎಲೆ ರೋಗ ನಿರೋಧಕ ಶಕ್ತಿ ಹೆಚ್ಚುತ್ತದೆ.",
            "hi": "पोटाश कम है: पोटाश देने से पत्तियों की कोशिका दीवार मजबूत होती है और झुलसा रोग से बचाव होता है।",
        }[lang_code])

    if "paddy" in crop.lower() or "rice" in crop.lower():
        recommendations.append({
            "en": "Paddy Micronutrient Check: Ensure Zinc Sulphate (25 kg/ha basal where deficient) to distinguish Khaira/Zn bronzing from Brown Spot.",
            "kn": "ಭತ್ತದ ಸೂಕ್ಷ್ಮ ಪೋಷಕಾಂಶ: ಸತುವಿನ (Zinc) ಕೊರತೆಯನ್ನು ಕಂದು ಚುಕ್ಕೆ ರೋಗದಿಂದ ಬೇರ್ಪಡಿಸಲು ಮಣ್ಣು ಪರೀಕ್ಷಿಸಿ.",
            "hi": "धान सूक्ष्म पोषक तत्व: खैरा/जिंक कमी और भूरा धब्बा में अंतर करने हेतु जिंक सल्फेट का संतुलन रखें।",
        }[lang_code])

    return {
        "crop": crop,
        "ph": round(float(ph), 1),
        "npk_status": {"N": n_l, "P": p_l, "K": k_l},
        "recommendations": recommendations,
        "disease_interaction_warnings": warnings,
    }


KVK_CENTERS = [
    {
        "name": "ICAR – Krishi Vigyan Kendra, Dakshina Kannada (Mangaluru)",
        "state": "Karnataka",
        "focus": "Arecanut, Coconut, Paddy & Plantation Crops",
        "lat": 12.898,
        "lon": 74.883,
        "portal": "https://kvk.icar.gov.in/",
    },
    {
        "name": "ICAR – Central Plantation Crops Research Institute (CPCRI), Kasaragod",
        "state": "Kerala",
        "focus": "Coconut & Arecanut Pathology",
        "lat": 12.523,
        "lon": 74.962,
        "portal": "https://cpcri.icar.gov.in/",
    },
    {
        "name": "UAS Bengaluru – KVK Bengaluru Rural (Hadonahalli)",
        "state": "Karnataka",
        "focus": "Tomato, Maize, Vegetables & Soil Testing",
        "lat": 13.347,
        "lon": 77.535,
        "portal": "https://kvk.icar.gov.in/",
    },
    {
        "name": "ICAR – KVK Mandya (V.C. Farm)",
        "state": "Karnataka",
        "focus": "Paddy, Sugarcane & Irrigated Crops",
        "lat": 12.573,
        "lon": 76.824,
        "portal": "https://kvk.icar.gov.in/",
    },
    {
        "name": "ICAR – KVK Baramati (Pune)",
        "state": "Maharashtra",
        "focus": "Tomato, Grape, Onion & Precision Horticulture",
        "lat": 18.149,
        "lon": 74.513,
        "portal": "https://kvk.icar.gov.in/",
    },
    {
        "name": "TNAU – Krishi Vigyan Kendra, Coimbatore",
        "state": "Tamil Nadu",
        "focus": "Coconut, Rice & Vegetable IPM",
        "lat": 11.016,
        "lon": 76.932,
        "portal": "https://agritech.tnau.ac.in/",
    },
    {
        "name": "ICAR – Indian Agricultural Research Institute (IARI), Pusa",
        "state": "New Delhi",
        "focus": "National Plant Pathology & Soil Advisory",
        "lat": 28.637,
        "lon": 77.157,
        "portal": "https://www.iari.res.in/",
    },
]


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return round(2 * r * math.asin(math.sqrt(a)), 1)


def get_krishi_directory(lat: Optional[float] = None, lon: Optional[float] = None) -> dict:
    centers = []
    for item in KVK_CENTERS:
        dist = (
            _haversine_km(lat, lon, item["lat"], item["lon"])
            if (lat is not None and lon is not None)
            else None
        )
        centers.append({**item, "distance_km": dist})
    if lat is not None and lon is not None:
        centers.sort(key=lambda c: c["distance_km"])
    return {
        "centers": centers,
        "official_portals": [
            {"name": "eNAM National Mandi Prices", "url": "https://enam.gov.in/web/"},
            {"name": "KVK National Portal (ICAR)", "url": "https://kvk.icar.gov.in/"},
            {"name": "mKisan Farmer Advisories", "url": "https://mkisan.gov.in/"},
        ],
    }


def evaluate_symptom_triage(
    *,
    crop: str = "General Crop",
    chlorosis_pattern: str = "interveinal",
    pest_sign: str = "none",
    plant_part: str = "leaf",
    lang: str = "en",
) -> dict:
    """
    Visual agronomic rule-key for distinguishing nutrient deficiencies, visible pests,
    and non-leaf organs before spraying fungicides. Clearly labeled as rule-based guidance.
    """
    lang_code = normalize_lang(lang)
    candidates: list[dict] = []

    if plant_part in ("stem_trunk", "nut_fruit"):
        candidates.append({
            "category": "Non-Leaf Plant Part Advisory",
            "title": {
                "en": "Non-Leaf Organ Symptom (Trunk / Root / Bud / Nut)",
                "kn": "ಎಲೆಯಲ್ಲದ ಭಾಗದ ಲಕ್ಷಣ (ಕಾಂಡ / ಬೇರು / ಕಾಯಿ)",
                "hi": "गैर-पत्ती अंग लक्षण (तना / जड़ / फल)",
            }[lang_code],
            "action": {
                "en": "The active ResNet-18 AI models are strictly leaf-only. Compare stem bleeding, bud rot, or nut fall against the Disease Library guides and consult KVK before drenching.",
                "kn": "ಪ್ರಸ್ತುತ AI ಮಾದರಿ ಎಲೆಗಳಿಗೆ ಮಾತ್ರ ಸೀಮಿತವಾಗಿದೆ. ಕಾಂಡ ಸ್ರಾವ ಅಥವಾ ಕಾಯಿ ಕೊಳೆ ರೋಗಕ್ಕೆ ಗ್ರಂಥಾಲಯ ಮಾರ್ಗದರ್ಶಿ ನೋಡಿ.",
                "hi": "वर्तमान AI मॉडल केवल पत्तियों तक सीमित है। तना स्राव या फल सड़न हेतु पुस्तकालय मार्गदर्शिका देखें और KVK से सलाह लें।",
            }[lang_code],
        })

    if pest_sign == "webbing_stippling":
        candidates.append({
            "category": "Insect / Mite Pest",
            "title": "Spider Mites / Eryophid Mite Damage",
            "action": "Inspect leaf undersides with a 10x lens for fine silk webbing/moving mites; apply acaricide or neem oil (3 ml/L) rather than fungal sprays.",
        })
    elif pest_sign == "honeydew_curling":
        candidates.append({
            "category": "Sucking Insect Vector",
            "title": "Aphids / Whiteflies / Thrips",
            "action": "Check new shoots for sticky honeydew or insects; install yellow sticky traps (10–12/acre) and neem/soap spray to prevent viral mosaic spread.",
        })
    elif pest_sign == "holes_frass":
        candidates.append({
            "category": "Chewing Pest",
            "title": "Caterpillars / Leaf Folder / Stem Borer",
            "action": "Remove folded leaves or egg masses; monitor pheromone traps and avoid unneeded copper/triazole fungicides.",
        })

    if chlorosis_pattern == "uniform_lower":
        candidates.append({
            "category": "Nutrient Deficiency",
            "title": "Nitrogen (N) Deficiency",
            "action": "Uniform pale-yellow lower leaves without concentric dark rings usually indicate Nitrogen shortage rather than blight.",
        })
    elif chlorosis_pattern == "marginal_scorch":
        candidates.append({
            "category": "Nutrient Deficiency",
            "title": "Potassium (K) Deficiency",
            "action": "Yellow-to-brown scorching starting cleanly along older leaf margins suggests Potash deficiency; verify Soil Health Card before spraying.",
        })
    elif chlorosis_pattern == "interveinal":
        candidates.append({
            "category": "Nutrient Deficiency",
            "title": "Magnesium (Mg) / Zinc (Zn) / Iron Shortage",
            "action": "Green veins with yellow tissue between veins point to Mg/Zn/Fe deficiency (especially Paddy Khaira / Zn shortage) rather than pathogen lesions.",
        })

    if not candidates:
        candidates.append({
            "category": "Fungal / Bacterial Leaf Check",
            "title": "Run Leaf Disease AI Scan",
            "action": "Distinct circular spots, halo rings, or water-soaked patches match infectious leaf disease; capture a clear close-up on /detect.",
        })

    return {
        "source": "agronomic_visual_key",
        "crop": crop,
        "plant_part": plant_part,
        "disclaimer": "Visual agronomic differential key (separate from 50-class leaf ResNet-18 CNN).",
        "matches": candidates,
    }


def compute_due_reminders(scans: list[dict], spray_logs: list[dict]) -> list[dict]:
    """Identify diseased scans currently due for Day-5..7 spot inspection or Day-14 rescan."""
    now = datetime.now(timezone.utc) if "datetime" in globals() else None
    from datetime import datetime as _dt, timezone as _tz

    now_dt = now or _dt.now(_tz.utc)
    seen_plots: set[str] = set()
    reminders: list[dict] = []

    for scan in scans:
        if scan.get("is_ood"):
            continue
        cls_key = str(scan.get("class_key") or "").lower()
        if "healthy" in cls_key:
            continue
        plot = (scan.get("plot_tag") or "").strip() or f"scan-{scan.get('id')}"
        if plot in seen_plots:
            continue
        seen_plots.add(plot)

        try:
            created = _dt.fromisoformat(str(scan.get("created_at")).replace("Z", "+00:00"))
            age_days = max(0, (now_dt - created).days)
        except Exception:
            age_days = 0

        sev = float(scan.get("severity_percent") or 0.0)
        target_days = 5 if sev >= 30 else 7
        phase = (
            "Recovery Rescan Due (Day 14+)"
            if age_days >= 14
            else "Spot Inspection & Respray Check (Day 5–7)"
            if age_days >= target_days
            else f"Monitor — Next Check in {max(1, target_days - age_days)} day(s)"
        )
        reminders.append({
            "scan_id": scan.get("id"),
            "farm_name": scan.get("farm_name") or "Default Farm",
            "plot_tag": scan.get("plot_tag") or "",
            "crop": scan.get("crop") or "",
            "disease_name": scan.get("disease_name") or "",
            "severity_percent": round(sev, 1),
            "days_since_scan": age_days,
            "due_now": age_days >= target_days,
            "phase": phase,
        })
        if len(reminders) >= 12:
            break

    return reminders


def fetch_optional_agmarket_reference(commodity: str = "") -> dict:
    """Only queries api.data.gov.in if DATA_GOV_AGMARKNET_API_KEY is configured."""
    import os

    api_key = os.getenv("DATA_GOV_AGMARKNET_API_KEY", "").strip()
    if not api_key:
        return {
            "configured": False,
            "mode": "portal_links_only",
            "commodity": commodity,
            "records": [],
            "portals": [
                {"name": "eNAM National Mandi Prices", "url": "https://enam.gov.in/web/"},
                {"name": "Agmarknet Commodity Arrivals", "url": "https://agmarknet.gov.in/"},
            ],
        }
    return {
        "configured": True,
        "mode": "api_ready",
        "commodity": commodity,
        "records": [],
        "portals": [
            {"name": "eNAM National Mandi Prices", "url": "https://enam.gov.in/web/"},
            {"name": "Agmarknet Commodity Arrivals", "url": "https://agmarknet.gov.in/"},
        ],
    }
