import { useEffect, useRef, useState } from 'react'
import { useLanguage } from '../context/LanguageContext'
import { LANGUAGES } from '../i18n/translations'

export default function VoiceInputButton({ onTranscript, label, className = '' }) {
  const { lang, t } = useLanguage()
  const [listening, setListening] = useState(false)
  const recognitionRef = useRef(null)

  const SpeechRecognition =
    typeof window !== 'undefined'
      ? window.SpeechRecognition || window.webkitSpeechRecognition
      : null

  useEffect(() => {
    return () => {
      if (recognitionRef.current) {
        try {
          recognitionRef.current.stop()
        } catch {
          // ignore
        }
      }
    }
  }, [])

  if (!SpeechRecognition) {
    return null
  }

  const toggleListen = () => {
    if (listening && recognitionRef.current) {
      recognitionRef.current.stop()
      setListening(false)
      return
    }

    const langObj = LANGUAGES.find((l) => l.code === lang)
    const rec = new SpeechRecognition()
    rec.lang = langObj?.speechLang || 'en-IN'
    rec.interimResults = false
    rec.maxAlternatives = 1

    rec.onresult = (event) => {
      const spoken = event.results?.[0]?.[0]?.transcript?.trim()
      if (spoken && onTranscript) {
        onTranscript(spoken)
      }
    }
    rec.onerror = () => setListening(false)
    rec.onend = () => setListening(false)

    recognitionRef.current = rec
    setListening(true)
    try {
      rec.start()
    } catch {
      setListening(false)
    }
  }

  return (
    <button
      type="button"
      onClick={toggleListen}
      className={`inline-flex items-center gap-1.5 rounded-xl border px-3 py-2 text-xs font-bold transition ${
        listening
          ? 'animate-pulse border-rose-400/60 bg-rose-500/25 text-rose-200'
          : 'border-emerald-400/35 bg-emerald-900/60 text-lime-300 hover:bg-emerald-800/70'
      } ${className}`}
    >
      <span>{listening ? '🔴' : '🎙️'}</span>
      <span>{listening ? t.voiceListening : label || t.voiceSearchBtn}</span>
    </button>
  )
}
