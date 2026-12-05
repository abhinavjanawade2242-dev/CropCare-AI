export const API_URL = (import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000')
  .trim()
  .replace(/\/+$/, '')
const AUTH_TOKEN_KEY = 'cropcare_auth_token'

export function getAuthToken() {
  try {
    return sessionStorage.getItem(AUTH_TOKEN_KEY) || ''
  } catch {
    return ''
  }
}

export function setAuthToken(token) {
  try {
    localStorage.removeItem(AUTH_TOKEN_KEY)
    if (token) sessionStorage.setItem(AUTH_TOKEN_KEY, token)
    else sessionStorage.removeItem(AUTH_TOKEN_KEY)
  } catch {
    // Ignore storage errors
  }
}

function getCsrfToken() {
  try {
    if (typeof document === 'undefined') return ''
    const match = document.cookie.match(/(?:^|;\s*)cropcare_csrf=([^;]+)/)
    return match ? decodeURIComponent(match[1]) : ''
  } catch {
    return ''
  }
}

function authHeaders(extra = {}) {
  const headers = { ...extra }
  const token = getAuthToken()
  if (token) headers.Authorization = `Bearer ${token}`
  const csrf = getCsrfToken()
  if (csrf) headers['X-CSRF-Token'] = csrf
  return headers
}

async function parseErrorMessage(response) {
  let message = `Server returned ${response.status}`
  try {
    const data = await response.json()
    if (data?.detail) {
      message = data.detail
    }
  } catch {
    // Ignore JSON parse failures on non-JSON error payloads
  }
  return message
}

export async function fetchModelStatus() {
  const response = await fetch(`${API_URL}/model-status`)
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response))
  }
  return response.json()
}

export async function fetchSampleLeaves(lang = 'en') {
  const response = await fetch(
    `${API_URL}/sample-leaves?lang=${encodeURIComponent(lang)}`
  )
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response))
  }
  return response.json()
}

export async function predictLeafDisease(
  file,
  lang = 'en',
  cropHint = '',
  humidWeather = false,
  meta = {}
) {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('crop_hint', cropHint)
  formData.append('crop_scope', meta.cropScope || 'auto')
  formData.append('humid_weather', String(Boolean(humidWeather)))
  if (meta.plotTag) formData.append('plot_tag', meta.plotTag)
  if (meta.farmName) formData.append('farm_name', meta.farmName)
  if (meta.growthStage) formData.append('growth_stage', meta.growthStage)
  if (meta.latitude != null) formData.append('latitude', String(meta.latitude))
  if (meta.longitude != null) formData.append('longitude', String(meta.longitude))
  if (meta.leafQualityScore != null) {
    formData.append('leaf_quality_score', String(meta.leafQualityScore))
  }

  const response = await fetch(
    `${API_URL}/predict?lang=${encodeURIComponent(lang)}`,
    {
      method: 'POST',
      headers: authHeaders(),
      body: formData,
    }
  )

  if (!response.ok) {
    throw new Error(await parseErrorMessage(response))
  }

  return response.json()
}

export async function predictLeafBatch(
  files,
  lang = 'en',
  cropHint = '',
  humidWeather = false,
  meta = {}
) {
  const formData = new FormData()
  files.forEach((f) => formData.append('files', f))
  formData.append('crop_hint', cropHint)
  formData.append('crop_scope', meta.cropScope || 'auto')
  formData.append('humid_weather', String(Boolean(humidWeather)))
  if (meta.plotTag) formData.append('plot_tag', meta.plotTag)
  if (meta.farmName) formData.append('farm_name', meta.farmName)
  if (meta.growthStage) formData.append('growth_stage', meta.growthStage)
  if (meta.latitude != null) formData.append('latitude', String(meta.latitude))
  if (meta.longitude != null) formData.append('longitude', String(meta.longitude))
  if (meta.leafQualityScore != null) {
    formData.append('leaf_quality_score', String(meta.leafQualityScore))
  }

  const response = await fetch(
    `${API_URL}/predict-batch?lang=${encodeURIComponent(lang)}`,
    {
      method: 'POST',
      headers: authHeaders(),
      body: formData,
    }
  )

  if (!response.ok) {
    throw new Error(await parseErrorMessage(response))
  }

  return response.json()
}

export async function fetchSupportedClasses(lang = 'en', includeRegional = false) {
  const response = await fetch(
    `${API_URL}/supported-classes?lang=${encodeURIComponent(lang)}&include_regional=${includeRegional ? 'true' : 'false'}`
  )
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response))
  }
  return response.json()
}

export async function fetchRegionalCrops(lang = 'en') {
  const response = await fetch(
    `${API_URL}/regional-crops?lang=${encodeURIComponent(lang)}`
  )
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response))
  }
  return response.json()
}

export async function fetchTreatmentByClass(classKey, lang = 'en') {
  const response = await fetch(
    `${API_URL}/treatments/${encodeURIComponent(classKey)}?lang=${encodeURIComponent(lang)}`
  )
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response))
  }
  return response.json()
}

export async function fetchWeatherAdvisory({
  lat = 12.9716,
  lon = 77.5946,
  classKey = '',
  lang = 'en',
  manual = null,
} = {}) {
  const params = new URLSearchParams({
    lat: String(lat),
    lon: String(lon),
    class_key: classKey || '',
    lang,
  })
  if (manual) {
    if (manual.tempC != null) params.set('temp_c_override', String(manual.tempC))
    if (manual.humidity != null) params.set('humidity_override', String(manual.humidity))
    if (manual.rainProb != null) params.set('rain_prob_override', String(manual.rainProb))
    if (manual.windKmh != null) params.set('wind_kmh_override', String(manual.windKmh))
  }

  const response = await fetch(`${API_URL}/weather-advisory?${params.toString()}`)
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response))
  }
  return response.json()
}

export async function fetchScans(limit = 50, plotTag = '', farmName = '') {
  const params = new URLSearchParams({ limit: String(limit) })
  if (plotTag) params.set('plot_tag', plotTag)
  if (farmName) params.set('farm_name', farmName)
  const response = await fetch(`${API_URL}/scans?${params.toString()}`, {
    headers: authHeaders(),
  })
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response))
  }
  return response.json()
}

export async function fetchPlots() {
  const response = await fetch(`${API_URL}/scans/plots`)
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response))
  }
  return response.json()
}

export async function fetchPlotTimeline(plotTag) {
  const response = await fetch(
    `${API_URL}/scans/timeline/${encodeURIComponent(plotTag)}`
  )
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response))
  }
  return response.json()
}

export async function updateServerScanNotes(scanId, notes) {
  const response = await fetch(`${API_URL}/scans/${scanId}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ notes }),
  })
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response))
  }
  return response.json()
}

export async function submitScanFeedback(scanId, userFeedback, correctedLabel = '') {
  const response = await fetch(`${API_URL}/scans/${scanId}/feedback`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      user_feedback: userFeedback,
      corrected_label: correctedLabel,
    }),
  })
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response))
  }
  return response.json()
}

export async function deleteServerScan(scanId) {
  const response = await fetch(`${API_URL}/scans/${scanId}`, {
    method: 'DELETE',
  })
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response))
  }
  return response.json()
}

export async function fetchAnalyticsSummary() {
  const response = await fetch(`${API_URL}/analytics/summary`)
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response))
  }
  return response.json()
}

export async function fetchRadarClusters() {
  const response = await fetch(`${API_URL}/analytics/radar`)
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response))
  }
  return response.json()
}

export async function fetchFarms() {
  const response = await fetch(`${API_URL}/farms`, { headers: authHeaders() })
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response))
  }
  return response.json()
}

export async function createFarm(payload) {
  const response = await fetch(`${API_URL}/farms`, {
    method: 'POST',
    headers: authHeaders({ 'Content-Type': 'application/json' }),
    body: JSON.stringify(payload),
  })
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response))
  }
  return response.json()
}

export async function fetchSprayLogs(plotTag = '', farmName = '', limit = 40) {
  const params = new URLSearchParams({ limit: String(limit) })
  if (plotTag) params.set('plot_tag', plotTag)
  if (farmName) params.set('farm_name', farmName)
  const response = await fetch(`${API_URL}/spray-logs?${params.toString()}`)
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response))
  }
  return response.json()
}

export async function createSprayLog(payload) {
  const response = await fetch(`${API_URL}/spray-logs`, {
    method: 'POST',
    headers: authHeaders({ 'Content-Type': 'application/json' }),
    body: JSON.stringify(payload),
  })
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response))
  }
  return response.json()
}

export async function fetchConsultations(status = '') {
  const params = new URLSearchParams()
  if (status) params.set('status', status)
  const q = params.toString()
  const response = await fetch(`${API_URL}/consultations${q ? `?${q}` : ''}`, {
    headers: authHeaders(),
  })
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response))
  }
  return response.json()
}

export async function createConsultation(payload) {
  const response = await fetch(`${API_URL}/consultations`, {
    method: 'POST',
    headers: authHeaders({ 'Content-Type': 'application/json' }),
    body: JSON.stringify(payload),
  })
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response))
  }
  return response.json()
}

export async function replyConsultation(ticketId, officerReply, status = 'resolved') {
  const response = await fetch(`${API_URL}/consultations/${ticketId}`, {
    method: 'PATCH',
    headers: authHeaders({ 'Content-Type': 'application/json' }),
    body: JSON.stringify({ officer_reply: officerReply, status }),
  })
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response))
  }
  return response.json()
}

export async function fetchSoilAdvisory(payload, lang = 'en') {
  const response = await fetch(
    `${API_URL}/soil-advisory?lang=${encodeURIComponent(lang)}`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }
  )
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response))
  }
  return response.json()
}

export async function fetchKrishiDirectory(lat = null, lon = null) {
  const params = new URLSearchParams()
  if (lat != null && lon != null) {
    params.set('lat', String(lat))
    params.set('lon', String(lon))
  }
  const q = params.toString()
  const response = await fetch(`${API_URL}/krishi-directory${q ? `?${q}` : ''}`)
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response))
  }
  return response.json()
}

export async function requestAuthOtp(payload) {
  const response = await fetch(`${API_URL}/auth/request-otp`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response))
  }
  return response.json()
}

export async function verifyEmailOtp(payload) {
  const response = await fetch(`${API_URL}/auth/verify-email-otp`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response))
  }
  return response.json()
}

export async function registerUser({
  email,
  verification_token,
  username,
  password,
  display_name = '',
  role = 'farmer',
  license_id = '',
  dob = '',
  qualification = '',
  issuing_body = '',
  document = null,
}) {
  const formData = new FormData()
  formData.append('email', email)
  formData.append('verification_token', verification_token)
  formData.append('username', username)
  formData.append('password', password)
  formData.append('display_name', display_name)
  formData.append('role', role)
  if (license_id) formData.append('license_id', license_id)
  if (dob) formData.append('dob', dob)
  if (qualification) formData.append('qualification', qualification)
  if (issuing_body) formData.append('issuing_body', issuing_body)
  if (document) formData.append('document', document)

  const response = await fetch(`${API_URL}/auth/register`, {
    method: 'POST',
    credentials: 'include',
    body: formData,
  })
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response))
  }
  return response.json()
}

export async function resetPasswordWithOtp(payload) {
  const response = await fetch(`${API_URL}/auth/reset-password`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response))
  }
  return response.json()
}

export async function loginUser(payload) {
  const response = await fetch(`${API_URL}/auth/login`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response))
  }
  return response.json()
}

export async function logoutUser() {
  const response = await fetch(`${API_URL}/auth/logout`, {
    method: 'POST',
    credentials: 'include',
    headers: authHeaders(),
  })
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response))
  }
  return response.json()
}

export async function fetchCurrentUser() {
  const response = await fetch(`${API_URL}/auth/me`, {
    credentials: 'include',
    headers: authHeaders(),
  })
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response))
  }
  return response.json()
}

export async function fetchDueReminders({
  farmName = '',
  lat = 12.9716,
  lon = 77.5946,
  lang = 'en',
} = {}) {
  const params = new URLSearchParams({
    lat: String(lat),
    lon: String(lon),
    lang,
  })
  if (farmName) params.set('farm_name', farmName)
  const response = await fetch(`${API_URL}/reminders/due?${params.toString()}`, {
    headers: authHeaders(),
  })
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response))
  }
  return response.json()
}

export async function fetchFeedbackExport() {
  const response = await fetch(`${API_URL}/admin/feedback-export`, {
    headers: authHeaders(),
  })
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response))
  }
  return response.json()
}

export async function postSymptomTriage(payload, lang = 'en') {
  const response = await fetch(
    `${API_URL}/symptom-triage?lang=${encodeURIComponent(lang)}`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }
  )
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response))
  }
  return response.json()
}

export async function fetchAdminAgronomists() {
  const response = await fetch(`${API_URL}/admin/agronomists`, {
    credentials: 'include',
    headers: authHeaders(),
  })
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response))
  }
  return response.json()
}

export async function openAdminAgronomistDocument(userId) {
  const response = await fetch(
    `${API_URL}/admin/agronomists/${encodeURIComponent(userId)}/document`,
    {
      credentials: 'include',
      headers: authHeaders(),
    }
  )
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response))
  }
  const blob = await response.blob()
  const objectUrl = URL.createObjectURL(blob)
  window.open(objectUrl, '_blank', 'noopener,noreferrer')
  setTimeout(() => URL.revokeObjectURL(objectUrl), 60000)
}

export async function verifyAdminAgronomist(userId) {
  const response = await fetch(
    `${API_URL}/admin/agronomists/${encodeURIComponent(userId)}/verify`,
    {
      method: 'POST',
      credentials: 'include',
      headers: authHeaders(),
    }
  )
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response))
  }
  return response.json()
}

export async function rejectAdminAgronomist(userId) {
  const response = await fetch(
    `${API_URL}/admin/agronomists/${encodeURIComponent(userId)}`,
    {
      method: 'DELETE',
      credentials: 'include',
      headers: authHeaders(),
    }
  )
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response))
  }
  return response.json()
}
