from typing import Any, List, Optional
from pydantic import BaseModel


class TreatmentAdvice(BaseModel):
    cause: str = ""
    summary: str = ""
    cultural: List[str] = []
    chemical: List[str] = []
    biological: List[str] = []
    prevention: List[str] = []
    sources: List[str] = []
    last_reviewed: str = ""


class TopPrediction(BaseModel):
    disease_id: int
    class_key: str
    disease_name: str
    crop: str
    disease: str
    confidence: float


class DiagnosticTriage(BaseModel):
    category: str = ""
    pathogen_group: str = ""
    nutrient_lookalikes: List[str] = []
    visual_checks: List[str] = []


class PredictionResponse(BaseModel):
    scan_id: Optional[int] = None
    disease_id: int
    class_key: str
    disease_name: str
    crop: str
    disease: str
    cause_type: str = ""
    condition_summary: str = ""
    confidence: float
    raw_confidence: float = 0.0
    temperature: float = 1.0
    severity_level: str = "Unknown"
    severity_percent: float = 0.0
    is_out_of_distribution: bool = False
    ood_reason: str = ""
    inference_backend: str = "pytorch"
    top_predictions: List[TopPrediction] = []
    latency_ms: float = 0.0
    prediction_mode: str
    heatmap_url: Optional[str] = None
    heatmap_base64: Optional[str] = None
    treatment: Optional[TreatmentAdvice] = None
    warning: Optional[str] = ""
    plot_tag: str = ""
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    leaf_quality_score: float = 0.0
    crop_scope: str = "plantvillage"
    plant_part: str = "leaf"
    farm_name: str = "Default Farm"
    growth_stage: str = ""
    image_url: Optional[str] = ""
    yield_risk: Optional[dict[str, Any]] = None
    frac_candidates: List[dict[str, Any]] = []
    diagnostic_triage: Optional[DiagnosticTriage] = None


class BatchLeafItem(BaseModel):
    filename: str
    disease_name: str
    confidence: float
    severity_level: str
    is_out_of_distribution: bool


class BatchPredictionResponse(BaseModel):
    total_images: int
    valid_leaf_images: int
    rejected_non_leaf: int
    consensus_result: PredictionResponse
    per_image_results: List[BatchLeafItem] = []


class ScanNoteUpdate(BaseModel):
    notes: str = ""


class ScanFeedbackUpdate(BaseModel):
    user_feedback: str = ""  # "accurate" | "inaccurate"
    corrected_label: str = ""


class FarmCreate(BaseModel):
    name: str
    owner_name: str = ""
    location: str = ""
    role: str = "farmer"
    area_acres: float = 1.0


class SprayLogCreate(BaseModel):
    farm_name: str = "Default Farm"
    plot_tag: str = ""
    product_name: str
    frac_code: str
    notes: str = ""


class ConsultationCreate(BaseModel):
    scan_id: Optional[int] = None
    farm_name: str = "Default Farm"
    farmer_name: str = ""
    location: str = ""
    crop: str = ""
    disease_name: str = ""
    confidence: float = 0.0
    severity_percent: float = 0.0
    question: str = ""
    image_url: str = ""
    heatmap_url: str = ""


class ConsultationReply(BaseModel):
    officer_reply: str
    status: str = "resolved"


class SoilAdvisoryRequest(BaseModel):
    crop: str = "General Crop"
    n_level: str = "medium"
    p_level: str = "medium"
    k_level: str = "medium"
    ph: float = 6.5
    lang: str = "en"


class TelegramWebhookUpdate(BaseModel):
    update_id: Optional[int] = None
    message: Optional[dict[str, Any]] = None
    image_base64: Optional[str] = None
    photo_url: Optional[str] = None
    lang: str = "en"
    plot_tag: str = ""


class OtpRequestPayload(BaseModel):
    identifier: str
    channel: str = "email"
    purpose: str = "register"  # "register" | "reset"


class OtpVerifyPayload(BaseModel):
    challenge_id: str
    identifier: str
    otp_code: str
    purpose: str = "register"  # "register" | "reset"


class UserLogin(BaseModel):
    identifier: str  # username OR email
    password: str


class PasswordResetPayload(BaseModel):
    email: str
    reset_token: str
    new_password: str


class SymptomTriageRequest(BaseModel):
    crop: str = "General Crop"
    chlorosis_pattern: str = "interveinal"  # "uniform_lower" | "interveinal" | "marginal_scorch" | "patchy_spots"
    pest_sign: str = "none"  # "none" | "webbing_stippling" | "honeydew_curling" | "holes_frass"
    plant_part: str = "leaf"  # "leaf" | "stem_trunk" | "nut_fruit"
    lang: str = "en"
