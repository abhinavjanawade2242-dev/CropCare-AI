import { useMemo, useState } from 'react'
import { motion } from 'framer-motion'
import { useLanguage } from '../context/LanguageContext'
import DosageCalculator from './DosageCalculator'

const CHECKLIST_STORAGE_PREFIX = 'cropcare_checklist_v1_'

function loadCompletedSet(storageKey) {
  try {
    const raw = localStorage.getItem(storageKey)
    const parsed = raw ? JSON.parse(raw) : []
    return Array.isArray(parsed) ? parsed : []
  } catch {
    return []
  }
}

export default function TreatmentCard({ treatment, conditionKey = 'default' }) {
  const { t } = useLanguage()
  const storageKey = `${CHECKLIST_STORAGE_PREFIX}${conditionKey || 'default'}`
  const [completedIds, setCompletedIds] = useState(() => loadCompletedSet(storageKey))

  const totalSteps = useMemo(() => {
    if (!treatment) return 0
    return ['cultural', 'chemical', 'biological', 'prevention'].reduce(
      (sum, k) => sum + (treatment[k]?.length || 0),
      0
    )
  }, [treatment])

  if (!treatment) return null

  const toggleStep = (stepId) => {
    setCompletedIds((prev) => {
      const next = prev.includes(stepId)
        ? prev.filter((id) => id !== stepId)
        : [...prev, stepId]
      try {
        localStorage.setItem(storageKey, JSON.stringify(next))
      } catch {
        // ignore storage quota errors cleanly
      }
      return next
    })
  }

  const sections = [
    {
      key: 'cultural',
      title: t.culturalTitle,
      containerClass:
        'border-emerald-400/25 bg-emerald-900/45 print:bg-green-50 print:border-green-200',
      titleClass: 'text-emerald-300 print:text-green-800',
    },
    {
      key: 'chemical',
      title: t.chemicalTitle,
      containerClass:
        'border-amber-400/25 bg-amber-950/35 print:bg-yellow-50 print:border-yellow-200',
      titleClass: 'text-amber-300 print:text-yellow-800',
    },
    {
      key: 'biological',
      title: t.biologicalTitle,
      containerClass:
        'border-cyan-400/25 bg-cyan-950/35 print:bg-blue-50 print:border-blue-200',
      titleClass: 'text-cyan-300 print:text-blue-800',
    },
    {
      key: 'prevention',
      title: t.preventionTitle,
      containerClass:
        'border-purple-400/25 bg-purple-950/35 print:bg-purple-50 print:border-purple-200',
      titleClass: 'text-purple-300 print:text-purple-800',
    },
  ]

  const hasSprayGuidance =
    (treatment.chemical?.length || 0) > 0 || (treatment.biological?.length || 0) > 0

  return (
    <div className="mt-6">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-xl font-bold text-white print:text-gray-900">
          {t.treatmentTitle}
        </h3>
        {totalSteps > 0 && (
          <span className="no-print rounded-full border border-emerald-400/30 bg-emerald-900/60 px-3 py-1 font-mono text-xs font-bold text-lime-300">
            ✓ {completedIds.length}/{totalSteps} {t.checklistDoneCount}
          </span>
        )}
      </div>

      {sections.map((section, sectionIdx) => {
        const items = treatment[section.key]
        if (!items?.length) return null

        return (
          <motion.div
            key={section.key}
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: sectionIdx * 0.08 }}
            className={`mb-4 rounded-xl border p-5 ${section.containerClass}`}
          >
            <h4 className={`font-bold ${section.titleClass}`}>
              {section.title}
            </h4>
            <ul className="mt-2.5 space-y-2 text-sm text-emerald-50/90 print:text-gray-700">
              {items.map((item, idx) => {
                const stepId = `${section.key}-${idx}`
                const checked = completedIds.includes(stepId)
                return (
                  <li key={idx}>
                    <label className="flex cursor-pointer items-start gap-2.5">
                      <input
                        type="checkbox"
                        checked={checked}
                        onChange={() => toggleStep(stepId)}
                        className="no-print mt-1 h-4 w-4 shrink-0 accent-lime-400"
                      />
                      <span className={checked ? 'line-through opacity-60' : ''}>
                        {item}
                      </span>
                    </label>
                  </li>
                )
              })}
            </ul>
          </motion.div>
        )
      })}

      {/* Agronomic Source Citations & Last Reviewed Date */}
      {(treatment.sources?.length > 0 || treatment.last_reviewed) && (
        <div className="mt-4 rounded-xl border border-emerald-400/20 bg-emerald-950/55 p-4 text-xs text-emerald-200/80 print:border-gray-300 print:bg-gray-50 print:text-gray-700">
          {treatment.sources?.length > 0 && (
            <div>
              <span className="font-bold text-emerald-300 print:text-gray-900">
                📚 {t.sourcesTitle}:{' '}
              </span>
              <span>{treatment.sources.join(' • ')}</span>
            </div>
          )}
          {treatment.last_reviewed && (
            <div className="mt-1 font-mono text-[11px] text-emerald-300/70 print:text-gray-500">
              {t.lastReviewedLabel}: {treatment.last_reviewed}
            </div>
          )}
        </div>
      )}

      {hasSprayGuidance && (
        <>
          <div className="mt-4 rounded-xl border border-amber-400/25 bg-amber-950/35 p-4 text-left text-xs">
            <h4 className="font-extrabold text-amber-200">
              🧤 {t.ppeChecklistTitle}
            </h4>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-amber-100/85">
              <li>{t.guideSafetyTip1}</li>
              <li>{t.guideSafetyTip2}</li>
              <li>{t.guideSafetyTip3}</li>
            </ul>
          </div>
          <DosageCalculator treatment={treatment} />
        </>
      )}
    </div>
  )
}
