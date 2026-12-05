import { useEffect, useRef, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { motion } from 'framer-motion'
import {
  API_URL,
  createConsultation,
  fetchSampleLeaves,
  fetchSupportedClasses,
  fetchTreatmentByClass,
  predictLeafBatch,
  predictLeafDisease,
  submitScanFeedback,
} from '../api/client'
import ConditionSummary from '../components/ConditionSummary'
import ConfidenceGauge from '../components/ConfidenceGauge'
import DifferentialWizard from '../components/DifferentialWizard'
import HeatmapViewer from '../components/HeatmapViewer'
import LeafCropperModal from '../components/LeafCropperModal'
import Navbar from '../components/Navbar'
import PageMotionBanner from '../components/PageMotionBanner'
import PlotQrModal from '../components/PlotQrModal'
import SprayCalendarCard from '../components/SprayCalendarCard'
import Tilt3DCard from '../components/Tilt3DCard'
import TreatmentCard from '../components/TreatmentCard'
import WeatherAdvisoryCard from '../components/WeatherAdvisoryCard'
import { useFarm } from '../context/FarmContext'
import { useLanguage } from '../context/LanguageContext'
import { saveScanToHistory } from '../utils/history'
import { analyzeFileQuality, analyzeFramePixels } from '../utils/leafQuality'
import {
  enqueueOfflineScan,
  loadOfflineQueue,
  queueItemToFile,
  removeOfflineQueueItem,
} from '../utils/offlineQueue'
import { preloadOfflineModel, runOfflineOnnxPrediction } from '../utils/offlineOnnx'
import { buildShareableReportText, shareOrCopyReport } from '../utils/reportExport'

function getSeverityBadgeClass(result) {
  if (result?.class_key?.toLowerCase().includes('healthy')) {
    return 'text-lime-300 print:text-green-700'
  }
  const pct = Number(result?.severity_percent) || 0
  if (pct < 15) return 'text-amber-300 print:text-amber-700'
  if (pct <= 40) return 'text-orange-300 print:text-orange-700'
  return 'text-rose-300 print:text-red-700'
}

function getUrgencyBanner(result, t) {
  if (!result) return null
  if (result.class_key?.toLowerCase().includes('healthy')) {
    return {
      text: t.urgencyHealthy,
      style:
        'border-emerald-400/35 bg-emerald-900/50 text-emerald-100 print:bg-green-50 print:text-green-900',
    }
  }
  const pct = Number(result.severity_percent) || 0
  if (pct < 15) {
    return {
      text: t.urgencyMild,
      style:
        'border-amber-400/35 bg-amber-950/50 text-amber-200 print:bg-amber-50 print:text-amber-900',
    }
  }
  if (pct <= 40) {
    return {
      text: t.urgencyModerate,
      style:
        'border-orange-400/40 bg-orange-950/55 text-orange-200 print:bg-orange-50 print:text-orange-900',
    }
  }
  return {
    text: t.urgencySevere,
    style:
      'border-rose-400/45 bg-rose-950/60 text-rose-200 print:bg-red-50 print:text-red-900',
  }
}

function Detect() {
  const { lang, t } = useLanguage()
  const { activeFarm } = useFarm()
  const [searchParams] = useSearchParams()
  const [scanMode, setScanMode] = useState('single') // 'single' | 'batch'
  const [image, setImage] = useState(null)
  const [batchFiles, setBatchFiles] = useState([])
  const [cropHint, setCropHint] = useState(() => searchParams.get('crop') || '')
  const [cropScope, setCropScope] = useState('auto')
  const [growthStage, setGrowthStage] = useState('')
  const [cropModalOpen, setCropModalOpen] = useState(false)
  const [plotTag, setPlotTag] = useState(() => searchParams.get('plot') || '')
  const [humidWeather, setHumidWeather] = useState(false)
  const [gpsEnabled, setGpsEnabled] = useState(false)
  const [coords, setCoords] = useState({ latitude: null, longitude: null })
  const [samples, setSamples] = useState([])
  const [cameraOpen, setCameraOpen] = useState(false)
  const [facingMode, setFacingMode] = useState('environment')
  const [liveQuality, setLiveQuality] = useState(null)
  const [uploadQuality, setUploadQuality] = useState(null)
  const [dragActive, setDragActive] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState(null)
  const [batchSummary, setBatchSummary] = useState(null)
  const [shareStatus, setShareStatus] = useState('')
  const [offlineQueue, setOfflineQueue] = useState(() => loadOfflineQueue())
  const [syncingOffline, setSyncingOffline] = useState(false)
  const [offlineNotice, setOfflineNotice] = useState('')
  const [qrModalOpen, setQrModalOpen] = useState(false)
  const [feedbackSent, setFeedbackSent] = useState('')
  const [feedbackWrongOpen, setFeedbackWrongOpen] = useState(false)
  const [correctedLabel, setCorrectedLabel] = useState('')
  const [onnxLoading, setOnnxLoading] = useState(false)
  const [onnxCached, setOnnxCached] = useState(false)

  // KVK Expert Escalation state
  const [kvkOpen, setKvkOpen] = useState(false)
  const [kvkLocation, setKvkLocation] = useState('')
  const [kvkStatus, setKvkStatus] = useState('')

  const videoRef = useRef(null)
  const streamRef = useRef(null)
  const resultLangRef = useRef(lang)
  const selectFileRef = useRef(null)

  // Live pre-capture camera framing & blur/light analysis
  useEffect(() => {
    if (!cameraOpen) return
    const timer = setInterval(() => {
      const video = videoRef.current
      if (video && video.readyState >= 2 && video.videoWidth > 0) {
        const metrics = analyzeFramePixels(video)
        if (metrics) setLiveQuality(metrics)
      }
    }, 450)
    return () => clearInterval(timer)
  }, [cameraOpen])

  // Stop camera stream on unmount & support Ctrl+V clipboard image paste
  useEffect(() => {
    const handlePaste = (event) => {
      const items = event.clipboardData?.items
      if (!items) return
      for (const item of items) {
        if (item.type.startsWith('image/')) {
          const pasted = item.getAsFile()
          if (pasted && selectFileRef.current) {
            selectFileRef.current(pasted)
          }
          break
        }
      }
    }
    window.addEventListener('paste', handlePaste)
    return () => {
      window.removeEventListener('paste', handlePaste)
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((track) => track.stop())
      }
    }
  }, [])

  const handleToggleGps = (checked) => {
    setGpsEnabled(checked)
    if (!checked) {
      setCoords({ latitude: null, longitude: null })
      return
    }
    if (navigator.geolocation) {
      navigator.geolocation.getCurrentPosition(
        (pos) => {
          setCoords({
            latitude: Math.round(pos.coords.latitude * 10000) / 10000,
            longitude: Math.round(pos.coords.longitude * 10000) / 10000,
          })
        },
        () => {
          setGpsEnabled(false)
        },
        { timeout: 6000 }
      )
    }
  }

  useEffect(() => {
    let ignore = false
    fetchSampleLeaves(lang)
      .then((data) => {
        if (!ignore) setSamples(data.samples || [])
      })
      .catch(() => {
        if (!ignore) setSamples([])
      })
    return () => {
      ignore = true
    }
  }, [lang])

  useEffect(() => {
    if (!result?.class_key || resultLangRef.current === lang) return
    let cancelled = false

    async function syncResultLanguage() {
      try {
        const [treatmentRes, classesRes] = await Promise.all([
          fetchTreatmentByClass(result.class_key, lang),
          fetchSupportedClasses(lang, true),
        ])
        if (cancelled) return

        const classMap = new Map(
          (classesRes.classes || []).map((c) => [c.class_key, c])
        )
        const primaryInfo = classMap.get(result.class_key)
        const localizedTop = (result.top_predictions || []).map((tp) => {
          const match = classMap.get(tp.class_key)
          return match
            ? {
                ...tp,
                crop: match.crop,
                disease: match.disease,
                disease_name: match.disease_name,
              }
            : tp
        })

        const newTreatment = treatmentRes.treatment || result.treatment
        resultLangRef.current = lang
        setResult((prev) =>
          prev
            ? {
                ...prev,
                ...(primaryInfo
                  ? {
                      crop: primaryInfo.crop,
                      disease: primaryInfo.disease,
                      disease_name: primaryInfo.disease_name,
                    }
                  : {}),
                top_predictions: localizedTop,
                cause_type: newTreatment?.cause || prev.cause_type,
                condition_summary:
                  newTreatment?.summary || prev.condition_summary,
                treatment: newTreatment,
              }
            : prev
        )
      } catch {
        // Keep existing result if offline or backend unreachable
      }
    }

    syncResultLanguage()
    return () => {
      cancelled = true
    }
  }, [lang, result])

  const validateCandidateFile = (file) => {
    const allowed = ['image/jpeg', 'image/png', 'image/webp']
    if (file.type && !allowed.includes(file.type)) {
      setError(t.invalidFileType)
      return false
    }
    if (file.size > 10 * 1024 * 1024) {
      setError(t.fileTooLarge)
      return false
    }
    return true
  }

  const revokeCurrentPreviews = () => {
    if (image?.preview?.startsWith('blob:')) URL.revokeObjectURL(image.preview)
    for (const b of batchFiles) {
      if (b?.preview?.startsWith('blob:')) URL.revokeObjectURL(b.preview)
    }
  }

  const selectFile = (file) => {
    if (!file || !validateCandidateFile(file)) return
    revokeCurrentPreviews()
    setError('')
    setResult(null)
    setBatchSummary(null)
    setShareStatus('')
    setOfflineNotice('')
    setFeedbackSent('')
    setFeedbackWrongOpen(false)
    const preview = URL.createObjectURL(file)
    setImage({ file, preview })
    analyzeFileQuality(preview).then((metrics) => setUploadQuality(metrics))
  }

  useEffect(() => {
    selectFileRef.current = selectFile
  })

  const selectBatch = (fileList) => {
    const arr = Array.from(fileList || []).slice(0, 5)
    if (!arr.length) return
    if (!arr.every(validateCandidateFile)) return
    revokeCurrentPreviews()
    setError('')
    setResult(null)
    setBatchSummary(null)
    setShareStatus('')
    setOfflineNotice('')
    setFeedbackSent('')
    setFeedbackWrongOpen(false)
    const mapped = arr.map((file) => ({
      file,
      preview: URL.createObjectURL(file),
    }))
    setBatchFiles(mapped)
    if (mapped[0]?.preview) {
      analyzeFileQuality(mapped[0].preview).then((metrics) =>
        setUploadQuality(metrics)
      )
    }
  }

  const handleSampleSelect = async (sample) => {
    try {
      setError('')
      setScanMode('single')
      const resp = await fetch(`${API_URL}${sample.image_url}`, {
        mode: 'cors',
        cache: 'no-store',
      })
      if (!resp.ok) {
        throw new Error(`HTTP ${resp.status}`)
      }
      const blob = await resp.blob()
      const file = new File([blob], sample.filename, {
        type: blob.type || 'image/jpeg',
      })
      selectFile(file)
    } catch (err) {
      console.error('Sample load error:', err)
      setError(
        err instanceof TypeError && err.message === 'Failed to fetch'
          ? t.connectionError
          : err.message || t.connectionError
      )
    }
  }

  const handleImageChange = (event) => {
    if (scanMode === 'batch') {
      selectBatch(event.target.files)
    } else {
      selectFile(event.target.files?.[0])
    }
  }

  const handleDrop = (event) => {
    event.preventDefault()
    setDragActive(false)
    if (scanMode === 'batch') {
      selectBatch(event.dataTransfer.files)
    } else {
      const dropped = event.dataTransfer.files?.[0]
      if (dropped) selectFile(dropped)
    }
  }

  const startCamera = async (overrideMode = facingMode) => {
    try {
      setError('')
      setScanMode('single')
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((track) => track.stop())
      }
      let stream
      try {
        stream = await navigator.mediaDevices.getUserMedia({
          video: { facingMode: { ideal: overrideMode } },
        })
      } catch {
        stream = await navigator.mediaDevices.getUserMedia({ video: true })
      }
      streamRef.current = stream
      setCameraOpen(true)

      setTimeout(() => {
        if (videoRef.current) {
          videoRef.current.srcObject = stream
        }
      }, 100)
    } catch (err) {
      console.error('Camera error:', err)
      setError(t.cameraError)
    }
  }

  const flipCamera = () => {
    const nextMode = facingMode === 'environment' ? 'user' : 'environment'
    setFacingMode(nextMode)
    startCamera(nextMode)
  }

  const stopCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop())
      streamRef.current = null
    }
    setLiveQuality(null)
    setCameraOpen(false)
  }

  const capturePhoto = () => {
    if (!videoRef.current) return
    const video = videoRef.current

    if (!video.videoWidth || !video.videoHeight) {
      setError(t.cameraNotReady)
      return
    }

    const canvas = document.createElement('canvas')
    canvas.width = video.videoWidth
    canvas.height = video.videoHeight

    const context = canvas.getContext('2d')
    context.drawImage(video, 0, 0, canvas.width, canvas.height)

    canvas.toBlob(
      (blob) => {
        if (!blob) {
          setError(t.captureError)
          return
        }

        const file = new File([blob], 'crop-leaf-camera.jpg', {
          type: 'image/jpeg',
        })

        selectFile(file)
        stopCamera()
      },
      'image/jpeg',
      0.95
    )
  }

  const detectDisease = async () => {
    const metaPayload = {
      plotTag: plotTag.trim(),
      farmName: activeFarm,
      growthStage,
      cropScope,
      latitude: coords.latitude,
      longitude: coords.longitude,
      leafQualityScore: uploadQuality?.score ?? 0,
    }

    if (scanMode === 'batch') {
      if (!batchFiles.length) {
        setError(t.selectImageFirst)
        return
      }
      setLoading(true)
      setError('')
      setResult(null)
      setBatchSummary(null)
      try {
        const data = await predictLeafBatch(
          batchFiles.map((b) => b.file),
          lang,
          cropHint,
          humidWeather,
          metaPayload
        )
        resultLangRef.current = lang
        setResult(data.consensus_result)
        setBatchSummary(data)
        if (!data.consensus_result?.is_out_of_distribution) {
          saveScanToHistory(data.consensus_result, batchFiles[0]?.preview)
        }
      } catch (err) {
        setError(
          err instanceof TypeError && err.message === 'Failed to fetch'
            ? t.connectionError
            : err.message || t.predictionError
        )
      } finally {
        setLoading(false)
      }
      return
    }

    if (!image?.file) {
      setError(t.selectImageFirst)
      return
    }

    setLoading(true)
    setError('')
    setResult(null)
    setBatchSummary(null)
    setShareStatus('')
    setOfflineNotice('')

    try {
      const data = await predictLeafDisease(
        image.file,
        lang,
        cropHint,
        humidWeather,
        metaPayload
      )
      resultLangRef.current = lang
      setResult(data)
      if (!data.is_out_of_distribution) {
        saveScanToHistory(data, image.preview)
      }
    } catch (err) {
      console.error('Prediction error:', err)

      if (err instanceof TypeError && err.message === 'Failed to fetch') {
        setError(t.connectionError)
      } else {
        setError(err.message || t.predictionError)
      }
    } finally {
      setLoading(false)
    }
  }

  const handleSaveOfflineQueue = async () => {
    const file = scanMode === 'batch' ? batchFiles[0]?.file : image?.file
    if (!file) return
    const next = await enqueueOfflineScan({
      file,
      cropHint,
      humidWeather,
      plotTag: plotTag.trim(),
      latitude: coords.latitude,
      longitude: coords.longitude,
      leafQualityScore: uploadQuality?.score ?? 0,
      offlineTriage: uploadQuality?.offlineTriage || null,
    })
    setOfflineQueue(next)
    setOfflineNotice(t.offlineSavedNotice)
  }

  const handleSyncOfflineQueue = async () => {
    if (!offlineQueue.length) return
    setSyncingOffline(true)
    setError('')
    let lastResult = null
    for (const item of offlineQueue) {
      try {
        const file = await queueItemToFile(item)
        const data = await predictLeafDisease(
          file,
          lang,
          item.cropHint,
          item.humidWeather,
          {
            plotTag: item.plotTag,
            latitude: item.latitude,
            longitude: item.longitude,
            leafQualityScore: item.leafQualityScore,
          }
        )
        lastResult = data
        if (!data.is_out_of_distribution) {
          await saveScanToHistory(data, item.dataUrl)
        }
        setOfflineQueue(removeOfflineQueueItem(item.id))
      } catch {
        setError(t.connectionError)
        break
      }
    }
    setSyncingOffline(false)
    if (lastResult) {
      setResult(lastResult)
    }
  }

  const handlePreloadOnnx = async () => {
    setOnnxLoading(true)
    setError('')
    try {
      await preloadOfflineModel('all')
      setOnnxCached(true)
    } catch (err) {
      setError(err.message || 'Failed to preload offline ONNX model.')
    } finally {
      setOnnxLoading(false)
    }
  }

  const runOfflineOnnx = async () => {
    const src = scanMode === 'batch' ? batchFiles[0]?.preview : image?.preview
    if (!src) return
    setOnnxLoading(true)
    setError('')
    try {
      const offlineResult = await runOfflineOnnxPrediction(src, {
        plotTag: plotTag.trim(),
        cropScope,
        cropHint,
        lang,
      })
      setOnnxCached(true)
      resultLangRef.current = lang
      setResult(offlineResult)
      if (!offlineResult.is_out_of_distribution) {
        saveScanToHistory(offlineResult, src)
      }
    } catch (err) {
      setError(err.message || 'Offline ONNX inference failed.')
    } finally {
      setOnnxLoading(false)
    }
  }

  // Preload/refresh offline queue sync automatically when browser reconnects
  useEffect(() => {
    const handleOnline = () => {
      if (loadOfflineQueue().length > 0 && !syncingOffline) {
        handleSyncOfflineQueue()
      }
    }
    window.addEventListener('online', handleOnline)
    return () => window.removeEventListener('online', handleOnline)
  })

  const handleShare = async () => {
    if (!result) return
    const outcome = await shareOrCopyReport(result, t)
    if (outcome === 'copied') {
      setShareStatus(t.copiedReport)
      setTimeout(() => setShareStatus(''), 3000)
    }
  }

  const handleKvkShare = async () => {
    if (!result) return
    const baseText = buildShareableReportText(result, t)
    const packet = `${t.kvkTitle}\nLocation/Contact: ${
      kvkLocation || 'Not specified'
    }\nHumid Weather: ${humidWeather ? 'Yes' : 'No'}\n\n${baseText}`

    if (navigator.share) {
      try {
        await navigator.share({ title: t.kvkTitle, text: packet })
        return
      } catch {
        // fallback to clipboard
      }
    }
    if (navigator.clipboard?.writeText) {
      await navigator.clipboard.writeText(packet)
      setKvkStatus(t.kvkCopied)
      setTimeout(() => setKvkStatus(''), 3000)
    }
  }

  const buildKvkMailto = () => {
    if (!result) return '#'
    const subject = encodeURIComponent(
      `[CropCare AI Consultation] ${result.disease_name}`
    )
    const body = encodeURIComponent(
      `Location/Contact: ${kvkLocation || 'Not specified'}\n\n${buildShareableReportText(
        result,
        t
      )}`
    )
    return `mailto:?subject=${subject}&body=${body}`
  }

  const handleSubmitConsultation = async () => {
    if (!result) return
    try {
      await createConsultation({
        scan_id: result.scan_id || null,
        farm_name: activeFarm,
        location: kvkLocation.trim() || plotTag.trim(),
        crop: result.crop || '',
        disease_name: result.disease_name || result.disease || 'Unknown',
        confidence: Number(result.confidence || 0),
        severity_percent: Number(result.severity_percent || 0),
        question: kvkLocation.trim() || `Needs review (${growthStage || 'standard stage'})`,
      })
      setKvkStatus(t.consultSubmitted)
      setTimeout(() => setKvkStatus(''), 4000)
    } catch {
      setKvkStatus(t.connectionError)
    }
  }

  const handleApplyRoiCrop = (croppedFile, previewUrlCropped) => {
    setImage({ file: croppedFile, preview: previewUrlCropped })
    setCropModalOpen(false)
    analyzeFileQuality(croppedFile).then(setUploadQuality).catch(() => {})
  }

  const chooseAnotherImage = () => {
    setImage(null)
    setBatchFiles([])
    setUploadQuality(null)
    setResult(null)
    setBatchSummary(null)
    setError('')
    setShareStatus('')
    setOfflineNotice('')
    setKvkOpen(false)
    setKvkStatus('')
  }

  const previewUrl =
    scanMode === 'batch' ? batchFiles[0]?.preview : image?.preview

  const heatmapSrc = result?.heatmap_base64
    ? `data:image/png;base64,${result.heatmap_base64}`
    : result?.heatmap_url
    ? `${API_URL}${result.heatmap_url}`
    : null

  const urgency = getUrgencyBanner(result, t)
  const hasPendingUpload =
    (scanMode === 'single' && image) ||
    (scanMode === 'batch' && batchFiles.length > 0)

  return (
    <div className="min-h-screen px-4 pb-12 pt-2 text-emerald-50">
      <Navbar />

      <div className="mx-auto max-w-4xl">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: -24 }}
          animate={{ opacity: 1, y: 0 }}
          className="no-print text-center"
        >
          <h1 className="text-4xl font-extrabold tracking-tight text-white">
            {t.detectTitle}
          </h1>
          <p className="mt-2 text-emerald-200/80">{t.detectSubtitle}</p>
        </motion.div>

        <PageMotionBanner variant="detect" compact />

        {/* Main Glassmorphic 3D Card */}
        <motion.div
          initial={{ opacity: 0, y: 18, scale: 0.97 }}
          animate={{ opacity: 1, y: 0, scale: 1 }}
          transition={{ duration: 0.45, type: 'spring', stiffness: 140 }}
          className="mx-auto mt-8 max-w-2xl rounded-3xl border border-emerald-400/30 bg-emerald-950/70 p-8 shadow-[0_25px_70px_rgba(0,0,0,0.45)] backdrop-blur-2xl print:border-0 print:bg-white print:p-0 print:shadow-none"
        >
          {/* Offline Queue Sync Banner */}
          {offlineQueue.length > 0 && (
            <div className="no-print mb-5 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-cyan-400/35 bg-cyan-950/55 px-4 py-3 text-xs">
              <span className="font-bold text-cyan-200">
                📶 {t.offlineQueueTitle}: {offlineQueue.length}
              </span>
              <button
                type="button"
                onClick={handleSyncOfflineQueue}
                disabled={syncingOffline}
                className="rounded-lg bg-cyan-400 px-3 py-1.5 font-extrabold text-emerald-950 hover:bg-cyan-300 disabled:opacity-60"
              >
                {syncingOffline ? '...' : t.offlineSyncAllBtn}
              </button>
            </div>
          )}

          {/* Error */}
          {error && (
            <div className="mb-6 rounded-xl border border-rose-400/40 bg-rose-950/70 p-4 text-rose-200">
              <div className="mt-1 text-sm font-semibold">⚠️ {error}</div>
              {hasPendingUpload && (
                <div className="mt-3 flex flex-wrap gap-2">
                  <button
                    type="button"
                    onClick={runOfflineOnnx}
                    disabled={onnxLoading}
                    className="rounded-lg bg-gradient-to-r from-cyan-400 to-teal-300 px-3 py-1.5 text-xs font-extrabold text-emerald-950 hover:opacity-95 disabled:opacity-60"
                  >
                    ⚡ {onnxLoading ? t.offlineOnnxRunning : t.offlineOnnxBtn}
                  </button>
                  <button
                    type="button"
                    onClick={handleSaveOfflineQueue}
                    className="rounded-lg border border-cyan-400/40 bg-cyan-950/70 px-3 py-1.5 text-xs font-bold text-cyan-200 hover:bg-cyan-900/70"
                  >
                    💾 {t.offlineSaveBtn}
                  </button>
                </div>
              )}
            </div>
          )}

          {offlineNotice && (
            <div className="mb-5 rounded-xl border border-cyan-400/35 bg-cyan-950/50 p-3.5 text-xs font-semibold text-cyan-200">
              ✓ {offlineNotice}
            </div>
          )}

          {/* Mode Toggle & Optional Field Context */}
          {!hasPendingUpload && !cameraOpen && !result && (
            <div className="mb-6 space-y-4">
              <div className="flex justify-end">
                <button
                  type="button"
                  onClick={handlePreloadOnnx}
                  disabled={onnxLoading || onnxCached}
                  className="rounded-full border border-cyan-400/35 bg-cyan-950/50 px-3 py-1 text-[11px] font-bold text-cyan-200 hover:bg-cyan-900/60 disabled:opacity-75"
                >
                  {onnxCached
                    ? `✓ ${t.preloadOnnxDone}`
                    : onnxLoading
                    ? '...'
                    : `⚡ ${t.preloadOnnxBtn}`}
                </button>
              </div>
              <div className="grid grid-cols-2 gap-2 rounded-xl border border-emerald-400/20 bg-emerald-900/50 p-1">
                <button
                  type="button"
                  onClick={() => setScanMode('single')}
                  className={`rounded-lg py-2 text-xs font-bold transition ${
                    scanMode === 'single'
                      ? 'bg-gradient-to-r from-emerald-400 to-lime-400 text-emerald-950 shadow'
                      : 'text-emerald-100/80 hover:text-white'
                  }`}
                >
                  🍃 {t.singleScanMode}
                </button>
                <button
                  type="button"
                  onClick={() => setScanMode('batch')}
                  className={`rounded-lg py-2 text-xs font-bold transition ${
                    scanMode === 'batch'
                      ? 'bg-gradient-to-r from-emerald-400 to-lime-400 text-emerald-950 shadow'
                      : 'text-emerald-100/80 hover:text-white'
                  }`}
                >
                  🌿 {t.batchScanMode}
                </button>
              </div>

              <div className="grid gap-3 rounded-xl border border-emerald-400/20 bg-emerald-900/35 p-3.5 sm:grid-cols-2">
                <div className="sm:col-span-2">
                  <label className="block text-[11px] font-bold uppercase tracking-wider text-emerald-300/80">
                    🌾 {t.cropScopeLabel}
                  </label>
                  <div className="mt-1.5 grid grid-cols-3 gap-1.5 rounded-lg border border-emerald-400/20 bg-emerald-950/65 p-1">
                    {[
                      { id: 'auto', label: t.cropScopeAuto },
                      { id: 'plantvillage', label: t.cropScopePlantVillage },
                      { id: 'regional', label: t.cropScopeRegional },
                    ].map((opt) => (
                      <button
                        key={opt.id}
                        type="button"
                        onClick={() => setCropScope(opt.id)}
                        className={`rounded-md px-2 py-1.5 text-[11px] font-bold transition ${
                          cropScope === opt.id
                            ? 'bg-emerald-400 text-emerald-950 shadow'
                            : 'text-emerald-100/75 hover:text-white'
                        }`}
                      >
                        {opt.label}
                      </button>
                    ))}
                  </div>
                </div>
                <div>
                  <label className="block text-[11px] font-bold uppercase tracking-wider text-emerald-300/80">
                    {t.cropHintLabel}
                  </label>
                  <input
                    type="text"
                    value={cropHint}
                    onChange={(e) => setCropHint(e.target.value)}
                    placeholder={t.cropHintPlaceholder}
                    className="mt-1 w-full rounded-lg border border-emerald-400/25 bg-emerald-950/70 px-3 py-1.5 text-xs text-white placeholder-emerald-200/45 focus:border-lime-400 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-bold uppercase tracking-wider text-emerald-300/80">
                    🏷️ {t.plotTagLabel}
                  </label>
                  <div className="mt-1 flex gap-1.5">
                    <input
                      type="text"
                      value={plotTag}
                      onChange={(e) => setPlotTag(e.target.value)}
                      placeholder={t.plotTagPlaceholder}
                      className="w-full rounded-lg border border-emerald-400/25 bg-emerald-950/70 px-3 py-1.5 text-xs text-white placeholder-emerald-200/45 focus:border-lime-400 focus:outline-none"
                    />
                    {plotTag.trim() && (
                      <button
                        type="button"
                        onClick={() => setQrModalOpen(true)}
                        className="shrink-0 rounded-lg border border-sky-400/35 bg-sky-900/60 px-2.5 py-1 text-[11px] font-bold text-sky-200 hover:bg-sky-800/70"
                      >
                        QR
                      </button>
                    )}
                  </div>
                </div>
                <div className="sm:col-span-2">
                  <label className="block text-[11px] font-bold uppercase tracking-wider text-emerald-300/80">
                    🌱 {t.growthStageLabel}
                  </label>
                  <select
                    value={growthStage}
                    onChange={(e) => setGrowthStage(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-emerald-400/25 bg-emerald-950/90 px-3 py-1.5 text-xs font-semibold text-white focus:border-lime-400 focus:outline-none"
                  >
                    <option value="">{t.growthStageAuto}</option>
                    <option value="nursery">{t.growthStageNursery}</option>
                    <option value="vegetative">{t.growthStageVegetative}</option>
                    <option value="flowering">{t.growthStageFlowering}</option>
                    <option value="fruiting">{t.growthStageFruiting}</option>
                  </select>
                </div>
                <label className="flex items-center gap-2.5 text-xs font-semibold text-emerald-100">
                  <input
                    type="checkbox"
                    checked={humidWeather}
                    onChange={(e) => setHumidWeather(e.target.checked)}
                    className="h-4 w-4 accent-lime-400"
                  />
                  <span>🌧️ {t.humidWeatherLabel}</span>
                </label>
                <div className="sm:col-span-2">
                  <label className="block text-[11px] font-bold uppercase tracking-wider text-emerald-300/80">
                    🌱 {t.growthStageLabel}
                  </label>
                  <select
                    value={growthStage}
                    onChange={(e) => setGrowthStage(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-emerald-400/25 bg-emerald-950/90 px-3 py-1.5 text-xs font-semibold text-white focus:border-lime-400 focus:outline-none"
                  >
                    <option value="">{t.growthStageAuto}</option>
                    <option value="nursery">{t.growthStageNursery}</option>
                    <option value="vegetative">{t.growthStageVegetative}</option>
                    <option value="flowering">{t.growthStageFlowering}</option>
                    <option value="fruiting">{t.growthStageFruiting}</option>
                  </select>
                </div>
                <label className="flex items-center gap-2.5 text-xs font-semibold text-emerald-100">
                  <input
                    type="checkbox"
                    checked={gpsEnabled}
                    onChange={(e) => handleToggleGps(e.target.checked)}
                    className="h-4 w-4 accent-lime-400"
                  />
                  <span>
                    📡 {t.attachGpsLabel}
                    {coords.latitude != null ? ` (${t.gpsAttached})` : ''}
                  </span>
                </label>
              </div>
            </div>
          )}

          {/* Upload / Camera Selection + Sample Leaf Quick Tester */}
          {!hasPendingUpload && !cameraOpen && (
            <div>
              <div
                className={`grid gap-5 ${
                  scanMode === 'single' ? 'sm:grid-cols-2' : ''
                }`}
              >
                <Tilt3DCard className="h-full rounded-2xl border-2 border-dashed border-emerald-400/45 bg-emerald-900/40 shadow-lg">
                  <label
                    htmlFor="leaf-image"
                    onDragOver={(e) => {
                      e.preventDefault()
                      setDragActive(true)
                    }}
                    onDragLeave={() => setDragActive(false)}
                    onDrop={handleDrop}
                    className={`flex h-full cursor-pointer flex-col items-center justify-center rounded-2xl p-9 text-center transition ${
                      dragActive ? 'bg-emerald-800/70' : 'hover:bg-emerald-800/40'
                    }`}
                  >
                    <div className="flex h-16 w-16 items-center justify-center rounded-2xl border border-emerald-400/40 bg-emerald-950/90 text-4xl shadow-[0_0_20px_rgba(52,211,153,0.3)]">
                      📁
                    </div>
                    <h2 className="mt-4 text-xl font-bold text-white">
                      {t.uploadImage}
                    </h2>
                    <p className="mt-2 text-sm text-emerald-200/75">
                      {scanMode === 'batch' ? t.batchUploadHint : t.uploadHint}
                    </p>

                    <input
                      id="leaf-image"
                      type="file"
                      multiple={scanMode === 'batch'}
                      accept="image/jpeg,image/png,image/webp"
                      onChange={handleImageChange}
                      className="hidden"
                    />
                  </label>
                </Tilt3DCard>

                {scanMode === 'single' && (
                  <Tilt3DCard
                    onClick={() => startCamera()}
                    className="h-full cursor-pointer rounded-2xl border-2 border-emerald-400/35 bg-emerald-900/40 p-9 text-center shadow-lg transition hover:bg-emerald-800/40"
                  >
                    <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl border border-emerald-400/40 bg-emerald-950/90 text-4xl shadow-[0_0_20px_rgba(52,211,153,0.3)]">
                      📷
                    </div>
                    <h2 className="mt-4 text-xl font-bold text-white">
                      {t.useCamera}
                    </h2>
                    <p className="mt-2 text-sm text-emerald-200/75">
                      {t.cameraHint}
                    </p>
                  </Tilt3DCard>
                )}
              </div>

              {/* Sample Leaf Presets */}
              {samples.length > 0 && (
                <div className="mt-7 border-t border-emerald-400/20 pt-5">
                  <p className="mb-3 text-xs font-bold uppercase tracking-wider text-emerald-300/85">
                    {t.trySampleLeaves}
                  </p>
                  <div className="grid grid-cols-3 gap-2.5 sm:grid-cols-6">
                    {samples.map((s) => (
                      <motion.button
                        key={s.filename}
                        type="button"
                        whileHover={{ y: -3, scale: 1.04 }}
                        whileTap={{ scale: 0.96 }}
                        onClick={() => handleSampleSelect(s)}
                        className="group overflow-hidden rounded-xl border border-emerald-400/25 bg-emerald-900/45 p-1.5 text-left transition hover:border-lime-300/70"
                      >
                        <img
                          src={`${API_URL}${s.image_url}`}
                          alt={s.disease_name}
                          crossOrigin="anonymous"
                          className="h-14 w-full rounded-lg object-cover"
                        />
                        <p className="mt-1 truncate text-[10px] font-bold text-emerald-100 group-hover:text-lime-300">
                          {s.crop}
                        </p>
                      </motion.button>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Camera with Live Leaf Framing & Quality Assistant */}
          {cameraOpen && (
            <div>
              <h2 className="mb-4 text-center text-xl font-bold text-white">
                {t.useCamera}
              </h2>

              <div className="relative overflow-hidden rounded-2xl border border-emerald-400/30 bg-black shadow-lg">
                <video
                  ref={videoRef}
                  autoPlay
                  playsInline
                  className="w-full"
                />
                {/* Framing Target Reticle */}
                <div className="pointer-events-none absolute inset-8 rounded-2xl border-2 border-dashed border-lime-300/60" />

                {liveQuality && (
                  <div className="pointer-events-none absolute inset-x-3 bottom-3 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-emerald-400/35 bg-emerald-950/85 px-3 py-2 text-xs backdrop-blur-md">
                    <span className="font-bold text-white">
                      {t.qualityTitle}:{' '}
                      <span
                        className={
                          liveQuality.score >= 70
                            ? 'text-lime-300'
                            : 'text-amber-300'
                        }
                      >
                        {liveQuality.score}/100
                      </span>
                    </span>
                    <div className="flex flex-wrap gap-1.5 text-[11px] font-bold">
                      {liveQuality.ready ? (
                        <span className="rounded-full bg-emerald-500/25 px-2.5 py-0.5 text-lime-300">
                          ✓ {t.qualityReady}
                        </span>
                      ) : (
                        <>
                          {liveQuality.isBlurry && (
                            <span className="rounded-full bg-rose-500/25 px-2.5 py-0.5 text-rose-200">
                              {t.qualityBlur}
                            </span>
                          )}
                          {liveQuality.isTooDark && (
                            <span className="rounded-full bg-amber-500/25 px-2.5 py-0.5 text-amber-200">
                              {t.qualityDark}
                            </span>
                          )}
                          {liveQuality.hasGlare && (
                            <span className="rounded-full bg-amber-500/25 px-2.5 py-0.5 text-amber-200">
                              {t.qualityGlare}
                            </span>
                          )}
                          {liveQuality.isFar && (
                            <span className="rounded-full bg-sky-500/25 px-2.5 py-0.5 text-sky-200">
                              {t.qualityFar}
                            </span>
                          )}
                        </>
                      )}
                    </div>
                  </div>
                )}
              </div>

              <div className="mt-4 grid grid-cols-3 gap-3">
                <button
                  type="button"
                  onClick={capturePhoto}
                  className="col-span-3 rounded-xl bg-gradient-to-r from-emerald-400 to-lime-400 px-6 py-3 font-extrabold text-emerald-950 shadow-md hover:opacity-95 sm:col-span-1"
                >
                  📸 {t.captureBtn}
                </button>
                <button
                  type="button"
                  onClick={flipCamera}
                  className="rounded-xl border border-sky-400/35 bg-sky-950/60 px-4 py-3 text-xs font-bold text-sky-200 hover:bg-sky-900/70"
                >
                  🔄 {t.switchCameraBtn}
                </button>
                <button
                  type="button"
                  onClick={stopCamera}
                  className="rounded-xl border border-emerald-400/35 bg-emerald-900/60 px-6 py-3 font-bold text-emerald-100 hover:bg-emerald-900"
                >
                  {t.cancelBtn}
                </button>
              </div>
            </div>
          )}

          {/* Selected Image(s) + Animated Laser Scan During Loading */}
          {hasPendingUpload && !result && (
            <div>
              <h2 className="mb-4 text-center text-xl font-bold text-white">
                {t.selectedLeaf}
              </h2>

              {scanMode === 'batch' ? (
                <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
                  {batchFiles.map((item, idx) => (
                    <div
                      key={idx}
                      className="relative overflow-hidden rounded-xl border border-emerald-400/30 bg-black/40"
                    >
                      <img
                        src={item.preview}
                        alt={`Leaf ${idx + 1}`}
                        className="h-32 w-full object-cover"
                      />
                      {loading && (
                        <motion.div
                          animate={{ top: ['4%', '90%', '4%'] }}
                          transition={{
                            duration: 1.5,
                            repeat: Infinity,
                            ease: 'easeInOut',
                          }}
                          className="pointer-events-none absolute inset-x-0 h-1 bg-lime-300 shadow-[0_0_14px_4px_rgba(163,230,53,0.8)]"
                        />
                      )}
                    </div>
                  ))}
                </div>
              ) : (
                <div className="relative mx-auto w-fit overflow-hidden rounded-2xl border border-emerald-400/35 shadow-[0_0_30px_rgba(16,185,129,0.25)]">
                  <img
                    src={image.preview}
                    alt={t.selectedLeaf}
                    className="mx-auto max-h-96 rounded-2xl object-contain"
                  />
                  {loading && (
                    <motion.div
                      animate={{ top: ['4%', '92%', '4%'] }}
                      transition={{
                        duration: 1.5,
                        repeat: Infinity,
                        ease: 'easeInOut',
                      }}
                      className="pointer-events-none absolute inset-x-0 h-1.5 bg-gradient-to-r from-transparent via-lime-300 to-transparent shadow-[0_0_24px_7px_rgba(163,230,53,0.9)]"
                    />
                  )}
                </div>
              )}

              {uploadQuality && (
                <div className="mt-4 rounded-xl border border-emerald-400/25 bg-emerald-900/45 p-3.5 text-xs">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-bold text-emerald-100">
                      🎯 {t.qualityTitle}:{' '}
                      <span
                        className={
                          uploadQuality.score >= 70
                            ? 'text-lime-300'
                            : 'text-amber-300'
                        }
                      >
                        {uploadQuality.score}/100
                      </span>
                    </span>
                    <span className="font-mono text-[11px] text-emerald-200/80">
                      Leaf framing: {uploadQuality.foliageFramingPct}% •{' '}
                      {uploadQuality.ready
                        ? t.qualityReady
                        : uploadQuality.isBlurry
                        ? t.qualityBlur
                        : uploadQuality.isFar
                        ? t.qualityFar
                        : uploadQuality.isTooDark
                        ? t.qualityDark
                        : t.qualityGlare}
                    </span>
                  </div>

                  {uploadQuality.offlineTriage?.hasFoliage && (
                    <div className="mt-2 border-t border-emerald-400/15 pt-2 text-[11px] text-cyan-200/90">
                      <span className="font-bold">{t.offlineTriageBadge}:</span>{' '}
                      Healthy Green {uploadQuality.offlineTriage.healthyGreenPct}%
                      {' • '}Chlorosis (Yellow){' '}
                      {uploadQuality.offlineTriage.chlorosisPct}% • Spots{' '}
                      {uploadQuality.offlineTriage.necroticPct}% (Est.{' '}
                      {uploadQuality.offlineTriage.severityEstimate})
                    </div>
                  )}
                </div>
              )}

              {scanMode === 'single' && image?.preview && (
                <button
                  type="button"
                  onClick={() => setCropModalOpen(true)}
                  disabled={loading}
                  className="mt-4 w-full rounded-xl border border-lime-400/40 bg-emerald-950/70 px-4 py-2 text-xs font-extrabold text-lime-300 hover:bg-emerald-900"
                >
                  ✂️ {t.cropRoiBtn}
                </button>
              )}

              <button
                type="button"
                onClick={chooseAnotherImage}
                disabled={loading}
                className="mt-4 w-full rounded-xl border border-emerald-400/30 bg-emerald-900/50 px-6 py-3 font-semibold text-emerald-100 hover:bg-emerald-900 disabled:opacity-50"
              >
                {t.chooseAnother}
              </button>

              <motion.button
                type="button"
                whileHover={!loading ? { y: -2, scale: 1.02 } : undefined}
                whileTap={!loading ? { scale: 0.98 } : undefined}
                onClick={detectDisease}
                disabled={loading || onnxLoading}
                className="mt-3 w-full rounded-2xl bg-gradient-to-r from-emerald-400 to-lime-400 px-6 py-4 text-lg font-extrabold text-emerald-950 shadow-[0_0_28px_rgba(52,211,153,0.4)] disabled:cursor-not-allowed disabled:opacity-60"
              >
                {loading ? `🔄 ${t.analyzing}` : `🔍 ${t.detectBtn}`}
              </motion.button>

              {scanMode === 'single' && (
                <button
                  type="button"
                  onClick={runOfflineOnnx}
                  disabled={loading || onnxLoading}
                  className="mt-2.5 w-full rounded-xl border border-cyan-400/35 bg-cyan-950/45 px-4 py-2.5 text-xs font-extrabold text-cyan-200 hover:bg-cyan-900/60 disabled:opacity-60"
                >
                  ⚡ {onnxLoading ? t.offlineOnnxRunning : t.offlineOnnxBtn}
                </button>
              )}
            </div>
          )}

          {/* Non-Leaf / OOD Rejection State */}
          {result && result.is_out_of_distribution && (
            <div className="text-center">
              <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl border border-amber-400/40 bg-amber-950/70 text-3xl shadow-lg">
                🚫
              </div>

              <h2 className="mt-4 text-2xl font-extrabold text-amber-300">
                {t.notALeafTitle}
              </h2>

              <p className="mt-2 text-sm leading-relaxed text-emerald-100/85">
                {result.ood_reason || result.warning}
              </p>

              <p className="mt-2 rounded-xl border border-amber-400/25 bg-amber-950/40 p-3 text-xs text-amber-200/90">
                {t.notALeafHint}
              </p>

              {previewUrl && (
                <img
                  src={previewUrl}
                  alt={t.selectedLeaf}
                  className="mx-auto mt-5 max-h-56 rounded-xl border border-amber-400/30 object-contain opacity-85"
                />
              )}

              <motion.button
                type="button"
                whileHover={{ y: -2, scale: 1.02 }}
                whileTap={{ scale: 0.98 }}
                onClick={chooseAnotherImage}
                className="no-print mt-6 w-full rounded-2xl bg-gradient-to-r from-emerald-400 to-lime-400 px-6 py-4 text-lg font-extrabold text-emerald-950 shadow-[0_0_24px_rgba(52,211,153,0.35)]"
              >
                🔄 {t.chooseAnother}
              </motion.button>
            </div>
          )}

          {/* Valid Leaf Diagnosis Result */}
          {result && !result.is_out_of_distribution && (
            <div>
              <div className="mb-5 flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-2xl font-bold text-white print:text-gray-900">
                  🌿 {t.diagnosisResult}
                </h2>
                <div className="flex items-center gap-2">
                  {result.latency_ms > 0 && (
                    <span className="rounded-full border border-emerald-400/25 bg-emerald-900/70 px-3 py-1 font-mono text-xs font-semibold text-emerald-200 print:border-gray-300 print:bg-gray-100 print:text-gray-700">
                      {result.latency_ms} ms
                    </span>
                  )}
                  <span className="rounded-full border border-lime-400/35 bg-lime-400/15 px-3 py-1 font-mono text-xs font-semibold text-lime-300 print:border-gray-300 print:bg-green-100 print:text-green-800">
                    {result.inference_backend || 'pytorch'}
                  </span>
                  {result.crop_scope && (
                    <span className="rounded-full border border-emerald-400/30 bg-emerald-900/65 px-3 py-1 font-mono text-xs font-semibold text-emerald-200">
                      {result.crop_scope}
                      {result.plant_part && result.plant_part !== 'leaf'
                        ? ` • ${result.plant_part}`
                        : ''}
                    </span>
                  )}
                  {result.plot_tag && (
                    <button
                      type="button"
                      onClick={() => setQrModalOpen(true)}
                      className="no-print rounded-full border border-sky-400/40 bg-sky-900/60 px-3 py-1 font-mono text-xs font-bold text-sky-200 hover:bg-sky-800/70"
                    >
                      🏷️ {result.plot_tag} • QR
                    </button>
                  )}
                </div>
              </div>

              {/* Multi-Leaf Batch Consensus Summary */}
              {batchSummary && (
                <div className="mb-5 rounded-xl border border-emerald-400/30 bg-emerald-900/50 p-4 text-xs">
                  <p className="font-bold uppercase tracking-wider text-lime-300">
                    🌿 {t.batchConsensusSummary}: {batchSummary.valid_leaf_images}/
                    {batchSummary.total_images}
                  </p>
                  <div className="mt-2 space-y-1">
                    {batchSummary.per_image_results.map((item, i) => (
                      <div
                        key={i}
                        className="flex items-center justify-between text-emerald-100/85"
                      >
                        <span className="truncate">{item.filename}</span>
                        <span className="font-mono">
                          {item.is_out_of_distribution
                            ? t.notALeafTitle
                            : `${item.disease_name} (${item.confidence}%)`}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Action Priority / Urgency Banner */}
              {urgency && (
                <div
                  className={`mb-5 rounded-xl border px-4 py-3 text-xs font-bold ${urgency.style}`}
                >
                  {urgency.text}
                </div>
              )}

              {/* Prediction Summary */}
              <div className="rounded-2xl border border-emerald-400/25 bg-emerald-900/45 p-6 print:border-gray-300 print:bg-green-50">
                <div className="text-center">
                  <p className="text-xs font-bold uppercase tracking-wider text-emerald-300/80 print:text-gray-500">
                    {t.predictedCondition}
                  </p>
                  <h3 className="mt-1 bg-gradient-to-r from-white via-emerald-200 to-lime-300 bg-clip-text text-3xl font-extrabold text-transparent print:text-green-700">
                    {result.disease_name}
                  </h3>
                </div>

                {/* Plain-language condition explanation */}
                <ConditionSummary
                  cause={result.cause_type || result.treatment?.cause}
                  summary={result.condition_summary || result.treatment?.summary}
                  title={result.disease_name}
                />

                <div className="mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                  <div className="rounded-xl border border-emerald-400/20 bg-emerald-950/60 p-3.5 shadow-inner print:bg-white">
                    <p className="text-xs text-emerald-300/75 print:text-gray-500">
                      {t.crop}
                    </p>
                    <p className="text-sm font-bold text-white print:text-gray-800">
                      {result.crop}
                    </p>
                  </div>

                  <div className="rounded-xl border border-emerald-400/20 bg-emerald-950/60 p-3.5 shadow-inner print:bg-white">
                    <p className="text-xs text-emerald-300/75 print:text-gray-500">
                      {t.condition}
                    </p>
                    <p className="text-sm font-bold text-white print:text-gray-800">
                      {result.disease}
                    </p>
                  </div>

                  <div className="rounded-xl border border-emerald-400/20 bg-emerald-950/60 p-3.5 shadow-inner print:bg-white">
                    <p className="text-xs text-emerald-300/75 print:text-gray-500">
                      {t.severity}
                    </p>
                    <p
                      className={`text-sm font-bold ${getSeverityBadgeClass(
                        result
                      )}`}
                    >
                      {result.severity_level || '-'}
                      {result.severity_percent > 0
                        ? ` (${result.severity_percent}%)`
                        : ''}
                    </p>
                  </div>

                  <div className="rounded-xl border border-emerald-400/20 bg-emerald-950/60 p-3.5 shadow-inner print:bg-white">
                    <p className="text-xs text-emerald-300/75 print:text-gray-500">
                      {t.mode}
                    </p>
                    <p className="text-sm font-bold text-lime-300 print:text-green-700">
                      {result.prediction_mode === 'real'
                        ? t.realModel
                        : result.prediction_mode}
                    </p>
                  </div>
                </div>

                {/* Animated Confidence Gauge + Top-3 Candidates */}
                <ConfidenceGauge
                  confidence={result.confidence}
                  topPredictions={result.top_predictions}
                />

                {result.yield_risk && !result.is_out_of_distribution && (
                  <div className="mt-4 rounded-xl border border-emerald-400/25 bg-emerald-950/70 p-3.5 text-left text-xs">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="font-extrabold uppercase tracking-wider text-lime-300">
                        📉 {t.yieldRiskLabel} ({result.yield_risk.stage})
                      </span>
                      <span className="rounded-full bg-amber-400/20 px-2.5 py-0.5 font-mono font-bold text-amber-200">
                        {result.yield_risk.risk_level} ({result.yield_risk.estimated_unmanaged_loss_band})
                      </span>
                    </div>
                    <p className="mt-1.5 text-emerald-100/90">
                      {result.yield_risk.note}
                    </p>
                  </div>
                )}

                <DifferentialWizard result={result} />
              </div>

              {/* Export / Print / KVK Escalation Toolbar */}
              <div className="no-print mt-5 flex flex-wrap items-center gap-3">
                <button
                  type="button"
                  onClick={() => window.print()}
                  className="flex-1 rounded-xl border border-emerald-400/40 bg-emerald-900/60 px-4 py-2.5 text-sm font-bold text-emerald-100 hover:bg-emerald-800"
                >
                  🖨️ {t.printPdf}
                </button>
                <button
                  type="button"
                  onClick={handleShare}
                  className="flex-1 rounded-xl border border-emerald-400/30 bg-emerald-950/70 px-4 py-2.5 text-sm font-bold text-emerald-100 hover:bg-emerald-900"
                >
                  📤 {t.shareReport}
                </button>
                <button
                  type="button"
                  onClick={() => setKvkOpen((v) => !v)}
                  className="w-full rounded-xl border border-amber-400/35 bg-amber-950/50 px-4 py-2.5 text-sm font-bold text-amber-200 hover:bg-amber-900/60"
                >
                  🧑‍🌾 {t.kvkEscalateBtn}
                </button>
              </div>
              {shareStatus && (
                <p className="no-print mt-2 text-center text-xs font-semibold text-lime-300">
                  ✓ {shareStatus}
                </p>
              )}

              {/* KVK Escalation Drawer */}
              {kvkOpen && (
                <div className="no-print mt-4 rounded-xl border border-amber-400/30 bg-amber-950/40 p-4 text-left">
                  <h4 className="text-sm font-extrabold text-amber-200">
                    {t.kvkTitle}
                  </h4>
                  <p className="mt-1 text-xs text-amber-100/80">
                    {t.kvkSubtitle}
                  </p>
                  <input
                    type="text"
                    value={kvkLocation}
                    onChange={(e) => setKvkLocation(e.target.value)}
                    placeholder={t.kvkLocationPlaceholder}
                    className="mt-3 w-full rounded-lg border border-amber-400/30 bg-emerald-950/80 px-3 py-2 text-xs text-white placeholder-amber-200/45 focus:border-lime-400 focus:outline-none"
                  />
                  <div className="mt-3 flex flex-wrap gap-2">
                    <button
                      type="button"
                      onClick={handleKvkShare}
                      className="rounded-lg bg-amber-400 px-3.5 py-2 text-xs font-extrabold text-emerald-950 hover:bg-amber-300"
                    >
                      {t.kvkSendBtn}
                    </button>
                    <a
                      href={buildKvkMailto()}
                      className="rounded-lg border border-amber-400/40 px-3.5 py-2 text-xs font-bold text-amber-200 hover:bg-amber-900/60"
                    >
                      ✉️ {t.kvkEmailBtn}
                    </a>
                    <button
                      type="button"
                      onClick={handleSubmitConsultation}
                      className="rounded-lg border border-cyan-400/40 bg-cyan-950/60 px-3.5 py-2 text-xs font-extrabold text-cyan-200 hover:bg-cyan-900/60"
                    >
                      📥 {t.consultSubmitBtn}
                    </button>
                  </div>
                  {kvkStatus && (
                    <p className="mt-2 text-xs font-semibold text-lime-300">
                      ✓ {kvkStatus}
                    </p>
                  )}
                </div>
              )}

              {/* Interactive Grad-CAM Comparison */}
              <HeatmapViewer originalSrc={previewUrl} heatmapSrc={heatmapSrc} />

              {/* Pathogen vs Nutrient Deficiency Differential Triage */}
              {result.diagnostic_triage && (
                <div className="mt-5 rounded-2xl border border-violet-400/25 bg-violet-950/35 p-4 text-left">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h4 className="text-sm font-extrabold text-violet-200">
                      🔬 {t.triageTitle}
                    </h4>
                    <span className="rounded-full border border-violet-400/35 bg-violet-900/60 px-2.5 py-0.5 text-[11px] font-bold text-violet-100">
                      {result.diagnostic_triage.category}
                    </span>
                  </div>
                  {result.diagnostic_triage.nutrient_lookalikes?.map((line, i) => (
                    <p
                      key={i}
                      className="mt-2 text-xs leading-relaxed text-emerald-50/90"
                    >
                      • {line}
                    </p>
                  ))}
                  {result.diagnostic_triage.visual_checks?.map((line, i) => (
                    <p
                      key={`chk-${i}`}
                      className="mt-1 text-xs leading-relaxed text-violet-200/85"
                    >
                      ✓ {line}
                    </p>
                  ))}
                </div>
              )}

              {/* Weather-Triggered Spray Window & Outbreak Risk Advisor */}
              <WeatherAdvisoryCard
                classKey={result.class_key}
                initialLat={result.latitude ?? coords.latitude}
                initialLon={result.longitude ?? coords.longitude}
              />

              {/* Treatment Cards (including Checkable Plan, PPE Reminders & Dosage Calculator) */}
              <TreatmentCard
                key={result.class_key}
                treatment={result.treatment}
                conditionKey={result.class_key}
              />

              {/* Spray Follow-up Calendar (.ics + Browser Reminder) & FRAC Resistance Tracker */}
              <SprayCalendarCard
                result={result}
                farmName={activeFarm}
                plotTag={plotTag.trim()}
              />

              {/* Farmer Accuracy Feedback Bar */}
              {result.scan_id && (
                <div className="no-print mt-5 rounded-2xl border border-emerald-400/25 bg-emerald-900/35 p-4 text-left text-xs">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-bold text-emerald-100">
                      🙋 {t.feedbackQuestion}
                    </span>
                    {!feedbackSent && (
                      <div className="flex gap-2">
                        <button
                          type="button"
                          onClick={() => {
                            submitScanFeedback(result.scan_id, 'accurate', '')
                              .then(() => setFeedbackSent(t.feedbackSaved))
                              .catch(() => {})
                          }}
                          className="rounded-lg border border-emerald-400/40 bg-emerald-500/20 px-3 py-1 font-bold text-lime-300 hover:bg-emerald-500/35"
                        >
                          👍 {t.feedbackAccurate}
                        </button>
                        <button
                          type="button"
                          onClick={() => setFeedbackWrongOpen((v) => !v)}
                          className="rounded-lg border border-rose-400/40 bg-rose-500/15 px-3 py-1 font-bold text-rose-200 hover:bg-rose-500/30"
                        >
                          👎 {t.feedbackWrong}
                        </button>
                      </div>
                    )}
                  </div>

                  {feedbackWrongOpen && !feedbackSent && (
                    <div className="mt-3 flex flex-wrap gap-2">
                      <input
                        type="text"
                        value={correctedLabel}
                        onChange={(e) => setCorrectedLabel(e.target.value)}
                        placeholder={t.feedbackSelectCorrect}
                        className="flex-1 rounded-lg border border-emerald-400/25 bg-emerald-950/75 px-3 py-1.5 text-xs text-white placeholder-emerald-200/45 focus:border-lime-400 focus:outline-none"
                      />
                      <button
                        type="button"
                        onClick={() => {
                          submitScanFeedback(
                            result.scan_id,
                            'inaccurate',
                            correctedLabel
                          )
                            .then(() => {
                              setFeedbackSent(t.feedbackSaved)
                              setFeedbackWrongOpen(false)
                            })
                            .catch(() => {})
                        }}
                        className="rounded-lg bg-lime-400 px-3.5 py-1.5 font-extrabold text-emerald-950"
                      >
                        Save
                      </button>
                    </div>
                  )}

                  {feedbackSent && (
                    <p className="mt-2 font-semibold text-lime-300">
                      ✓ {feedbackSent}
                    </p>
                  )}
                </div>
              )}

              {/* Warning */}
              {result.warning && (
                <div className="mt-4 rounded-xl border border-amber-400/30 bg-amber-950/50 p-4 text-sm text-amber-200 print:bg-yellow-50 print:text-yellow-800">
                  ⚠️ {result.warning}
                </div>
              )}

              {/* New Detection */}
              <motion.button
                type="button"
                whileHover={{ y: -2, scale: 1.02 }}
                whileTap={{ scale: 0.98 }}
                onClick={chooseAnotherImage}
                className="no-print mt-6 w-full rounded-2xl bg-gradient-to-r from-emerald-400 to-lime-400 px-6 py-4 text-lg font-extrabold text-emerald-950 shadow-[0_0_24px_rgba(52,211,153,0.35)]"
              >
                🔄 {t.detectAnother}
              </motion.button>
            </div>
          )}
        </motion.div>

        <p className="no-print mt-5 text-center text-sm text-emerald-200/70">
          {t.supportedFormats} • {t.pasteHint}
        </p>
      </div>

      {cropModalOpen && image?.preview && (
        <LeafCropperModal
          isOpen={cropModalOpen}
          imageUrl={image.preview}
          fileName={image.file?.name}
          onCancel={() => setCropModalOpen(false)}
          onApplyCrop={handleApplyRoiCrop}
        />
      )}

      {qrModalOpen && plotTag.trim() && (
        <PlotQrModal
          plotTag={plotTag.trim()}
          crop={result?.crop || cropHint}
          onClose={() => setQrModalOpen(false)}
        />
      )}
    </div>
  )
}

export default Detect
