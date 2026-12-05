import { useRef } from 'react'
import { motion, useMotionValue, useSpring, useTransform } from 'framer-motion'

export default function Tilt3DCard({
  children,
  className = '',
  maxTilt = 14,
  onClick,
}) {
  const ref = useRef(null)
  const mouseX = useMotionValue(0.5)
  const mouseY = useMotionValue(0.5)

  const smoothX = useSpring(mouseX, { stiffness: 240, damping: 22 })
  const smoothY = useSpring(mouseY, { stiffness: 240, damping: 22 })

  const rotateY = useTransform(smoothX, [0, 1], [-maxTilt, maxTilt])
  const rotateX = useTransform(smoothY, [0, 1], [maxTilt, -maxTilt])

  const glareBg = useTransform([smoothX, smoothY], ([x, y]) => {
    const px = Math.round(x * 100)
    const py = Math.round(y * 100)
    return `radial-gradient(circle at ${px}% ${py}%, rgba(52,211,153,0.24), rgba(34,211,238,0.12) 38%, transparent 68%)`
  })

  const handleMouseMove = (e) => {
    const rect = ref.current?.getBoundingClientRect()
    if (!rect) return
    mouseX.set((e.clientX - rect.left) / rect.width)
    mouseY.set((e.clientY - rect.top) / rect.height)
  }

  const handleMouseLeave = () => {
    mouseX.set(0.5)
    mouseY.set(0.5)
  }

  return (
    <div style={{ perspective: 1150 }}>
      <motion.div
        ref={ref}
        onMouseMove={handleMouseMove}
        onMouseLeave={handleMouseLeave}
        onClick={onClick}
        style={{
          rotateX,
          rotateY,
          transformStyle: 'preserve-3d',
        }}
        whileHover={{
          scale: 1.035,
          y: -6,
          boxShadow: '0 22px 48px rgba(2,18,12,0.55), 0 0 28px rgba(16,185,129,0.22)',
        }}
        whileTap={onClick ? { scale: 0.97 } : undefined}
        transition={{ type: 'spring', stiffness: 260, damping: 18 }}
        className={`shimmer-card relative ${className}`}
      >
        {/* Sky-Mist & Sprout Specular Glare */}
        <motion.div
          style={{ background: glareBg }}
          className="pointer-events-none absolute inset-0 rounded-[inherit] opacity-95"
        />
        <div style={{ transform: 'translateZ(26px)' }}>{children}</div>
      </motion.div>
    </div>
  )
}
