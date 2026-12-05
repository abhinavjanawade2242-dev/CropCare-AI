const QUEUE_KEY = 'cropcare_offline_queue_v1'
const MAX_QUEUE_ITEMS = 8

export function loadOfflineQueue() {
  try {
    const raw = localStorage.getItem(QUEUE_KEY)
    const parsed = raw ? JSON.parse(raw) : []
    return Array.isArray(parsed) ? parsed : []
  } catch {
    return []
  }
}

function saveOfflineQueue(items) {
  try {
    localStorage.setItem(QUEUE_KEY, JSON.stringify(items.slice(0, MAX_QUEUE_ITEMS)))
  } catch {
    // Ignore storage quota issues cleanly
  }
}

function fileToCompressedDataUrl(file) {
  return new Promise((resolve) => {
    const img = new Image()
    img.onload = () => {
      const maxDim = 900
      const scale = Math.min(1, maxDim / Math.max(img.width, img.height))
      const canvas = document.createElement('canvas')
      canvas.width = Math.max(1, Math.round(img.width * scale))
      canvas.height = Math.max(1, Math.round(img.height * scale))
      const ctx = canvas.getContext('2d')
      ctx.drawImage(img, 0, 0, canvas.width, canvas.height)
      resolve(canvas.toDataURL('image/jpeg', 0.82))
    }
    img.onerror = () => resolve('')
    img.src = URL.createObjectURL(file)
  })
}

export async function enqueueOfflineScan({
  file,
  cropHint = '',
  humidWeather = false,
  plotTag = '',
  latitude = null,
  longitude = null,
  leafQualityScore = 0,
  offlineTriage = null,
}) {
  const dataUrl = await fileToCompressedDataUrl(file)
  if (!dataUrl) return loadOfflineQueue()

  const item = {
    id: `off-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
    queuedAt: new Date().toISOString(),
    filename: file.name || 'offline-leaf.jpg',
    dataUrl,
    cropHint,
    humidWeather,
    plotTag,
    latitude,
    longitude,
    leafQualityScore,
    offlineTriage,
  }

  const next = [item, ...loadOfflineQueue()].slice(0, MAX_QUEUE_ITEMS)
  saveOfflineQueue(next)
  return next
}

export function removeOfflineQueueItem(id) {
  const next = loadOfflineQueue().filter((item) => item.id !== id)
  saveOfflineQueue(next)
  return next
}

export async function queueItemToFile(item) {
  const res = await fetch(item.dataUrl)
  const blob = await res.blob()
  return new File([blob], item.filename || 'offline-leaf.jpg', {
    type: blob.type || 'image/jpeg',
  })
}
