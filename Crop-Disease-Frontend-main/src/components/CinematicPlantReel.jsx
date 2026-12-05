import { AnimatePresence, motion } from 'framer-motion'
import { Link } from 'react-router-dom'
import { useVideoHudState } from '../context/VideoReelContext'
import { VIDEO_CHAPTERS, VIDEO_DURATION_SEC } from '../utils/plantVideoRenderer'

export default function CinematicPlantReel() {
  const {
    playing,
    elapsedHud,
    activeChapter,
    peekMode,
    togglePeekMode,
    togglePlaying,
    seekTo,
  } = useVideoHudState()

  const showResultCard = elapsedHud >= 10.1

  return (
    <section className="mx-auto mt-10 max-w-6xl px-2">
      <motion.div
        initial={{ opacity: 0, y: 18 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true, amount: 0.15 }}
        transition={{ duration: 0.45, type: 'spring', stiffness: 120 }}
        className="rounded-3xl border border-emerald-400/35 bg-emerald-950/60 p-5 shadow-[0_24px_64px_rgba(2,18,12,0.52)] backdrop-blur-xl"
      >
        {/* Top Controls Row */}
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-emerald-400 via-lime-400 to-cyan-400 text-base text-emerald-950 shadow">
              🎬
            </span>
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <h2 className="text-sm font-extrabold text-white sm:text-base">
                  Live Fullscreen Background Sequence
                </h2>
                <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-400/45 bg-emerald-900/85 px-2.5 py-0.5 text-[11px] font-bold text-lime-300">
                  <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-lime-400" />
                  {activeChapter.icon} {activeChapter.label}
                </span>
              </div>
              <p className="text-[11px] text-emerald-200/75">
                Canopy → Single Leaf Zoom → Grad-CAM Scan → Live Diagnosis playing fullscreen behind the page.
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <span className="rounded-full border border-emerald-400/40 bg-emerald-900/85 px-3 py-1 font-mono text-[11px] font-bold text-emerald-100">
              00:{String(Math.floor(elapsedHud)).padStart(2, '0')} / 00:14
            </span>
            <button
              type="button"
              onClick={togglePeekMode}
              className={`rounded-xl border px-3 py-1.5 text-xs font-extrabold transition ${
                peekMode
                  ? 'border-lime-300 bg-gradient-to-r from-emerald-400 via-lime-400 to-cyan-400 text-emerald-950 shadow'
                  : 'border-emerald-400/40 bg-emerald-900/80 text-emerald-100 hover:bg-emerald-800'
              }`}
            >
              {peekMode ? '✨ Show UI' : '👁 Clear View'}
            </button>
            <button
              type="button"
              onClick={togglePlaying}
              className="rounded-xl border border-lime-400/45 bg-emerald-800/85 px-3.5 py-1.5 text-xs font-extrabold text-emerald-100 transition hover:bg-emerald-700"
            >
              {playing ? '⏸ Pause' : '▶ Play'}
            </button>
          </div>
        </div>

        {/* Stage 4 Interactive Website Detection Preview */}
        <AnimatePresence>
          {showResultCard && (
            <motion.div
              initial={{ opacity: 0, y: 12, scale: 0.98 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              exit={{ opacity: 0, y: 8, scale: 0.98 }}
              transition={{ type: 'spring', stiffness: 200, damping: 22 }}
              className="mt-4 flex flex-col justify-between gap-4 rounded-2xl border border-lime-400/40 bg-emerald-900/80 p-4 text-xs shadow-lg sm:flex-row sm:items-center"
            >
              <div className="space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="rounded-full bg-lime-400/20 px-2.5 py-0.5 text-[10px] font-extrabold text-lime-300">
                    ✓ CropCare AI Output
                  </span>
                  <span className="font-mono text-[11px] font-bold text-cyan-300">
                    96.4% Conf. • Grad-CAM Active
                  </span>
                </div>
                <h3 className="text-sm font-extrabold text-white sm:text-base">
                  Tomato — Early Blight (Moderate Severity • 24%)
                </h3>
                <p className="text-[11px] text-emerald-100/85">
                  Action: Prune lower infected leaves cleanly • Apply FRAC M03 (Mancozeb 75% WP @ 2 g/L)
                </p>
              </div>

              <Link
                to="/detect"
                className="shrink-0 rounded-xl bg-gradient-to-r from-emerald-400 via-lime-400 to-cyan-400 px-4 py-2.5 text-center text-xs font-extrabold text-emerald-950 shadow hover:brightness-110"
              >
                Open Live Disease Detector →
              </Link>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Interactive Chapter Scrub Bar */}
        <div className="mt-4 space-y-2.5">
          <div className="h-1.5 w-full overflow-hidden rounded-full bg-emerald-900">
            <div
              className="h-full rounded-full bg-gradient-to-r from-emerald-400 via-lime-400 to-cyan-400 transition-[width] duration-150"
              style={{ width: `${(elapsedHud / VIDEO_DURATION_SEC) * 100}%` }}
            />
          </div>

          <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
            {VIDEO_CHAPTERS.map((chap) => {
              const isActive = activeChapter.id === chap.id
              return (
                <button
                  key={chap.id}
                  type="button"
                  onClick={() => seekTo(chap.start + 0.15)}
                  className={`rounded-xl border px-3 py-2 text-left text-xs font-bold transition ${
                    isActive
                      ? 'border-lime-300/75 bg-gradient-to-r from-emerald-500/25 via-lime-400/20 to-cyan-500/25 text-white shadow'
                      : 'border-emerald-400/25 bg-emerald-900/60 text-emerald-100/75 hover:bg-emerald-800/65 hover:text-white'
                  }`}
                >
                  <span className="mr-1.5">{chap.icon}</span>
                  {chap.label}
                </button>
              )
            })}
          </div>
        </div>
      </motion.div>
    </section>
  )
}
