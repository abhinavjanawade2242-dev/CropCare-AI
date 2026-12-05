import { useEffect, useRef } from 'react'
import { useLocation } from 'react-router-dom'
import { useVideoReel } from '../context/VideoReelContext'
import { drawFullscreenPlantScene } from '../utils/plantVideoRenderer'

export default function Ambient3DBackground() {
  const canvasRef = useRef(null)
  const { pathname } = useLocation()
  const isHome = pathname === '/'
  const isHomeRef = useRef(isHome)
  const { advanceTime, peekMode } = useVideoReel()

  useEffect(() => {
    isHomeRef.current = isHome
  }, [isHome])

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return undefined
    const ctx = canvas.getContext('2d')
    if (!ctx) return undefined
    let animId = 0
    let viewW = window.innerWidth
    let viewH = window.innerHeight

    const resize = () => {
      const dpr = Math.min(window.devicePixelRatio || 1, 1.75)
      viewW = window.innerWidth
      viewH = window.innerHeight
      canvas.width = Math.floor(viewW * dpr)
      canvas.height = Math.floor(viewH * dpr)
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
    }
    resize()
    window.addEventListener('resize', resize)

    // Interactive camera parallax driven smoothly by pointer
    let targetCamX = 0
    let targetCamY = 0
    let camX = 0
    let camY = 0

    const onPointerMove = (e) => {
      targetCamX = (e.clientX / Math.max(1, window.innerWidth) - 0.5) * 2
      targetCamY = (e.clientY / Math.max(1, window.innerHeight) - 0.5) * 2
    }
    window.addEventListener('mousemove', onPointerMove, { passive: true })

    // Previous emerald-lime-cyan aurora palette RGB channels
    const sporePalette = [
      '16, 185, 129',
      '52, 211, 153',
      '163, 230, 53',
      '34, 211, 238',
      '45, 212, 191',
    ]

    const spores = Array.from({ length: 64 }, (_, i) => ({
      x: (((i * 173) % 1000) / 1000 - 0.5) * 2.4,
      y: (((i * 293) % 1000) / 1000 - 0.5) * 2.2,
      z: 0.16 + ((i * 71) % 1000) / 1000,
      size: 1.3 + (i % 3),
      hue: sporePalette[i % sporePalette.length],
    }))

    // Floating 3D tumbling botanical leaf petals in depth space
    const leaves = Array.from({ length: 16 }, (_, i) => ({
      x: (((i * 317) % 1000) / 1000 - 0.5) * 2.2,
      y: (((i * 461) % 1000) / 1000 - 0.5) * 2.0,
      z: 0.25 + ((i * 113) % 850) / 1000,
      rotY: (i * 0.7) % (Math.PI * 2),
      rotZ: (i * 0.4) % (Math.PI * 2),
      spinY: (i % 2 === 0 ? 1 : -1) * (0.011 + (i % 4) * 0.003),
      spinZ: (i % 3 === 0 ? 1 : -1) * 0.007,
      scale: 8 + (i % 5) * 2.4,
      hue: i % 4 === 0 ? '34, 211, 238' : i % 2 === 0 ? '163, 230, 53' : '16, 185, 129',
    }))

    let lastTs = performance.now()

    const render = (now) => {
      const dt = Math.min(0.08, Math.max(0, (now - lastTs) / 1000))
      lastTs = now
      const elapsed = advanceTime(dt)

      camX += (targetCamX - camX) * 0.045
      camY += (targetCamY - camY) * 0.045

      ctx.clearRect(0, 0, viewW, viewH)

      // Fullscreen 14s video sequence (vivid on launch '/', calm atmospheric canopy on inner pages)
      drawFullscreenPlantScene(ctx, viewW, viewH, elapsed, { subdued: !isHomeRef.current })

      const cx = viewW / 2 + camX * 42
      const cy = viewH / 2 + camY * 26

      // Depth-parallax floating ambient spores & windblown pollen
      for (const p of spores) {
        p.z -= 0.0021
        if (p.z <= 0.07) p.z = 1.18
        const sx = cx + ((p.x - camX * 0.14) / p.z) * (viewW * 0.44)
        const sy = cy + ((p.y - camY * 0.12) / p.z) * (viewH * 0.44)
        const r = Math.max(0.7, (p.size / p.z) * 0.88)
        const alpha = Math.min(0.65, (1.18 - p.z) * 0.5)

        if (sx >= -24 && sx <= viewW + 24 && sy >= -24 && sy <= viewH + 24) {
          ctx.beginPath()
          ctx.arc(sx, sy, r, 0, Math.PI * 2)
          ctx.fillStyle = `rgba(${p.hue}, ${alpha})`
          ctx.fill()
        }
      }

      // Spin 3D botanical leaf petals in foreground parallax
      for (const leaf of leaves) {
        leaf.z -= 0.0012
        leaf.y -= 0.0004
        leaf.rotY += leaf.spinY
        leaf.rotZ += leaf.spinZ
        if (leaf.z <= 0.14) leaf.z = 1.1
        if (leaf.y < -1.1) leaf.y = 1.05

        const sx = cx + ((leaf.x - camX * 0.18) / leaf.z) * (viewW * 0.42)
        const sy = cy + ((leaf.y - camY * 0.14) / leaf.z) * (viewH * 0.42)
        if (sx < -40 || sx > viewW + 40 || sy < -40 || sy > viewH + 40) continue

        const persp = Math.min(2.0, 0.72 / leaf.z)
        const foldX = Math.max(0.22, Math.abs(Math.cos(leaf.rotY)))
        const alpha = Math.min(0.3, (1.12 - leaf.z) * 0.28)

        ctx.save()
        ctx.translate(sx, sy)
        ctx.rotate(leaf.rotZ)
        ctx.scale(persp * foldX, persp)
        ctx.beginPath()
        ctx.moveTo(0, -leaf.scale)
        ctx.quadraticCurveTo(leaf.scale * 0.75, 0, 0, leaf.scale)
        ctx.quadraticCurveTo(-leaf.scale * 0.75, 0, 0, -leaf.scale)
        ctx.fillStyle = `rgba(${leaf.hue}, ${alpha})`
        ctx.fill()
        ctx.restore()
      }

      animId = requestAnimationFrame(render)
    }

    animId = requestAnimationFrame(render)
    return () => {
      cancelAnimationFrame(animId)
      window.removeEventListener('resize', resize)
      window.removeEventListener('mousemove', onPointerMove)
    }
  }, [advanceTime])

  const scrimGradient = isHome
    ? 'linear-gradient(90deg, rgba(2, 18, 12, 0.56) 0%, rgba(2, 18, 12, 0.22) 48%, rgba(2, 18, 12, 0.08) 100%), linear-gradient(180deg, rgba(2, 18, 12, 0.34) 0%, rgba(2, 18, 12, 0.08) 45%, rgba(2, 18, 12, 0.45) 100%)'
    : 'linear-gradient(180deg, rgba(2, 18, 12, 0.55) 0%, rgba(2, 26, 18, 0.62) 50%, rgba(2, 18, 12, 0.74) 100%)'

  return (
    <div
      className="no-print pointer-events-none fixed inset-0 z-0 overflow-hidden bg-[#02120c]"
      aria-hidden="true"
    >
      {/* Fullscreen Animated Plant-to-Leaf-to-AI Video Canvas */}
      <canvas ref={canvasRef} className="fixed inset-0 h-full w-full" />

      {/* Readability & Depth Vignette Scrim */}
      <div
        className="fixed inset-0 transition-opacity duration-500"
        style={{
          opacity: isHome && peekMode ? 0.14 : 1,
          background: scrimGradient,
        }}
      />
    </div>
  )
}
