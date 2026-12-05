import { useMemo } from 'react'
import { useLanguage } from '../context/LanguageContext'

export default function FieldZoneMap({ scans = [], activeFarm = 'Default Farm' }) {
  const { t } = useLanguage()

  const zoneStats = useMemo(() => {
    const groups = {}
    scans.forEach((s) => {
      const zone = (s.plot_tag || 'Unassigned Zone').trim() || 'Unassigned Zone'
      if (!groups[zone]) {
        groups[zone] = {
          zone,
          total: 0,
          diseased: 0,
          severitySum: 0,
          latSum: 0,
          lonSum: 0,
          gpsCount: 0,
        }
      }
      const g = groups[zone]
      g.total += 1
      const isHealthy = String(s.class_key || '').toLowerCase().includes('healthy')
      if (!isHealthy) g.diseased += 1
      g.severitySum += Number(s.severity_percent || 0)
      if (s.latitude != null && s.longitude != null) {
        g.latSum += Number(s.latitude)
        g.lonSum += Number(s.longitude)
        g.gpsCount += 1
      }
    })

    return Object.values(groups).map((g) => {
      const avgSev = g.total ? g.severitySum / g.total : 0
      const diseasedRatio = g.total ? (g.diseased / g.total) * 100 : 0
      const stressIndex = Math.round(avgSev * 0.6 + diseasedRatio * 0.4)
      const healthScore = Math.max(0, 100 - stressIndex)
      return {
        ...g,
        avgSev: Math.round(avgSev),
        stressIndex,
        healthScore,
        centerLat: g.gpsCount ? g.latSum / g.gpsCount : null,
        centerLon: g.gpsCount ? g.lonSum / g.gpsCount : null,
      }
    })
  }, [scans])

  const firstGpsZone = zoneStats.find((z) => z.centerLat != null && z.centerLon != null)
  const eoBrowserUrl = firstGpsZone
    ? `https://apps.sentinel-hub.com/eo-browser/?zoom=15&lat=${firstGpsZone.centerLat.toFixed(5)}&lng=${firstGpsZone.centerLon.toFixed(5)}&themeId=AGRICULTURE`
    : 'https://apps.sentinel-hub.com/eo-browser/?themeId=AGRICULTURE'

  const handleDownloadGeoJson = () => {
    const features = zoneStats.map((z, idx) => ({
      type: 'Feature',
      properties: {
        farm: activeFarm,
        zone: z.zone,
        scans: z.total,
        diseased_scans: z.diseased,
        empirical_canopy_health_score: z.healthScore,
        avg_lesion_severity_pct: z.avgSev,
      },
      geometry: {
        type: 'Point',
        coordinates:
          z.centerLon != null && z.centerLat != null
            ? [Number(z.centerLon.toFixed(5)), Number(z.centerLat.toFixed(5))]
            : [77.5946 + idx * 0.002, 12.9716 + idx * 0.002],
      },
    }))

    const fc = { type: 'FeatureCollection', features }
    const blob = new Blob([JSON.stringify(fc, null, 2)], {
      type: 'application/geo+json',
    })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `cropcare-${activeFarm.toLowerCase().replace(/[^a-z0-9]+/g, '-')}-zones.geojson`
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    setTimeout(() => URL.revokeObjectURL(url), 1000)
  }

  return (
    <div className="glass-card rounded-2xl p-6 text-emerald-50">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-xl font-extrabold text-lime-300">
            🛰️ {t.zoneMapTitle}
          </h3>
          <p className="mt-1 text-xs text-emerald-100/80">{t.zoneMapSubtitle}</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            disabled={zoneStats.length === 0}
            onClick={handleDownloadGeoJson}
            className="rounded-xl border border-emerald-400/35 bg-emerald-900/70 px-3.5 py-2 text-xs font-extrabold text-lime-200 hover:bg-emerald-800 disabled:opacity-50"
          >
            ⬇ GeoJSON
          </button>
          <a
            href={eoBrowserUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="rounded-xl bg-gradient-to-r from-cyan-400 to-lime-400 px-3.5 py-2 text-xs font-extrabold text-emerald-950 shadow hover:brightness-110"
          >
            ↗ Sentinel-Hub EO
          </a>
        </div>
      </div>

      {zoneStats.length === 0 ? (
        <p className="rounded-xl border border-emerald-500/20 bg-emerald-950/50 p-4 text-xs text-emerald-200/75">
          {t.zoneMapEmpty}
        </p>
      ) : (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {zoneStats.map((z) => {
            const barColor =
              z.healthScore >= 75
                ? 'from-emerald-400 to-lime-400'
                : z.healthScore >= 45
                ? 'from-amber-400 to-yellow-300'
                : 'from-red-500 to-orange-400'
            return (
              <div
                key={z.zone}
                className="rounded-xl border border-emerald-400/25 bg-emerald-950/75 p-4 text-xs"
              >
                <div className="flex items-center justify-between">
                  <span className="font-extrabold text-white">{z.zone}</span>
                  <span className="font-mono font-bold text-lime-300">
                    {z.healthScore}/100
                  </span>
                </div>
                <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-emerald-900">
                  <div
                    className={`h-full rounded-full bg-gradient-to-r ${barColor}`}
                    style={{ width: `${Math.max(8, z.healthScore)}%` }}
                  />
                </div>
                <div className="mt-2 flex items-center justify-between text-[11px] text-emerald-200/80">
                  <span>
                    {z.total} {t.zoneScansCount}
                  </span>
                  <span>
                    {t.zoneAvgSeverity}: {z.avgSev}%
                  </span>
                </div>
                {z.centerLat != null && (
                  <p className="mt-1 font-mono text-[10px] text-emerald-300/70">
                    GPS {z.centerLat.toFixed(4)}, {z.centerLon.toFixed(4)}
                  </p>
                )}
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}
