/* eslint-disable react-refresh/only-export-components */
import { createContext, useCallback, useContext, useEffect, useState } from 'react'

const PwaInstallContext = createContext({
  isStandalone: false,
  hasNativePrompt: false,
  isIos: false,
  showInstallGuide: false,
  setShowInstallGuide: () => {},
  triggerInstall: async () => {},
})

function detectStandalone() {
  if (typeof window === 'undefined') return false
  const mm = typeof window.matchMedia === 'function'
    ? window.matchMedia('(display-mode: standalone)')
    : null
  return Boolean(mm?.matches || window.navigator?.standalone === true)
}

function detectIos() {
  if (typeof navigator === 'undefined') return false
  return /iphone|ipad|ipod/i.test(navigator.userAgent || '')
}

export function PwaInstallProvider({ children }) {
  const [deferredPrompt, setDeferredPrompt] = useState(null)
  const [isStandalone, setIsStandalone] = useState(() => detectStandalone())
  const [showInstallGuide, setShowInstallGuide] = useState(false)
  const [isIos] = useState(() => detectIos())

  useEffect(() => {
    const onBeforeInstall = (e) => {
      e.preventDefault()
      setDeferredPrompt(e)
    }
    const onInstalled = () => {
      setDeferredPrompt(null)
      setIsStandalone(true)
      setShowInstallGuide(false)
    }

    const mm = typeof window.matchMedia === 'function'
      ? window.matchMedia('(display-mode: standalone)')
      : null
    const onModeChange = (e) => setIsStandalone(Boolean(e.matches || window.navigator?.standalone === true))

    window.addEventListener('beforeinstallprompt', onBeforeInstall)
    window.addEventListener('appinstalled', onInstalled)
    mm?.addEventListener?.('change', onModeChange)

    return () => {
      window.removeEventListener('beforeinstallprompt', onBeforeInstall)
      window.removeEventListener('appinstalled', onInstalled)
      mm?.removeEventListener?.('change', onModeChange)
    }
  }, [])

  const triggerInstall = useCallback(async () => {
    if (deferredPrompt && typeof deferredPrompt.prompt === 'function') {
      await deferredPrompt.prompt()
      try {
        const choice = await deferredPrompt.userChoice
        if (choice?.outcome === 'accepted') {
          setDeferredPrompt(null)
          setShowInstallGuide(false)
          return
        }
      } catch {
        // Ignore userChoice cancellation errors
      }
      setDeferredPrompt(null)
      return
    }
    setShowInstallGuide(true)
  }, [deferredPrompt])

  return (
    <PwaInstallContext.Provider
      value={{
        isStandalone,
        hasNativePrompt: Boolean(deferredPrompt),
        isIos,
        showInstallGuide,
        setShowInstallGuide,
        triggerInstall,
      }}
    >
      {children}
    </PwaInstallContext.Provider>
  )
}

export function usePwaInstall() {
  return useContext(PwaInstallContext)
}
