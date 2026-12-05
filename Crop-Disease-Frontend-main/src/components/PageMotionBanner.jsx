import { useEffect, useState } from 'react'
import { AnimatePresence, motion } from 'framer-motion'

const VARIANT_CONFIG = {
  detect: {
    badge: 'Live Detection Pipeline',
    title: 'Leaf Capture → ROI Crop → ONNX Inference → Grad-CAM',
    steps: [
      { icon: '📸', label: 'Frame Leaf', detail: 'Auto-orient EXIF & glare/blur check' },
      { icon: '✂️', label: 'Crop Lesion', detail: 'Isolate infected foliage area cleanly' },
      { icon: '🧠', label: 'Dual ResNet-18', detail: 'PlantVillage + Regional Leaf specialist' },
      { icon: '🔥', label: 'Grad-CAM XAI', detail: 'Highlights diseased zones + treatment plan' },
    ],
  },
  library: {
    badge: 'Animated Specimen Reel',
    title: 'Visual Pathology Key Across 50 Leaf Classes',
    steps: [
      { icon: '🍅', label: 'Early Blight', detail: 'Dark concentric bullseye rings & yellow halo' },
      { icon: '🌾', label: 'Paddy Blast', detail: 'Diamond/spindle gray lesions with brown rim' },
      { icon: '🥥', label: 'Gray Leaf Spot', detail: 'Sunken silver-gray oval patches on frond' },
      { icon: '🌿', label: 'Healthy Leaf', detail: 'Uniform chlorophyll tone & clean veins' },
    ],
  },
  history: {
    badge: 'Recovery & Geo Telemetry',
    title: 'Track Leaf Severity Recovery Across Sprays & Plots',
    steps: [
      { icon: '📉', label: 'Day 0: 42% Sev.', detail: 'Initial symptomatic leaf flagged in Plot-A' },
      { icon: '🧪', label: 'Day 3: FRAC Log', detail: 'Mode-of-action rotation prevents resistance' },
      { icon: '🌱', label: 'Day 7: 16% Sev.', detail: 'Spot check shows slowing lesion spread' },
      { icon: '✅', label: 'Day 14: 4% Healthy', detail: 'Canopy recovered & verified in timeline' },
    ],
  },
  guide: {
    badge: 'Field Best-Practice Reel',
    title: 'Clear Leaf Framing + Weather-Safe Spray & Soil NPK',
    steps: [
      { icon: '☀️', label: 'Diffused Light', detail: 'Avoid harsh glare or heavy shadow blur' },
      { icon: '🎯', label: 'Single Leaf Fill', detail: 'Center one symptomatic leaf at 15–25 cm' },
      { icon: '💨', label: 'Wind < 15 km/h', detail: 'Check weather spray window before application' },
      { icon: '🧤', label: 'PPE & NPK Balance', detail: 'Protect skin/pollinators & check soil pH' },
    ],
  },
}

export default function PageMotionBanner({ variant = 'detect', compact = false }) {
  const cfg = VARIANT_CONFIG[variant] || VARIANT_CONFIG.detect
  const [stepIdx, setStepIdx] = useState(0)

  useEffect(() => {
    const timer = setInterval(() => {
      setStepIdx((prev) => (prev + 1) % cfg.steps.length)
    }, 2400)
    return () => clearInterval(timer)
  }, [cfg.steps.length])

  const current = cfg.steps[stepIdx]

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.45 }}
      className={`no-print shimmer-card mx-auto ${
        compact ? 'mt-5' : 'mt-6'
      } overflow-hidden rounded-2xl border border-emerald-400/30 bg-emerald-950/75 p-4 shadow-[0_14px_38px_rgba(2,18,12,0.45),0_0_22px_rgba(16,185,129,0.12)] backdrop-blur-2xl`}
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-400/40 bg-emerald-900/85 px-2.5 py-0.5 text-[10px] font-extrabold uppercase tracking-wider text-lime-300">
            <span className="h-1.5 w-1.5 animate-ping rounded-full bg-lime-400" />
            {cfg.badge}
          </span>
          <span className="text-xs font-extrabold text-white">{cfg.title}</span>
        </div>

        {/* Live Animated Visual Preview Pill */}
        <AnimatePresence mode="wait">
          <motion.div
            key={`${variant}-${stepIdx}`}
            initial={{ opacity: 0, x: 16 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -16 }}
            transition={{ duration: 0.28 }}
            className="flex items-center gap-2 rounded-xl border border-lime-400/35 bg-emerald-900/80 px-3 py-1.5 text-xs"
          >
            <span className="text-base">{current.icon}</span>
            <div>
              <div className="font-extrabold text-emerald-50">{current.label}</div>
              <div className="text-[10px] text-lime-300">{current.detail}</div>
            </div>
          </motion.div>
        </AnimatePresence>
      </div>

      {/* 4-Step Animated Filmstrip */}
      <div className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-4">
        {cfg.steps.map((s, idx) => {
          const active = idx === stepIdx
          return (
            <button
              key={s.label}
              type="button"
              onClick={() => setStepIdx(idx)}
              className={`relative overflow-hidden rounded-xl border px-3 py-2 text-left text-xs transition ${
                active
                  ? 'border-lime-300/70 bg-gradient-to-br from-emerald-500/25 via-lime-400/15 to-cyan-500/20 text-white shadow-[0_0_18px_rgba(16,185,129,0.22)]'
                  : 'border-emerald-400/25 bg-emerald-900/55 text-emerald-100/75 hover:bg-emerald-800/65 hover:text-white'
              }`}
            >
              <div className="flex items-center gap-1.5 font-extrabold">
                <span>{s.icon}</span>
                <span>{s.label}</span>
              </div>
              <div className="mt-0.5 truncate text-[10px] opacity-80">{s.detail}</div>
              {active && (
                <motion.div
                  layoutId={`bannerBar-${variant}`}
                  className="mt-1.5 h-0.5 w-full rounded-full bg-gradient-to-r from-emerald-400 via-lime-400 to-cyan-400"
                />
              )}
            </button>
          )
        })}
      </div>
    </motion.div>
  )
}
