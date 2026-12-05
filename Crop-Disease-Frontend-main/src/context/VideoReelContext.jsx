/* eslint-disable react-refresh/only-export-components */
import { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react'
import { VIDEO_CHAPTERS, VIDEO_DURATION_SEC } from '../utils/plantVideoRenderer'

const VideoReelContext = createContext(null)

/**
 * High-performance fullscreen background-video controller.
 * Keeps playback time in refs + listener subscriptions so 60fps canvas rendering
 * NEVER causes full-tree React re-renders on Home, Navbar, or Hero3DStage.
 */
export function VideoReelProvider({ children }) {
  const [playing, setPlaying] = useState(true)
  const [peekMode, setPeekMode] = useState(false)

  const playingRef = useRef(true)
  const elapsedRef = useRef(0)
  const listenersRef = useRef(new Set())

  useEffect(() => {
    playingRef.current = playing
  }, [playing])

  useEffect(() => {
    const id = setInterval(() => {
      if (!playingRef.current) return
      listenersRef.current.forEach((cb) => cb(elapsedRef.current))
    }, 180)
    return () => clearInterval(id)
  }, [])

  const advanceTime = useCallback((dt) => {
    if (playingRef.current) {
      elapsedRef.current = (elapsedRef.current + dt) % VIDEO_DURATION_SEC
    }
    return elapsedRef.current
  }, [])

  const togglePlaying = useCallback(() => {
    setPlaying((p) => !p)
  }, [])

  const seekTo = useCallback((sec) => {
    const clamped = ((sec % VIDEO_DURATION_SEC) + VIDEO_DURATION_SEC) % VIDEO_DURATION_SEC
    elapsedRef.current = clamped
    listenersRef.current.forEach((cb) => cb(clamped))
  }, [])

  const togglePeekMode = useCallback(() => {
    setPeekMode((v) => !v)
  }, [])

  const subscribeElapsed = useCallback((cb) => {
    listenersRef.current.add(cb)
    cb(elapsedRef.current)
    return () => {
      listenersRef.current.delete(cb)
    }
  }, [])

  return (
    <VideoReelContext.Provider
      value={{
        playing,
        peekMode,
        setPeekMode,
        togglePeekMode,
        togglePlaying,
        seekTo,
        advanceTime,
        subscribeElapsed,
      }}
    >
      {children}
    </VideoReelContext.Provider>
  )
}

export function useVideoReel() {
  const ctx = useContext(VideoReelContext)
  const [localPlaying, setLocalPlaying] = useState(true)
  const [localPeek, setLocalPeek] = useState(false)
  const fallbackRef = useRef(0)
  const fallbackPlayRef = useRef(true)

  if (ctx) return ctx

  return {
    playing: localPlaying,
    peekMode: localPeek,
    setPeekMode: setLocalPeek,
    togglePeekMode: () => setLocalPeek((v) => !v),
    togglePlaying: () => {
      fallbackPlayRef.current = !fallbackPlayRef.current
      setLocalPlaying(fallbackPlayRef.current)
    },
    seekTo: (sec) => {
      fallbackRef.current = ((sec % VIDEO_DURATION_SEC) + VIDEO_DURATION_SEC) % VIDEO_DURATION_SEC
    },
    advanceTime: (dt) => {
      if (fallbackPlayRef.current) {
        fallbackRef.current = (fallbackRef.current + dt) % VIDEO_DURATION_SEC
      }
      return fallbackRef.current
    },
    subscribeElapsed: () => () => {},
  }
}

export function useVideoHudState() {
  const ctx = useVideoReel()
  const [elapsedHud, setElapsedHud] = useState(0)

  useEffect(() => {
    return ctx.subscribeElapsed(setElapsedHud)
  }, [ctx])

  const activeChapter =
    VIDEO_CHAPTERS.find((c) => elapsedHud >= c.start && elapsedHud < c.end) || VIDEO_CHAPTERS[0]

  return {
    ...ctx,
    elapsedHud,
    activeChapter,
  }
}
