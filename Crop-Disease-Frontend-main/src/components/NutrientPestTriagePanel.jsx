import { useState } from 'react'
import { postSymptomTriage } from '../api/client'
import { useLanguage } from '../context/LanguageContext'

export default function NutrientPestTriagePanel() {
  const { lang, t } = useLanguage()
  const [crop, setCrop] = useState('Rice (Paddy)')
  const [plantPart, setPlantPart] = useState('leaf')
  const [chlorosis, setChlorosis] = useState('interveinal')
  const [pestSign, setPestSign] = useState('none')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)

  const handleCheck = async (e) => {
    e.preventDefault()
    setLoading(true)
    try {
      const res = await postSymptomTriage(
        {
          crop,
          plant_part: plantPart,
          chlorosis_pattern: chlorosis,
          pest_sign: pestSign,
        },
        lang
      )
      setResult(res)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="glass-card rounded-2xl p-6 text-emerald-50">
      <div className="mb-4">
        <h3 className="text-xl font-extrabold text-cyan-300">🔍 {t.triageKeyTitle}</h3>
        <p className="mt-1 text-sm text-emerald-100/80">{t.triageKeySubtitle}</p>
      </div>

      <form onSubmit={handleCheck} className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div>
          <label className="mb-1 block text-xs font-bold uppercase text-emerald-200/80">
            {t.soilCropLabel}
          </label>
          <input
            type="text"
            value={crop}
            onChange={(e) => setCrop(e.target.value)}
            className="w-full rounded-xl border border-emerald-400/30 bg-emerald-950 px-3 py-2 text-xs text-white"
          />
        </div>
        <div>
          <label className="mb-1 block text-xs font-bold uppercase text-emerald-200/80">
            {t.triagePartLabel}
          </label>
          <select
            value={plantPart}
            onChange={(e) => setPlantPart(e.target.value)}
            className="w-full rounded-xl border border-emerald-400/30 bg-emerald-950 px-3 py-2 text-xs text-white"
          >
            <option value="leaf">Leaf</option>
            <option value="stem_trunk">Stem / Trunk</option>
            <option value="nut_fruit">Nut / Panicle / Fruit</option>
          </select>
        </div>
        <div>
          <label className="mb-1 block text-xs font-bold uppercase text-emerald-200/80">
            {t.triageColorLabel}
          </label>
          <select
            value={chlorosis}
            onChange={(e) => setChlorosis(e.target.value)}
            className="w-full rounded-xl border border-emerald-400/30 bg-emerald-950 px-3 py-2 text-xs text-white"
          >
            <option value="interveinal">Yellow Between Green Veins</option>
            <option value="uniform_lower">Uniform Pale Lower Leaves</option>
            <option value="marginal_scorch">Brown Scorched Leaf Edges</option>
            <option value="patchy_spots">Distinct Circular / Halo Spots</option>
          </select>
        </div>
        <div>
          <label className="mb-1 block text-xs font-bold uppercase text-emerald-200/80">
            {t.triagePestLabel}
          </label>
          <select
            value={pestSign}
            onChange={(e) => setPestSign(e.target.value)}
            className="w-full rounded-xl border border-emerald-400/30 bg-emerald-950 px-3 py-2 text-xs text-white"
          >
            <option value="none">No Insects Seen</option>
            <option value="webbing_stippling">Fine Webbing / Speckles (Mites)</option>
            <option value="honeydew_curling">Sticky Dew / Curl (Aphids/Whitefly)</option>
            <option value="holes_frass">Holes / Chewed Margin (Larvae)</option>
          </select>
        </div>

        <div className="sm:col-span-2 lg:col-span-4 flex justify-end">
          <button
            type="submit"
            disabled={loading}
            className="rounded-xl bg-gradient-to-r from-cyan-400 to-lime-400 px-5 py-2 text-xs font-extrabold text-emerald-950 shadow hover:brightness-110"
          >
            {loading ? '...' : t.triageAnalyzeBtn}
          </button>
        </div>
      </form>

      {result && (
        <div className="mt-4 space-y-2.5 rounded-xl border border-cyan-400/30 bg-emerald-950/75 p-4 text-xs">
          <p className="font-mono text-[11px] text-cyan-300">{result.disclaimer}</p>
          {(result.matches || []).map((m, idx) => (
            <div
              key={`${m.title}-${idx}`}
              className="rounded-lg border border-emerald-500/20 bg-emerald-900/45 p-3"
            >
              <span className="rounded bg-cyan-400/20 px-2 py-0.5 font-mono text-[10px] font-bold text-cyan-200">
                {m.category}
              </span>
              <h4 className="mt-1 font-extrabold text-white">{m.title}</h4>
              <p className="mt-1 text-emerald-100/90">{m.action}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
