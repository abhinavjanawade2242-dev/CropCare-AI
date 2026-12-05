import { useEffect, useState } from 'react'
import QRCode from 'qrcode'
import { useLanguage } from '../context/LanguageContext'

export default function PlotQrModal({ plotTag, crop = '', onClose }) {
  const { t } = useLanguage()
  const [qrUrl, setQrUrl] = useState('')

  const targetUrl =
    typeof window !== 'undefined'
      ? `${window.location.origin}/detect?plot=${encodeURIComponent(plotTag)}${
          crop ? `&crop=${encodeURIComponent(crop)}` : ''
        }`
      : `/detect?plot=${encodeURIComponent(plotTag)}`

  useEffect(() => {
    let cancelled = false
    QRCode.toDataURL(targetUrl, {
      width: 220,
      margin: 2,
      color: { dark: '#022c22', light: '#ecfdf5' },
    })
      .then((url) => {
        if (!cancelled) setQrUrl(url)
      })
      .catch(() => {})
    return () => {
      cancelled = true
    }
  }, [targetUrl])

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm">
      <div className="w-full max-w-sm rounded-3xl border border-emerald-400/35 bg-emerald-950 p-6 text-center shadow-2xl">
        <h3 className="text-lg font-extrabold text-white">🏷️ {t.qrTitle}</h3>
        <p className="mt-1 font-mono text-xs font-bold text-lime-300">
          {plotTag} {crop ? `• ${crop}` : ''}
        </p>

        {qrUrl && (
          <img
            src={qrUrl}
            alt={`QR ${plotTag}`}
            className="mx-auto mt-4 rounded-2xl border-4 border-emerald-300/60 bg-white p-1.5 shadow-lg"
          />
        )}

        <p className="mt-3 text-xs text-emerald-200/80">{t.qrScanHint}</p>

        <div className="no-print mt-5 flex gap-2">
          <button
            type="button"
            onClick={() => window.print()}
            className="flex-1 rounded-xl bg-gradient-to-r from-emerald-400 to-lime-400 py-2.5 text-xs font-extrabold text-emerald-950"
          >
            🖨️ {t.qrPrintBtn}
          </button>
          <button
            type="button"
            onClick={onClose}
            className="flex-1 rounded-xl border border-emerald-400/30 bg-emerald-900/60 py-2.5 text-xs font-bold text-emerald-100"
          >
            {t.cancelBtn}
          </button>
        </div>
      </div>
    </div>
  )
}
