import { analyzeFramePixels } from './leafQuality'

const IMAGENET_MEAN = [0.485, 0.456, 0.406]
const IMAGENET_STD = [0.229, 0.224, 0.225]
const IMAGE_SIZE = 224

const MODEL_SPECS = {
  plantvillage: {
    modelUrl: '/models/model_best.onnx',
    labelMapUrl: '/models/label_map.json',
    configUrl: null,
    defaultTemp: 1.0008,
  },
  regional: {
    modelUrl: '/models/regional_model_best.onnx',
    labelMapUrl: '/models/regional_label_map.json',
    configUrl: '/models/regional_model_config.json',
    defaultTemp: 1.0,
  },
}

const REGIONAL_KEYWORDS = ['paddy', 'rice', 'coconut', 'areca', 'arecanut']
const PV_KEYWORDS = [
  'apple', 'blueberry', 'cherry', 'corn', 'maize', 'grape', 'orange',
  'peach', 'pepper', 'potato', 'raspberry', 'soybean', 'squash', 'strawberry', 'tomato',
]

const cachedBundles = {}
let cachedOfflineTreatments = null

async function loadOfflineTreatmentBundle() {
  if (cachedOfflineTreatments) return cachedOfflineTreatments
  try {
    const res = await fetch('/data/treatments_offline.json')
    if (res.ok) {
      cachedOfflineTreatments = await res.json()
      return cachedOfflineTreatments
    }
  } catch {
    // Fallback cleanly if uncached
  }
  return null
}

function resolveOfflineTreatment(bundle, classKey, crop, disease, lang = 'en') {
  if (!bundle) return null
  const code = lang === 'kn' || lang === 'hi' ? lang : 'en'
  const baseMap = bundle.base || {}
  const i18n = bundle.i18n || {}
  const records = i18n.records || {}

  const norm = (k) => String(k || '').replace(/\s+/g, '_').replace(/–/g, '-').toLowerCase()
  const target = norm(classKey)
  const canonical =
    (classKey in baseMap ? classKey : null) ||
    Object.keys(baseMap).find((k) => norm(k) === target)

  const treatment =
    (canonical && records[canonical]?.[code]) ||
    (canonical && baseMap[canonical]) ||
    null

  let locCrop = crop
  let locDisease = disease
  if (code !== 'en') {
    locCrop = i18n.crops?.[crop]?.[code] || crop
    locDisease = i18n.diseases?.[disease]?.[code] || disease
  }

  return {
    crop: locCrop,
    disease: locDisease,
    disease_name: `${locCrop} – ${locDisease}`,
    treatment,
  }
}

function formatClassName(classKey) {
  const parts = String(classKey || '').split('___')
  const crop = (parts[0] || classKey).replace(/_/g, ' ').replace(/\s+/g, ' ').trim()
  const disease = (parts[1] || 'Healthy').replace(/_/g, ' ').replace(/\s+/g, ' ').trim()
  return {
    crop,
    disease,
    disease_name: `${crop} – ${disease}`,
  }
}

async function getOrtModule() {
  const ort = await import('onnxruntime-web/wasm')
  ort.env.wasm.wasmPaths = {
    wasm: '/ort/ort-wasm-simd-threaded.wasm',
  }
  ort.env.wasm.numThreads = 1
  return ort
}

async function ensureScopeLoaded(scopeKey) {
  if (cachedBundles[scopeKey]) {
    return cachedBundles[scopeKey]
  }
  const spec = MODEL_SPECS[scopeKey]
  if (!spec) throw new Error(`Unknown offline model scope: ${scopeKey}`)

  const labelRes = await fetch(spec.labelMapUrl)
  if (!labelRes.ok) throw new Error(`Unable to load offline label map for ${scopeKey}`)
  const labelMap = await labelRes.json()

  let temperature = spec.defaultTemp
  let plantParts = {}
  if (spec.configUrl) {
    try {
      const cfgRes = await fetch(spec.configUrl)
      if (cfgRes.ok) {
        const cfg = await cfgRes.json()
        const t = Number(cfg?.calibration?.temperature)
        if (t >= 0.5 && t <= 5.0) temperature = t
        plantParts = cfg?.plant_parts || {}
      }
    } catch {
      // keep defaults cleanly
    }
  }

  const ort = await getOrtModule()
  const session = await ort.InferenceSession.create(spec.modelUrl, {
    executionProviders: ['wasm'],
  })
  cachedBundles[scopeKey] = { session, labelMap, temperature, plantParts }
  return cachedBundles[scopeKey]
}

export async function preloadOfflineModel(scope = 'all') {
  const runtimeUrls = ['/ort/ort-wasm-simd-threaded.wasm', '/data/treatments_offline.json']
  const scopesToLoad =
    scope === 'all' ? ['plantvillage', 'regional'] : [scope]

  const urls = [...runtimeUrls]
  for (const s of scopesToLoad) {
    const spec = MODEL_SPECS[s]
    if (!spec) continue
    urls.push(spec.modelUrl, spec.labelMapUrl)
    if (spec.configUrl) urls.push(spec.configUrl)
  }

  for (const url of urls) {
    const res = await fetch(url)
    if (!res.ok) {
      throw new Error(`Failed to cache ${url} (HTTP ${res.status})`)
    }
  }
  await Promise.all(scopesToLoad.map((s) => ensureScopeLoaded(s)))
  return true
}

function imageToInputTensorData(img) {
  const canvas = document.createElement('canvas')
  canvas.width = IMAGE_SIZE
  canvas.height = IMAGE_SIZE
  const ctx = canvas.getContext('2d', { willReadFrequently: true })
  ctx.drawImage(img, 0, 0, IMAGE_SIZE, IMAGE_SIZE)
  const { data } = ctx.getImageData(0, 0, IMAGE_SIZE, IMAGE_SIZE)

  const plane = IMAGE_SIZE * IMAGE_SIZE
  const tensorData = new Float32Array(3 * plane)
  for (let i = 0; i < plane; i++) {
    const p = i * 4
    const r = data[p] / 255.0
    const g = data[p + 1] / 255.0
    const b = data[p + 2] / 255.0
    tensorData[i] = (r - IMAGENET_MEAN[0]) / IMAGENET_STD[0]
    tensorData[plane + i] = (g - IMAGENET_MEAN[1]) / IMAGENET_STD[1]
    tensorData[2 * plane + i] = (b - IMAGENET_MEAN[2]) / IMAGENET_STD[2]
  }
  return tensorData
}

function softmaxCalibrated(logits, temp = 1.0) {
  let maxVal = -Infinity
  for (let i = 0; i < logits.length; i++) {
    const scaled = logits[i] / temp
    if (scaled > maxVal) maxVal = scaled
  }
  const exps = new Float64Array(logits.length)
  let sum = 0
  for (let i = 0; i < logits.length; i++) {
    const val = Math.exp(logits[i] / temp - maxVal)
    exps[i] = val
    sum += val
  }
  for (let i = 0; i < logits.length; i++) {
    exps[i] /= sum || 1
  }
  return exps
}

async function scoreOfflineScope(scopeKey, inputTensor, frameMetrics) {
  const { session, labelMap, temperature } =
    await ensureScopeLoaded(scopeKey)
  const outputMap = await session.run({ input: inputTensor })
  const logits = outputMap.logits.data

  const rawProbs = softmaxCalibrated(logits, 1.0)
  const calProbs = softmaxCalibrated(logits, temperature)

  const indexed = Array.from(calProbs, (prob, idx) => ({ idx, prob }))
  indexed.sort((a, b) => b.prob - a.prob)
  const top3 = indexed.slice(0, 3).map((item) => {
    const key = labelMap[String(item.idx)] || `Class_${item.idx}`
    return {
      disease_id: item.idx,
      class_key: key,
      ...formatClassName(key),
      confidence: Math.round(item.prob * 10000) / 100,
    }
  })

  const primary = top3[0]
  const rawMax = Math.max(...logits)
  const plantPart = 'leaf'
  const hasFoliage = frameMetrics?.offlineTriage?.hasFoliage ?? true
  const isOod = !hasFoliage || rawMax < 4.5 || primary.confidence < 60.0

  return {
    scopeKey,
    temperature,
    top3,
    primary,
    rawMax,
    rawConfidence: Math.round(rawProbs[primary.disease_id] * 10000) / 100,
    plantPart,
    isOod,
  }
}

export async function runOfflineOnnxPrediction(
  fileOrUrl,
  { plotTag = '', cropScope = 'auto', cropHint = '', lang = 'en' } = {}
) {
  const t0 = performance.now()
  const ort = await getOrtModule()

  const img = await new Promise((resolve, reject) => {
    const el = new Image()
    el.crossOrigin = 'anonymous'
    el.onload = () => resolve(el)
    el.onerror = () =>
      reject(new Error('Could not decode image for offline inference.'))
    el.src =
      typeof fileOrUrl === 'string' ? fileOrUrl : URL.createObjectURL(fileOrUrl)
  })

  const frameMetrics = analyzeFramePixels(img)
  const tensorData = imageToInputTensorData(img)
  const inputTensor = new ort.Tensor('float32', tensorData, [
    1,
    3,
    IMAGE_SIZE,
    IMAGE_SIZE,
  ])

  const hint = (cropHint || '').toLowerCase()
  let targetScope = cropScope || 'auto'
  if (targetScope === 'auto') {
    if (REGIONAL_KEYWORDS.some((k) => hint.includes(k))) {
      targetScope = 'regional'
    } else if (PV_KEYWORDS.some((k) => hint.includes(k))) {
      targetScope = 'plantvillage'
    }
  }

  let chosen
  if (targetScope === 'plantvillage' || targetScope === 'regional') {
    chosen = await scoreOfflineScope(targetScope, inputTensor, frameMetrics)
  } else {
    const pvRes = await scoreOfflineScope('plantvillage', inputTensor, frameMetrics)
    let regRes
    try {
      regRes = await scoreOfflineScope('regional', inputTensor, frameMetrics)
    } catch {
      regRes = null
    }
    if (!regRes) {
      chosen = pvRes
    } else if (!pvRes.isOod && regRes.isOod) {
      chosen = pvRes
    } else if (pvRes.isOod && !regRes.isOod) {
      chosen = regRes
    } else {
      const pvScore = pvRes.primary.confidence + pvRes.rawMax
      const regScore = regRes.primary.confidence + regRes.rawMax
      chosen = regScore > pvScore ? regRes : pvRes
    }
  }

  const { primary, top3, rawMax: _unused, rawConfidence, temperature, plantPart, isOod, scopeKey } = chosen
  void _unused

  const isHealthy = primary.class_key.toLowerCase().includes('healthy')
  const severityPercent = isHealthy
    ? 0.0
    : frameMetrics?.offlineTriage?.estimatedAffectedPct ?? 12.0
  const severityLevel = isHealthy
    ? 'None (Healthy)'
    : severityPercent < 15
    ? 'Mild'
    : severityPercent <= 40
    ? 'Moderate'
    : 'Severe'

  const latencyMs = Math.round((performance.now() - t0) * 10) / 10
  const offlineBundle = await loadOfflineTreatmentBundle()
  const resolved = !isOod
    ? resolveOfflineTreatment(offlineBundle, primary.class_key, primary.crop, primary.disease, lang)
    : null

  return {
    scan_id: null,
    disease_id: primary.disease_id,
    class_key: primary.class_key,
    disease_name: resolved?.disease_name || primary.disease_name,
    crop: resolved?.crop || primary.crop,
    disease: resolved?.disease || primary.disease,
    crop_scope: scopeKey,
    plant_part: plantPart,
    cause_type:
      resolved?.treatment?.cause || 'Offline On-Device ResNet-18 ONNX Diagnosis',
    condition_summary: isOod
      ? 'High uncertainty or non-leaf image detected offline.'
      : resolved?.treatment?.summary ||
        `Detected ${primary.disease_name} offline in the browser using the exported ResNet-18 ONNX weights (${scopeKey}).`,
    confidence: primary.confidence,
    raw_confidence: rawConfidence,
    temperature,
    severity_level: severityLevel,
    severity_percent: severityPercent,
    is_out_of_distribution: isOod,
    ood_reason: isOod
      ? 'No clear crop specimen detected or low confidence in offline ONNX inference.'
      : '',
    inference_backend: 'onnxruntime-web (offline)',
    top_predictions: top3,
    latency_ms: latencyMs,
    prediction_mode: 'offline-onnx',
    heatmap_url: null,
    heatmap_base64: null,
    treatment: resolved?.treatment || null,
    warning: resolved?.treatment
      ? 'Executed offline with local ResNet-18 ONNX + cached localized treatment plan. Connect online to sync scan & Grad-CAM overlays.'
      : 'Executed offline in browser via ONNX Runtime Web. Connect online to generate Grad-CAM overlays and full multilingual agronomic treatment details.',
    plot_tag: plotTag,
  }
}
