import { useEffect, useState } from 'react'
import { fetchKrishiDirectory } from '../api/client'
import { useLanguage } from '../context/LanguageContext'

export default function KrishiDirectoryPanel() {
  const { t } = useLanguage()
  const [data, setData] = useState(null)
  const [locStatus, setLocStatus] = useState('')
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    let cancelled = false
    fetchKrishiDirectory()
      .then((res) => {
        if (!cancelled) setData(res)
      })
      .catch(() => {})
    return () => {
      cancelled = true
    }
  }, [])

  const handleSortByGps = () => {
    if (typeof navigator === 'undefined' || !navigator.geolocation) {
      setLocStatus(t.gpsUnavailable)
      return
    }
    setLoading(true)
    navigator.geolocation.getCurrentPosition(
      async (pos) => {
        try {
          const res = await fetchKrishiDirectory(
            pos.coords.latitude,
            pos.coords.longitude
          )
          setData(res)
          setLocStatus(
            `${pos.coords.latitude.toFixed(3)}, ${pos.coords.longitude.toFixed(3)}`
          )
        } finally {
          setLoading(false)
        }
      },
      () => {
        setLoading(false)
        setLocStatus(t.gpsPermissionDenied)
      },
      { timeout: 6000 }
    )
  }

  return (
    <div className="glass-card rounded-2xl p-6 text-emerald-50">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-xl font-extrabold text-lime-300">🏛️ {t.kvkDirTitle}</h3>
          <p className="mt-1 text-sm text-emerald-100/80">{t.kvkDirSubtitle}</p>
        </div>
        <button
          type="button"
          disabled={loading}
          onClick={handleSortByGps}
          className="rounded-xl border border-emerald-400/35 bg-emerald-900/70 px-4 py-2 text-xs font-extrabold text-lime-200 hover:bg-emerald-800"
        >
          📍 {loading ? '...' : t.kvkNearestBtn}
        </button>
      </div>

      {locStatus && (
        <p className="mb-3 font-mono text-xs text-lime-300">📍 {locStatus}</p>
      )}

      <div className="grid gap-3 md:grid-cols-2">
        {(data?.centers || []).map((c) => (
          <div
            key={c.name}
            className="rounded-xl border border-emerald-400/25 bg-emerald-950/75 p-4 text-xs"
          >
            <div className="flex items-start justify-between gap-2">
              <div>
                <h4 className="font-extrabold text-white">{c.name}</h4>
                <p className="text-emerald-200/75">{c.state}</p>
              </div>
              {c.distance_km != null && (
                <span className="rounded-full bg-lime-400/20 px-2.5 py-0.5 font-mono font-bold text-lime-300">
                  ~{c.distance_km} km
                </span>
              )}
            </div>
            <p className="mt-2 text-emerald-100/85">{c.focus}</p>
            <div className="mt-2 flex flex-wrap items-center justify-between gap-2 border-t border-emerald-500/20 pt-2">
              <a
                href="tel:18001801551"
                className="font-mono font-bold text-lime-300 hover:underline"
              >
                📞 Kisan 1800-180-1551
              </a>
              <a
                href={c.portal}
                target="_blank"
                rel="noopener noreferrer"
                className="text-[11px] font-bold text-cyan-300 hover:underline"
              >
                ↗ Portal
              </a>
            </div>
          </div>
        ))}
      </div>

      {(data?.official_portals || []).length > 0 && (
        <div className="mt-4 rounded-xl border border-amber-400/25 bg-amber-950/30 p-3">
          <p className="mb-2 text-xs font-extrabold uppercase tracking-wider text-amber-300">
            🌾 {t.kvkOfficialPortalsTitle}
          </p>
          <div className="flex flex-wrap gap-2">
            {data.official_portals.map((portal) => (
              <a
                key={portal.url}
                href={portal.url}
                target="_blank"
                rel="noopener noreferrer"
                className="rounded-lg border border-amber-400/35 bg-emerald-950/80 px-3 py-1.5 text-xs font-bold text-amber-200 hover:bg-amber-900/40"
              >
                ↗ {portal.name}
              </a>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
