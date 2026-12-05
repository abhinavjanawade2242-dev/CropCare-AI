import { useCallback, useEffect, useRef, useState } from 'react'
import { useLanguage } from '../context/LanguageContext'

const DEFAULT_BOX = { x: 0.12, y: 0.12, w: 0.76, h: 0.76 }

export default function LeafCropperModal({
  isOpen,
  imageUrl,
  fileName = 'leaf-roi.jpg',
  onCancel,
  onApplyCrop,
}) {
  const { t } = useLanguage()
  const imgRef = useRef(null)
  const containerRef = useRef(null)
  const dragStateRef = useRef(null)
  const [box, setBox] = useState(DEFAULT_BOX)
  const [applying, setApplying] = useState(false)

  useEffect(() => {
    if (!isOpen) return undefined
    const handleKey = (e) => {
      if (e.key === 'Escape') onCancel?.()
    }
    window.addEventListener('keydown', handleKey)
    return () => window.removeEventListener('keydown', handleKey)
  }, [isOpen, onCancel])

  const getNormalizedPoint = useCallback((clientX, clientY) => {
    const rect = containerRef.current?.getBoundingClientRect()
    if (!rect || !rect.width || !rect.height) return { nx: 0.5, ny: 0.5 }
    return {
      nx: Math.max(0, Math.min(1, (clientX - rect.left) / rect.width)),
      ny: Math.max(0, Math.min(1, (clientY - rect.top) / rect.height)),
    }
  }, [])

  const startDraw = (e) => {
    if (e.target?.dataset?.handle) return
    const point = 'touches' in e ? e.touches[0] : e
    const { nx, ny } = getNormalizedPoint(point.clientX, point.clientY)
    dragStateRef.current = { mode: 'draw', startX: nx, startY: ny }
  }

  const startMove = (e) => {
    e.stopPropagation()
    const point = 'touches' in e ? e.touches[0] : e
    const { nx, ny } = getNormalizedPoint(point.clientX, point.clientY)
    dragStateRef.current = { mode: 'move', startX: nx, startY: ny, origin: { ...box } }
  }

  const onPointerMove = useCallback(
    (e) => {
      if (!dragStateRef.current) return
      const point = 'touches' in e ? e.touches[0] : e
      const { nx, ny } = getNormalizedPoint(point.clientX, point.clientY)
      const st = dragStateRef.current
      if (st.mode === 'move') {
        const dx = nx - st.startX
        const dy = ny - st.startY
        setBox({
          x: Math.max(0, Math.min(1 - st.origin.w, st.origin.x + dx)),
          y: Math.max(0, Math.min(1 - st.origin.h, st.origin.y + dy)),
          w: st.origin.w,
          h: st.origin.h,
        })
      } else {
        const x = Math.min(st.startX, nx)
        const y = Math.min(st.startY, ny)
        const w = Math.max(0.15, Math.abs(nx - st.startX))
        const h = Math.max(0.15, Math.abs(ny - st.startY))
        setBox({
          x: Math.min(x, 1 - 0.15),
          y: Math.min(y, 1 - 0.15),
          w: Math.min(w, 1 - Math.min(x, 1 - 0.15)),
          h: Math.min(h, 1 - Math.min(y, 1 - 0.15)),
        })
      }
    },
    [getNormalizedPoint]
  )

  const endPointer = () => {
    dragStateRef.current = null
  }

  const handleApply = async () => {
    const img = imgRef.current
    if (!img || !img.naturalWidth || !img.naturalHeight) return
    setApplying(true)
    try {
      const sx = Math.round(box.x * img.naturalWidth)
      const sy = Math.round(box.y * img.naturalHeight)
      const sw = Math.max(32, Math.round(box.w * img.naturalWidth))
      const sh = Math.max(32, Math.round(box.h * img.naturalHeight))

      const canvas = document.createElement('canvas')
      canvas.width = sw
      canvas.height = sh
      const ctx = canvas.getContext('2d')
      ctx.drawImage(img, sx, sy, sw, sh, 0, 0, sw, sh)

      const blob = await new Promise((resolve) =>
        canvas.toBlob(resolve, 'image/jpeg', 0.94)
      )
      if (!blob) return
      const safeName = fileName.replace(/\.[^.]+$/, '') + '-roi.jpg'
      const croppedFile = new File([blob], safeName, { type: 'image/jpeg' })
      const previewUrl = URL.createObjectURL(croppedFile)
      onApplyCrop?.(croppedFile, previewUrl)
    } finally {
      setApplying(false)
    }
  }

  if (!isOpen || !imageUrl) return null

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-4 backdrop-blur-md"
      role="dialog"
      aria-modal="true"
      aria-label={t.cropRoiTitle}
    >
      <div className="w-full max-w-xl rounded-2xl border border-emerald-400/35 bg-emerald-950 p-5 text-white shadow-2xl">
        <div className="mb-3 flex items-center justify-between gap-3">
          <div>
            <h3 className="text-lg font-extrabold text-lime-300">✂️ {t.cropRoiTitle}</h3>
            <p className="text-xs text-emerald-100/75">{t.cropRoiSubtitle}</p>
          </div>
          <button
            type="button"
            onClick={() => setBox(DEFAULT_BOX)}
            className="rounded-lg border border-emerald-400/35 bg-emerald-900/70 px-3 py-1 text-xs font-bold text-emerald-100 hover:bg-emerald-800"
          >
            ↺ {t.cropRoiReset}
          </button>
        </div>

        <div
          ref={containerRef}
          onMouseDown={startDraw}
          onMouseMove={onPointerMove}
          onMouseUp={endPointer}
          onMouseLeave={endPointer}
          onTouchStart={startDraw}
          onTouchMove={onPointerMove}
          onTouchEnd={endPointer}
          className="relative mx-auto max-h-[60vh] w-fit cursor-crosshair select-none overflow-hidden rounded-xl border border-emerald-500/40 bg-black/60"
        >
          <img
            ref={imgRef}
            src={imageUrl}
            alt="Leaf ROI preview"
            draggable={false}
            className="block max-h-[58vh] w-auto max-w-full object-contain opacity-85"
          />

          <div
            data-handle="box"
            onMouseDown={startMove}
            onTouchStart={startMove}
            style={{
              left: `${box.x * 100}%`,
              top: `${box.y * 100}%`,
              width: `${box.w * 100}%`,
              height: `${box.h * 100}%`,
            }}
            className="absolute cursor-move border-2 border-lime-400 bg-lime-400/10 shadow-[0_0_0_9999px_rgba(0,0,0,0.52)]"
          >
            <span className="pointer-events-none absolute -top-5 left-0 rounded bg-lime-400 px-1.5 py-0.5 font-mono text-[10px] font-extrabold text-emerald-950">
              {Math.round(box.w * 100)}% × {Math.round(box.h * 100)}%
            </span>
          </div>
        </div>

        <div className="mt-4 flex flex-wrap items-center justify-end gap-3">
          <button
            type="button"
            onClick={onCancel}
            className="rounded-xl border border-emerald-400/35 bg-emerald-900/60 px-4 py-2 text-xs font-bold text-emerald-100 hover:bg-emerald-800"
          >
            {t.closeLabel}
          </button>
          <button
            type="button"
            disabled={applying}
            onClick={handleApply}
            className="rounded-xl bg-gradient-to-r from-emerald-500 to-lime-400 px-5 py-2 text-xs font-extrabold text-emerald-950 shadow-lg hover:brightness-110 disabled:opacity-60"
          >
            {applying ? '...' : `✓ ${t.cropRoiApply}`}
          </button>
        </div>
      </div>
    </div>
  )
}
