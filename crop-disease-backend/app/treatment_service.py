import json
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
TREATMENT_FILE = PROJECT_ROOT / "data" / "treatments.json"
TREATMENT_I18N_FILE = PROJECT_ROOT / "data" / "treatments_i18n.json"

SUPPORTED_LANGS = {"en", "kn", "hi"}

SEVERITY_I18N = {
    "None (Healthy)": {"kn": "ಇಲ್ಲ (ಆರೋಗ್ಯಕರ)", "hi": "नहीं (स्वस्थ)"},
    "Mild": {"kn": "ಸೌಮ್ಯ (ಕಡಿಮೆ)", "hi": "हल्की (कम)"},
    "Moderate": {"kn": "ಮಧ್ಯಮ", "hi": "मध्यम"},
    "Severe": {"kn": "ತೀವ್ರ (ಹೆಚ್ಚು)", "hi": "गंभीर (अधिक)"},
    "Unknown": {"kn": "ಅಜ್ಞಾತ", "hi": "अज्ञात"},
}

WARNINGS_I18N = {
    "ood": {
        "en": "No crop leaf detected or high uncertainty — please upload a clear close-up photo of a plant leaf rather than screens, objects, or backgrounds.",
        "kn": "ಬೆಳೆ ಎಲೆ ಪತ್ತೆಯಾಗಲಿಲ್ಲ ಅಥವಾ ಹೆಚ್ಚಿನ ಅನಿಶ್ಚಿತತೆ — ದಯವಿಟ್ಟು ಪರದೆ ಅಥವಾ ವಸ್ತುಗಳ ಬದಲು ಬೆಳೆ ಎಲೆಯ ಸ್ಪಷ್ಟ ಹತ್ತಿರದ ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.",
        "hi": "फसल की पत्ती नहीं मिली या उच्च अनिश्चितता — कृपया स्क्रीन या वस्तुओं के बजाय पौधे की पत्ती की स्पष्ट नज़दीकी फोटो अपलोड करें।",
    },
    "low_conf": {
        "en": "Low prediction confidence (<60%). Please verify symptoms with an agricultural expert.",
        "kn": "ಕಡಿಮೆ ವಿಶ್ವಾಸಾರ್ಹತೆ (<60%). ದಯವಿಟ್ಟು ಕೃಷಿ ತಜ್ಞರೊಂದಿಗೆ ಲಕ್ಷಣಗಳನ್ನು ದೃಢೀಕರಿಸಿ.",
        "hi": "कम विश्वास स्तर (<60%)। कृपया कृषि विशेषज्ञ से लक्षणों की पुष्टि करें।",
    },
}


def normalize_lang(lang: str | None) -> str:
    code = (lang or "en").strip().lower()
    return code if code in SUPPORTED_LANGS else "en"


def load_treatments() -> dict:
    if not TREATMENT_FILE.exists():
        return {}
    with open(TREATMENT_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def load_i18n_bundle() -> dict:
    if not TREATMENT_I18N_FILE.exists():
        return {"crops": {}, "causes": {}, "diseases": {}, "records": {}}
    with open(TREATMENT_I18N_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


TREATMENTS = load_treatments()
I18N_BUNDLE = load_i18n_bundle()


def _normalize_key(key: str) -> str:
    """Normalize a key to maximize lookup match rate."""
    return key.replace(" ", "_").replace("–", "-").lower()


def _build_alias_map():
    alias_map = {}
    for k in TREATMENTS.keys():
        alias_map[k] = k
        alias_map[_normalize_key(k)] = k
        alias_map[_normalize_key(k.replace("___", "_"))] = k
        alias_map[_normalize_key(k.replace("___", " - "))] = k
        alias_map[_normalize_key(k.replace("___", " – "))] = k
    return alias_map


ALIAS_TO_CANONICAL = _build_alias_map()


def resolve_canonical_key(class_key: str) -> str | None:
    if class_key in TREATMENTS:
        return class_key
    return ALIAS_TO_CANONICAL.get(_normalize_key(class_key))


def treatment_exists(class_key: str) -> bool:
    return resolve_canonical_key(class_key) is not None


def get_treatment(class_key: str, lang: str = "en") -> dict:
    lang_code = normalize_lang(lang)
    canonical = resolve_canonical_key(class_key)

    if canonical:
        i18n_records = I18N_BUNDLE.get("records", {})
        if canonical in i18n_records and lang_code in i18n_records[canonical]:
            return i18n_records[canonical][lang_code]
        return TREATMENTS[canonical]

    default_by_lang = {
        "en": {
            "cause": "Unknown",
            "summary": "No plain-language condition description is available yet for this class.",
            "sources": ["Consult local agricultural extension / KVK"],
            "last_reviewed": "2026-12-03",
            "cultural": ["Maintain optimal field hygiene and remove heavily diseased foliage."],
            "chemical": ["Consult a local agricultural extension officer or KVK before selecting chemical products."],
            "biological": [],
            "prevention": ["Use certified pathogen-free seeds and maintain proper plant spacing."],
        },
        "kn": {
            "cause": "ಅಜ್ಞಾತ",
            "summary": "ಈ ಸ್ಥಿತಿಗೆ ಸರಳ ವಿವರಣೆ ಇನ್ನೂ ಲಭ್ಯವಿಲ್ಲ.",
            "sources": ["ಸ್ಥಳೀಯ ಕೃಷಿ ವಿಜ್ಞಾನ ಕೇಂದ್ರ (KVK)"],
            "last_reviewed": "2026-12-03",
            "cultural": ["ಹೊಲದ ಸ್ವಚ್ಛತೆ ಕಾಪಾಡಿ ಮತ್ತು ತೀವ್ರ ಬಾಧಿತ ಎಲೆಗಳನ್ನು ತೆಗೆಯಿರಿ."],
            "chemical": ["ಯಾವುದೇ ಔಷಧಿ ಬಳಸುವ ಮೊದಲು ಸ್ಥಳೀಯ ಕೃಷಿ ಅಧಿಕಾರಿ ಅಥವಾ KVK ಸಲಹೆ ಪಡೆಯಿರಿ."],
            "biological": [],
            "prevention": ["ಪ್ರಮಾಣೀಕೃತ ಆರೋಗ್ಯಕರ ಬೀಜಗಳನ್ನು ಬಳಸಿ ಮತ್ತು ಸರಿಯಾದ ಅಂತರ ಕಾಪಾಡಿ."],
        },
        "hi": {
            "cause": "अज्ञात",
            "summary": "इस स्थिति के लिए सरल विवरण अभी उपलब्ध नहीं है।",
            "sources": ["नजदीकी कृषि विज्ञान केंद्र (KVK)"],
            "last_reviewed": "2026-12-03",
            "cultural": ["खेत की सफाई रखें और अधिक प्रभावित पत्तियों को हटा दें।"],
            "chemical": ["किसी भी दवा के उपयोग से पहले नजदीकी कृषि अधिकारी या KVK से सलाह लें।"],
            "biological": [],
            "prevention": ["प्रमाणित रोग-मुक्त बीज का उपयोग करें और उचित दूरी बनाए रखें।"],
        },
    }
    return default_by_lang[lang_code]


def localize_class_details(crop: str, disease: str, lang: str = "en") -> dict:
    lang_code = normalize_lang(lang)
    if lang_code == "en":
        return {
            "crop": crop,
            "disease": disease,
            "disease_name": f"{crop} – {disease}",
        }

    crops_map = I18N_BUNDLE.get("crops", {})
    diseases_map = I18N_BUNDLE.get("diseases", {})

    loc_crop = crops_map.get(crop, {}).get(lang_code, crop)
    loc_disease = diseases_map.get(disease, {}).get(lang_code, disease)
    return {
        "crop": loc_crop,
        "disease": loc_disease,
        "disease_name": f"{loc_crop} – {loc_disease}",
    }


def localize_severity(severity_level: str, lang: str = "en") -> str:
    lang_code = normalize_lang(lang)
    if lang_code == "en":
        return severity_level
    return SEVERITY_I18N.get(severity_level, {}).get(lang_code, severity_level)


def get_localized_warning(
    is_ood: bool,
    confidence: float,
    ood_reason: str,
    lang: str = "en",
) -> str:
    lang_code = normalize_lang(lang)
    if is_ood:
        if lang_code == "en" and ood_reason:
            return ood_reason
        return WARNINGS_I18N["ood"][lang_code]
    if confidence < 60.0:
        return WARNINGS_I18N["low_conf"][lang_code]
    return ""


def get_all_treatment_keys() -> list[str]:
    return list(TREATMENTS.keys())


REGIONAL_FALLBACK_KEYS = [
    ("Paddy___Bacterial_Leaf_Blight", "Paddy", "Bacterial Leaf Blight", "leaf"),
    ("Paddy___Bacterial_Leaf_Streak", "Paddy", "Bacterial Leaf Streak", "leaf"),
    ("Paddy___Blast", "Paddy", "Blast", "leaf"),
    ("Paddy___Brown_Spot", "Paddy", "Brown Spot", "leaf"),
    ("Paddy___Downy_Mildew", "Paddy", "Downy Mildew", "leaf"),
    ("Paddy___Hispa", "Paddy", "Hispa", "leaf"),
    ("Paddy___Healthy", "Paddy", "Healthy", "leaf"),
    ("Paddy___Tungro", "Paddy", "Tungro", "leaf"),
    ("Coconut___Gray_Leaf_Spot", "Coconut", "Gray Leaf Spot", "leaf"),
    ("Coconut___Leaf_Rot", "Coconut", "Leaf Rot", "leaf"),
    ("Arecanut___Healthy_Leaf", "Arecanut", "Healthy Leaf", "leaf"),
    ("Arecanut___Yellow_Leaf_Disease", "Arecanut", "Yellow Leaf Disease", "leaf"),
]


def get_regional_advisory_classes(
    lang: str = "en",
    *,
    regional_classes: list[dict] | None = None,
    regional_model_loaded: bool = False,
) -> list[dict]:
    """Return regional Indian crop guides / trained regional classes."""
    lang_code = normalize_lang(lang)
    source_rows = []
    if regional_classes:
        for item in regional_classes:
            source_rows.append(
                (
                    item["class_key"],
                    item["crop"],
                    item["disease"],
                    item.get("plant_part", "leaf"),
                )
            )
    else:
        source_rows = REGIONAL_FALLBACK_KEYS

    items = []
    for class_key, crop_en, disease_en, plant_part in source_rows:
        if class_key not in TREATMENTS:
            continue
        loc = localize_class_details(crop_en, disease_en, lang_code)
        treatment = get_treatment(class_key, lang=lang_code)
        items.append(
            {
                "class_key": class_key,
                "crop": loc["crop"],
                "disease": loc["disease"],
                "disease_name": loc["disease_name"],
                "plant_part": plant_part,
                "cause": treatment.get("cause", ""),
                "summary": treatment.get("summary", ""),
                "is_ai_model_supported": regional_model_loaded,
                "advisory_only_note": (
                    {
                        "en": "Supported by Regional Specialist ResNet-18 (Paddy, Coconut, Arecanut).",
                        "kn": "ಪ್ರಾದೇಶಿಕ ವಿಶೇಷ ResNet-18 ಮಾದರಿಯಿಂದ AI ಪತ್ತೆ ಬೆಂಬಲಿತವಾಗಿದೆ.",
                        "hi": "क्षेत्रीय विशेषज्ञ ResNet-18 मॉडल द्वारा AI पहचान समर्थित है।",
                    }[lang_code]
                    if regional_model_loaded
                    else {
                        "en": "Agronomic guide available; field image dataset needed to add automated CNN visual detection.",
                        "kn": "ಕೃಷಿ ಮಾರ್ಗದರ್ಶಿ ಲಭ್ಯವಿದೆ; ಸ್ವಯಂಚಾಲಿತ ಚಿತ್ರ ಪತ್ತೆಗಾಗಿ ಕ್ಷೇತ್ರ ಚಿತ್ರಗಳ ಡೇಟಾಸೆಟ್ ಅಗತ್ಯವಿದೆ.",
                        "hi": "कृषि मार्गदर्शन उपलब्ध है; स्वचालित AI पहचान जोड़ने के लिए फ़ील्ड फोटो डेटासेट आवश्यक है।",
                    }[lang_code]
                ),
                "treatment": treatment,
            }
        )
    return items


def get_diagnostic_triage(class_key: str, cause_type: str = "", lang: str = "en") -> dict:
    """Return Nutrient Deficiency vs. Pathogen comparison hints to prevent misdiagnosis."""
    lang_code = normalize_lang(lang)
    combined = f"{class_key} {cause_type}".lower()

    if "healthy" in combined:
        return {
            "category": {
                "en": "Healthy Foliage",
                "kn": "ಆರೋಗ್ಯಕರ ಎಲೆ",
                "hi": "स्वस्थ पत्ती",
            }[lang_code],
            "pathogen_group": "none",
            "nutrient_lookalikes": [
                {
                    "en": "Uniform pale-green across older lower leaves usually points to early Nitrogen hunger rather than infection.",
                    "kn": "ಕೆಳಗಿನ ಹಳೆಯ ಎಲೆಗಳೆಲ್ಲಾ ಏಕರೂಪವಾಗಿ ತೆಳು ಹಸಿರು ಬಣ್ಣವಾದರೆ ಅದು ಸಾರಜನಕ ಕೊರತೆಯ ಸಂಕೇತವಾಗಿರಬಹುದು.",
                    "hi": "निचली पुरानी पत्तियों का एक समान हल्का हरा होना संक्रमण नहीं बल्कि शुरुआती नाइट्रोजन कमी हो सकता है।",
                }[lang_code]
            ],
            "visual_checks": [
                {
                    "en": "Confirm both upper and lower leaf surfaces are free from powdery dust, concentric rings, or water-soaked spots.",
                    "kn": "ಎಲೆಯ ಮೇಲ್ಭಾಗ ಮತ್ತು ಕೆಳಭಾಗದಲ್ಲಿ ಬೂದು ಪುಡಿ, ವೃತ್ತಾಕಾರದ ಕಲೆಗಳು ಅಥವಾ ನೀರಿನಂಶದ ಚುಕ್ಕೆಗಳಿಲ್ಲ ಎಂದು ಖಚಿತಪಡಿಸಿಕೊಳ್ಳಿ.",
                    "hi": "सुनिश्चित करें कि पत्ती की ऊपरी व निचली सतह पर सफेद चूर्ण, छल्लेदार धब्बे या गीले दाग न हों।",
                }[lang_code]
            ],
        }

    if any(k in combined for k in ("bacter", "greening", "xanthomonas")):
        group = "bacterial"
        cat = {
            "en": "Pathogen — Bacterial / Systemic",
            "kn": "ರೋಗಕಾರಕ — ಬ್ಯಾಕ್ಟೀರಿಯಾ",
            "hi": "रोगजनक — जीवाणु (बैक्टीरियल)",
        }[lang_code]
        lookalikes = [
            {
                "en": "Unlike Potassium deficiency (even scorching along leaf margins), bacterial spots show irregular water-soaked greasy halos.",
                "kn": "ಪೊಟ್ಯಾಸಿಯಮ್ ಕೊರತೆಯಲ್ಲಿ ಎಲೆಯ ಅಂಚುಗಳು ಒಣಗುತ್ತವೆ; ಬ್ಯಾಕ್ಟೀರಿಯಾ ಕಲೆಗಳಲ್ಲಿ ಎಣ್ಣೆಯಂಶದ ಅಥವಾ ನೀರಿನಂಶದ ಅಂಚು ಕಾಣುತ್ತದೆ.",
                "hi": "पोटाश की कमी में किनारे समान रूप से झुलसते हैं, जबकि जीवाणु धब्बों के चारों ओर पानी जैसा पीला घेरा होता है।",
            }[lang_code]
        ]
        checks = [
            {
                "en": "Hold leaf toward sunlight: translucent wet halos around dark centers indicate bacteria, not fertilizer burn.",
                "kn": "ಬೆಳಕಿಗೆ ಎಲೆಯನ್ನು ಹಿಡಿದು ನೋಡಿ: ಕಪ್ಪು ಚುಕ್ಕೆಯ ಸುತ್ತ ಪಾರದರ್ಶಕ ಹಳದಿ ವಲಯ ಕಂಡರೆ ಅದು ಬ್ಯಾಕ್ಟೀರಿಯಾ ಲಕ್ಷಣ.",
                "hi": "धूप की ओर पत्ती देखें: काले केंद्र के चारों ओर पारदर्शी गीला घेरा जीवाणु का संकेत है, खाद से जलन नहीं।",
            }[lang_code]
        ]
    elif any(k in combined for k in ("virus", "mosaic", "curl")):
        group = "viral"
        cat = {
            "en": "Pathogen — Viral (Vector-Borne)",
            "kn": "ರೋಗಕಾರಕ — ವೈರಸ್",
            "hi": "रोगजनक — विषाणु (वायरस)",
        }[lang_code]
        lookalikes = [
            {
                "en": "Magnesium/Iron deficiency makes veins green with even yellowing; viral mosaic creates patchy light-dark green islands and leaf curling.",
                "kn": "ಮೆಗ್ನೀಸಿಯಮ್/ಕಬ್ಬಿಣದ ಕೊರತೆಯಲ್ಲಿ ನರಗಳು ಹಸಿರಾಗಿರುತ್ತವೆ; ವೈರಸ್‌ನಲ್ಲಿ ಅಸಮ ಹಸಿರು-ಹಳದಿ ಕಲೆಗಳು ಮತ್ತು ಎಲೆ ಸುರುಳಿ ಕಾಣುತ್ತದೆ.",
                "hi": "मैग्नीशियम/लोहे की कमी में शिराएँ हरी रहती हैं; वायरस मोज़ेक में असमान हल्के-गहरे धब्बे व पत्तियाँ मुड़ती हैं।",
            }[lang_code]
        ]
        checks = [
            {
                "en": "Check undersides of young shoots for whiteflies, aphids, or thrips carrying the virus.",
                "kn": "ಹೊಸ ಚಿಗುರುಗಳ ಕೆಳಭಾಗದಲ್ಲಿ ಬಿಳಿ ನೊಣಗಳು ಅಥವಾ ಹೇನುಗಳಿವೆಯೇ ಎಂದು ಪರಿಶೀಲಿಸಿ.",
                "hi": "नई कोंपलों की निचली सतह पर सफेद मक्खी या माहू की जाँच करें जो वायरस फैलाते हैं।",
            }[lang_code]
        ]
    elif any(k in combined for k in ("mite", "pest")):
        group = "pest"
        cat = {
            "en": "Pest Damage (Arthropod)",
            "kn": "ಕೀಟ ಹಾನಿ",
            "hi": "कीट क्षति",
        }[lang_code]
        lookalikes = [
            {
                "en": "Tiny yellow stippling can resemble Zinc deficiency, but spider mites leave faint silky webbing beneath leaves.",
                "kn": "ಸಣ್ಣ ಹಳದಿ ಚುಕ್ಕೆಗಳು ಸತುವಿನ ಕೊರತೆಯಂತೆ ಕಾಣಬಹುದು, ಆದರೆ ಮೈಟ್ ಕೀಟಗಳು ಎಲೆಯ ಕೆಳಗೆ ಸೂಕ್ಷ್ಮ ಬಲೆ ಕಟ್ಟುತ್ತವೆ.",
                "hi": "छोटे पीले दाने जिंक की कमी जैसे दिख सकते हैं, लेकिन माइट्स पत्ती के नीचे हल्का जाला बनाते हैं।",
            }[lang_code]
        ]
        checks = [
            {
                "en": "Tap a leaf over white paper to spot moving red/yellow pinpoint specks.",
                "kn": "ಬಿಳಿ ಕಾಗದದ ಮೇಲೆ ಎಲೆಯನ್ನು ತಟ್ಟಿ ಚಲಿಸುವ ಸಣ್ಣ ಕೆಂಪು/ಹಳದಿ ಹುಳುಗಳಿವೆಯೇ ನೋಡಿ.",
                "hi": "सफेद कागज़ पर पत्ती झटकें ताकि चलते हुए सूक्ष्म लाल/पीले कीट दिख सकें।",
            }[lang_code]
        ]
    else:
        group = "fungal"
        cat = {
            "en": "Pathogen — Fungal / Oomycete",
            "kn": "ರೋಗಕಾರಕ — ಶಿಲೀಂಧ್ರ",
            "hi": "रोगजनक — फफूंद (फंगल)",
        }[lang_code]
        lookalikes = [
            {
                "en": "Nutrient burn starts symmetrically from leaf tips/margins without spores; fungal spots show concentric bullseye rings, rust pustules, or mold fuzz.",
                "kn": "ಪೋಷಕಾಂಶ ಕೊರತೆ ಎಲೆಯ ತುದಿ/ಅಂಚಿನಿಂದ ಸಮವಾಗಿ ಬರುತ್ತದೆ; ಶಿಲೀಂಧ್ರದಲ್ಲಿ ವೃತ್ತಾಕಾರದ ಕಲೆ ಅಥವಾ ಬೂದು ಪದರ ಕಾಣುತ್ತದೆ.",
                "hi": "पोषक तत्व कमी किनारे से समान शुरू होती है; फफूंद में गोल छल्ले, जंग जैसे दाने या सफेद परत दिखती है।",
            }[lang_code]
        ]
        checks = [
            {
                "en": "Inspect spots early morning for fuzzy spores/powder on leaf undersides.",
                "kn": "ಬೆಳಿಗ್ಗೆ ಎಲೆಯ ಕೆಳಭಾಗದಲ್ಲಿ ಬೂದು ಅಥವಾ ಬಿಳಿ ಪೌಡರ್/ಶಿಲೀಂಧ್ರ ಇದೆಯೇ ಪರಿಶೀಲಿಸಿ.",
                "hi": "सुबह पत्ती की निचली सतह पर फफूंद के रेशे या चूर्ण की जाँच करें।",
            }[lang_code]
        ]

    return {
        "category": cat,
        "pathogen_group": group,
        "nutrient_lookalikes": lookalikes,
        "visual_checks": checks,
    }
