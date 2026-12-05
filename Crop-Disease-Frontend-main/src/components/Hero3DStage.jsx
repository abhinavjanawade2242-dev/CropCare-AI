import { useEffect, useRef, useState } from 'react'
import { motion, useMotionValue, useSpring, useTransform } from 'framer-motion'
import { useLanguage } from '../context/LanguageContext'

function WireframeSphere3D({ boosted }) {
  const canvasRef = useRef(null)
  const boostedRef = useRef(boosted)

  useEffect(() => {
    boostedRef.current = boosted
  }, [boosted])

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const ctx = canvas.getContext('2d')
    let animId = 0

    const size = 360
    canvas.width = size
    canvas.height = size

    const numPts = 52
    const points = []
    const goldenAngle = Math.PI * (3 - Math.sqrt(5))
    for (let i = 0; i < numPts; i++) {
      const y = 1 - (i / (numPts - 1)) * 2
      const r = Math.sqrt(1 - y * y)
      const theta = goldenAngle * i
      points.push([Math.cos(theta) * r, y, Math.sin(theta) * r])
    }

    let angleY = 0
    let angleX = 0.35

    const render = () => {
      const speedMul = boostedRef.current ? 2.1 : 1.0
      angleY += 0.0085 * speedMul
      angleX += 0.0028 * speedMul
      ctx.clearRect(0, 0, size, size)

      const cosY = Math.cos(angleY)
      const sinY = Math.sin(angleY)
      const cosX = Math.cos(angleX)
      const sinX = Math.sin(angleX)

      const projected = points.map(([px, py, pz]) => {
        const x1 = px * cosY - pz * sinY
        const z1 = pz * cosY + px * sinY
        const y2 = py * cosX - z1 * sinX
        const z2 = z1 * cosX + py * sinX
        const scale = 2.65 / (3.2 - z2)
        return {
          x: size / 2 + x1 * 130 * scale,
          y: size / 2 + y2 * 130 * scale,
          z: z2,
        }
      })

      for (let i = 0; i < projected.length; i++) {
        for (let j = i + 1; j < projected.length; j++) {
          const dx = projected[i].x - projected[j].x
          const dy = projected[i].y - projected[j].y
          const dist = Math.hypot(dx, dy)
          if (dist < 68) {
            const avgZ = (projected[i].z + projected[j].z) / 2
            const alpha = Math.max(0.08, Math.min(0.55, (avgZ + 1) * 0.25))
            ctx.beginPath()
            ctx.moveTo(projected[i].x, projected[i].y)
            ctx.lineTo(projected[j].x, projected[j].y)
            // Alternate emerald & lime lattice edges
            ctx.strokeStyle =
              (i + j) % 2 === 0
                ? `rgba(52, 211, 153, ${alpha})`
                : `rgba(163, 230, 53, ${alpha})`
            ctx.lineWidth = 1.15
            ctx.stroke()
          }
        }
      }

      for (let i = 0; i < projected.length; i++) {
        const pt = projected[i]
        const alpha = Math.max(0.24, Math.min(0.95, (pt.z + 1) * 0.46))
        ctx.beginPath()
        ctx.arc(pt.x, pt.y, pt.z > 0 ? 2.7 : 1.5, 0, Math.PI * 2)
        ctx.fillStyle =
          i % 3 === 0
            ? `rgba(34, 211, 238, ${alpha})`
            : `rgba(163, 230, 53, ${alpha})`
        ctx.fill()
      }

      animId = requestAnimationFrame(render)
    }

    animId = requestAnimationFrame(render)
    return () => cancelAnimationFrame(animId)
  }, [])

  return (
    <canvas
      ref={canvasRef}
      className="pointer-events-none h-[330px] w-[330px] opacity-95 sm:h-[370px] sm:w-[370px]"
    />
  )
}

export default function Hero3DStage() {
  const { t } = useLanguage()
  const stageRef = useRef(null)
  const [hovered, setHovered] = useState(false)
  const [pulseCount, setPulseCount] = useState(0)

  const mouseX = useMotionValue(0.5)
  const mouseY = useMotionValue(0.5)

  const smoothX = useSpring(mouseX, { stiffness: 170, damping: 20 })
  const smoothY = useSpring(mouseY, { stiffness: 170, damping: 20 })

  const rotateY = useTransform(smoothX, [0, 1], [-18, 18])
  const rotateX = useTransform(smoothY, [0, 1], [18, -18])

  const handleMove = (e) => {
    const rect = stageRef.current?.getBoundingClientRect()
    if (!rect) return
    mouseX.set((e.clientX - rect.left) / rect.width)
    mouseY.set((e.clientY - rect.top) / rect.height)
  }

  const handleLeave = () => {
    setHovered(false)
    mouseX.set(0.5)
    mouseY.set(0.5)
  }

  return (
    <div
      ref={stageRef}
      onMouseEnter={() => setHovered(true)}
      onMouseMove={handleMove}
      onMouseLeave={handleLeave}
      onClick={() => setPulseCount((c) => c + 1)}
      style={{ perspective: 1300 }}
      className="relative mx-auto flex h-[390px] w-full max-w-[460px] cursor-pointer items-center justify-center select-none"
    >
      <motion.div
        style={{
          rotateX,
          rotateY,
          transformStyle: 'preserve-3d',
        }}
        animate={{ y: [0, -12, 0] }}
        transition={{
          y: { duration: 4.4, repeat: Infinity, ease: 'easeInOut' },
        }}
        className="relative flex h-84 w-84 items-center justify-center"
      >
        {/* Back 3D Rotating Wireframe Lattice */}
        <div
          style={{ transform: 'translateZ(-52px)' }}
          className="absolute inset-0 flex items-center justify-center"
        >
          <WireframeSphere3D boosted={hovered} />
        </div>

        {/* Dual Counter-Rotating 3D Orbital Rings (Emerald & Lime) */}
        <motion.div
          style={{ transform: 'translateZ(-18px) rotateX(68deg)' }}
          animate={{ rotateZ: [0, 360] }}
          transition={{ duration: 16, repeat: Infinity, ease: 'linear' }}
          className="pointer-events-none absolute h-[310px] w-[310px] rounded-full border-2 border-dashed border-emerald-400/45 shadow-[0_0_24px_rgba(16,185,129,0.25)]"
        />
        <motion.div
          style={{ transform: 'translateZ(-8px) rotateX(62deg) rotateY(22deg)' }}
          animate={{ rotateZ: [360, 0] }}
          transition={{ duration: 12, repeat: Infinity, ease: 'linear' }}
          className="pointer-events-none absolute h-[265px] w-[265px] rounded-full border border-lime-400/55 shadow-[0_0_20px_rgba(163,230,53,0.3)]"
        />

        {/* Volumetric Neon Aurora Aura */}
        <motion.div
          key={pulseCount}
          initial={{ scale: 0.9, opacity: 0.65 }}
          animate={{ scale: [1, 1.12, 1], opacity: [0.35, 0.55, 0.35] }}
          transition={{ duration: 3.6, repeat: Infinity, ease: 'easeInOut' }}
          style={{
            transform: 'translateZ(-28px)',
            background:
              'radial-gradient(circle, rgba(16,185,129,0.35) 0%, rgba(34,211,238,0.25) 55%, transparent 80%)',
          }}
          className="absolute inset-4 rounded-full blur-2xl"
        />

        {/* Core 3D Translucent Botanical Leaf Hologram Card */}
        <motion.div
          whileHover={{ scale: 1.04 }}
          transition={{ type: 'spring', stiffness: 260, damping: 18 }}
          style={{ transform: 'translateZ(30px)' }}
          className="shimmer-card relative flex h-64 w-64 flex-col items-center justify-center overflow-hidden rounded-3xl border border-emerald-400/40 bg-emerald-950/82 p-5 shadow-[0_25px_75px_rgba(2,18,12,0.75),0_0_40px_rgba(16,185,129,0.24)] backdrop-blur-2xl sm:h-72 sm:w-72"
        >
          <div
            className="pointer-events-none absolute inset-0 opacity-25"
            style={{
              backgroundImage:
                'radial-gradient(circle, #34d399 1px, transparent 1px)',
              backgroundSize: '18px 18px',
            }}
          />

          {/* Botanical Leaf Hologram + Grad-CAM Hotspots */}
          <motion.div
            animate={{ rotateY: hovered ? [0, 8, -8, 0] : [0, 4, -4, 0] }}
            transition={{ duration: 5.5, repeat: Infinity, ease: 'easeInOut' }}
            className="relative flex h-44 w-44 items-center justify-center"
          >
            <svg
              viewBox="0 0 200 200"
              className="h-full w-full drop-shadow-[0_0_26px_rgba(52,211,153,0.55)]"
            >
              <defs>
                <linearGradient id="leafHolo" x1="0%" y1="0%" x2="100%" y2="100%">
                  <stop offset="0%" stopColor="#a3e635" />
                  <stop offset="50%" stopColor="#10b981" />
                  <stop offset="100%" stopColor="#047857" />
                </linearGradient>
                <radialGradient id="heatSpot1" cx="50%" cy="50%" r="50%">
                  <stop offset="0%" stopColor="#ef4444" stopOpacity="0.95" />
                  <stop offset="55%" stopColor="#f59e0b" stopOpacity="0.7" />
                  <stop offset="100%" stopColor="#10b981" stopOpacity="0" />
                </radialGradient>
                <radialGradient id="heatSpot2" cx="50%" cy="50%" r="50%">
                  <stop offset="0%" stopColor="#22d3ee" stopOpacity="0.9" />
                  <stop offset="60%" stopColor="#34d399" stopOpacity="0.55" />
                  <stop offset="100%" stopColor="#047857" stopOpacity="0" />
                </radialGradient>
              </defs>

              <path
                d="M100 18 C148 36, 174 88, 160 138 C148 168, 120 182, 100 182 C80 182, 52 168, 40 138 C26 88, 52 36, 100 18 Z"
                fill="url(#leafHolo)"
              />
              <path
                d="M100 26 L100 188 M100 66 L136 52 M100 94 L146 78 M100 124 L142 110 M100 76 L64 60 M100 106 L54 90 M100 136 L60 120"
                stroke="#d1fae5"
                strokeWidth="3"
                strokeLinecap="round"
                fill="none"
                opacity="0.9"
              />

              <motion.circle
                cx="124"
                cy="95"
                r="26"
                fill="url(#heatSpot1)"
                animate={{ scale: [0.85, 1.22, 0.85], opacity: [0.75, 1, 0.75] }}
                transition={{ duration: 2.3, repeat: Infinity, ease: 'easeInOut' }}
              />
              <motion.circle
                cx="76"
                cy="126"
                r="22"
                fill="url(#heatSpot2)"
                animate={{ scale: [1.08, 0.82, 1.08], opacity: [0.65, 0.95, 0.65] }}
                transition={{ duration: 2.8, repeat: Infinity, ease: 'easeInOut' }}
              />
            </svg>

            {/* Laser Scan Beam (Cyan -> Lime) */}
            <motion.div
              animate={{ top: ['6%', '88%', '6%'] }}
              transition={{ duration: 2.6, repeat: Infinity, ease: 'easeInOut' }}
              className="pointer-events-none absolute inset-x-0 h-1 rounded-full bg-gradient-to-r from-transparent via-cyan-300 to-transparent shadow-[0_0_24px_6px_rgba(34,211,238,0.85)]"
            />
          </motion.div>

          <div className="relative mt-2 flex items-center gap-2 rounded-full border border-emerald-400/40 bg-emerald-900/90 px-3.5 py-1 text-[11px] font-bold tracking-wide text-lime-200 shadow">
            <span className="h-2 w-2 animate-ping rounded-full bg-lime-400" />
            <span>{t.stageScanStatus}</span>
          </div>
        </motion.div>

        {/* Floating 3D Satellite Chip 1 */}
        <motion.div
          style={{ transform: 'translateZ(72px)' }}
          animate={{ y: [0, -8, 0], rotateZ: [-1.5, 1.5, -1.5] }}
          transition={{ duration: 3.4, repeat: Infinity, ease: 'easeInOut' }}
          whileHover={{ scale: 1.08 }}
          className="absolute -left-7 top-4 rounded-2xl border border-emerald-400/45 bg-emerald-950/90 px-3.5 py-2 text-emerald-100 shadow-[0_14px_32px_rgba(0,0,0,0.45)] backdrop-blur-xl"
        >
          <p className="text-[10px] font-bold uppercase tracking-wider text-lime-300">
            ResNet-18
          </p>
          <p className="text-xs font-extrabold text-white">
            99.18% • {t.stageAccuracy}
          </p>
        </motion.div>

        {/* Floating 3D Satellite Chip 2 */}
        <motion.div
          style={{ transform: 'translateZ(88px)' }}
          animate={{ y: [0, 8, 0], rotateZ: [1.5, -1.5, 1.5] }}
          transition={{ duration: 3.9, repeat: Infinity, ease: 'easeInOut' }}
          whileHover={{ scale: 1.08 }}
          className="absolute -right-8 top-12 rounded-2xl border border-lime-300/60 bg-gradient-to-br from-emerald-400 via-lime-400 to-cyan-400 px-3.5 py-2 text-emerald-950 shadow-[0_14px_30px_rgba(16,185,129,0.4)]"
        >
          <p className="text-[10px] font-extrabold">XAI • Grad-CAM</p>
          <p className="text-xs font-extrabold">{t.stageExplainability}</p>
        </motion.div>

        {/* Floating 3D Satellite Chip 3 */}
        <motion.div
          style={{ transform: 'translateZ(64px)' }}
          animate={{ y: [0, -6, 0] }}
          transition={{ duration: 4.2, repeat: Infinity, ease: 'easeInOut' }}
          whileHover={{ scale: 1.08 }}
          className="absolute -bottom-3 -right-4 rounded-2xl border border-cyan-400/45 bg-emerald-900/90 px-3.5 py-2 text-white shadow-[0_14px_30px_rgba(0,0,0,0.45)] backdrop-blur-xl"
        >
          <p className="text-[10px] font-bold uppercase tracking-wider text-cyan-300">
            {t.stageLanguages}
          </p>
          <p className="text-xs font-extrabold">EN • ಕನ್ನಡ • हिन्दी</p>
        </motion.div>

        {/* Floating 3D Satellite Chip 4 (50 Leaf Classes) */}
        <motion.div
          style={{ transform: 'translateZ(56px)' }}
          animate={{ y: [0, 6, 0] }}
          transition={{ duration: 4.8, repeat: Infinity, ease: 'easeInOut' }}
          whileHover={{ scale: 1.08 }}
          className="absolute -bottom-2 -left-6 rounded-2xl border border-lime-400/45 bg-emerald-900/90 px-3.5 py-2 text-emerald-100 shadow-[0_14px_30px_rgba(0,0,0,0.45)] backdrop-blur-xl"
        >
          <p className="text-[10px] font-bold uppercase tracking-wider text-lime-300">
            Dual ONNX AI
          </p>
          <p className="text-xs font-extrabold text-white">50 Leaf Classes</p>
        </motion.div>
      </motion.div>
    </div>
  )
}
