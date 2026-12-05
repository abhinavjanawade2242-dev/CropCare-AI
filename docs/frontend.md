# Frontend Architecture & Guide (`Crop-Disease-Frontend-main`)

## Stack
- **React 19** + **Vite 8** + **Tailwind CSS v4**
- **Framer Motion** for 3D card tilt, transitions, and scanner laser animation
- **ONNX Runtime Web (`onnxruntime-web/wasm`)** for offline in-browser ResNet-18 inference
- **QRCode (`qrcode`)** for printable plant/plot QR markers
- **PWA** (`public/manifest.webmanifest`, `public/sw.js` v3)

---

## Routes (`src/App.jsx` — Lazy-Loaded)

| Route | Page | Purpose |
|---|---|---|
| `/` | `Home.jsx` | Landing hero, 3D wireframe scanner stage, EN/KN/HI selector |
| `/detect` | `Detect.jsx` | Single & Multi-Leaf (2–5) scan, Interactive Leaf ROI Cropper (`LeafCropperModal`), Growth Stage & Yield Risk Estimator, mobile rear/front camera + live quality HUD, Ctrl+V paste, Crop Scope (`Auto` / `PlantVillage` / `Regional`), Offline ONNX inference & queue sync, Differential Symptom Q&A Wizard (`DifferentialWizard`), Grad-CAM comparison, Pathogen vs. Nutrient Triage, Weather Spray Advisor, Treatment checklist + PPE + Dosage Calculator, Spray Follow-Up `.ics` Calendar & FRAC Rotation Log (`SprayCalendarCard`), KVK Escalation & Agronomist Ticket submission, QR tags, feedback bar |
| `/library` | `Library.jsx` | Unified searchable library across all 50 active leaf classes (38 PlantVillage + 12 Regional Leaf) + Voice Search |
| `/history` | `History.jsx` | Due Follow-Up Reminders Banner, Farm Profile & Verified Role indicator, Analytics dashboard, Scan Records (with persistent server `image_url` thumbnails, Voice Notes, CSV/JSON/Active-Learning exports), Before/After Recovery Timeline, Plot Zone Canopy Stress Map + GeoJSON + Sentinel-Hub EO (`FieldZoneMap`), Geo Outbreak Radar, Agronomist Ticket Queue (with uploaded leaf + Grad-CAM previews) |
| `/guide` | `Guide.jsx` | Photo capture guide, AI coverage scope, PPE/PHI safety guidelines, Nutrient Deficiency vs. Pest Visual Key (`NutrientPestTriagePanel`), Soil Health NPK/pH Advisor (`SoilHealthAdvisor`), Verified ICAR/KVK Distance Locator & Official Mandi Portals (`KrishiDirectoryPanel`) |
| `/login` | `Login.jsx` | Dedicated Sign-In page (direct username/email + password login without OTP) + Forgot Password email OTP reset flow |
| `/register` | `Register.jsx` | Dedicated Sign-Up page (Step 1: Email OTP verification → Step 2: Unique `^[A-Za-z0-9_]{3,30}$` username + password + Agronomist credential & proof document upload) |
| `/admin` | `AdminAgronomists.jsx` | Strictly scoped Admin panel (`role === 'admin'`) exposing ONLY Verify/Confirm and Reject/Remove controls for registered Agronomists and viewing uploaded credential documents |
| `*` | `NotFound.jsx` | 404 fallback page |

---

## Commands (from `Crop-Disease-Frontend-main`)
- Install packages: `npm install`
- Dev server: `npm run dev` (`http://localhost:5173`)
- Lint: `npm run lint`
- Unit & Component Tests: `npm test` (`vitest run`)
- Production build: `npm run build` (`dist/`)
