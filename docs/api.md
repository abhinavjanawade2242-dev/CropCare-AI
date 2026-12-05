# Backend API Specification

Base URL (local): `http://127.0.0.1:8000`  
Swagger UI: `http://127.0.0.1:8000/docs`

---

## Endpoints

| Method | Endpoint | Query / Body | Purpose |
|---|---|---|---|
| `GET` | `/` | — | Root liveness check |
| `GET` | `/health` | — | Health probe |
| `GET` | `/model-status` | — | Model load status, temperature `T`, inference backend, regional model metrics |
| `GET` | `/supported-classes` | `?lang=en\|kn\|hi&include_regional=false` | List 38 PlantVillage classes (or 50 active leaf classes with `include_regional=true`) |
| `GET` | `/regional-crops` | `?lang=en\|kn\|hi` | List Paddy, Coconut & Arecanut conditions (`is_ai_model_supported` flag + plant part) |
| `GET` | `/sample-leaves` | `?lang=en\|kn\|hi` | Sample leaf presets under `/static/samples/` |
| `GET` | `/treatments/{class_key}` | `?lang=en\|kn\|hi` | Localized treatment advice, citations & review date |
| `GET` | `/weather-advisory` | `?lat=&lon=&class_key=&lang=` | Open-Meteo + offline fallback spray-window safety & pathogen outbreak risk |
| `POST` | `/predict` | `multipart/form-data` (`file`, `crop_hint`, `crop_scope`, `humid_weather`, `plot_tag`, `farm_name`, `growth_stage`, `latitude`, `longitude`, `leaf_quality_score`) + `?lang=` | Single-specimen leaf diagnosis, EXIF auto-orient, Grad-CAM, severity, OOD check, `diagnostic_triage`, `yield_risk`, `frac_candidates` |
| `POST` | `/predict-batch` | `multipart/form-data` (`files` 1–5, `crop_hint`, `crop_scope`, `humid_weather`, `plot_tag`, `farm_name`, `growth_stage`, `latitude`, `longitude`, `leaf_quality_score`) + `?lang=` | Multi-leaf consensus diagnosis |
| `GET` | `/scans` | `?limit=50&crop=&plot_tag=&farm_name=` | Recent scans from SQLite (`data/scans.db`) |
| `GET` | `/scans/plots` | — | Distinct tracked plots with before/after severity deltas |
| `GET` | `/scans/timeline/{plot_tag}` | — | Chronological recovery timeline for a plot |
| `PATCH` | `/scans/{scan_id}` | `{"notes": "..."}` | Update field/plot notes on a scan |
| `POST` | `/scans/{scan_id}/feedback` | `{"user_feedback": "accurate\|inaccurate", "corrected_label": ""}` | Submit farmer diagnosis accuracy feedback |
| `DELETE` | `/scans/{scan_id}` | — | Delete a scan record |
| `GET` | `/analytics/summary` | — | Aggregate scan count, avg confidence, avg latency, verified accuracy, top diseases & crops |
| `GET` | `/analytics/radar` | — | Geo-clustered spatial outbreak hotspots |
| `POST` | `/integrations/telegram/webhook` | JSON (`image_base64` / `photo_url` / Telegram `message.photo`) | Automated Telegram crop diagnosis reply |
| `POST` | `/integrations/whatsapp/webhook` | Form (`MediaUrl0` / `image_base64`, `From`, `Body`) | Twilio-compatible WhatsApp TwiML XML diagnosis reply |
| `GET` | `/farms` | — | List registered farm profiles |
| `POST` | `/farms` | JSON (`name`, `owner_name`, `location`, `role`, `area_acres`) | Create or update optional farm profile |
| `GET` | `/spray-logs` | `?plot_tag=&farm_name=&limit=40` | List chemical/biological spray history |
| `POST` | `/spray-logs` | JSON (`farm_name`, `plot_tag`, `product_name`, `frac_code`, `notes`) | Log spray application with consecutive FRAC/IRAC rotation warning |
| `GET` | `/consultations` | `?status=&limit=50` | List agronomist consultation tickets |
| `POST` | `/consultations` | JSON (`scan_id`, `farm_name`, `plot_tag`, `crop`, `predicted_disease`, `confidence`, `farmer_question`) | Submit leaf diagnosis to agronomist queue |
| `PATCH` | `/consultations/{ticket_id}` | JSON (`officer_reply`, `status`) | Save agronomist reply / resolve ticket |
| `POST` | `/soil-advisory` | JSON (`crop`, `n_level`, `p_level`, `k_level`, `ph`) + `?lang=` | Balanced NPK, pH correction, and disease-immunity advisory |
| `GET` | `/krishi-directory` | `?lat=&lon=` | Haversine distance-sorted ICAR/KVK centers & official e-NAM/mKisan/Agmarknet links |
| `POST` | `/auth/request-otp`, `/auth/verify-email-otp`, `/auth/register`, `/auth/login`, `/auth/logout`, `/auth/reset-password`, `GET /auth/me`, `GET /auth/hash-table-stats` | Email OTP verification on signup/forgot-password, unique username (`^[A-Za-z0-9_]{3,30}$`) + credential/document upload, `HttpOnly` cookie + CSRF or Bearer JWT, server-side `/auth/logout` revocation, Admin-gated `/auth/hash-table-stats`, and non-password `UserHashTable` store | Hardened email auth, password-free hash table lookup, and verified Agronomist RBAC |
| `POST` | `/symptom-triage` | JSON (`crop`, `chlorosis_pattern`, `pest_sign`, `plant_part`) + `?lang=` | Rule-based Nutrient Deficiency vs. Pest & Non-Leaf Visual Key |
| `GET` | `/reminders/due` | `?farm_name=&lat=&lon=&lang=` | Due Day 5–7 spot inspection / Day 14 rescan alerts paired with weather spray window |
| `GET` | `/agmarket-reference` | `?commodity=` | Honest `portal_links_only` or optional live `DATA_GOV_AGMARKNET_API_KEY` hook |
| `GET`, `POST`, `DELETE` | `/admin/agronomists`, `/admin/agronomists/{user_id}/document`, `/admin/agronomists/{user_id}/verify`, `/admin/agronomists/{user_id}` | Bearer token (`admin` only) | Strictly scoped Admin endpoints (`require_admin`) to inspect private uploaded credential documents, confirm (`is_verified=True`), or permanently reject/remove registered Agronomist accounts |
| `GET` | `/admin/feedback-export` | Bearer token (`agronomist`) | Exports farmer-verified & corrected scans for active-learning fine-tuning |

---

## Environment Variables (`crop-disease-backend/.env.example`)
- `PORT` (default `8000`)
- `ALLOWED_ORIGINS` (comma-separated origins)
- `RATE_LIMIT_PER_MIN` (default `120`)
- `SCAN_DB_PATH` (default `data/scans.db`)
- `USE_ONNX` (`0` or `1`; uses exported `model_best.onnx` & `regional_model_best.onnx`)
- `DATABASE_URL`, `AUTH_SECRET_KEY`, `AGRONOMIST_INVITE_CODE`, `DATA_GOV_AGMARKNET_API_KEY` (optional PostgreSQL migration & production integration keys)
- `ADMIN_EMAIL`, `ADMIN_USERNAME`, `ADMIN_PASSWORD` (optional bootstrap credentials for the strictly scoped Admin account on startup)
- `AUTH_LOGIN_MAX_FAILURES`, `AUTH_OTP_MAX_REQUESTS`, `AUTH_OTP_IP_MAX_REQUESTS`, `AUTH_TOKEN_TTL_SECONDS`, `ENVIRONMENT`, `REQUIRE_AUTH`, `TRUST_PROXY_HEADERS`, `WHATSAPP_WEBHOOK_SECRET` (auth lockouts, strict production auth/docs enforcement, proxy IP header trust, session TTL, and webhook verification)
- `TELEGRAM_BOT_TOKEN` & `TELEGRAM_SECRET_TOKEN` (optional live Telegram Bot delivery & header check)
