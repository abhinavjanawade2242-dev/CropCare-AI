import { Suspense, lazy, useEffect, useState } from 'react'
import { AnimatePresence, MotionConfig, motion } from 'framer-motion'
import { BrowserRouter, Route, Routes, useLocation } from 'react-router-dom'
import Ambient3DBackground from './components/Ambient3DBackground'
import CustomCursor from './components/CustomCursor'
import ErrorBoundary from './components/ErrorBoundary'
import InstallAppModal from './components/InstallAppModal'
import MobileAppNav from './components/MobileAppNav'
import { FarmProvider } from './context/FarmContext'
import { LanguageProvider, useLanguage } from './context/LanguageContext'
import { PwaInstallProvider } from './context/PwaInstallContext'
import { VideoReelProvider } from './context/VideoReelContext'

const RELOAD_FLAG = 'cropcare_chunk_reloaded'

function lazyWithRetry(importer) {
  return lazy(async () => {
    try {
      const mod = await importer()
      try {
        sessionStorage.removeItem(RELOAD_FLAG)
      } catch {
        // Ignore storage errors
      }
      return mod
    } catch (err) {
      const msg = String(err?.message || err || '')
      const isChunkError =
        /dynamically imported module|Importing a module script failed|Loading chunk|Failed to fetch/i.test(
          msg
        )
      if (isChunkError && typeof window !== 'undefined') {
        let alreadyReloaded = false
        try {
          alreadyReloaded = sessionStorage.getItem(RELOAD_FLAG) === '1'
          if (!alreadyReloaded) {
            sessionStorage.setItem(RELOAD_FLAG, '1')
          }
        } catch {
          // Ignore storage errors
        }
        if (!alreadyReloaded) {
          window.location.reload()
          return new Promise(() => {})
        }
      }
      throw err
    }
  })
}

const Home = lazyWithRetry(() => import('./pages/Home'))
const Detect = lazyWithRetry(() => import('./pages/Detect'))
const Library = lazyWithRetry(() => import('./pages/Library'))
const History = lazyWithRetry(() => import('./pages/History'))
const Guide = lazyWithRetry(() => import('./pages/Guide'))
const Login = lazyWithRetry(() => import('./pages/Login'))
const Register = lazyWithRetry(() => import('./pages/Register'))
const AdminAgronomists = lazyWithRetry(() => import('./pages/AdminAgronomists'))
const NotFound = lazyWithRetry(() => import('./pages/NotFound'))

function OfflineStatusBanner() {
  const { t } = useLanguage()
  const [online, setOnline] = useState(
    typeof navigator !== 'undefined' ? navigator.onLine : true
  )

  useEffect(() => {
    const goOnline = () => setOnline(true)
    const goOffline = () => setOnline(false)
    window.addEventListener('online', goOnline)
    window.addEventListener('offline', goOffline)
    return () => {
      window.removeEventListener('online', goOnline)
      window.removeEventListener('offline', goOffline)
    }
  }, [])

  if (online) return null
  return (
    <div className="no-print sticky top-0 z-40 bg-amber-500 px-4 py-1.5 text-center text-xs font-extrabold text-emerald-950 shadow">
      ⚠️ {t.browserOfflineBanner}
    </div>
  )
}

function PageLoader() {
  return (
    <div className="flex min-h-screen items-center justify-center text-sm font-bold text-emerald-200">
      🌿 Loading CropCare AI...
    </div>
  )
}

function AnimatedRoutes() {
  const location = useLocation()
  return (
    <AnimatePresence mode="wait">
      <motion.div
        key={location.pathname}
        className="relative z-10 pb-24 md:pb-0"
        initial={{ opacity: 0, y: 12, scale: 0.99 }}
        animate={{ opacity: 1, y: 0, scale: 1 }}
        exit={{ opacity: 0, y: -8, scale: 0.99 }}
        transition={{ duration: 0.24, ease: 'easeOut' }}
      >
        <Suspense fallback={<PageLoader />}>
          <Routes location={location}>
            <Route path="/" element={<Home />} />
            <Route path="/detect" element={<Detect />} />
            <Route path="/library" element={<Library />} />
            <Route path="/history" element={<History />} />
            <Route path="/guide" element={<Guide />} />
            <Route path="/login" element={<Login />} />
            <Route path="/register" element={<Register />} />
            <Route path="/admin" element={<AdminAgronomists />} />
            <Route path="*" element={<NotFound />} />
          </Routes>
        </Suspense>
      </motion.div>
    </AnimatePresence>
  )
}

function App() {
  useEffect(() => {
    const onPreloadError = () => {
      try {
        if (sessionStorage.getItem(RELOAD_FLAG) !== '1') {
          sessionStorage.setItem(RELOAD_FLAG, '1')
          window.location.reload()
        }
      } catch {
        window.location.reload()
      }
    }
    window.addEventListener('vite:preloadError', onPreloadError)
    return () => window.removeEventListener('vite:preloadError', onPreloadError)
  }, [])

  return (
    <ErrorBoundary>
      <MotionConfig reducedMotion="user">
        <LanguageProvider>
          <FarmProvider>
            <PwaInstallProvider>
              <VideoReelProvider>
                <OfflineStatusBanner />
                <CustomCursor />
                <BrowserRouter>
                  <Ambient3DBackground />
                  <AnimatedRoutes />
                  <MobileAppNav />
                  <InstallAppModal />
                </BrowserRouter>
              </VideoReelProvider>
            </PwaInstallProvider>
          </FarmProvider>
        </LanguageProvider>
      </MotionConfig>
    </ErrorBoundary>
  )
}

export default App
