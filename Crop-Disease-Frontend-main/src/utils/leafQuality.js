/**
 * Client-side Canvas Pre-Capture Leaf Quality & Offline Color-Lesion Triage
 * Runs zero-network pixel checks on live <video> streams or uploaded images.
 */

const SAMPLE_SIZE = 128

function drawSourceToGrid(source) {
  const canvas = document.createElement('canvas')
  canvas.width = SAMPLE_SIZE
  canvas.height = SAMPLE_SIZE
  const ctx = canvas.getContext('2d', { willReadFrequently: true })
  if (!ctx) return null
  ctx.drawImage(source, 0, 0, SAMPLE_SIZE, SAMPLE_SIZE)
  return ctx.getImageData(0, 0, SAMPLE_SIZE, SAMPLE_SIZE).data
}

export function analyzeFramePixels(source) {
  const data = drawSourceToGrid(source)
  if (!data) return null

  const n = SAMPLE_SIZE * SAMPLE_SIZE
  const gray = new Float32Array(n)
  let lumSum = 0
  let blownGlare = 0
  let centerFoliage = 0
  let centerCount = 0
  let healthyGreen = 0
  let chlorosisYellow = 0
  let necroticSpot = 0

  const cMin = Math.floor(SAMPLE_SIZE * 0.15)
  const cMax = Math.floor(SAMPLE_SIZE * 0.85)

  for (let y = 0; y < SAMPLE_SIZE; y++) {
    for (let x = 0; x < SAMPLE_SIZE; x++) {
      const idx = y * SAMPLE_SIZE + x
      const p = idx * 4
      const r = data[p]
      const g = data[p + 1]
      const b = data[p + 2]

      const lum = 0.299 * r + 0.587 * g + 0.114 * b
      gray[idx] = lum
      lumSum += lum

      if (r > 244 && g > 244 && b > 244) {
        blownGlare++
      }

      // Healthy / olive / yellow / brown leaf tone heuristics
      const isGreen = g > r * 1.04 && g > b * 1.08 && g > 42
      const isYellow = r > 125 && g > 110 && b < 95 && Math.abs(r - g) < 55
      const isNecrotic = r > 65 && r > g * 1.15 && g > b * 1.05 && lum < 170

      if (isGreen) healthyGreen++
      if (isYellow) chlorosisYellow++
      if (isNecrotic) necroticSpot++

      if (x >= cMin && x <= cMax && y >= cMin && y <= cMax) {
        centerCount++
        if (isGreen || isYellow || isNecrotic) {
          centerFoliage++
        }
      }
    }
  }

  // Discrete 4-neighbor Laplacian variance for sharpness (blur detection)
  let lapSum = 0
  let lapSqSum = 0
  let lapN = 0
  for (let y = 1; y < SAMPLE_SIZE - 1; y++) {
    for (let x = 1; x < SAMPLE_SIZE - 1; x++) {
      const i = y * SAMPLE_SIZE + x
      const lap =
        gray[i - 1] +
        gray[i + 1] +
        gray[i - SAMPLE_SIZE] +
        gray[i + SAMPLE_SIZE] -
        4 * gray[i]
      lapSum += lap
      lapSqSum += lap * lap
      lapN++
    }
  }
  const lapMean = lapSum / Math.max(1, lapN)
  const sharpnessVar = lapSqSum / Math.max(1, lapN) - lapMean * lapMean

  const avgLum = lumSum / n
  const glarePct = (blownGlare / n) * 100
  const foliageFramingPct = (centerFoliage / Math.max(1, centerCount)) * 100

  const isBlurry = sharpnessVar < 95
  const isTooDark = avgLum < 52
  const hasGlare = glarePct > 14
  const isFar = foliageFramingPct < 18

  let score = 100
  if (isBlurry) score -= 35
  else if (sharpnessVar < 180) score -= 12
  if (isTooDark) score -= 25
  if (hasGlare) score -= 20
  if (isFar) score -= 25
  score = Math.max(10, Math.min(100, Math.round(score)))

  // Offline leaf lesion estimate within detected foliage
  const foliageTotal = Math.max(1, healthyGreen + chlorosisYellow + necroticSpot)
  const affectedPct = Math.min(
    100,
    Math.round(((chlorosisYellow + necroticSpot) / foliageTotal) * 1000) / 10
  )

  return {
    score,
    sharpnessVar: Math.round(sharpnessVar),
    avgLum: Math.round(avgLum),
    glarePct: Math.round(glarePct * 10) / 10,
    foliageFramingPct: Math.round(foliageFramingPct),
    isBlurry,
    isTooDark,
    hasGlare,
    isFar,
    ready: !isBlurry && !isTooDark && !isFar,
    offlineTriage: {
      healthyGreenPct: Math.round((healthyGreen / foliageTotal) * 100),
      chlorosisPct: Math.round((chlorosisYellow / foliageTotal) * 100),
      necroticPct: Math.round((necroticSpot / foliageTotal) * 100),
      estimatedAffectedPct: affectedPct,
      hasFoliage: foliageFramingPct >= 14,
      severityEstimate:
        affectedPct < 10 ? 'Mild' : affectedPct <= 35 ? 'Moderate' : 'Severe',
    },
  }
}

export function analyzeFileQuality(fileOrUrl) {
  return new Promise((resolve) => {
    const img = new Image()
    img.crossOrigin = 'anonymous'
    img.onload = () => {
      try {
        resolve(analyzeFramePixels(img))
      } catch {
        resolve(null)
      }
    }
    img.onerror = () => resolve(null)
    img.src =
      typeof fileOrUrl === 'string' ? fileOrUrl : URL.createObjectURL(fileOrUrl)
  })
}
