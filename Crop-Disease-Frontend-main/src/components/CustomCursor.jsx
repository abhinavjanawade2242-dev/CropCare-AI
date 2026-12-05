import { useEffect, useState } from 'react'
import { motion, useMotionValue, useSpring } from 'framer-motion'

export default function CustomCursor() {
  const [enabled, setEnabled] = useState(false)
  const [visible, setVisible] = useState(false)
  const [mode, setMode] = useState('default') // 'default' | 'pointer' | 'text'
  const [pressed, setPressed] = useState(false)

  const cursorX = useMotionValue(-100)
  const cursorY = useMotionValue(-100)

  const ringX = useSpring(cursorX, { stiffness: 320, damping: 26, mass: 0.5 })
  const ringY = useSpring(cursorY, { stiffness: 320, damping: 26, mass: 0.5 })

  const glowX = useSpring(cursorX, { stiffness: 115, damping: 24 })
  const glowY = useSpring(cursorY, { stiffness: 115, damping: 24 })

  useEffect(() => {
    const media = window.matchMedia('(pointer: fine)')
    const syncPointerType = () => setEnabled(media.matches)
    syncPointerType()
    media.addEventListener('change', syncPointerType)

    if (!media.matches) {
      return () => media.removeEventListener('change', syncPointerType)
    }

    const onMove = (e) => {
      cursorX.set(e.clientX)
      cursorY.set(e.clientY)
      setVisible(true)

      const target = e.target
      if (!(target instanceof Element)) {
        setMode('default')
        return
      }
      if (target.closest('input[type="text"], input[type="email"], input[type="password"], textarea')) {
        setMode('text')
      } else if (
        target.closest(
          'button, a, label, select, input[type="range"], [role="button"]'
        )
      ) {
        setMode('pointer')
      } else {
        setMode('default')
      }
    }

    const onLeave = () => setVisible(false)
    const onDown = () => setPressed(true)
    const onUp = () => setPressed(false)

    window.addEventListener('mousemove', onMove, { passive: true })
    document.addEventListener('mouseleave', onLeave)
    window.addEventListener('mousedown', onDown)
    window.addEventListener('mouseup', onUp)

    return () => {
      media.removeEventListener('change', syncPointerType)
      window.removeEventListener('mousemove', onMove)
      document.removeEventListener('mouseleave', onLeave)
      window.removeEventListener('mousedown', onDown)
      window.removeEventListener('mouseup', onUp)
    }
  }, [cursorX, cursorY])

  if (!enabled || !visible) return null

  const ringScale = pressed ? 0.78 : mode === 'pointer' ? 1.55 : 1

  return (
    <div className="no-print pointer-events-none fixed inset-0 z-[9999] overflow-hidden">
      {/* Ambient Sky & Canopy Glow Spotlight */}
      <motion.div
        style={{
          x: glowX,
          y: glowY,
          translateX: '-50%',
          translateY: '-50%',
          background: 'radial-gradient(circle, rgba(16,185,129,0.2), rgba(34,211,238,0.1), transparent 70%)',
        }}
        className="absolute h-60 w-60 rounded-full blur-2xl"
      />

      {mode === 'text' ? (
        <motion.div
          style={{
            x: cursorX,
            y: cursorY,
            translateX: '-50%',
            translateY: '-50%',
          }}
          className="absolute h-6 w-0.5 rounded-full bg-emerald-200 shadow-[0_0_12px_#34d399]"
        />
      ) : (
        <>
          <motion.div
            style={{
              x: ringX,
              y: ringY,
              translateX: '-50%',
              translateY: '-50%',
            }}
            animate={{
              scale: ringScale,
              rotate: mode === 'pointer' ? 45 : 0,
              borderColor:
                mode === 'pointer'
                  ? 'rgba(163, 230, 53, 0.95)'
                  : 'rgba(52, 211, 153, 0.72)',
              backgroundColor:
                mode === 'pointer'
                  ? 'rgba(34, 211, 238, 0.16)'
                  : 'rgba(16, 185, 129, 0.05)',
            }}
            transition={{ type: 'spring', stiffness: 360, damping: 24 }}
            className="absolute flex h-9 w-9 items-center justify-center rounded-full border-2 shadow-[0_0_18px_rgba(16,185,129,0.38)]"
          >
            <div className="h-3 w-3 rounded-sm border border-emerald-200/50" />
          </motion.div>

          <motion.div
            style={{
              x: cursorX,
              y: cursorY,
              translateX: '-50%',
              translateY: '-50%',
            }}
            animate={{
              scale: pressed ? 1.8 : mode === 'pointer' ? 0.65 : 1,
            }}
            className="absolute h-2 w-2 rounded-full bg-lime-400 shadow-[0_0_10px_#a3e635]"
          />
        </>
      )}
    </div>
  )
}
