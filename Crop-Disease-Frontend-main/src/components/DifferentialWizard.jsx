import { useMemo, useState } from 'react'
import { useLanguage } from '../context/LanguageContext'

function inferSymptomProfile(candidate) {
  const text = `${candidate?.class_key || ''} ${candidate?.disease_name || ''} ${candidate?.disease || ''}`.toLowerCase()
  if (text.includes('healthy')) return 'healthy'
  if (text.includes('mosaic') || text.includes('curl') || text.includes('virus') || text.includes('tungro') || text.includes('wilt')) {
    return 'viral_vector'
  }
  if (text.includes('bacterial') || text.includes('ooze') || text.includes('streaks')) {
    return 'bacterial'
  }
  if (text.includes('mite')) {
    return 'pest_mite'
  }
  return 'fungal'
}

export default function DifferentialWizard({ result }) {
  const { t } = useLanguage()
  const [answers, setAnswers] = useState({
    lesionEdge: '',
    powderyOrOoze: '',
    leafCurlOrMottling: '',
  })

  const top3 = useMemo(
    () => (Array.isArray(result?.top_predictions) ? result.top_predictions.slice(0, 3) : []),
    [result]
  )

  const shouldShow = useMemo(() => {
    if (!result || result.is_out_of_distribution || top3.length < 2) return false
    const p1 = Number(top3[0]?.confidence || result.confidence || 0)
    const p2 = Number(top3[1]?.confidence || 0)
    return p1 < 85 || p1 - p2 < 22
  }, [result, top3])

  const ranked = useMemo(() => {
    if (!shouldShow) return []
    const answeredCount = Object.values(answers).filter(Boolean).length
    return top3
      .map((item) => {
        const profile = inferSymptomProfile(item)
        let bonus = 0
        if (answers.lesionEdge === 'water_soaked' && profile === 'bacterial') bonus += 18
        if (answers.lesionEdge === 'ring_spot' && profile === 'fungal') bonus += 16
        if (answers.lesionEdge === 'clean_green' && profile === 'healthy') bonus += 18

        if (answers.powderyOrOoze === 'dust_mold' && profile === 'fungal') bonus += 18
        if (answers.powderyOrOoze === 'sticky_ooze' && profile === 'bacterial') bonus += 18
        if (answers.powderyOrOoze === 'webbing' && profile === 'pest_mite') bonus += 20

        if (answers.leafCurlOrMottling === 'yes_mosaic' && profile === 'viral_vector') bonus += 22
        if (answers.leafCurlOrMottling === 'no' && profile !== 'viral_vector') bonus += 6

        return {
          ...item,
          profile,
          adjustedScore: Math.min(99, Math.round(Number(item.confidence || 0) + bonus)),
          bonus,
        }
      })
      .sort((a, b) => (answeredCount > 0 ? b.adjustedScore - a.adjustedScore : b.confidence - a.confidence))
  }, [answers, shouldShow, top3])

  if (!shouldShow) return null

  const answeredAny = Boolean(
    answers.lesionEdge || answers.powderyOrOoze || answers.leafCurlOrMottling
  )

  return (
    <div className="mt-5 rounded-2xl border border-amber-400/35 bg-amber-950/30 p-4 text-emerald-50">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h4 className="text-sm font-extrabold text-amber-300">
            🩺 {t.diffWizardTitle}
          </h4>
          <p className="text-xs text-emerald-100/75">{t.diffWizardSubtitle}</p>
        </div>
        {answeredAny && (
          <button
            type="button"
            onClick={() =>
              setAnswers({ lesionEdge: '', powderyOrOoze: '', leafCurlOrMottling: '' })
            }
            className="rounded-lg border border-amber-400/30 px-2.5 py-1 text-[11px] font-bold text-amber-200 hover:bg-amber-900/40"
          >
            {t.cropRoiReset}
          </button>
        )}
      </div>

      <div className="grid gap-3 md:grid-cols-3">
        <div className="rounded-xl border border-emerald-500/25 bg-emerald-950/60 p-3">
          <p className="mb-2 text-xs font-bold text-emerald-200">{t.diffQ1Title}</p>
          <div className="flex flex-col gap-1.5 text-xs">
            {[
              { id: 'ring_spot', label: t.diffQ1OptSpot },
              { id: 'water_soaked', label: t.diffQ1OptWater },
              { id: 'clean_green', label: t.diffQ1OptClean },
            ].map((opt) => (
              <button
                key={opt.id}
                type="button"
                onClick={() => setAnswers((prev) => ({ ...prev, lesionEdge: opt.id }))}
                className={`rounded-lg border px-2.5 py-1.5 text-left font-semibold transition ${
                  answers.lesionEdge === opt.id
                    ? 'border-lime-400 bg-lime-400/20 text-lime-200'
                    : 'border-emerald-500/20 bg-emerald-900/40 text-emerald-100/80 hover:border-emerald-400/40'
                }`}
              >
                {opt.label}
              </button>
            ))}
          </div>
        </div>

        <div className="rounded-xl border border-emerald-500/25 bg-emerald-950/60 p-3">
          <p className="mb-2 text-xs font-bold text-emerald-200">{t.diffQ2Title}</p>
          <div className="flex flex-col gap-1.5 text-xs">
            {[
              { id: 'dust_mold', label: t.diffQ2OptMold },
              { id: 'sticky_ooze', label: t.diffQ2OptOoze },
              { id: 'webbing', label: t.diffQ2OptWeb },
            ].map((opt) => (
              <button
                key={opt.id}
                type="button"
                onClick={() => setAnswers((prev) => ({ ...prev, powderyOrOoze: opt.id }))}
                className={`rounded-lg border px-2.5 py-1.5 text-left font-semibold transition ${
                  answers.powderyOrOoze === opt.id
                    ? 'border-lime-400 bg-lime-400/20 text-lime-200'
                    : 'border-emerald-500/20 bg-emerald-900/40 text-emerald-100/80 hover:border-emerald-400/40'
                }`}
              >
                {opt.label}
              </button>
            ))}
          </div>
        </div>

        <div className="rounded-xl border border-emerald-500/25 bg-emerald-950/60 p-3">
          <p className="mb-2 text-xs font-bold text-emerald-200">{t.diffQ3Title}</p>
          <div className="flex flex-col gap-1.5 text-xs">
            {[
              { id: 'yes_mosaic', label: t.diffQ3OptYes },
              { id: 'no', label: t.diffQ3OptNo },
            ].map((opt) => (
              <button
                key={opt.id}
                type="button"
                onClick={() => setAnswers((prev) => ({ ...prev, leafCurlOrMottling: opt.id }))}
                className={`rounded-lg border px-2.5 py-1.5 text-left font-semibold transition ${
                  answers.leafCurlOrMottling === opt.id
                    ? 'border-lime-400 bg-lime-400/20 text-lime-200'
                    : 'border-emerald-500/20 bg-emerald-900/40 text-emerald-100/80 hover:border-emerald-400/40'
                }`}
              >
                {opt.label}
              </button>
            ))}
          </div>
        </div>
      </div>

      {answeredAny && ranked.length > 0 && (
        <div className="mt-3 rounded-xl border border-lime-400/35 bg-emerald-950/80 p-3">
          <p className="text-xs font-bold uppercase tracking-wider text-lime-300">
            {t.diffBestMatchLabel}
          </p>
          <div className="mt-1.5 flex flex-wrap items-center justify-between gap-2">
            <span className="text-sm font-extrabold text-white">
              {ranked[0].crop} — {ranked[0].disease_name}
            </span>
            <span className="rounded-full bg-lime-400/20 px-3 py-0.5 font-mono text-xs font-bold text-lime-300">
              AI {ranked[0].confidence}% {ranked[0].bonus > 0 ? `+ ${t.diffSymptomFit}` : ''}
            </span>
          </div>
        </div>
      )}
    </div>
  )
}
