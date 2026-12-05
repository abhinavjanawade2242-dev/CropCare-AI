from typing import Optional
import httpx

from app.treatment_service import get_treatment, normalize_lang


OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"


def _classify_pathogen_type(class_key: str, cause_text: str) -> str:
    combined = f"{class_key} {cause_text}".lower()
    if "healthy" in combined:
        return "healthy"
    if any(k in combined for k in ("blight", "mildew", "oomycete", "phytophthora", "plasmopara")):
        return "oomycete_or_mildew"
    if any(k in combined for k in ("bacter", "xanthomonas", "pseudomonas", "greening")):
        return "bacterial"
    if any(k in combined for k in ("virus", "mosaic", "curl")):
        return "viral"
    if any(k in combined for k in ("mite", "pest", "spider")):
        return "pest"
    return "fungal"


MESSAGES = {
    "en": {
        "safe": "Good spray window: Low rain risk and calm winds over the next 6–12 hours.",
        "caution": "Caution: Moderate humidity or breeze — spray early morning/late evening with a sticker adjuvant.",
        "avoid": "Avoid spraying now: Rain or high wind within 6 hours will wash off or drift the spray.",
        "risk_high": "High spread risk: Warm, humid or wet conditions strongly favor lesion expansion and spore germination.",
        "risk_moderate": "Moderate spread risk: Monitor shaded lower leaves closely over the next 3–5 days.",
        "risk_low": "Low spread risk: Current conditions do not strongly accelerate leaf infection.",
    },
    "kn": {
        "safe": "ಸಿಂಪಡಣೆಗೆ ಉತ್ತಮ ಸಮಯ: ಮುಂದಿನ 6–12 ಗಂಟೆಗಳಲ್ಲಿ ಮಳೆ ಮತ್ತು ಗಾಳಿಯ ಅಪಾಯ ಕಡಿಮೆ ಇದೆ.",
        "caution": "ಎಚ್ಚರಿಕೆ: ಮಧ್ಯಮ ತೇವಾಂಶ ಅಥವಾ ಗಾಳಿ ಇದೆ — ಬೆಳಿಗ್ಗೆ ಬೇಗ ಅಥವಾ ಸಂಜೆ ಸಿಂಪಡಿಸಿ.",
        "avoid": "ಈಗ ಸಿಂಪಡಿಸಬೇಡಿ: ಮುಂದಿನ 6 ಗಂಟೆಗಳಲ್ಲಿ ಮಳೆ ಅಥವಾ ಜೋರು ಗಾಳಿ ಔಷಧಿಯನ್ನು ತೊಳೆಯಬಹುದು.",
        "risk_high": "ಹೆಚ್ಚಿನ ಹರಡುವಿಕೆ ಅಪಾಯ: ತೇವಾಂಶ ಮತ್ತು ಮಳೆ ರೋಗ ವೇಗವಾಗಿ ಹರಡಲು ಕಾರಣವಾಗುತ್ತದೆ.",
        "risk_moderate": "ಮಧ್ಯಮ ಹರಡುವಿಕೆ ಅಪಾಯ: ಮುಂದಿನ 3–5 ದಿನಗಳ ಕಾಲ ಎಲೆಗಳನ್ನು ಗಮನಿಸಿ.",
        "risk_low": "ಕಡಿಮೆ ಹರಡುವಿಕೆ ಅಪಾಯ: ಪ್ರಸ್ತುತ ಹವಾಮಾನವು ರೋಗ ಹರಡುವಿಕೆಯನ್ನು ತೀವ್ರಗೊಳಿಸುವುದಿಲ್ಲ.",
    },
    "hi": {
        "safe": "छिड़काव के लिए अच्छा समय: अगले 6–12 घंटों में बारिश और तेज हवा की संभावना कम है।",
        "caution": "सावधानी: मध्यम नमी या हवा है — सुबह जल्दी या शाम को स्टिकर के साथ छिड़काव करें।",
        "avoid": "अभी छिड़काव न करें: अगले 6 घंटों में बारिश या तेज हवा से दवा धुल या उड़ सकती है।",
        "risk_high": "फैलाव का उच्च जोखिम: गर्म और नम मौसम रोग के बीजाणुओं को तेजी से बढ़ाता है।",
        "risk_moderate": "फैलाव का मध्यम जोखिम: अगले 3–5 दिनों तक निचली पत्तियों की निगरानी करें।",
        "risk_low": "फैलाव का कम जोखिम: वर्तमान मौसम संक्रमण को तेजी से नहीं बढ़ाएगा।",
    },
}


async def evaluate_weather_advisory(
    *,
    lat: float,
    lon: float,
    class_key: str = "",
    lang: str = "en",
    temp_c_override: Optional[float] = None,
    humidity_override: Optional[float] = None,
    rain_prob_override: Optional[float] = None,
    rain_mm_override: Optional[float] = None,
    wind_kmh_override: Optional[float] = None,
) -> dict:
    lang_code = normalize_lang(lang)
    treatment = get_treatment(class_key, lang="en") if class_key else {}
    pathogen_type = _classify_pathogen_type(class_key, treatment.get("cause", ""))

    source = "manual"
    temp_c = temp_c_override
    humidity = humidity_override
    rain_prob_6h = rain_prob_override
    rain_mm_6h = rain_mm_override
    wind_kmh = wind_kmh_override
    hourly_preview = []

    has_full_override = all(
        v is not None for v in (temp_c, humidity, rain_prob_6h, wind_kmh)
    )

    if not has_full_override:
        try:
            async with httpx.AsyncClient(timeout=4.0) as client:
                resp = await client.get(
                    OPEN_METEO_URL,
                    params={
                        "latitude": lat,
                        "longitude": lon,
                        "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,precipitation",
                        "hourly": "temperature_2m,relative_humidity_2m,precipitation_probability,precipitation,wind_speed_10m",
                        "forecast_days": 2,
                        "timezone": "auto",
                    },
                )
                resp.raise_for_status()
                payload = resp.json()
                current = payload.get("current", {})
                hourly = payload.get("hourly", {})

                temp_c = float(current.get("temperature_2m", 26.0)) if temp_c is None else temp_c
                humidity = float(current.get("relative_humidity_2m", 68.0)) if humidity is None else humidity
                wind_kmh = float(current.get("wind_speed_10m", 8.0)) if wind_kmh is None else wind_kmh

                probs = hourly.get("precipitation_probability", [])[:6]
                rains = hourly.get("precipitation", [])[:6]
                times = hourly.get("time", [])[:8]
                h_temps = hourly.get("temperature_2m", [])[:8]
                h_rh = hourly.get("relative_humidity_2m", [])[:8]

                if rain_prob_6h is None:
                    rain_prob_6h = float(max(probs) if probs else 10.0)
                if rain_mm_6h is None:
                    rain_mm_6h = round(float(sum(rains) if rains else 0.0), 2)

                for i, ts in enumerate(times):
                    hourly_preview.append(
                        {
                            "time": ts,
                            "temp_c": h_temps[i] if i < len(h_temps) else temp_c,
                            "humidity": h_rh[i] if i < len(h_rh) else humidity,
                            "rain_prob": probs[i] if i < len(probs) else 0,
                        }
                    )
                source = "open-meteo"
        except Exception:
            source = "offline-fallback"

    temp_c = float(temp_c if temp_c is not None else 26.0)
    humidity = float(humidity if humidity is not None else 68.0)
    rain_prob_6h = float(rain_prob_6h if rain_prob_6h is not None else 15.0)
    rain_mm_6h = float(rain_mm_6h if rain_mm_6h is not None else 0.0)
    wind_kmh = float(wind_kmh if wind_kmh is not None else 8.0)

    # 1. Spray-Window Safety evaluation
    if rain_mm_6h >= 1.5 or rain_prob_6h >= 55.0 or wind_kmh >= 20.0:
        spray_window = "avoid"
    elif rain_prob_6h >= 30.0 or wind_kmh >= 13.0 or temp_c >= 34.0:
        spray_window = "caution"
    else:
        spray_window = "safe"

    # 2. Outbreak spread risk tailored to pathogen ecology
    if pathogen_type == "healthy":
        outbreak_risk = "moderate" if (humidity >= 82.0 and rain_prob_6h >= 40.0) else "low"
    elif pathogen_type in ("oomycete_or_mildew", "fungal"):
        if humidity >= 78.0 and 16.0 <= temp_c <= 30.0:
            outbreak_risk = "high"
        elif humidity >= 62.0 or rain_prob_6h >= 35.0:
            outbreak_risk = "moderate"
        else:
            outbreak_risk = "low"
    elif pathogen_type == "bacterial":
        if rain_mm_6h >= 1.0 or (humidity >= 75.0 and rain_prob_6h >= 40.0):
            outbreak_risk = "high"
        elif humidity >= 65.0:
            outbreak_risk = "moderate"
        else:
            outbreak_risk = "low"
    else:
        outbreak_risk = "moderate" if temp_c >= 27.0 and humidity < 60.0 else "low"

    msg_pack = MESSAGES[lang_code]
    risk_key = f"risk_{outbreak_risk}"

    return {
        "source": source,
        "location": {"lat": round(lat, 4), "lon": round(lon, 4)},
        "pathogen_type": pathogen_type,
        "current": {
            "temp_c": round(temp_c, 1),
            "humidity_percent": round(humidity, 1),
            "rain_prob_6h": round(rain_prob_6h, 1),
            "rain_mm_6h": round(rain_mm_6h, 2),
            "wind_kmh": round(wind_kmh, 1),
        },
        "spray_window": spray_window,
        "spray_message": msg_pack[spray_window],
        "outbreak_risk": outbreak_risk,
        "risk_message": msg_pack[risk_key],
        "hourly_preview": hourly_preview,
    }
