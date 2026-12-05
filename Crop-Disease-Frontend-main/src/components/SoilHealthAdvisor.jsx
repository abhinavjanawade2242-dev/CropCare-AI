import { useState } from 'react'
import { fetchSoilAdvisory } from '../api/client'
import { useLanguage } from '../context/LanguageContext'

const CROPS = [
  'Tomato',
  'Potato',
  'Rice (Paddy)',
  'Coconut',
  'Arecanut',
  'Corn (maize)',
  'Pepper, bell',
  'Grape',
  'Apple',
]

const LEVELS = ['low', 'medium', 'optimal', 'high']

export default function SoilHealthAdvisor() {
  const { lang, t } = useLanguage()
  const [crop, setCrop] = useState('Tomato')
  const [nLevel, setNLevel] = useState('medium')
  const [pLevel, setPLevel] = useState('optimal')
  const [kLevel, setKLevel] = useState('low')
  const [ph, setPh] = useState(6.2)
  const [advisory, setAdvisory] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const handleAnalyze = async (e) => {
    e.preventDefault()
    setLoading(true)
    setError('')
    try {
      const data = await fetchSoilAdvisory(
        {
          crop,
          n_level: nLevel,
          p_level: pLevel,
          k_level: kLevel,
          ph: Number(ph) || 6.5,
        },
        lang
      )
      setAdvisory(data)
    } catch (err) {
      setError(err.message || t.soilOfflineErr)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="glass-card rounded-2xl p-6 text-emerald-50">
      <div className="mb-4">
        <h3 className="text-xl font-extrabold text-lime-300">🧪 {t.soilTitle}</h3>
        <p className="mt-1 text-sm text-emerald-100/80">{t.soilSubtitle}</p>
      </div>

      <form onSubmit={handleAnalyze} className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
        <div>
          <label className="mb-1 block text-xs font-bold uppercase text-emerald-200/80">
            {t.soilCropLabel}
          </label>
          <select
            value={crop}
            onChange={(e) => setCrop(e.target.value)}
            className="w-full rounded-xl border border-emerald-400/30 bg-emerald-950 px-3 py-2 text-xs font-semibold text-white"
          >
            {CROPS.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
        </div>

        {[
          { label: 'Nitrogen (N)', val: nLevel, set: setNLevel },
          { label: 'Phosphorus (P)', val: pLevel, set: setPLevel },
          { label: 'Potassium (K)', val: kLevel, set: setKLevel },
        ].map((item) => (
          <div key={item.label}>
            <label className="mb-1 block text-xs font-bold uppercase text-emerald-200/80">
              {item.label}
            </label>
            <select
              value={item.val}
              onChange={(e) => item.set(e.target.value)}
              className="w-full rounded-xl border border-emerald-400/30 bg-emerald-950 px-3 py-2 text-xs font-semibold uppercase text-white"
            >
              {LEVELS.map((lvl) => (
                <option key={lvl} value={lvl}>
                  {lvl}
                </option>
              ))}
            </select>
          </div>
        ))}

        <div>
          <label className="mb-1 block text-xs font-bold uppercase text-emerald-200/80">
            Soil pH ({ph})
          </label>
          <input
            type="range"
            min="4.0"
            max="8.8"
            step="0.1"
            value={ph}
            onChange={(e) => setPh(Number(e.target.value))}
            className="mt-2 w-full accent-lime-400"
          />
        </div>

        <div className="sm:col-span-2 lg:col-span-5 flex justify-end">
          <button
            type="submit"
            disabled={loading}
            className="rounded-xl bg-gradient-to-r from-emerald-500 to-lime-400 px-5 py-2 text-xs font-extrabold text-emerald-950 shadow-lg hover:brightness-110 disabled:opacity-60"
          >
            {loading ? '...' : t.soilCalculateBtn}
          </button>
        </div>
      </form>

      {error && (
        <p className="mt-3 rounded-lg border border-red-400/40 bg-red-950/50 px-3 py-2 text-xs text-red-200">
          {error}
        </p>
      )}

      {advisory && (
        <div className="mt-4 space-y-3 rounded-xl border border-emerald-400/30 bg-emerald-950/75 p-4 text-xs">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="font-extrabold text-lime-300">
              {advisory.crop} · pH {advisory.ph}
            </span>
            <span className="rounded-full bg-emerald-800/80 px-2.5 py-0.5 font-mono font-bold uppercase text-emerald-100">
              N:{advisory.npk_status?.N} P:{advisory.npk_status?.P} K:{advisory.npk_status?.K}
            </span>
          </div>
          <ul className="list-disc space-y-1.5 pl-4 text-emerald-100/90">
            {(advisory.recommendations || []).map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
          {(advisory.disease_interaction_warnings || []).map((warn) => (
            <p
              key={warn}
              className="rounded-lg border border-amber-400/35 bg-amber-950/50 px-3 py-2 text-amber-200"
            >
              ⚠️ {warn}
            </p>
          ))}
        </div>
      )}
    </div>
  )
}
