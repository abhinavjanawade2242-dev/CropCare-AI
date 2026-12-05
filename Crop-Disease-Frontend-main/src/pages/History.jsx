import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { motion } from 'framer-motion'
import {
  API_URL,
  deleteServerScan,
  fetchAnalyticsSummary,
  fetchConsultations,
  fetchDueReminders,
  fetchFeedbackExport,
  fetchPlots,
  fetchPlotTimeline,
  fetchRadarClusters,
  fetchScans,
  replyConsultation,
  updateServerScanNotes,
} from '../api/client'
import FieldZoneMap from '../components/FieldZoneMap'
import Navbar from '../components/Navbar'
import OutbreakRadar from '../components/OutbreakRadar'
import PageMotionBanner from '../components/PageMotionBanner'
import PlotQrModal from '../components/PlotQrModal'
import Tilt3DCard from '../components/Tilt3DCard'
import VoiceInputButton from '../components/VoiceInputButton'
import { useFarm } from '../context/FarmContext'
import { useLanguage } from '../context/LanguageContext'
import {
  clearScanHistory,
  deleteScanEntry,
  loadScanHistory,
  updateScanNotes,
} from '../utils/history'

function exportHistoryToCsv(items) {
  const escape = (val) => `"${String(val ?? '').replace(/"/g, '""')}"`
  const header = [
    'Timestamp',
    'Crop',
    'Condition',
    'Cause',
    'Confidence (%)',
    'Severity',
    'Notes',
  ].join(',')

  const rows = items.map((item) =>
    [
      escape(item.timestamp || item.created_at),
      escape(item.crop),
      escape(item.disease_name),
      escape(item.cause_type),
      escape(item.confidence),
      escape(item.severity_level),
      escape(item.notes),
    ].join(',')
  )

  const blob = new Blob([[header, ...rows].join('\n')], {
    type: 'text/csv;charset=utf-8;',
  })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = 'cropcare-scan-history.csv'
  link.click()
  URL.revokeObjectURL(url)
}

function exportHistoryToJson(items) {
  const clean = items.map((item) => ({ ...item, thumbnail: undefined }))
  const blob = new Blob([JSON.stringify(clean, null, 2)], {
    type: 'application/json;charset=utf-8;',
  })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = 'cropcare-scan-backup.json'
  link.click()
  URL.revokeObjectURL(url)
}

export default function History() {
  const { lang, t } = useLanguage()
  const { farms, activeFarm, setActiveFarm, addFarm, userRole, authUser } = useFarm()
  const [localItems, setLocalItems] = useState(() => loadScanHistory())
  const [serverScans, setServerScans] = useState(null)
  const [analytics, setAnalytics] = useState(null)
  const [plots, setPlots] = useState([])
  const [selectedPlot, setSelectedPlot] = useState('')
  const [timeline, setTimeline] = useState(null)
  const [radarData, setRadarData] = useState(null)
  const [consultations, setConsultations] = useState([])
  const [remindersData, setRemindersData] = useState(null)
  const [replyDrafts, setReplyDrafts] = useState({})
  const [newFarmName, setNewFarmName] = useState('')
  const [activeTab, setActiveTab] = useState('records') // 'records' | 'timeline' | 'radar' | 'zones' | 'queue'
  const [qrTarget, setQrTarget] = useState(null)
  const [query, setQuery] = useState('')

  useEffect(() => {
    let ignore = false
    Promise.all([
      fetchScans(60, '', activeFarm),
      fetchAnalyticsSummary(),
      fetchPlots().catch(() => ({ plots: [] })),
      fetchRadarClusters().catch(() => null),
      fetchConsultations().catch(() => ({ consultations: [] })),
      fetchDueReminders({ farmName: activeFarm, lang }).catch(() => null),
    ])
      .then(([scansRes, analyticsRes, plotsRes, radarRes, consultRes, remRes]) => {
        if (ignore) return
        setServerScans(scansRes.scans || [])
        setAnalytics(analyticsRes || null)
        const plotList = plotsRes?.plots || []
        setPlots(plotList)
        if (plotList.length > 0) {
          setSelectedPlot(plotList[0].plot_tag)
        }
        setRadarData(radarRes)
        setConsultations(consultRes?.consultations || [])
        setRemindersData(remRes)
      })
      .catch(() => {
        if (!ignore) setServerScans(null)
      })
    return () => {
      ignore = true
    }
  }, [activeFarm, lang])

  useEffect(() => {
    if (!selectedPlot) return
    let ignore = false
    fetchPlotTimeline(selectedPlot)
      .then((res) => {
        if (!ignore) setTimeline(res)
      })
      .catch(() => {
        if (!ignore) setTimeline(null)
      })
    return () => {
      ignore = true
    }
  }, [selectedPlot])

  const activeTimeline = selectedPlot ? timeline : null

  // Merge server SQLite records with local browser thumbnails where matched
  const items = useMemo(() => {
    if (!serverScans) return localItems
    const thumbByClass = new Map()
    for (const l of localItems) {
      if (l.thumbnail && !thumbByClass.has(l.class_key)) {
        thumbByClass.set(l.class_key, l.thumbnail)
      }
    }
    return serverScans.map((s) => ({
      id: `srv-${s.id}`,
      serverId: s.id,
      timestamp: s.created_at,
      crop: s.crop,
      disease_name: s.disease_name,
      class_key: s.class_key,
      cause_type: s.cause_type,
      confidence: s.confidence,
      severity_level: s.severity_level,
      severity_percent: s.severity_percent ?? 0,
      plot_tag: s.plot_tag || '',
      latitude: s.latitude ?? null,
      longitude: s.longitude ?? null,
      notes: s.notes || '',
      thumbnail: s.image_url ? `${API_URL}${s.image_url}` : thumbByClass.get(s.class_key) || '',
    }))
  }, [serverScans, localItems])

  const filteredItems = useMemo(() => {
    const q = query.trim().toLowerCase()
    if (!q) return items
    return items.filter(
      (item) =>
        item.crop?.toLowerCase().includes(q) ||
        item.disease_name?.toLowerCase().includes(q) ||
        item.plot_tag?.toLowerCase().includes(q) ||
        item.notes?.toLowerCase().includes(q)
    )
  }, [items, query])

  const handleNoteChange = (item, note) => {
    if (item.serverId) {
      setServerScans((prev) =>
        prev
          ? prev.map((s) => (s.id === item.serverId ? { ...s, notes: note } : s))
          : prev
      )
      updateServerScanNotes(item.serverId, note).catch(() => {})
    } else {
      setLocalItems(updateScanNotes(item.id, note))
    }
  }

  const handleDelete = (item) => {
    if (item.serverId) {
      setServerScans((prev) =>
        prev ? prev.filter((s) => s.id !== item.serverId) : prev
      )
      deleteServerScan(item.serverId).catch(() => {})
    } else {
      setLocalItems(deleteScanEntry(item.id))
    }
  }

  const handleClearAll = () => {
    setLocalItems(clearScanHistory())
  }

  return (
    <div className="min-h-screen px-4 pb-12 pt-2 text-emerald-50">
      <Navbar />

      <div className="mx-auto max-w-5xl">
        <motion.div
          initial={{ opacity: 0, y: -14 }}
          animate={{ opacity: 1, y: 0 }}
          className="flex flex-wrap items-center justify-between gap-4"
        >
          <div>
            <div className="flex flex-wrap items-center gap-2.5">
              <h1 className="text-3xl font-extrabold text-white">
                {t.historyTitle}
              </h1>
              {serverScans && (
                <span className="rounded-full border border-emerald-400/35 bg-emerald-900/70 px-2.5 py-0.5 text-[11px] font-bold text-lime-300">
                  ● {t.serverSyncedBadge}
                </span>
              )}
            </div>
            <p className="mt-1 text-sm text-emerald-200/80">
              {t.historySubtitle}
            </p>
          </div>

          {items.length > 0 && (
            <div className="flex items-center gap-2.5">
              <button
                type="button"
                onClick={() => exportHistoryToCsv(filteredItems)}
                className="rounded-xl border border-emerald-400/35 bg-emerald-900/60 px-4 py-2 text-xs font-semibold text-lime-300 hover:bg-emerald-800/70"
              >
                ⬇️ {t.exportCsv}
              </button>
              <button
                type="button"
                onClick={() => exportHistoryToJson(filteredItems)}
                className="rounded-xl border border-teal-400/35 bg-teal-950/60 px-4 py-2 text-xs font-semibold text-teal-200 hover:bg-teal-900/70"
              >
                📦 {t.exportJson}
              </button>
              {userRole === 'agronomist' && (
                <button
                  type="button"
                  onClick={() => {
                    fetchFeedbackExport()
                      .then((data) => {
                        const blob = new Blob([JSON.stringify(data, null, 2)], {
                          type: 'application/json;charset=utf-8;',
                        })
                        const url = URL.createObjectURL(blob)
                        const link = document.createElement('a')
                        link.href = url
                        link.download = 'cropcare-active-learning-feedback.json'
                        link.click()
                        URL.revokeObjectURL(url)
                      })
                      .catch(() => {})
                  }}
                  className="rounded-xl border border-cyan-400/35 bg-cyan-950/60 px-4 py-2 text-xs font-semibold text-cyan-200 hover:bg-cyan-900/70"
                >
                  🧬 {t.exportFeedbackDataset}
                </button>
              )}
              {!serverScans && (
                <button
                  type="button"
                  onClick={handleClearAll}
                  className="rounded-xl border border-rose-400/35 bg-rose-950/60 px-4 py-2 text-xs font-semibold text-rose-200 hover:bg-rose-900/70"
                >
                  {t.clearHistory}
                </button>
              )}
            </div>
          )}
        </motion.div>

        <div className="mt-6">
          <PageMotionBanner variant="history" compact />
        </div>

        {/* Server Analytics Dashboard */}
        {analytics && analytics.total_scans > 0 && (
          <div className="mt-6 rounded-2xl border border-emerald-400/25 bg-emerald-950/65 p-5 shadow-lg backdrop-blur-2xl">
            <p className="mb-3 text-xs font-bold uppercase tracking-wider text-emerald-300/85">
              📊 {t.analyticsTitle}
            </p>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <div className="rounded-xl border border-emerald-400/20 bg-emerald-900/50 p-3.5">
                <p className="text-xs text-emerald-200/75">{t.totalScans}</p>
                <p className="mt-1 text-2xl font-extrabold text-white">
                  {analytics.total_scans}
                </p>
              </div>
              <div className="rounded-xl border border-emerald-400/20 bg-emerald-900/50 p-3.5">
                <p className="text-xs text-emerald-200/75">{t.avgConfidence}</p>
                <p className="mt-1 text-2xl font-extrabold text-lime-300">
                  {analytics.avg_confidence}%
                </p>
              </div>
              <div className="rounded-xl border border-emerald-400/20 bg-emerald-900/50 p-3.5">
                <p className="text-xs text-emerald-200/75">{t.severeCases}</p>
                <p className="mt-1 text-2xl font-extrabold text-rose-300">
                  {analytics.severe_cases}
                </p>
              </div>
              <div className="rounded-xl border border-emerald-400/20 bg-emerald-900/50 p-3.5">
                <p className="text-xs text-emerald-200/75">
                  {analytics.feedback_total > 0
                    ? t.confirmedAccuracyLabel
                    : t.avgLatencyLabel}
                </p>
                <p className="mt-1 text-2xl font-extrabold text-cyan-300">
                  {analytics.feedback_total > 0
                    ? `${analytics.confirmed_accurate}/${analytics.feedback_total}`
                    : `${analytics.avg_latency_ms} ms`}
                </p>
              </div>
            </div>

            {(analytics.top_diseases?.length > 0 || analytics.by_crop?.length > 0) && (
              <div className="mt-4 grid gap-4 md:grid-cols-2">
                {analytics.top_diseases?.length > 0 && (
                  <div className="rounded-xl border border-emerald-400/15 bg-emerald-900/35 p-3.5">
                    <p className="mb-2 text-[11px] font-bold uppercase tracking-wider text-emerald-200/80">
                      {t.topDiseasesLabel}
                    </p>
                    <div className="space-y-2">
                      {analytics.top_diseases.map((d, i) => {
                        const pct = Math.min(
                          100,
                          Math.round((d.count / Math.max(1, analytics.total_scans)) * 100)
                        )
                        return (
                          <div key={i} className="text-xs">
                            <div className="flex justify-between text-emerald-50">
                              <span className="truncate">{d.disease_name}</span>
                              <span className="font-mono text-lime-300">{d.count}</span>
                            </div>
                            <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-emerald-950">
                              <div
                                className="h-full rounded-full bg-gradient-to-r from-emerald-400 to-lime-400"
                                style={{ width: `${pct}%` }}
                              />
                            </div>
                          </div>
                        )
                      })}
                    </div>
                  </div>
                )}

                {analytics.by_crop?.length > 0 && (
                  <div className="rounded-xl border border-emerald-400/15 bg-emerald-900/35 p-3.5">
                    <p className="mb-2 text-[11px] font-bold uppercase tracking-wider text-emerald-200/80">
                      {t.byCropLabel}
                    </p>
                    <div className="space-y-2">
                      {analytics.by_crop.map((c, i) => {
                        const pct = Math.min(
                          100,
                          Math.round((c.count / Math.max(1, analytics.total_scans)) * 100)
                        )
                        return (
                          <div key={i} className="text-xs">
                            <div className="flex justify-between text-emerald-50">
                              <span className="truncate">{c.crop}</span>
                              <span className="font-mono text-cyan-300">{c.count}</span>
                            </div>
                            <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-emerald-950">
                              <div
                                className="h-full rounded-full bg-gradient-to-r from-teal-400 to-cyan-400"
                                style={{ width: `${pct}%` }}
                              />
                            </div>
                          </div>
                        )
                      })}
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        )}

        {remindersData?.reminders?.length > 0 && (
          <div className="mt-4 rounded-2xl border border-amber-400/30 bg-amber-950/35 p-4 text-xs">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="font-extrabold text-amber-300">
                ⏰ {t.remindersTitle} ({remindersData.due_count} {t.remindersDueLabel})
              </span>
              {remindersData.weather_window && (
                <span className="rounded-full border border-emerald-400/30 bg-emerald-950/70 px-2.5 py-0.5 font-mono text-[11px] text-lime-200">
                  {remindersData.weather_window.toUpperCase()}
                </span>
              )}
            </div>
            <div className="mt-2 grid gap-2 sm:grid-cols-2">
              {remindersData.reminders.slice(0, 4).map((r) => (
                <div
                  key={`${r.scan_id}-${r.plot_tag}`}
                  className="rounded-xl border border-emerald-500/20 bg-emerald-950/70 px-3 py-2"
                >
                  <div className="flex items-center justify-between font-bold text-white">
                    <span>{r.crop} {r.plot_tag ? `· ${r.plot_tag}` : ''}</span>
                    <span className={r.due_now ? 'text-amber-300' : 'text-emerald-300'}>
                      Day {r.days_since_scan}
                    </span>
                  </div>
                  <p className="mt-0.5 text-[11px] text-emerald-100/80">{r.phase}</p>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Farm Profiles Header Bar */}
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-emerald-400/20 bg-emerald-950/60 px-4 py-3 text-xs">
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-bold text-emerald-200">{t.farmLabel}:</span>
            <select
              value={activeFarm}
              onChange={(e) => setActiveFarm(e.target.value)}
              className="rounded-lg border border-emerald-400/30 bg-emerald-900/80 px-2.5 py-1 font-bold text-lime-200"
            >
              {farms.map((f) => (
                <option key={f.id || f.name} value={f.name}>
                  {f.name}
                </option>
              ))}
            </select>
            <input
              type="text"
              value={newFarmName}
              onChange={(e) => setNewFarmName(e.target.value)}
              placeholder={t.farmNamePlaceholder}
              className="rounded-lg border border-emerald-400/25 bg-emerald-900/50 px-2.5 py-1 text-white placeholder-emerald-200/45"
            />
            <button
              type="button"
              onClick={() => {
                if (!newFarmName.trim()) return
                addFarm({ name: newFarmName.trim() }).then(() => setNewFarmName('')).catch(() => {})
              }}
              className="rounded-lg bg-lime-400/20 px-2.5 py-1 font-bold text-lime-200 ring-1 ring-lime-400/35 hover:bg-lime-400/30"
            >
              {t.farmNewBtn}
            </button>
          </div>
          <Link
            to="/login"
            className={`rounded-lg border px-3 py-1 font-extrabold ${
              userRole === 'agronomist'
                ? 'border-cyan-400/45 bg-cyan-950/80 text-cyan-200'
                : 'border-emerald-400/30 bg-emerald-900/60 text-emerald-100 hover:bg-emerald-800'
            }`}
          >
            {userRole === 'agronomist'
              ? `✓ ${authUser?.license_id || t.farmRoleAgronomist}`
              : `🔒 ${t.farmRoleFarmer} · ${t.authSignInBtn}`}
          </Link>
        </div>

        {/* View Mode Tabs */}
        <div className="mt-4 flex flex-wrap gap-2 rounded-2xl border border-emerald-400/20 bg-emerald-950/65 p-1.5 backdrop-blur-xl">
          {[
            { id: 'records', label: `🗂️ ${t.tabHistoryList}` },
            { id: 'timeline', label: `📈 ${t.tabTimeline}` },
            { id: 'zones', label: `🛰️ ${t.tabFieldZones}` },
            { id: 'radar', label: `📡 ${t.tabRadar}` },
            { id: 'queue', label: `📥 ${t.tabExpertQueue} (${consultations.length})` },
          ].map((tab) => (
            <button
              key={tab.id}
              type="button"
              onClick={() => setActiveTab(tab.id)}
              className={`flex-1 rounded-xl px-4 py-2.5 text-xs font-bold transition ${
                activeTab === tab.id
                  ? 'bg-gradient-to-r from-emerald-400 to-lime-400 text-emerald-950 shadow'
                  : 'text-emerald-100/80 hover:text-white'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {/* Recovery Timeline Tab (Before vs After) */}
        {activeTab === 'timeline' && (
          <div className="mt-6 rounded-2xl border border-emerald-400/25 bg-emerald-950/70 p-6 backdrop-blur-2xl">
            <h2 className="text-lg font-extrabold text-white">
              📈 {t.timelineTitle}
            </h2>
            {plots.length === 0 ? (
              <p className="mt-4 text-sm text-emerald-200/75">
                {t.timelineEmpty}
              </p>
            ) : (
              <div className="mt-4 space-y-5">
                <div className="flex flex-wrap gap-2">
                  {plots.map((p) => (
                    <button
                      key={p.plot_tag}
                      type="button"
                      onClick={() => setSelectedPlot(p.plot_tag)}
                      className={`rounded-full border px-3.5 py-1.5 font-mono text-xs font-bold transition ${
                        selectedPlot === p.plot_tag
                          ? 'border-lime-300 bg-lime-400/20 text-lime-200'
                          : 'border-emerald-400/25 bg-emerald-900/50 text-emerald-100 hover:border-emerald-300'
                      }`}
                    >
                      🏷️ {p.plot_tag} ({p.scan_count})
                    </button>
                  ))}
                </div>

                {activeTimeline && activeTimeline.scans?.length > 0 && (
                  <div className="space-y-4">
                    <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-emerald-400/20 bg-emerald-900/45 p-4">
                      <div>
                        <p className="font-mono text-xs text-emerald-300">
                          {activeTimeline.plot_tag} • {activeTimeline.scan_count} scans
                        </p>
                        <p className="mt-0.5 text-sm font-bold text-white">
                          Severity: {activeTimeline.first_severity_percent}% →{' '}
                          {activeTimeline.latest_severity_percent}% (
                          {activeTimeline.severity_delta > 0 ? '+' : ''}
                          {activeTimeline.severity_delta}%)
                        </p>
                      </div>
                      <span
                        className={`rounded-full px-3 py-1 text-xs font-extrabold ${
                          activeTimeline.trend === 'improving'
                            ? 'bg-emerald-500/25 text-lime-300'
                            : activeTimeline.trend === 'worsening'
                            ? 'bg-rose-500/25 text-rose-300'
                            : 'bg-amber-500/20 text-amber-200'
                        }`}
                      >
                        {activeTimeline.trend === 'improving'
                          ? t.trendImproving
                          : activeTimeline.trend === 'worsening'
                          ? t.trendWorsening
                          : activeTimeline.trend === 'stable'
                          ? t.trendStable
                          : t.trendBaseline}
                      </span>
                    </div>

                    {/* Side-by-side Baseline vs Latest */}
                    <div className="grid gap-4 md:grid-cols-2">
                      {[
                        { label: t.baselineScan, scan: activeTimeline.scans[0] },
                        {
                          label: t.latestScan,
                          scan: activeTimeline.scans[activeTimeline.scans.length - 1],
                        },
                      ].map((entry, idx) => (
                        <div
                          key={idx}
                          className="rounded-xl border border-emerald-400/20 bg-emerald-950/75 p-4"
                        >
                          <p className="text-[11px] font-bold uppercase tracking-wider text-lime-300">
                            {entry.label}
                          </p>
                          <p className="mt-1 font-bold text-white">
                            {entry.scan.disease_name}
                          </p>
                          <p className="mt-1 font-mono text-xs text-emerald-200/80">
                            Severity: {entry.scan.severity_level} (
                            {entry.scan.severity_percent}%) •{' '}
                            {entry.scan.confidence}%
                          </p>
                          <p className="mt-1 text-[11px] text-emerald-300/65">
                            {new Date(entry.scan.created_at).toLocaleString()}
                          </p>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        )}

        {/* Community Outbreak Radar Tab */}
        {activeTab === 'radar' && <OutbreakRadar radarData={radarData} />}

        {/* Field Zone Canopy Health & GeoJSON Tab */}
        {activeTab === 'zones' && (
          <div className="mt-6">
            <FieldZoneMap scans={items} activeFarm={activeFarm} />
          </div>
        )}

        {/* Agronomist Consultation Queue Tab */}
        {activeTab === 'queue' && (
          <div className="mt-6 space-y-4">
            {consultations.length === 0 ? (
              <div className="glass-card rounded-2xl p-6 text-center text-sm text-emerald-200/75">
                {t.consultEmpty}
              </div>
            ) : (
              consultations.map((ticket) => (
                <div
                  key={ticket.id}
                  className="glass-card rounded-2xl p-5 text-xs text-emerald-50"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-extrabold text-white">
                      #{ticket.id} · {ticket.crop || 'Crop'} — {ticket.disease_name} ({ticket.confidence}%)
                    </span>
                    <span
                      className={`rounded-full px-2.5 py-0.5 font-mono font-bold uppercase ${
                        ticket.status === 'resolved'
                          ? 'bg-emerald-500/25 text-lime-300'
                          : 'bg-amber-500/25 text-amber-200'
                      }`}
                    >
                      {ticket.status}
                    </span>
                  </div>
                  <p className="mt-1 text-emerald-200/75">
                    {ticket.farm_name} {ticket.location ? `· ${ticket.location}` : ''} · {String(ticket.created_at || '').slice(0, 16)}
                  </p>
                  {ticket.image_url && (
                    <div className="mt-2 flex flex-wrap items-center gap-3">
                      <img
                        src={`${API_URL}${ticket.image_url}`}
                        alt={ticket.disease_name}
                        className="h-16 w-16 rounded-lg border border-emerald-400/30 object-cover"
                      />
                      {ticket.heatmap_url && (
                        <a
                          href={`${API_URL}${ticket.heatmap_url}`}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="font-mono text-[11px] font-bold text-cyan-300 hover:underline"
                        >
                          🔥 Grad-CAM Overlay
                        </a>
                      )}
                    </div>
                  )}
                  {ticket.question && (
                    <p className="mt-2 rounded-lg bg-emerald-950/70 p-2.5 text-emerald-100">
                      👨‍🌾 {ticket.question}
                    </p>
                  )}
                  {ticket.officer_reply ? (
                    <p className="mt-2 rounded-lg border border-cyan-400/30 bg-cyan-950/50 p-2.5 text-cyan-200">
                      🔬 {ticket.officer_reply}
                    </p>
                  ) : userRole === 'agronomist' ? (
                    <div className="mt-3 flex flex-wrap gap-2">
                      <input
                        type="text"
                        value={replyDrafts[ticket.id] || ''}
                        onChange={(e) =>
                          setReplyDrafts((prev) => ({
                            ...prev,
                            [ticket.id]: e.target.value,
                          }))
                        }
                        placeholder={t.consultReplyPlaceholder}
                        className="flex-1 rounded-lg border border-emerald-400/30 bg-emerald-950/80 px-3 py-1.5 text-white placeholder-emerald-200/45"
                      />
                      <button
                        type="button"
                        onClick={() => {
                          const text = (replyDrafts[ticket.id] || '').trim()
                          if (!text) return
                          replyConsultation(ticket.id, text, 'resolved')
                            .then((res) => {
                              if (res?.ticket) {
                                setConsultations((prev) =>
                                  prev.map((item) =>
                                    item.id === ticket.id ? res.ticket : item
                                  )
                                )
                              }
                            })
                            .catch(() => {})
                        }}
                        className="rounded-lg bg-gradient-to-r from-cyan-400 to-lime-400 px-3.5 py-1.5 font-extrabold text-emerald-950"
                      >
                        ✓ {t.consultReplyBtn}
                      </button>
                    </div>
                  ) : (
                    <div className="mt-3 flex flex-wrap items-center justify-between gap-2 rounded-lg border border-cyan-400/20 bg-cyan-950/30 px-3 py-2">
                      <span className="text-[11px] text-cyan-200/80">
                        🔒 {t.authOfficerRequiredNotice}
                      </span>
                      <Link
                        to="/login"
                        className="rounded-md border border-cyan-400/35 px-2.5 py-1 text-[11px] font-bold text-cyan-200 hover:bg-cyan-900/50"
                      >
                        {t.authSignInBtn}
                      </Link>
                    </div>
                  )}
                </div>
              ))
            )}
          </div>
        )}

        {activeTab === 'records' && items.length > 0 && (
          <div className="mt-5 flex flex-wrap items-center gap-2.5">
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder={t.historySearchPlaceholder}
              className="flex-1 rounded-xl border border-emerald-400/25 bg-emerald-950/65 px-4 py-2.5 text-sm text-white placeholder-emerald-200/50 backdrop-blur-xl focus:border-lime-400 focus:outline-none"
            />
            <VoiceInputButton onTranscript={(spoken) => setQuery(spoken)} />
          </div>
        )}

        {activeTab === 'records' && filteredItems.length === 0 ? (
          <div className="mt-8 rounded-2xl border border-emerald-400/20 bg-emerald-950/65 p-10 text-center text-emerald-200/75 shadow-xl backdrop-blur-xl">
            {t.noHistory}
          </div>
        ) : activeTab === 'records' ? (
          <div className="mt-8 grid gap-5 md:grid-cols-2">
            {filteredItems.map((item) => (
              <Tilt3DCard
                key={item.id}
                maxTilt={6}
                className="flex h-full flex-col justify-between rounded-2xl border border-emerald-400/25 bg-emerald-950/70 p-5 shadow-[0_18px_40px_rgba(0,0,0,0.35)] backdrop-blur-2xl"
              >
                <div>
                  <div className="flex gap-4">
                    {item.thumbnail ? (
                      <img
                        src={item.thumbnail}
                        alt={item.disease_name}
                        className="h-20 w-20 shrink-0 rounded-xl border border-emerald-400/30 object-cover shadow"
                      />
                    ) : (
                      <div className="flex h-20 w-20 shrink-0 items-center justify-center rounded-xl bg-emerald-900 text-3xl">
                        🌿
                      </div>
                    )}

                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center justify-between gap-1">
                        <span className="text-xs font-bold uppercase tracking-wider text-lime-300">
                          {item.crop}
                        </span>
                        <span className="text-[11px] text-emerald-200/60">
                          {new Date(item.timestamp).toLocaleString()}
                        </span>
                      </div>

                      <h2 className="mt-1 truncate text-lg font-bold text-white">
                        {item.disease_name}
                      </h2>

                      <div className="mt-1.5 flex flex-wrap gap-2 text-xs font-semibold">
                        <span className="rounded-full border border-emerald-400/30 bg-emerald-900/70 px-2.5 py-0.5 text-lime-300">
                          {Number(item.confidence).toFixed(1)}%
                        </span>
                        {item.severity_level && (
                          <span className="rounded-full border border-amber-400/30 bg-amber-950/60 px-2.5 py-0.5 text-amber-200">
                            {t.severity}: {item.severity_level}
                          </span>
                        )}
                        {item.plot_tag && (
                          <span className="rounded-full border border-sky-400/30 bg-sky-950/60 px-2.5 py-0.5 font-mono text-sky-200">
                            🏷️ {item.plot_tag}
                          </span>
                        )}
                        {item.latitude != null && (
                          <span className="rounded-full border border-teal-400/30 bg-teal-950/60 px-2 py-0.5 font-mono text-[10px] text-teal-200">
                            📍 GPS
                          </span>
                        )}
                      </div>
                    </div>
                  </div>

                  {item.condition_summary && (
                    <p className="mt-3 rounded-lg border border-emerald-400/15 bg-emerald-900/40 p-3 text-xs leading-relaxed text-emerald-100/90">
                      {item.condition_summary}
                    </p>
                  )}

                  <div className="mt-4">
                    <div className="flex items-center justify-between gap-2">
                      <label className="block text-xs font-bold text-emerald-300/80">
                        {t.notesLabel}
                      </label>
                      <VoiceInputButton
                        label={t.voiceDictateNote}
                        onTranscript={(spoken) =>
                          handleNoteChange(
                            item,
                            item.notes ? `${item.notes} ${spoken}` : spoken
                          )
                        }
                        className="px-2 py-1 text-[10px]"
                      />
                    </div>
                    <textarea
                      rows={2}
                      value={item.notes || ''}
                      onChange={(e) => handleNoteChange(item, e.target.value)}
                      placeholder={t.notesPlaceholder}
                      className="mt-1 w-full rounded-lg border border-emerald-400/25 bg-emerald-900/50 p-2.5 text-xs text-white placeholder-emerald-200/45 focus:border-lime-400 focus:outline-none"
                    />
                  </div>
                </div>

                <div className="mt-3 flex items-center justify-between">
                  {item.plot_tag ? (
                    <button
                      type="button"
                      onClick={() =>
                        setQrTarget({ plotTag: item.plot_tag, crop: item.crop })
                      }
                      className="text-xs font-semibold text-sky-300 hover:underline"
                    >
                      🏷️ {t.qrGenerateBtn}
                    </button>
                  ) : (
                    <span />
                  )}
                  <button
                    type="button"
                    onClick={() => handleDelete(item)}
                    className="text-xs font-semibold text-rose-300 hover:underline"
                  >
                    {t.deleteItem}
                  </button>
                </div>
              </Tilt3DCard>
            ))}
          </div>
        ) : null}

        {qrTarget && (
          <PlotQrModal
            plotTag={qrTarget.plotTag}
            crop={qrTarget.crop}
            onClose={() => setQrTarget(null)}
          />
        )}
      </div>
    </div>
  )
}
