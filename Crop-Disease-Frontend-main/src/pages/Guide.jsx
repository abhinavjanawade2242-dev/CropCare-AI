import { motion } from 'framer-motion'
import { Link } from 'react-router-dom'
import KrishiDirectoryPanel from '../components/KrishiDirectoryPanel'
import Navbar from '../components/Navbar'
import NutrientPestTriagePanel from '../components/NutrientPestTriagePanel'
import PageMotionBanner from '../components/PageMotionBanner'
import SoilHealthAdvisor from '../components/SoilHealthAdvisor'
import Tilt3DCard from '../components/Tilt3DCard'
import { useLanguage } from '../context/LanguageContext'

export default function Guide() {
  const { t } = useLanguage()

  const cards = [
    {
      icon: '📸',
      title: t.guidePhotoTitle,
      bullets: [t.guidePhotoTip1, t.guidePhotoTip2, t.guidePhotoTip3],
    },
    {
      icon: '🧠',
      title: t.guideModelTitle,
      bullets: [t.guideModelTip1, t.guideModelTip2, t.guideModelTip3],
    },
    {
      icon: '🧤',
      title: t.guideSafetyTitle,
      bullets: [t.guideSafetyTip1, t.guideSafetyTip2, t.guideSafetyTip3],
    },
  ]

  return (
    <div className="min-h-screen px-4 pb-14 pt-2 text-emerald-50">
      <Navbar />
      <div className="mx-auto max-w-5xl">
        <motion.div
          initial={{ opacity: 0, y: -14 }}
          animate={{ opacity: 1, y: 0 }}
          className="text-center"
        >
          <h1 className="text-3xl font-extrabold text-white md:text-4xl">
            📘 {t.guideTitle}
          </h1>
          <p className="mt-2 text-sm text-emerald-200/80">{t.guideSubtitle}</p>
        </motion.div>

        <PageMotionBanner variant="guide" compact />

        <div className="mt-8 grid gap-6 md:grid-cols-3">
          {cards.map((card, i) => (
            <Tilt3DCard
              key={i}
              maxTilt={6}
              className="rounded-2xl border border-emerald-400/25 bg-emerald-950/70 p-6 shadow-xl backdrop-blur-2xl"
            >
              <div className="flex h-12 w-12 items-center justify-center rounded-xl border border-emerald-400/30 bg-emerald-900/70 text-2xl">
                {card.icon}
              </div>
              <h2 className="mt-4 text-lg font-extrabold text-white">
                {card.title}
              </h2>
              <ul className="mt-3 list-disc space-y-2 pl-5 text-xs leading-relaxed text-emerald-100/85">
                {card.bullets.map((b, idx) => (
                  <li key={idx}>{b}</li>
                ))}
              </ul>
            </Tilt3DCard>
          ))}
        </div>

        <div className="mt-8 space-y-6">
          <NutrientPestTriagePanel />
          <SoilHealthAdvisor />
          <KrishiDirectoryPanel />
        </div>

        <div className="mt-8 rounded-2xl border border-emerald-400/25 bg-emerald-950/70 p-6 text-center backdrop-blur-2xl">
          <p className="text-sm text-emerald-100/85">{t.reportFooter}</p>
          <Link
            to="/detect"
            className="mt-4 inline-block rounded-xl bg-gradient-to-r from-emerald-400 to-lime-400 px-6 py-3 text-sm font-extrabold text-emerald-950"
          >
            📷 {t.startDetection}
          </Link>
        </div>
      </div>
    </div>
  )
}
