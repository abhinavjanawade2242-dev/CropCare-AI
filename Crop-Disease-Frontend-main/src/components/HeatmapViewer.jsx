import { useState } from 'react'
import { useLanguage } from '../context/LanguageContext'

export default function HeatmapViewer({ originalSrc, heatmapSrc }) {
  const { t } = useLanguage()
  const [mode, setMode] = useState('slider')
  const [sliderPos, setSliderPos] = useState(50)

  if (!heatmapSrc) return null

  const modes = [
    { id: 'slider', label: t.modeSlider },
    { id: 'side-by-side', label: t.modeSideBySide },
    { id: 'overlay', label: t.modeOverlay },
  ]

  return (
    <div className="mt-6 rounded-2xl border border-emerald-400/25 bg-emerald-950/60 p-5 shadow-inner print:border-gray-300 print:bg-gray-50">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-lg font-bold text-white print:text-gray-900">
            {t.heatmapTitle}
          </h3>
          <p className="text-xs text-emerald-200/75 print:text-gray-600">
            {t.heatmapSubtitle}
          </p>
        </div>

        <div className="no-print flex rounded-xl border border-emerald-400/20 bg-emerald-900/70 p-1">
          {modes.map((tab) => (
            <button
              key={tab.id}
              type="button"
              onClick={() => setMode(tab.id)}
              className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                mode === tab.id
                  ? 'bg-gradient-to-r from-emerald-400 to-lime-400 text-emerald-950 shadow-sm'
                  : 'text-emerald-100/80 hover:text-white'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      {mode === 'slider' && originalSrc && (
        <div>
          <div className="relative mx-auto aspect-square max-h-80 w-full max-w-sm overflow-hidden rounded-xl border border-emerald-400/30 bg-black shadow-lg">
            <img
              src={heatmapSrc}
              alt={t.labelGradcam}
              crossOrigin="anonymous"
              className="h-full w-full object-contain"
            />

            <img
              src={originalSrc}
              alt={t.labelOriginal}
              style={{ clipPath: `inset(0 ${100 - sliderPos}% 0 0)` }}
              className="pointer-events-none absolute inset-0 h-full w-full object-contain"
            />

            <div
              style={{ left: `${sliderPos}%` }}
              className="pointer-events-none absolute inset-y-0 w-0.5 bg-lime-300 shadow-[0_0_8px_#a3e635]"
            />

            <span className="pointer-events-none absolute bottom-2 left-2 rounded bg-black/70 px-2 py-0.5 text-[11px] font-semibold text-white">
              {t.labelOriginal}
            </span>
            <span className="pointer-events-none absolute bottom-2 right-2 rounded bg-black/70 px-2 py-0.5 text-[11px] font-semibold text-lime-300">
              {t.labelGradcam}
            </span>
          </div>

          <div className="no-print mx-auto mt-3 max-w-sm">
            <input
              type="range"
              min="0"
              max="100"
              value={sliderPos}
              onChange={(e) => setSliderPos(Number(e.target.value))}
              aria-label={t.modeSlider}
              className="w-full accent-lime-400"
            />
          </div>
        </div>
      )}

      {mode === 'side-by-side' && (
        <div className="grid gap-4 sm:grid-cols-2">
          <div className="rounded-xl border border-emerald-400/20 bg-emerald-900/50 p-2 shadow-sm print:bg-white">
            <img
              src={originalSrc}
              alt={t.labelOriginalLeaf}
              className="mx-auto max-h-64 w-full rounded-lg object-contain"
            />
            <p className="mt-2 text-center text-xs font-semibold text-emerald-100 print:text-gray-700">
              {t.labelOriginalLeaf}
            </p>
          </div>
          <div className="rounded-xl border border-emerald-400/20 bg-emerald-900/50 p-2 shadow-sm print:bg-white">
            <img
              src={heatmapSrc}
              alt={t.labelGradcamFocus}
              className="mx-auto max-h-64 w-full rounded-lg object-contain"
            />
            <p className="mt-2 text-center text-xs font-semibold text-lime-300 print:text-gray-700">
              {t.labelGradcamFocus}
            </p>
          </div>
        </div>
      )}

      {mode === 'overlay' && (
        <img
          src={heatmapSrc}
          alt={t.labelGradcamFocus}
          className="mx-auto max-h-80 rounded-xl border border-emerald-400/30 object-contain shadow-lg"
        />
      )}

      <div className="no-print mt-4 flex justify-end">
        <a
          href={heatmapSrc}
          download="gradcam-leaf-heatmap.png"
          className="rounded-lg border border-emerald-400/30 bg-emerald-900/70 px-3 py-1.5 text-xs font-semibold text-emerald-100 hover:bg-emerald-800"
        >
          ⬇️ {t.downloadHeatmap}
        </a>
      </div>
    </div>
  )
}
