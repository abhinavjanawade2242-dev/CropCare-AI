import { useEffect, useMemo, useState } from 'react'
import { createSprayLog, fetchSprayLogs } from '../api/client'
import { useLanguage } from '../context/LanguageContext'
import { buildFollowUpIcs, downloadIcsFile } from '../utils/icsCalendar'

const FRAC_GROUPS = [
  'FRAC 3 (Triazole - Tebuconazole / Difenoconazole)',
  'FRAC 11 (Strobilurin - Azoxystrobin)',
  'FRAC M01 (Copper Oxychloride / Hydroxide)',
  'FRAC M03 (Mancozeb / Dithiocarbamate)',
  'FRAC M05 (Chlorothalonil)',
  'FRAC 9 (Tricyclazole - Paddy Blast)',
  'FRAC 40 (Mandipropamid / Dimethomorph)',
  'FRAC 27 (Cymoxanil)',
  'FRAC BM02 (Bio - Trichoderma / Bacillus)',
  'IRAC 4A (Neonicotinoid - Imidacloprid)',
]

export default function SprayCalendarCard({
  result,
  farmName = 'Default Farm',
  plotTag = '',
}) {
  const { t } = useLanguage()
  const [logs, setLogs] = useState([])
  const [productName, setProductName] = useState('')
  const [fracCode, setFracCode] = useState('FRAC 3')
  const [notes, setNotes] = useState('')
  const [saving, setSaving] = useState(false)
  const [warning, setWarning] = useState(null)
  const [notifStatus, setNotifStatus] = useState('')

  const effectivePlot = plotTag || result?.plot_tag || 'Plot-A'
  const effectiveFarm = farmName || result?.farm_name || 'Default Farm'

  const followUpDays = useMemo(() => {
    const sev = Number(result?.severity_percent || 0)
    if (sev >= 30) return [0, 5, 12]
    if (sev >= 10) return [0, 7, 14]
    return [0, 10, 21]
  }, [result?.severity_percent])

  useEffect(() => {
    if (!result || result.is_out_of_distribution) return undefined
    let cancelled = false
    fetchSprayLogs(effectivePlot, effectiveFarm, 10)
      .then((data) => {
        if (!cancelled && Array.isArray(data?.logs)) {
          setLogs(data.logs)
        }
      })
      .catch(() => {})
    return () => {
      cancelled = true
    }
  }, [effectiveFarm, effectivePlot, result])

  if (!result || result.is_out_of_distribution) return null
  const isHealthy = String(result.class_key || '').toLowerCase().includes('healthy')
  if (isHealthy) return null

  const fracCandidates = Array.isArray(result.frac_candidates) ? result.frac_candidates : []

  const handleDownloadIcs = () => {
    const content = buildFollowUpIcs({
      diseaseName: result.disease_name,
      crop: result.crop,
      plotTag: effectivePlot,
      farmName: effectiveFarm,
      followUpDays,
      treatmentSummary: result.condition_summary || '',
    })
    const slug = String(result.crop || 'leaf').toLowerCase().replace(/[^a-z0-9]+/g, '-')
    downloadIcsFile(content, `cropcare-${slug}-spray-schedule.ics`)
  }

  const handleBrowserReminder = async () => {
    if (typeof window === 'undefined' || !('Notification' in window)) {
      setNotifStatus(t.sprayNotifUnsupported)
      return
    }
    const perm = await Notification.requestPermission()
    if (perm === 'granted') {
      new Notification(`CropCare AI: ${result.crop} Follow-Up`, {
        body: `${result.disease_name} (${effectivePlot}) — Day ${followUpDays[1]} inspection scheduled.`,
      })
      setNotifStatus(t.sprayNotifEnabled)
    } else {
      setNotifStatus(t.sprayNotifDenied)
    }
  }

  const handleLogSpray = async (e) => {
    e.preventDefault()
    if (!productName.trim()) return
    setSaving(true)
    setWarning(null)
    try {
      const res = await createSprayLog({
        farm_name: effectiveFarm,
        plot_tag: effectivePlot,
        product_name: productName.trim(),
        frac_code: fracCode.split(' (')[0].trim(),
        notes: notes.trim(),
      })
      if (res?.log) {
        setLogs((prev) => [res.log, ...prev].slice(0, 10))
      }
      if (res?.rotation_warning) {
        setWarning(res.rotation_warning)
      }
      setProductName('')
      setNotes('')
    } catch {
      setWarning(t.sprayLogOfflineErr)
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="no-print mt-5 rounded-2xl border border-emerald-400/25 bg-emerald-950/75 p-4 text-emerald-50">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h4 className="text-sm font-extrabold text-lime-300">
            📅 {t.sprayCalTitle}
          </h4>
          <p className="text-xs text-emerald-100/75">{t.sprayCalSubtitle}</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={handleDownloadIcs}
            className="rounded-lg bg-lime-400/20 px-3 py-1.5 text-xs font-extrabold text-lime-200 ring-1 ring-lime-400/40 hover:bg-lime-400/30"
          >
            ⬇ {t.sprayExportIcs}
          </button>
          <button
            type="button"
            onClick={handleBrowserReminder}
            className="rounded-lg border border-emerald-400/35 bg-emerald-900/60 px-3 py-1.5 text-xs font-bold text-emerald-100 hover:bg-emerald-800"
          >
            🔔 {t.sprayEnableAlert}
          </button>
        </div>
      </div>

      {notifStatus && (
        <p className="mt-2 text-xs font-semibold text-lime-300">{notifStatus}</p>
      )}

      <div className="mt-3 grid grid-cols-3 gap-2 text-center text-xs">
        {followUpDays.map((d, idx) => (
          <div
            key={d}
            className="rounded-xl border border-emerald-400/20 bg-emerald-900/45 p-2.5"
          >
            <div className="font-mono text-[11px] font-bold text-lime-300">
              {t.sprayDayLabel} +{d}
            </div>
            <div className="mt-0.5 font-semibold text-white">
              {idx === 0 ? t.sprayStepInitial : idx === 1 ? t.sprayStepFollowup : t.sprayStepRescan}
            </div>
          </div>
        ))}
      </div>

      {fracCandidates.length > 0 && (
        <div className="mt-3 flex flex-wrap items-center gap-1.5 text-[11px]">
          <span className="font-bold text-amber-300">{t.fracDetectedLabel}:</span>
          {fracCandidates.map((c) => (
            <span
              key={`${c.frac_code}-${c.active}`}
              className="rounded-full border border-amber-400/35 bg-amber-950/50 px-2.5 py-0.5 font-mono text-amber-200"
            >
              {c.frac_code} · {c.active}
            </span>
          ))}
        </div>
      )}

      <form onSubmit={handleLogSpray} className="mt-4 border-t border-emerald-400/20 pt-3">
        <div className="mb-2 flex items-center justify-between">
          <span className="text-xs font-extrabold uppercase tracking-wider text-emerald-200">
            🔄 {t.fracTrackerTitle} ({effectivePlot})
          </span>
        </div>
        <div className="grid gap-2 sm:grid-cols-3">
          <input
            type="text"
            value={productName}
            onChange={(e) => setProductName(e.target.value)}
            placeholder={t.fracProductPlaceholder}
            className="rounded-lg border border-emerald-400/30 bg-emerald-900/60 px-3 py-1.5 text-xs text-white placeholder-emerald-200/50 focus:outline-none focus:ring-1 focus:ring-lime-400"
          />
          <select
            value={fracCode}
            onChange={(e) => setFracCode(e.target.value)}
            className="rounded-lg border border-emerald-400/30 bg-emerald-900/80 px-2.5 py-1.5 text-xs text-white focus:outline-none focus:ring-1 focus:ring-lime-400"
          >
            {FRAC_GROUPS.map((g) => (
              <option key={g} value={g}>
                {g}
              </option>
            ))}
          </select>
          <button
            type="submit"
            disabled={saving || !productName.trim()}
            className="rounded-lg bg-gradient-to-r from-emerald-500 to-lime-400 px-3 py-1.5 text-xs font-extrabold text-emerald-950 hover:brightness-110 disabled:opacity-50"
          >
            {saving ? '...' : `+ ${t.fracLogBtn}`}
          </button>
        </div>

        {warning && (
          <div className="mt-2 rounded-lg border border-red-400/45 bg-red-950/60 px-3 py-2 text-xs font-bold text-red-200">
            ⚠️ {warning}
          </div>
        )}

        {logs.length > 0 && (
          <div className="mt-2.5 space-y-1">
            {logs.slice(0, 3).map((item) => (
              <div
                key={item.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-emerald-500/20 bg-emerald-900/35 px-2.5 py-1 text-[11px]"
              >
                <span className="font-semibold text-white">
                  {item.product_name}{' '}
                  <span className="font-mono text-amber-300">({item.frac_code})</span>
                </span>
                <span className="text-emerald-200/70">
                  {String(item.created_at || '').slice(0, 10)}
                </span>
              </div>
            ))}
          </div>
        )}
      </form>
    </div>
  )
}
