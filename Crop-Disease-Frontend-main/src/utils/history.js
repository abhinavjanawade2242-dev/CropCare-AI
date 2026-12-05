const HISTORY_KEY = 'cropcare_scan_history_v1'
const MAX_ITEMS = 25

export function loadScanHistory() {
  try {
    const raw = localStorage.getItem(HISTORY_KEY)
    const parsed = raw ? JSON.parse(raw) : []
    return Array.isArray(parsed) ? parsed : []
  } catch {
    return []
  }
}

function persistHistory(items) {
  try {
    localStorage.setItem(HISTORY_KEY, JSON.stringify(items.slice(0, MAX_ITEMS)))
  } catch {
    // Ignore storage quota errors cleanly
  }
}

export function createThumbnailDataUrl(fileOrUrl) {
  return new Promise((resolve) => {
    const img = new Image()
    img.crossOrigin = 'anonymous'
    img.onload = () => {
      const maxDim = 140
      const scale = Math.min(1, maxDim / Math.max(img.width, img.height))
      const canvas = document.createElement('canvas')
      canvas.width = Math.max(1, Math.round(img.width * scale))
      canvas.height = Math.max(1, Math.round(img.height * scale))
      const ctx = canvas.getContext('2d')
      ctx.drawImage(img, 0, 0, canvas.width, canvas.height)
      resolve(canvas.toDataURL('image/jpeg', 0.65))
    }
    img.onerror = () => resolve('')
    img.src =
      typeof fileOrUrl === 'string' ? fileOrUrl : URL.createObjectURL(fileOrUrl)
  })
}

export async function saveScanToHistory(result, previewUrl) {
  if (!result?.class_key) return loadScanHistory()
  const thumbnail = previewUrl ? await createThumbnailDataUrl(previewUrl) : ''
  const entry = {
    id: `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
    timestamp: new Date().toISOString(),
    crop: result.crop,
    disease_name: result.disease_name,
    class_key: result.class_key,
    cause_type: result.cause_type || result.treatment?.cause || '',
    condition_summary: result.condition_summary || result.treatment?.summary || '',
    confidence: result.confidence,
    severity_level: result.severity_level || 'Unknown',
    severity_percent: result.severity_percent ?? 0,
    plot_tag: result.plot_tag || '',
    latitude: result.latitude ?? null,
    longitude: result.longitude ?? null,
    thumbnail,
    notes: '',
  }

  const next = [entry, ...loadScanHistory()].slice(0, MAX_ITEMS)
  persistHistory(next)
  return next
}

export function updateScanNotes(id, notes) {
  const next = loadScanHistory().map((item) =>
    item.id === id ? { ...item, notes } : item
  )
  persistHistory(next)
  return next
}

export function deleteScanEntry(id) {
  const next = loadScanHistory().filter((item) => item.id !== id)
  persistHistory(next)
  return next
}

export function clearScanHistory() {
  persistHistory([])
  return []
}
