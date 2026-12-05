export const VIDEO_DURATION_SEC = 14.0

export const VIDEO_CHAPTERS = [
  { id: 0, start: 0.0, end: 3.5, label: '1. Plant Canopy', icon: '🌿' },
  { id: 1, start: 3.5, end: 6.8, label: '2. Leaf Zoom', icon: '🔎' },
  { id: 2, start: 6.8, end: 10.2, label: '3. AI & Grad-CAM', icon: '🔥' },
  { id: 3, start: 10.2, end: 14.0, label: '4. Live Result', icon: '✅' },
]

function smoothstep(edge0, edge1, x) {
  const t = Math.max(0, Math.min(1, (x - edge0) / (edge1 - edge0)))
  return t * t * (3 - 2 * t)
}

/**
 * Draws the fullscreen animated plant canopy sequence in the deep-emerald,
 * lime, and cyan-teal aurora palette (`#02120c` -> `#064e3b` -> `#10b981` -> `#22d3ee`).
 */
export function drawFullscreenPlantScene(ctx, w, h, elapsed, { subdued = false } = {}) {
  if (!ctx || w <= 0 || h <= 0) return

  const unit = Math.min(w, h)
  const isWide = w >= h

  // 1. Deep nocturnal emerald aurora backdrop (#02120c -> #032217 -> #042f20)
  const bg = ctx.createLinearGradient(0, 0, w * 0.25, h)
  bg.addColorStop(0, '#02120c')
  bg.addColorStop(0.32, '#032318')
  bg.addColorStop(0.68, '#021c13')
  bg.addColorStop(1, '#010d08')
  ctx.fillStyle = bg
  ctx.fillRect(0, 0, w, h)

  // Soft emerald-cyan aurora glow in upper right
  const sunX = w * (isWide ? 0.68 : 0.6)
  const sunY = h * 0.22
  const sunGlow = ctx.createRadialGradient(sunX, sunY, unit * 0.04, sunX, sunY, Math.max(w, h) * 0.65)
  sunGlow.addColorStop(0, subdued ? 'rgba(34, 211, 238, 0.14)' : 'rgba(34, 211, 238, 0.32)')
  sunGlow.addColorStop(0.4, subdued ? 'rgba(16, 185, 129, 0.12)' : 'rgba(16, 185, 129, 0.26)')
  sunGlow.addColorStop(0.75, 'rgba(6, 78, 59, 0.14)')
  sunGlow.addColorStop(1, 'rgba(2, 18, 12, 0)')
  ctx.fillStyle = sunGlow
  ctx.fillRect(0, 0, w, h)

  // Volumetric cyan/emerald light shafts
  ctx.save()
  const beamAlpha = subdued ? 0.025 : 0.05
  for (let b = 0; b < 3; b++) {
    const bx0 = w * (0.48 + b * 0.16)
    const drift = Math.sin(elapsed * 0.6 + b) * (w * 0.02)
    const beamGrad = ctx.createLinearGradient(bx0, 0, bx0 - w * 0.2, h * 0.85)
    beamGrad.addColorStop(0, `rgba(52, 211, 153, ${beamAlpha})`)
    beamGrad.addColorStop(1, 'rgba(34, 211, 238, 0)')
    ctx.fillStyle = beamGrad
    ctx.beginPath()
    ctx.moveTo(bx0 + drift, 0)
    ctx.lineTo(bx0 + w * 0.11 + drift, 0)
    ctx.lineTo(bx0 - w * 0.14 + drift, h)
    ctx.lineTo(bx0 - w * 0.3 + drift, h)
    ctx.closePath()
    ctx.fill()
  }
  ctx.restore()

  // 2. Smooth Dolly Zoom Timeline (Scene 1 wide canopy -> Scene 2 macro single diseased leaf -> seamless return)
  const zoomIn = smoothstep(3.2, 6.5, elapsed)
  const zoomReset = smoothstep(13.2, 14.0, elapsed)
  const zoomProgress = zoomIn * (1 - zoomReset)

  const maxScale = isWide ? 2.15 : 1.95
  const scale = 1 + zoomProgress * (maxScale - 1)
  const sway = Math.sin(elapsed * 1.4) * (unit * 0.011) * (1 - zoomProgress * 0.7)

  const stemBaseX = w * (isWide ? 0.56 : 0.44)
  const stemBaseY = h * 1.04
  const stemTopX = stemBaseX + sway * 1.15
  const stemTopY = h * 0.15

  const leafAnchorX = stemBaseX + sway * 0.45
  const leafAnchorY = h * 0.54
  const leafLen = unit * (isWide ? 0.34 : 0.44)
  const leafWid = leafLen * 0.25

  const targetX = leafAnchorX + leafLen * 0.52
  const targetY = leafAnchorY + leafLen * 0.01

  const camX = (w * 0.5) * (1 - zoomProgress) + targetX * zoomProgress
  const camY = (h * 0.5) * (1 - zoomProgress) + targetY * zoomProgress

  ctx.save()
  ctx.translate(w * 0.5, h * 0.5)
  ctx.scale(scale, scale)
  ctx.translate(-camX, -camY)

  // Far horizon silhouette stalks
  for (let i = 0; i < 8; i++) {
    const sx = w * (0.06 + i * 0.13)
    const stalkSway = Math.sin(elapsed * 1.05 + i * 0.85) * (unit * 0.01)
    ctx.strokeStyle = 'rgba(6, 78, 59, 0.34)'
    ctx.lineWidth = Math.max(3, unit * 0.008)
    ctx.beginPath()
    ctx.moveTo(sx, h * 1.05)
    ctx.quadraticCurveTo(sx + stalkSway, h * 0.55, sx + stalkSway * 1.5, h * 0.12)
    ctx.stroke()
  }

  // Soft depth-of-field emerald bokeh discs
  for (let k = 0; k < 7; k++) {
    const kx = w * ((0.18 + k * 0.13) % 0.95) + Math.sin(elapsed * 0.5 + k) * 14
    const ky = h * (0.2 + ((k * 0.19) % 0.6)) + Math.cos(elapsed * 0.4 + k) * 10
    const kr = unit * (0.03 + (k % 3) * 0.022)
    const bgBokeh = ctx.createRadialGradient(kx, ky, 1, kx, ky, kr)
    bgBokeh.addColorStop(0, 'rgba(52, 211, 153, 0.14)')
    bgBokeh.addColorStop(1, 'rgba(16, 185, 129, 0)')
    ctx.fillStyle = bgBokeh
    ctx.beginPath()
    ctx.arc(kx, ky, kr, 0, Math.PI * 2)
    ctx.fill()
  }

  // Main botanical plant stem
  const stemGrad = ctx.createLinearGradient(stemBaseX, stemBaseY, stemTopX, stemTopY)
  stemGrad.addColorStop(0, '#022c22')
  stemGrad.addColorStop(0.45, '#065f46')
  stemGrad.addColorStop(1, '#10b981')

  ctx.strokeStyle = stemGrad
  ctx.lineWidth = Math.max(6, unit * 0.014)
  ctx.lineCap = 'round'
  ctx.beginPath()
  ctx.moveTo(stemBaseX, stemBaseY)
  ctx.quadraticCurveTo(stemBaseX + sway * 0.4, h * 0.58, stemTopX, stemTopY)
  ctx.stroke()

  // Companion emerald-lime foliage
  const drawLeaf = (ox, oy, angle, lenMul, widMul, topColor, bottomColor, veinAlpha = 0.28) => {
    const len = leafLen * lenMul
    const wid = leafWid * widMul
    ctx.save()
    ctx.translate(ox, oy)
    ctx.rotate(angle + sway * 0.0008)

    const gTop = ctx.createLinearGradient(0, -wid, len, 0)
    gTop.addColorStop(0, bottomColor)
    gTop.addColorStop(0.55, topColor)
    gTop.addColorStop(1, '#a3e635')
    ctx.fillStyle = gTop
    ctx.beginPath()
    ctx.moveTo(0, 0)
    ctx.bezierCurveTo(len * 0.28, -wid * 1.15, len * 0.74, -wid * 0.78, len, 0)
    ctx.quadraticCurveTo(len * 0.5, wid * 0.06, 0, 0)
    ctx.fill()

    const gBot = ctx.createLinearGradient(0, 0, len, wid)
    gBot.addColorStop(0, '#022c22')
    gBot.addColorStop(0.6, bottomColor)
    gBot.addColorStop(1, topColor)
    ctx.fillStyle = gBot
    ctx.beginPath()
    ctx.moveTo(0, 0)
    ctx.quadraticCurveTo(len * 0.5, wid * 0.06, len, 0)
    ctx.bezierCurveTo(len * 0.74, wid * 0.88, len * 0.28, wid * 1.1, 0, 0)
    ctx.fill()

    ctx.strokeStyle = `rgba(209, 250, 229, ${veinAlpha})`
    ctx.lineWidth = Math.max(1, unit * 0.0022)
    ctx.beginPath()
    ctx.moveTo(len * 0.03, 0)
    ctx.quadraticCurveTo(len * 0.5, wid * 0.03, len * 0.94, 0)
    ctx.stroke()

    ctx.restore()
  }

  drawLeaf(stemBaseX + sway * 0.22, h * 0.74, -2.55, 0.88, 0.82, '#047857', '#022c22', 0.22)
  drawLeaf(stemBaseX + sway * 0.5, h * 0.47, -2.72, 0.82, 0.74, '#059669', '#064e3b', 0.26)
  drawLeaf(stemBaseX + sway * 0.72, h * 0.3, -0.45, 0.78, 0.7, '#10b981', '#047857', 0.28)
  drawLeaf(stemBaseX + sway * 0.34, h * 0.85, 0.32, 0.75, 0.68, '#047857', '#022c22', 0.2)
  drawLeaf(stemTopX, stemTopY + unit * 0.015, -1.55, 0.52, 0.54, '#34d399', '#059669', 0.3)

  // Hero Target Symptomatic Leaf
  ctx.save()
  ctx.translate(leafAnchorX, leafAnchorY)
  ctx.rotate(0.05 + sway * 0.0005)

  ctx.shadowColor = 'rgba(0, 0, 0, 0.4)'
  ctx.shadowBlur = unit * 0.03

  const heroTop = ctx.createLinearGradient(0, -leafWid, leafLen, 0)
  heroTop.addColorStop(0, '#064e3b')
  heroTop.addColorStop(0.5, '#10b981')
  heroTop.addColorStop(1, '#a3e635')
  ctx.fillStyle = heroTop
  ctx.beginPath()
  ctx.moveTo(0, 0)
  ctx.bezierCurveTo(leafLen * 0.28, -leafWid * 1.18, leafLen * 0.74, -leafWid * 0.82, leafLen, leafWid * 0.02)
  ctx.quadraticCurveTo(leafLen * 0.5, leafWid * 0.06, 0, 0)
  ctx.fill()

  ctx.shadowBlur = 0
  const heroBot = ctx.createLinearGradient(0, 0, leafLen, leafWid)
  heroBot.addColorStop(0, '#022c22')
  heroBot.addColorStop(0.55, '#047857')
  heroBot.addColorStop(1, '#10b981')
  ctx.fillStyle = heroBot
  ctx.beginPath()
  ctx.moveTo(0, 0)
  ctx.quadraticCurveTo(leafLen * 0.5, leafWid * 0.06, leafLen, leafWid * 0.02)
  ctx.bezierCurveTo(leafLen * 0.74, leafWid * 0.92, leafLen * 0.28, leafWid * 1.14, 0, 0)
  ctx.fill()

  // Hero leaf luminous lime edge outline so zoom focus stands out cleanly
  ctx.strokeStyle = 'rgba(163, 230, 53, 0.42)'
  ctx.lineWidth = Math.max(1.2, unit * 0.0025)
  ctx.beginPath()
  ctx.moveTo(0, 0)
  ctx.bezierCurveTo(leafLen * 0.28, -leafWid * 1.18, leafLen * 0.74, -leafWid * 0.82, leafLen, leafWid * 0.02)
  ctx.bezierCurveTo(leafLen * 0.74, leafWid * 0.92, leafLen * 0.28, leafWid * 1.14, 0, 0)
  ctx.stroke()

  // Luminous midrib & secondary veins
  ctx.strokeStyle = 'rgba(209, 250, 229, 0.55)'
  ctx.lineWidth = Math.max(1.4, unit * 0.003)
  ctx.beginPath()
  ctx.moveTo(leafLen * 0.03, 0)
  ctx.quadraticCurveTo(leafLen * 0.52, leafWid * 0.04, leafLen * 0.94, leafWid * 0.02)
  ctx.stroke()

  ctx.strokeStyle = 'rgba(209, 250, 229, 0.3)'
  ctx.lineWidth = Math.max(0.9, unit * 0.0018)
  for (let v = 1; v <= 5; v++) {
    const vx = leafLen * (0.14 + v * 0.14)
    ctx.beginPath()
    ctx.moveTo(vx, leafWid * 0.02)
    ctx.quadraticCurveTo(vx + leafLen * 0.06, -leafWid * 0.34, vx + leafLen * 0.12, -leafWid * 0.58)
    ctx.moveTo(vx, leafWid * 0.02)
    ctx.quadraticCurveTo(vx + leafLen * 0.06, leafWid * 0.36, vx + leafLen * 0.12, leafWid * 0.6)
    ctx.stroke()
  }

  // Diseased Early Blight lesions
  const spots = [
    { x: leafLen * 0.52, y: -leafWid * 0.22, r: leafWid * 0.22 },
    { x: leafLen * 0.7, y: leafWid * 0.22, r: leafWid * 0.18 },
    { x: leafLen * 0.4, y: leafWid * 0.25, r: leafWid * 0.15 },
  ]
  for (const s of spots) {
    const halo = ctx.createRadialGradient(s.x, s.y, s.r * 0.3, s.x, s.y, s.r * 1.55)
    halo.addColorStop(0, 'rgba(180, 118, 22, 0.52)')
    halo.addColorStop(0.65, 'rgba(202, 138, 4, 0.28)')
    halo.addColorStop(1, 'rgba(202, 138, 4, 0)')
    ctx.fillStyle = halo
    ctx.beginPath()
    ctx.arc(s.x, s.y, s.r * 1.55, 0, Math.PI * 2)
    ctx.fill()

    ctx.beginPath()
    ctx.arc(s.x, s.y, s.r * 0.72, 0, Math.PI * 2)
    ctx.fillStyle = 'rgba(69, 26, 12, 0.88)'
    ctx.fill()
    ctx.strokeStyle = 'rgba(124, 45, 18, 0.75)'
    ctx.lineWidth = Math.max(0.8, unit * 0.0018)
    ctx.stroke()
  }

  // Scene 3 & 4: Refined Translucent Grad-CAM Thermal Heatmap Bloom
  const gradCamAlpha =
    smoothstep(6.9, 8.2, elapsed) * (1 - smoothstep(13.2, 13.9, elapsed))
  if (gradCamAlpha > 0.01 && !subdued) {
    const pulse = 0.88 + Math.sin(elapsed * 4.2) * 0.12
    for (const s of spots) {
      const hm = ctx.createRadialGradient(s.x, s.y, 1, s.x, s.y, s.r * 2.65)
      hm.addColorStop(0, `rgba(239, 68, 68, ${0.86 * gradCamAlpha * pulse})`)
      hm.addColorStop(0.45, `rgba(245, 158, 11, ${0.58 * gradCamAlpha * pulse})`)
      hm.addColorStop(0.8, `rgba(34, 211, 238, ${0.28 * gradCamAlpha * pulse})`)
      hm.addColorStop(1, 'rgba(16, 185, 129, 0)')
      ctx.fillStyle = hm
      ctx.beginPath()
      ctx.arc(s.x, s.y, s.r * 2.65, 0, Math.PI * 2)
      ctx.fill()
    }
  }

  ctx.restore()
  ctx.restore()

  // Precision AI Scanner Reticle & Cyan-Lime Laser Sweep
  if (!subdued && elapsed >= 2.0 && elapsed < 13.2) {
    const lockRatio = smoothstep(2.0, 4.8, elapsed)
    const boxW = unit * (0.36 + (1 - lockRatio) * 0.16)
    const boxH = unit * (0.23 + (1 - lockRatio) * 0.11)
    const bx = targetX * (1 - zoomProgress) + (w * 0.5) * zoomProgress - boxW / 2
    const by = targetY * (1 - zoomProgress) + (h * 0.5) * zoomProgress - boxH / 2

    ctx.save()
    ctx.strokeStyle = elapsed >= 6.8 ? 'rgba(163, 230, 53, 0.62)' : 'rgba(34, 211, 238, 0.58)'
    ctx.lineWidth = Math.max(1.5, unit * 0.0028)
    const cLen = unit * 0.036
    ctx.beginPath()
    ctx.moveTo(bx, by + cLen); ctx.lineTo(bx, by); ctx.lineTo(bx + cLen, by)
    ctx.moveTo(bx + boxW - cLen, by); ctx.lineTo(bx + boxW, by); ctx.lineTo(bx + boxW, by + cLen)
    ctx.moveTo(bx, by + boxH - cLen); ctx.lineTo(bx, by + boxH); ctx.lineTo(bx + cLen, by + boxH)
    ctx.moveTo(bx + boxW - cLen, by + boxH); ctx.lineTo(bx + boxW, by + boxH); ctx.lineTo(bx + boxW, by + boxH - cLen)
    ctx.stroke()

    if (elapsed >= 6.6 && elapsed < 10.3) {
      const scanFrac = ((elapsed - 6.6) * 0.85) % 1
      const ly = by + scanFrac * boxH
      const beam = ctx.createLinearGradient(bx, ly, bx + boxW, ly)
      beam.addColorStop(0, 'rgba(34, 211, 238, 0)')
      beam.addColorStop(0.5, 'rgba(209, 250, 229, 0.78)')
      beam.addColorStop(1, 'rgba(163, 230, 53, 0)')
      ctx.strokeStyle = beam
      ctx.lineWidth = Math.max(2, unit * 0.004)
      ctx.beginPath()
      ctx.moveTo(bx + 6, ly)
      ctx.lineTo(bx + boxW - 6, ly)
      ctx.stroke()
    }
    ctx.restore()
  }
}
