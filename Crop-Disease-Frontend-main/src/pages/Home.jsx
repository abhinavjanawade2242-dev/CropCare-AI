import { motion } from 'framer-motion'
import { useNavigate } from 'react-router-dom'
import CinematicPlantReel from '../components/CinematicPlantReel'
import Hero3DStage from '../components/Hero3DStage'
import Navbar from '../components/Navbar'
import Tilt3DCard from '../components/Tilt3DCard'
import { useLanguage } from '../context/LanguageContext'
import { usePwaInstall } from '../context/PwaInstallContext'
import { useVideoReel } from '../context/VideoReelContext'
import { LANGUAGES } from '../i18n/translations'

function Home() {
  const navigate = useNavigate()
  const { lang, setLang, t } = useLanguage()
  const { isStandalone, triggerInstall } = usePwaInstall()
  const { peekMode } = useVideoReel()

  const features = [
    { icon: '🧠', title: t.feat1Title, desc: t.feat1Desc },
    { icon: '🔥', title: t.feat2Title, desc: t.feat2Desc },
    { icon: '🗣️', title: t.feat3Title, desc: t.feat3Desc },
  ]

  return (
    <div className="min-h-screen px-4 pb-16 pt-2 text-emerald-50">
      <Navbar />

      {/* Landing Language Selector Banner */}
      <section
        className={`mx-auto mt-2 max-w-6xl px-2 transition-opacity duration-500 ${
          peekMode ? 'pointer-events-none opacity-0' : 'opacity-100'
        }`}
      >
        <motion.div
          initial={{ opacity: 0, y: -16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.45, type: 'spring', stiffness: 150 }}
          className="shimmer-card rounded-2xl border border-emerald-400/30 bg-emerald-950/60 p-5 shadow-[0_14px_40px_rgba(2,18,12,0.45),0_0_24px_rgba(16,185,129,0.12)] backdrop-blur-xl"
        >
          <div className="flex flex-col items-start justify-between gap-4 md:flex-row md:items-center">
            <div>
              <h2 className="text-base font-extrabold text-white">
                🌐 {t.chooseLanguageTitle}
              </h2>
              <p className="text-xs text-emerald-200/80">
                {t.chooseLanguageSubtitle}
              </p>
            </div>

            <div className="grid w-full grid-cols-3 gap-2.5 md:w-auto">
              {LANGUAGES.map((item) => {
                const active = lang === item.code
                return (
                  <motion.button
                    key={item.code}
                    type="button"
                    whileHover={{ y: -4, scale: 1.05 }}
                    whileTap={{ scale: 0.95 }}
                    onClick={() => setLang(item.code)}
                    aria-pressed={active}
                    className={`rounded-xl border-2 px-4 py-2.5 text-center transition ${
                      active
                        ? 'border-lime-300 bg-gradient-to-br from-emerald-400 via-lime-400 to-cyan-400 text-emerald-950 shadow-[0_0_26px_rgba(163,230,53,0.45)]'
                        : 'border-emerald-400/25 bg-emerald-900/65 text-emerald-100 hover:border-emerald-300/65 hover:bg-emerald-800/75'
                    }`}
                  >
                    <div className="text-sm font-extrabold">{item.nativeLabel}</div>
                    <div
                      className={`mt-0.5 text-[10px] ${
                        active ? 'font-semibold text-emerald-950' : 'text-emerald-200/75'
                      }`}
                    >
                      {item.sub}
                    </div>
                  </motion.button>
                )
              })}
            </div>
          </div>
        </motion.div>
      </section>

      {/* Hero with 3D Interactive Diagnostic Stage */}
      <main className="mx-auto max-w-6xl px-2 pt-8">
        <div
          className={`grid w-full items-center gap-10 transition-opacity duration-500 md:grid-cols-2 ${
            peekMode ? 'pointer-events-none opacity-0' : 'opacity-100'
          }`}
        >
          {/* Left Typography & 3D CTAs */}
          <motion.div
            initial={{ opacity: 0, x: -34 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.65, type: 'spring', stiffness: 120 }}
          >
            <motion.span
              animate={{ y: [0, -3, 0] }}
              transition={{ duration: 3.5, repeat: Infinity, ease: 'easeInOut' }}
              className="inline-flex items-center gap-2 rounded-full border border-emerald-400/40 bg-emerald-900/75 px-4 py-1.5 text-xs font-bold uppercase tracking-wider text-lime-300 shadow-[0_0_20px_rgba(16,185,129,0.2)] backdrop-blur"
            >
              <span className="h-2 w-2 animate-pulse rounded-full bg-lime-400" />
              {t.heroBadge}
            </motion.span>

            <h1 className="mt-5 text-4xl font-extrabold leading-tight tracking-tight text-white md:text-6xl">
              {t.heroTitle1}
              <span className="block bg-gradient-to-r from-emerald-300 via-lime-300 to-cyan-300 bg-clip-text text-transparent drop-shadow-[0_4px_24px_rgba(16,185,129,0.28)]">
                {t.heroTitle2}
              </span>
            </h1>

            <p className="mt-5 max-w-xl text-base leading-7 text-emerald-100/85 md:text-lg">
              {t.heroDesc}
            </p>

            <div className="mt-8 flex flex-wrap gap-4">
              <motion.button
                type="button"
                whileHover={{
                  y: -5,
                  scale: 1.06,
                  boxShadow: '0 0 40px rgba(52, 211, 153, 0.55)',
                }}
                whileTap={{ scale: 0.95 }}
                onClick={() => navigate('/detect')}
                className="shimmer-card rounded-2xl bg-gradient-to-r from-emerald-400 via-lime-400 to-cyan-400 px-8 py-4 text-lg font-extrabold text-emerald-950 shadow-[0_0_28px_rgba(163,230,53,0.42)]"
              >
                📷 {t.startDetection}
              </motion.button>

              <motion.button
                type="button"
                whileHover={{
                  y: -4,
                  scale: 1.04,
                  borderColor: 'rgba(52, 211, 153, 0.85)',
                }}
                whileTap={{ scale: 0.96 }}
                onClick={() => navigate('/library')}
                className="rounded-2xl border border-emerald-400/40 bg-emerald-900/70 px-7 py-4 text-lg font-bold text-emerald-100 backdrop-blur-xl transition hover:bg-emerald-800/80 hover:text-white"
              >
                {t.browseLibrary}
              </motion.button>

              {!isStandalone && (
                <motion.button
                  type="button"
                  whileHover={{ y: -4, scale: 1.04 }}
                  whileTap={{ scale: 0.96 }}
                  onClick={triggerInstall}
                  className="rounded-2xl border border-cyan-400/45 bg-cyan-950/70 px-6 py-4 text-base font-extrabold text-cyan-200 backdrop-blur-xl transition hover:bg-cyan-900/80 hover:text-white"
                >
                  📲 {t.installAppBtn}
                </motion.button>
              )}
            </div>
          </motion.div>

          {/* Right Interactive 3D Leaf Scanner Stage */}
          <motion.div
            initial={{ opacity: 0, scale: 0.84, rotateY: -16 }}
            animate={{ opacity: 1, scale: 1, rotateY: 0 }}
            transition={{ duration: 0.85, type: 'spring', stiffness: 100 }}
          >
            <Hero3DStage />
          </motion.div>
        </div>

        {/* Cinematic Launch Video Reel: Plant Canopy -> Zoom to Diseased Leaf -> AI Detection */}
        <CinematicPlantReel />

        {/* Bottom 3D Interactive Feature Trio */}
        <section
          className={`mt-14 grid gap-6 transition-opacity duration-500 md:grid-cols-3 ${
            peekMode ? 'pointer-events-none opacity-0' : 'opacity-100'
          }`}
        >
          {features.map((feat, idx) => (
            <motion.div
              key={idx}
              initial={{ opacity: 0, y: 26, rotateX: 8 }}
              animate={{ opacity: 1, y: 0, rotateX: 0 }}
              transition={{ delay: 0.18 + idx * 0.12, type: 'spring', stiffness: 130 }}
            >
              <Tilt3DCard className="h-full rounded-2xl border border-emerald-400/25 bg-emerald-950/60 p-6 shadow-[0_18px_40px_rgba(2,18,12,0.45)] backdrop-blur-xl">
                <motion.div
                  whileHover={{ rotate: [0, -10, 10, 0], scale: 1.15 }}
                  transition={{ duration: 0.45 }}
                  className="flex h-12 w-12 items-center justify-center rounded-2xl border border-emerald-400/35 bg-gradient-to-br from-emerald-800 to-emerald-950 text-2xl shadow-inner"
                >
                  {feat.icon}
                </motion.div>
                <h3 className="mt-4 text-lg font-extrabold text-white">
                  {feat.title}
                </h3>
                <p className="mt-2 text-sm leading-relaxed text-emerald-100/80">
                  {feat.desc}
                </p>
              </Tilt3DCard>
            </motion.div>
          ))}
        </section>
      </main>
    </div>
  )
}

export default Home
