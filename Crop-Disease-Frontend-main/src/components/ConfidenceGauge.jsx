import { motion } from 'framer-motion'
import { useLanguage } from '../context/LanguageContext'

function getConfidenceTheme(score, t) {
  if (score >= 80) {
    return {
      bar: 'bg-gradient-to-r from-emerald-400 to-lime-400',
      text: 'text-lime-300 print:text-green-700',
      badge: 'bg-emerald-400/20 text-lime-200 border border-emerald-400/35 print:bg-green-100 print:text-green-800',
      label: t.highConfidence,
    }
  }
  if (score >= 60) {
    return {
      bar: 'bg-gradient-to-r from-amber-400 to-yellow-400',
      text: 'text-amber-300 print:text-amber-700',
      badge: 'bg-amber-400/20 text-amber-200 border border-amber-400/35 print:bg-amber-100 print:text-amber-800',
      label: t.moderateConfidence,
    }
  }
  return {
    bar: 'bg-gradient-to-r from-rose-500 to-red-400',
    text: 'text-rose-300 print:text-red-700',
    badge: 'bg-rose-500/20 text-rose-200 border border-rose-400/35 print:bg-red-100 print:text-red-800',
    label: t.lowConfidence,
  }
}

export default function ConfidenceGauge({ confidence, topPredictions = [] }) {
  const { t } = useLanguage()
  const numeric = Math.max(0, Math.min(100, Number(confidence) || 0))
  const theme = getConfidenceTheme(numeric, t)

  return (
    <div className="mt-5 rounded-xl border border-emerald-400/20 bg-emerald-950/60 p-5 shadow-inner print:border-gray-300 print:bg-white">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-sm font-semibold text-emerald-200/90 print:text-gray-600">
          {t.confidenceTitle}
        </span>
        <div className="flex items-center gap-2">
          <span
            className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${theme.badge}`}
          >
            {theme.label}
          </span>
          <span className={`text-xl font-extrabold ${theme.text}`}>
            {numeric.toFixed(2)}%
          </span>
        </div>
      </div>

      {/* Animated Progress Gauge */}
      <div className="mt-3 h-3.5 w-full overflow-hidden rounded-full bg-emerald-900/90 print:bg-gray-200">
        <motion.div
          initial={{ width: 0 }}
          animate={{ width: `${numeric}%` }}
          transition={{ duration: 0.75, ease: 'easeOut' }}
          className={`h-full rounded-full ${theme.bar}`}
        />
      </div>

      {/* Top-3 Differential Diagnosis */}
      {topPredictions.length > 1 && (
        <div className="mt-5 border-t border-emerald-400/15 pt-4 print:border-gray-200">
          <p className="mb-2.5 text-xs font-bold uppercase tracking-wider text-emerald-300/80 print:text-gray-500">
            {t.topCandidatesTitle}
          </p>
          <div className="space-y-2">
            {topPredictions.map((item, idx) => {
              const itemConf = Math.max(
                0,
                Math.min(100, Number(item.confidence) || 0)
              )
              return (
                <div key={item.class_key || idx} className="text-sm">
                  <div className="flex items-center justify-between text-emerald-100 print:text-gray-700">
                    <span className={idx === 0 ? 'font-bold text-white print:text-gray-900' : ''}>
                      {idx + 1}. {item.disease_name}
                    </span>
                    <span className="font-mono text-xs font-semibold text-emerald-200/85 print:text-gray-600">
                      {itemConf.toFixed(2)}%
                    </span>
                  </div>
                  <div className="mt-1 h-1.5 w-full overflow-hidden rounded-full bg-emerald-900/80 print:bg-gray-200">
                    <motion.div
                      initial={{ width: 0 }}
                      animate={{ width: `${itemConf}%` }}
                      transition={{ duration: 0.6, delay: idx * 0.1 }}
                      className={`h-full rounded-full ${
                        idx === 0 ? 'bg-lime-400' : 'bg-emerald-500/50'
                      }`}
                    />
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      )}
    </div>
  )
}
