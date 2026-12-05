import { AnimatePresence, motion } from 'framer-motion'
import { useLanguage } from '../context/LanguageContext'
import { usePwaInstall } from '../context/PwaInstallContext'

export default function InstallAppModal() {
  const { t } = useLanguage()
  const { isIos, showInstallGuide, setShowInstallGuide } = usePwaInstall()

  return (
    <AnimatePresence>
      {showInstallGuide && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          className="no-print fixed inset-0 z-50 flex items-center justify-center bg-black/70 px-4 backdrop-blur-sm"
          onClick={() => setShowInstallGuide(false)}
        >
          <motion.div
            initial={{ opacity: 0, scale: 0.94, y: 12 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.94, y: 12 }}
            onClick={(e) => e.stopPropagation()}
            className="w-full max-w-md rounded-3xl border border-emerald-400/35 bg-emerald-950/95 p-6 text-emerald-50 shadow-2xl"
          >
            <div className="flex items-center gap-3">
              <img
                src="/logo-192.png"
                alt="CropCare AI App Icon"
                className="h-12 w-12 rounded-2xl border border-emerald-400/35 bg-[#02120c] p-1 object-contain"
              />
              <div>
                <h2 className="text-lg font-extrabold text-white">
                  {t.installModalTitle}
                </h2>
                <p className="text-xs text-emerald-200/80">
                  {t.installModalSubtitle}
                </p>
              </div>
            </div>

            <div className="mt-4 space-y-2.5 rounded-2xl border border-emerald-400/20 bg-emerald-900/50 p-4 text-xs leading-relaxed text-emerald-100">
              {isIos ? (
                <>
                  <p>1. {t.installIosStep1}</p>
                  <p>2. {t.installIosStep2}</p>
                  <p>3. {t.installIosStep3}</p>
                </>
              ) : (
                <>
                  <p>1. {t.installBrowserStep1}</p>
                  <p>2. {t.installBrowserStep2}</p>
                  <p>3. {t.installBrowserStep3}</p>
                </>
              )}
            </div>

            <button
              type="button"
              onClick={() => setShowInstallGuide(false)}
              className="mt-5 w-full rounded-xl bg-gradient-to-r from-emerald-400 via-lime-400 to-cyan-400 py-2.5 text-sm font-extrabold text-emerald-950 hover:brightness-110"
            >
              {t.installGotItBtn}
            </button>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  )
}
