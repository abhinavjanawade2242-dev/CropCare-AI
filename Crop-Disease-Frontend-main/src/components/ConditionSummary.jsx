import { useEffect, useState } from 'react'
import { useLanguage } from '../context/LanguageContext'

function getCauseBadgeStyle(cause = '') {
  const text = cause.toLowerCase()
  if (
    text.includes('healthy') ||
    text.includes('ಆರೋಗ್ಯಕರ') ||
    text.includes('स्वस्थ')
  ) {
    return 'bg-emerald-400/20 text-emerald-200 border-emerald-400/40 print:text-green-800 print:bg-green-100'
  }
  if (
    text.includes('bacterial') ||
    text.includes('ಬ್ಯಾಕ್ಟೀರಿಯಾ') ||
    text.includes('जीवाणु')
  ) {
    return 'bg-rose-500/20 text-rose-200 border-rose-400/40 print:text-rose-800 print:bg-rose-100'
  }
  if (
    text.includes('viral') ||
    text.includes('ವೈರಸ್') ||
    text.includes('विषाणु')
  ) {
    return 'bg-red-500/20 text-red-200 border-red-400/40 print:text-red-800 print:bg-red-100'
  }
  if (
    text.includes('pest') ||
    text.includes('ಕೀಟ') ||
    text.includes('कीट')
  ) {
    return 'bg-purple-500/20 text-purple-200 border-purple-400/40 print:text-purple-800 print:bg-purple-100'
  }
  return 'bg-amber-400/20 text-amber-200 border-amber-400/40 print:text-amber-800 print:bg-amber-100'
}

export default function ConditionSummary({ cause, summary, title }) {
  const { t, speechLang } = useLanguage()
  const [speaking, setSpeaking] = useState(false)
  const canSpeak = typeof window !== 'undefined' && 'speechSynthesis' in window

  useEffect(() => {
    return () => {
      if (canSpeak) {
        window.speechSynthesis.cancel()
      }
    }
  }, [canSpeak])

  if (!summary) return null

  const badgeStyle = getCauseBadgeStyle(cause)

  const toggleSpeech = () => {
    if (!canSpeak) return
    if (speaking) {
      window.speechSynthesis.cancel()
      setSpeaking(false)
      return
    }
    window.speechSynthesis.cancel()
    const utterance = new SpeechSynthesisUtterance(
      title ? `${title}. ${summary}` : summary
    )
    utterance.lang = speechLang
    utterance.onend = () => setSpeaking(false)
    utterance.onerror = () => setSpeaking(false)
    setSpeaking(true)
    window.speechSynthesis.speak(utterance)
  }

  return (
    <div className="mt-4 rounded-xl border border-emerald-400/25 bg-emerald-950/60 p-4 text-left shadow-inner print:border-gray-300 print:bg-white">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-xs font-bold uppercase tracking-wider text-emerald-300/90 print:text-gray-600">
          {t.inSimpleWords}
        </span>

        <div className="flex items-center gap-2">
          {cause && (
            <span
              className={`rounded-full border px-2.5 py-0.5 text-xs font-semibold ${badgeStyle}`}
            >
              {cause}
            </span>
          )}
          {canSpeak && (
            <button
              type="button"
              onClick={toggleSpeech}
              className="no-print rounded-full border border-emerald-400/30 bg-emerald-900/70 px-2.5 py-0.5 text-xs font-semibold text-emerald-100 hover:bg-emerald-800"
            >
              {speaking ? `⏹ ${t.stopListening}` : `🔊 ${t.listen}`}
            </button>
          )}
        </div>
      </div>
      <p className="mt-2 text-sm leading-relaxed text-emerald-50/95 print:text-gray-800">
        {summary}
      </p>
    </div>
  )
}
