import { StrictMode } from 'react'
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { render, screen, fireEvent, waitFor, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { LanguageProvider } from '../context/LanguageContext'
import { TRANSLATIONS } from '../i18n/translations'
import AdminAgronomists from '../pages/AdminAgronomists'
import Login from '../pages/Login'
import Register from '../pages/Register'
import DosageCalculator from '../components/DosageCalculator'
import DifferentialWizard from '../components/DifferentialWizard'
import NutrientPestTriagePanel from '../components/NutrientPestTriagePanel'
import SoilHealthAdvisor from '../components/SoilHealthAdvisor'
import SprayCalendarCard from '../components/SprayCalendarCard'
import TreatmentCard from '../components/TreatmentCard'
import ConditionSummary from '../components/ConditionSummary'
import { FarmProvider } from '../context/FarmContext'
import { buildFollowUpIcs } from '../utils/icsCalendar'
import CinematicPlantReel from '../components/CinematicPlantReel'
import PageMotionBanner from '../components/PageMotionBanner'
import Ambient3DBackground from '../components/Ambient3DBackground'
import { VideoReelProvider } from '../context/VideoReelContext'
import App from '../App'

describe('CropCare AI Frontend Core Suites', () => {
  beforeEach(() => {
    localStorage.clear()
    sessionStorage.clear()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('keeps EN, KN, and HI translation keys synchronized', () => {
    const enKeys = Object.keys(TRANSLATIONS.en).sort()
    const knKeys = Object.keys(TRANSLATIONS.kn).sort()
    const hiKeys = Object.keys(TRANSLATIONS.hi).sort()
    expect(knKeys).toEqual(enKeys)
    expect(hiKeys).toEqual(enKeys)
  })

  it('calculates tank-mix water, tanks, and formulation dosages accurately', () => {
    const treatment = {
      chemical: ['Apply Tricyclazole 75% WP @ 2 g/L at symptom onset.'],
    }
    render(
      <LanguageProvider>
        <DosageCalculator treatment={treatment} />
      </LanguageProvider>
    )

    // Default: 1 acre * 200 L/acre = 200 L water; 15 L tank -> 13.3 tanks; 2 g/L -> 30 g/tank, 400 g total
    expect(screen.getByText('200 L')).toBeInTheDocument()
    expect(screen.getByText('13.3')).toBeInTheDocument()
    expect(screen.getByText('30 g')).toBeInTheDocument()
    expect(screen.getByText('400 g')).toBeInTheDocument()
  })

  it('persists checkable treatment action steps and renders PPE safety reminder', () => {
    const treatment = {
      cultural: ['Prune affected lower leaves cleanly.'],
      chemical: ['Spray Mancozeb @ 2 g/L per KVK advice.'],
      biological: [],
      prevention: ['Rotate crops every 3 years.'],
      sources: ['ICAR – NCIPM'],
      last_reviewed: '2026-12-03',
    }
    render(
      <LanguageProvider>
        <TreatmentCard treatment={treatment} conditionKey="Tomato___Early_blight" />
      </LanguageProvider>
    )

    expect(screen.getByText(/0\/3/i)).toBeInTheDocument()
    expect(screen.getByText(/Sprayer Safety/i)).toBeInTheDocument()

    const boxes = screen.getAllByRole('checkbox')
    fireEvent.click(boxes[0])
    expect(screen.getByText(/1\/3/i)).toBeInTheDocument()
  })

  it('renders ConditionSummary with cause pill and plain-language summary', () => {
    render(
      <LanguageProvider>
        <ConditionSummary
          cause="Fungal"
          summary="Diamond-shaped spots on rice leaves."
          title="Paddy Blast"
        />
      </LanguageProvider>
    )
    expect(screen.getByText('Fungal')).toBeInTheDocument()
    expect(screen.getByText('Diamond-shaped spots on rice leaves.')).toBeInTheDocument()
  })

  it('generates RFC-5545 .ics calendar payload for spray follow-ups', () => {
    const ics = buildFollowUpIcs({
      diseaseName: 'Early Blight',
      crop: 'Tomato',
      plotTag: 'Plot-A',
      followUpDays: [0, 7, 14],
    })
    expect(ics).toContain('BEGIN:VCALENDAR')
    expect(ics).toContain('SUMMARY:CropCare AI: Initial Treatment & Pruning - Tomato (Early Blight) [Plot-A]')
    expect(ics).toContain('END:VCALENDAR')
  })

  it('renders DifferentialWizard on close Top-2 candidates and SoilHealthAdvisor form', () => {
    const borderlineResult = {
      is_out_of_distribution: false,
      confidence: 61,
      top_predictions: [
        { class_key: 'Tomato___Early_blight', crop: 'Tomato', disease: 'Early blight', disease_name: 'Tomato Early blight', confidence: 61 },
        { class_key: 'Tomato___Bacterial_spot', crop: 'Tomato', disease: 'Bacterial spot', disease_name: 'Tomato Bacterial spot', confidence: 52 },
      ],
    }
    render(
      <LanguageProvider>
        <DifferentialWizard result={borderlineResult} />
        <SprayCalendarCard
          result={{ ...borderlineResult, class_key: 'Tomato___Early_blight', disease_name: 'Tomato Early blight', crop: 'Tomato', severity_percent: 24, frac_candidates: [{ frac_code: 'FRAC M03', active: 'Mancozeb' }] }}
          farmName="Default Farm"
          plotTag="Plot-A"
        />
        <SoilHealthAdvisor />
      </LanguageProvider>
    )
    expect(screen.getByText(/Interactive Differential Symptom Check/i)).toBeInTheDocument()
    expect(screen.getByText(/FRAC M03 · Mancozeb/i)).toBeInTheDocument()
    expect(screen.getByText(/Soil Health & NPK\/pH Advisor/i)).toBeInTheDocument()
  })

  it('renders dedicated Login (with Forgot Password OTP) and Register (Email OTP first) pages plus NutrientPestTriagePanel', () => {
    render(
      <MemoryRouter>
        <LanguageProvider>
          <FarmProvider>
            <Login />
            <Register />
            <NutrientPestTriagePanel />
          </FarmProvider>
        </LanguageProvider>
      </MemoryRouter>
    )
    expect(screen.getByText(/Sign In to CropCare AI/i)).toBeInTheDocument()
    expect(screen.getByText(/Username or Email Address/i)).toBeInTheDocument()

    // Password visibility toggle switches between hidden password and plain text
    const pwdInput = screen.getByLabelText('Password')
    expect(pwdInput).toHaveAttribute('type', 'password')
    fireEvent.click(screen.getByRole('button', { name: /Show password/i }))
    expect(pwdInput).toHaveAttribute('type', 'text')
    fireEvent.click(screen.getByRole('button', { name: /Hide password/i }))
    expect(pwdInput).toHaveAttribute('type', 'password')

    fireEvent.click(screen.getByText(/Forgot Password\?/i))
    expect(screen.getByText(/Reset Password via Email OTP/i)).toBeInTheDocument()

    expect(screen.getByText(/Create CropCare Account/i)).toBeInTheDocument()
    expect(screen.getByText(/1\. Verify Email/i)).toBeInTheDocument()
    expect(screen.getByText(/2\. Set Username & Password/i)).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: /Mobile \(WhatsApp OTP\)/i }))
    expect(screen.getByText(/1\. Verify WhatsApp Mobile/i)).toBeInTheDocument()
    expect(screen.getByText(/Mobile Number \(WhatsApp\)/i)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Send WhatsApp OTP/i })).toBeInTheDocument()
    expect(screen.getByText(/SMS is not used/i)).toBeInTheDocument()
    expect(screen.getByText(/Nutrient Deficiency vs\. Pest/i)).toBeInTheDocument()
  })

  it('restricts AdminAgronomists to non-admins and renders verify/reject controls for admin users', async () => {
    const { unmount } = render(
      <MemoryRouter>
        <LanguageProvider>
          <FarmProvider>
            <AdminAgronomists />
          </FarmProvider>
        </LanguageProvider>
      </MemoryRouter>
    )
    expect(screen.getByText(/Admin access required/i)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /Verify & Confirm/i })).not.toBeInTheDocument()
    unmount()

    sessionStorage.setItem('cropcare_auth_token', 'fake-admin-jwt')
    vi.spyOn(globalThis, 'fetch').mockImplementation((url) => {
      const target = String(url)
      if (target.includes('/auth/me')) {
        return Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              user: { role: 'admin', username: 'sysadmin', identifier: 'admin@cropcare.local' },
            }),
        })
      }
      if (target.includes('/admin/agronomists')) {
        return Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              agronomists: [
                {
                  id: 7,
                  username: 'dr_ananya',
                  display_name: 'Dr. Ananya Deshmukh',
                  identifier: 'ananya@example.com',
                  license_id: 'AGR-KA-2024-001',
                  dob: '1986-04-12',
                  qualification: 'M.Sc. (Plant Pathology)',
                  issuing_body: 'Karnataka State Dept. of Agriculture',
                  document_url: '/static/credentials/cred_sample.pdf',
                  is_verified: false,
                },
              ],
            }),
        })
      }
      return Promise.resolve({ ok: true, json: () => Promise.resolve({ farms: [] }) })
    })

    render(
      <MemoryRouter>
        <LanguageProvider>
          <FarmProvider>
            <AdminAgronomists />
          </FarmProvider>
        </LanguageProvider>
      </MemoryRouter>
    )

    await waitFor(() => {
      expect(screen.getByText(/Dr\. Ananya Deshmukh/i)).toBeInTheDocument()
      expect(screen.getByText('AGR-KA-2024-001')).toBeInTheDocument()
      expect(screen.getByRole('button', { name: /Verify & Confirm/i })).toBeInTheDocument()
      expect(screen.getByRole('button', { name: 'Reject' })).toBeInTheDocument()
      expect(screen.getByRole('button', { name: /View Credential Document/i })).toBeInTheDocument()
    })
    expect(screen.queryByRole('button', { name: /Add Agronomist/i })).not.toBeInTheDocument()
  })
})

describe('CinematicPlantReel & PageMotionBanner interactive reels', () => {
  beforeEach(() => {
    if (typeof globalThis.IntersectionObserver === 'undefined') {
      globalThis.IntersectionObserver = class IntersectionObserver {
        observe() {}
        unobserve() {}
        disconnect() {}
      }
    }
  })

  it('renders CinematicPlantReel chapters and toggles play/pause safely in jsdom', () => {
    render(
      <MemoryRouter>
        <VideoReelProvider>
          <Ambient3DBackground />
          <CinematicPlantReel />
        </VideoReelProvider>
      </MemoryRouter>,
    )

    expect(screen.getByText('1. Plant Canopy')).toBeInTheDocument()
    expect(screen.getByText('2. Leaf Zoom')).toBeInTheDocument()
    expect(screen.getByText('3. AI & Grad-CAM')).toBeInTheDocument()
    expect(screen.getByText('4. Live Result')).toBeInTheDocument()

    const pauseBtn = screen.getByRole('button', { name: /⏸ Pause/i })
    fireEvent.click(pauseBtn)
    expect(screen.getByRole('button', { name: /▶ Play/i })).toBeInTheDocument()

    const peekBtn = screen.getByRole('button', { name: /👁 Clear View/i })
    fireEvent.click(peekBtn)
    expect(screen.getByRole('button', { name: /✨ Show UI/i })).toBeInTheDocument()

    fireEvent.click(screen.getByText('2. Leaf Zoom'))
    const bgCanvas = document.querySelector('canvas')
    expect(bgCanvas).toBeTruthy()
    expect(bgCanvas.className).toContain('fixed')
  })

  it('renders PageMotionBanner variants for detect, library, history, and guide', () => {
    const { rerender } = render(
      <MemoryRouter>
        <PageMotionBanner variant="detect" compact />
      </MemoryRouter>,
    )
    expect(screen.getByText('Live Detection Pipeline')).toBeInTheDocument()

    rerender(
      <MemoryRouter>
        <PageMotionBanner variant="library" compact />
      </MemoryRouter>,
    )
    expect(screen.getByText('Animated Specimen Reel')).toBeInTheDocument()

    rerender(
      <MemoryRouter>
        <PageMotionBanner variant="history" compact />
      </MemoryRouter>,
    )
    expect(screen.getByText('Recovery & Geo Telemetry')).toBeInTheDocument()

    rerender(
      <MemoryRouter>
        <PageMotionBanner variant="guide" compact />
      </MemoryRouter>,
    )
    expect(screen.getByText('Field Best-Practice Reel')).toBeInTheDocument()
  })

  it('mounts full App launch page without throwing errors', async () => {
    window.matchMedia =
      window.matchMedia ||
      (() => ({
        matches: false,
        addEventListener: () => {},
        removeEventListener: () => {},
      }))

    const noop = (...args) => {
      for (const a of args) {
        if (typeof a === 'number' && !Number.isFinite(a)) {
          throw new TypeError(`Non-finite canvas arg: ${a}`)
        }
      }
    }
    const fakeGrad = { addColorStop: noop }
    vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockImplementation(() => ({
      clearRect: noop,
      fillRect: noop,
      beginPath: noop,
      closePath: noop,
      moveTo: noop,
      lineTo: noop,
      quadraticCurveTo: noop,
      bezierCurveTo: noop,
      arc: noop,
      stroke: noop,
      fill: noop,
      save: noop,
      restore: noop,
      translate: noop,
      rotate: noop,
      scale: noop,
      setTransform: noop,
      createLinearGradient: () => fakeGrad,
      createRadialGradient: () => fakeGrad,
    }))

    const errSpy = vi.spyOn(console, 'error').mockImplementation(() => {})

    render(
      <StrictMode>
        <App />
      </StrictMode>,
    )

    await waitFor(() => {
      expect(screen.getByText(/CropCare AI/i)).toBeInTheDocument()
      expect(screen.getByAltText('CropCare AI logo')).toHaveAttribute('src', '/logo-icon.png')
      expect(screen.getByText(/Live Fullscreen Background Sequence/i)).toBeInTheDocument()
    })
    const mobileNav = screen.getByRole('navigation', { name: /Mobile App Navigation/i })
    expect(mobileNav).toBeInTheDocument()
    expect(within(mobileNav).getByRole('link', { name: /^📷?\s*Scan$/i })).toHaveAttribute('href', '/detect')
    const installButtons = screen.getAllByRole('button', { name: /Install App/i })
    fireEvent.click(installButtons[0])
    expect(screen.getByText(/Install CropCare AI App/i)).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: /Got it/i }))

    expect(screen.queryByText(/Something went wrong/i)).not.toBeInTheDocument()
    expect(errSpy).not.toHaveBeenCalled()
  })
})
