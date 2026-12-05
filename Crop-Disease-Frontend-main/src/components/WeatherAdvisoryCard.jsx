import { useEffect, useState } from 'react'
import { fetchWeatherAdvisory } from '../api/client'
import { useLanguage } from '../context/LanguageContext'

const BADGE_STYLES = {
  safe: 'border-emerald-400/40 bg-emerald-500/20 text-lime-300',
  caution: 'border-amber-400/40 bg-amber-500/20 text-amber-200',
  avoid: 'border-rose-400/45 bg-rose-500/20 text-rose-200',
  low: 'border-emerald-400/40 bg-emerald-500/15 text-emerald-200',
  moderate: 'border-amber-400/40 bg-amber-500/20 text-amber-200',
  high: 'border-rose-400/45 bg-rose-500/20 text-rose-200',
}

export default function WeatherAdvisoryCard({ classKey, initialLat, initialLon }) {
  const { lang, t } = useLanguage()
  const [coords, setCoords] = useState({
    lat: initialLat ?? 12.9716,
    lon: initialLon ?? 77.5946,
  })
  const [advisory, setAdvisory] = useState(null)
  const [loading, setLoading] = useState(false)
  const [simOpen, setSimOpen] = useState(false)
  const [manualRh, setManualRh] = useState(72)
  const [manualRain, setManualRain] = useState(20)

  const loadWeather = async (latVal, lonVal, manual = null) => {
    setLoading(true)
    try {
      const data = await fetchWeatherAdvisory({
        lat: latVal,
        lon: lonVal,
        classKey,
        lang,
        manual,
      })
      setAdvisory(data)
    } catch {
      setAdvisory(null)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (!classKey) return
    let cancelled = false
    fetchWeatherAdvisory({
      lat: coords.lat,
      lon: coords.lon,
      classKey,
      lang,
    })
      .then((data) => {
        if (!cancelled) setAdvisory(data)
      })
      .catch(() => {
        if (!cancelled) setAdvisory(null)
      })
    return () => {
      cancelled = true
    }
  }, [classKey, lang, coords.lat, coords.lon])

  const useBrowserGps = () => {
    if (!navigator.geolocation) return
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const lat = Math.round(pos.coords.latitude * 10000) / 10000
        const lon = Math.round(pos.coords.longitude * 10000) / 10000
        setCoords({ lat, lon })
        loadWeather(lat, lon)
      },
      () => {
        loadWeather(coords.lat, coords.lon)
      },
      { timeout: 6000 }
    )
  }

  const applyManualSim = () => {
    loadWeather(coords.lat, coords.lon, {
      tempC: 25,
      humidity: manualRh,
      rainProb: manualRain,
      windKmh: manualRain > 50 ? 18 : 7,
    })
  }

  const sprayLabelMap = {
    safe: t.spraySafe,
    caution: t.sprayCaution,
    avoid: t.sprayAvoid,
  }
  const riskLabelMap = {
    low: t.outbreakLow,
    moderate: t.outbreakModerate,
    high: t.outbreakHigh,
  }

  return (
    <div className="no-print mt-5 rounded-2xl border border-sky-400/25 bg-sky-950/35 p-4 text-left">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h4 className="text-sm font-extrabold text-sky-200">
          🌦️ {t.weatherTitle}
        </h4>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={useBrowserGps}
            className="rounded-lg border border-sky-400/35 bg-sky-900/60 px-2.5 py-1 text-[11px] font-bold text-sky-100 hover:bg-sky-800/70"
          >
            📍 {t.weatherUseGps}
          </button>
          <button
            type="button"
            onClick={() => setSimOpen((v) => !v)}
            className="rounded-lg border border-sky-400/25 bg-emerald-950/70 px-2.5 py-1 text-[11px] font-semibold text-sky-200/80 hover:text-white"
          >
            🎛️
          </button>
        </div>
      </div>

      {simOpen && (
        <div className="mt-3 grid gap-2 rounded-xl border border-sky-400/20 bg-emerald-950/60 p-3 text-xs sm:grid-cols-3">
          <label className="text-sky-100">
            RH: {manualRh}%
            <input
              type="range"
              min="30"
              max="98"
              value={manualRh}
              onChange={(e) => setManualRh(Number(e.target.value))}
              className="mt-1 w-full accent-sky-400"
            />
          </label>
          <label className="text-sky-100">
            Rain Chance: {manualRain}%
            <input
              type="range"
              min="0"
              max="100"
              value={manualRain}
              onChange={(e) => setManualRain(Number(e.target.value))}
              className="mt-1 w-full accent-sky-400"
            />
          </label>
          <button
            type="button"
            onClick={applyManualSim}
            className="self-center rounded-lg bg-sky-400 px-3 py-1.5 font-bold text-emerald-950 hover:bg-sky-300"
          >
            Simulate Conditions
          </button>
        </div>
      )}

      {loading ? (
        <p className="mt-3 text-xs text-sky-200/80">{t.weatherLoading}</p>
      ) : advisory ? (
        <div className="mt-3 space-y-3">
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <span
              className={`rounded-full border px-3 py-1 font-bold ${
                BADGE_STYLES[advisory.spray_window] || BADGE_STYLES.caution
              }`}
            >
              {sprayLabelMap[advisory.spray_window] || advisory.spray_window}
            </span>
            <span
              className={`rounded-full border px-3 py-1 font-bold ${
                BADGE_STYLES[advisory.outbreak_risk] || BADGE_STYLES.moderate
              }`}
            >
              {riskLabelMap[advisory.outbreak_risk] || advisory.outbreak_risk}
            </span>
            <span className="font-mono text-[11px] text-sky-200/75">
              {advisory.current.temp_c}°C • {advisory.current.humidity_percent}% RH •{' '}
              {advisory.current.rain_prob_6h}% rain • {advisory.current.wind_kmh} km/h
            </span>
          </div>

          <p className="text-xs leading-relaxed text-emerald-50/90">
            {advisory.spray_message}
          </p>
          <p className="text-xs leading-relaxed text-sky-100/80">
            {advisory.risk_message}
          </p>
        </div>
      ) : null}
    </div>
  )
}
