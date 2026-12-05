import { useMemo } from 'react'
import { useLanguage } from '../context/LanguageContext'

const ALERT_COLORS = {
  high: { fill: '#fb7185', stroke: '#ffe4e6', label: 'High Alert' },
  moderate: { fill: '#fbbf24', stroke: '#fef3c7', label: 'Watch' },
  healthy: { fill: '#84cc16', stroke: '#ecfccb', label: 'Healthy' },
}

export default function OutbreakRadar({ radarData }) {
  const { t } = useLanguage()
  const clusters = useMemo(() => radarData?.clusters || [], [radarData])

  const plotted = useMemo(() => {
    if (!clusters.length) return []
    const lats = clusters.map((c) => c.lat)
    const lons = clusters.map((c) => c.lon)
    const minLat = Math.min(...lats)
    const maxLat = Math.max(...lats)
    const minLon = Math.min(...lons)
    const maxLon = Math.max(...lons)
    const latSpan = Math.max(0.04, maxLat - minLat)
    const lonSpan = Math.max(0.04, maxLon - minLon)

    return clusters.map((c, idx) => {
      // Map geo coordinates onto concentric radar canvas (28..232 in 260x260)
      const normX = clusters.length === 1 ? 0.5 : (c.lon - minLon) / lonSpan
      const normY = clusters.length === 1 ? 0.5 : 1 - (c.lat - minLat) / latSpan
      return {
        ...c,
        cx: 42 + normX * 176,
        cy: 42 + normY * 176,
        r: Math.min(20, 7 + c.total_scans * 2.5),
        key: `${c.lat}_${c.lon}_${idx}`,
      }
    })
  }, [clusters])

  if (!clusters.length) {
    return (
      <div className="mt-6 rounded-2xl border border-emerald-400/20 bg-emerald-950/65 p-10 text-center text-sm text-emerald-200/80">
        📡 {t.radarEmpty}
      </div>
    )
  }

  return (
    <div className="mt-6 grid gap-6 lg:grid-cols-12">
      {/* Bioluminescent Spatial Radar Scope */}
      <div className="flex flex-col items-center justify-center rounded-2xl border border-emerald-400/25 bg-emerald-950/75 p-5 shadow-xl lg:col-span-5">
        <p className="mb-2 text-xs font-bold uppercase tracking-wider text-lime-300">
          📡 {t.radarTitle} ({radarData.cluster_count} {t.radarClusterCount})
        </p>

        <svg
          viewBox="0 0 260 260"
          className="h-64 w-64 rounded-full border border-emerald-400/35 bg-emerald-950 shadow-[0_0_35px_rgba(16,185,129,0.22)]"
        >
          <circle cx="130" cy="130" r="115" fill="none" stroke="rgba(52,211,153,0.18)" />
          <circle cx="130" cy="130" r="80" fill="none" stroke="rgba(52,211,153,0.18)" />
          <circle cx="130" cy="130" r="45" fill="none" stroke="rgba(52,211,153,0.22)" />
          <line x1="130" y1="8" x2="130" y2="252" stroke="rgba(52,211,153,0.14)" />
          <line x1="8" y1="130" x2="252" y2="130" stroke="rgba(52,211,153,0.14)" />

          {plotted.map((p) => {
            const palette = ALERT_COLORS[p.alert_level] || ALERT_COLORS.moderate
            return (
              <g key={p.key}>
                <circle
                  cx={p.cx}
                  cy={p.cy}
                  r={p.r + 6}
                  fill={palette.fill}
                  opacity="0.2"
                />
                <circle
                  cx={p.cx}
                  cy={p.cy}
                  r={p.r}
                  fill={palette.fill}
                  stroke={palette.stroke}
                  strokeWidth="1.5"
                />
                <text
                  x={p.cx}
                  y={p.cy + 3}
                  textAnchor="middle"
                  fontSize="9"
                  fontWeight="bold"
                  fill="#022c22"
                >
                  {p.total_scans}
                </text>
              </g>
            )
          })}
        </svg>

        <div className="mt-3 flex gap-4 text-[11px] font-semibold">
          <span className="text-rose-300">● High Alert</span>
          <span className="text-amber-300">● Watch</span>
          <span className="text-lime-300">● Healthy</span>
        </div>
      </div>

      {/* Cluster Feed */}
      <div className="space-y-3 lg:col-span-7">
        {clusters.map((c, idx) => (
          <div
            key={idx}
            className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-emerald-400/20 bg-emerald-950/70 p-4"
          >
            <div>
              <div className="flex items-center gap-2">
                <span className="font-mono text-xs text-lime-300">
                  {c.lat.toFixed(2)}, {c.lon.toFixed(2)}
                </span>
                <span className="rounded-full border border-emerald-400/30 bg-emerald-900/60 px-2 py-0.5 text-[10px] font-bold text-emerald-100">
                  {c.crops.join(', ')}
                </span>
              </div>
              <p className="mt-1 font-bold text-white">{c.top_disease}</p>
            </div>

            <div className="text-right font-mono text-xs">
              <p className="font-bold text-emerald-100">
                {c.diseased_scans}/{c.total_scans} diseased
              </p>
              <p className="text-amber-300">Avg severity: {c.avg_severity}%</p>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
