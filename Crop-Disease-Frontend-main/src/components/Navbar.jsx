import { useEffect, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { motion } from 'framer-motion'
import { fetchModelStatus } from '../api/client'
import { useFarm } from '../context/FarmContext'
import { LANGUAGES } from '../i18n/translations'
import { useLanguage } from '../context/LanguageContext'
import { usePwaInstall } from '../context/PwaInstallContext'

export default function Navbar() {
  const { lang, setLang, t } = useLanguage()
  const { farms, activeFarm, setActiveFarm, userRole, authUser, logout } = useFarm()
  const { isStandalone, triggerInstall } = usePwaInstall()
  const { pathname } = useLocation()
  const [modelOnline, setModelOnline] = useState(null)

  useEffect(() => {
    let active = true
    const check = async () => {
      try {
        const res = await fetchModelStatus()
        if (active) setModelOnline(Boolean(res?.model_loaded))
      } catch {
        if (active) setModelOnline(false)
      }
    }
    check()
    const timer = setInterval(check, 30000)
    return () => {
      active = false
      clearInterval(timer)
    }
  }, [])

  const navItems = [
    { path: '/detect', label: t.navDetect },
    { path: '/library', label: t.navLibrary },
    { path: '/history', label: t.navHistory },
    { path: '/guide', label: t.navGuide },
    ...(authUser?.role === 'admin'
      ? [{ path: '/admin', label: `🛡️ ${t.adminNavLabel}` }]
      : []),
  ]

  return (
    <motion.nav
      initial={{ opacity: 0, y: -14 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4, ease: 'easeOut' }}
      className="no-print sticky top-3 z-30 mx-auto mb-6 flex max-w-6xl flex-wrap items-center justify-between gap-3 rounded-2xl border border-emerald-400/30 bg-emerald-950/80 px-5 py-3 shadow-[0_14px_38px_rgba(2,18,12,0.55),0_0_24px_rgba(16,185,129,0.14)] backdrop-blur-2xl"
    >
      <div className="flex items-center gap-3">
        <Link
          to="/"
          className="flex items-center gap-2.5 text-xl font-extrabold tracking-tight text-white"
        >
          <motion.span
            whileHover={{ rotate: 8, scale: 1.12 }}
            transition={{ type: 'spring', stiffness: 320, damping: 16 }}
            className="flex h-10 w-10 items-center justify-center overflow-hidden rounded-xl border border-emerald-400/40 bg-emerald-950/85 p-0.5 shadow-[0_0_20px_rgba(16,185,129,0.38)]"
          >
            <img
              src="/logo-icon.png"
              alt="CropCare AI logo"
              className="h-full w-full object-contain"
            />
          </motion.span>
          <span className="bg-gradient-to-r from-emerald-200 via-lime-300 to-cyan-300 bg-clip-text text-transparent">
            {t.brand}
          </span>
        </Link>

        {modelOnline !== null && (
          <span
            className={`hidden items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-bold sm:inline-flex ${
              modelOnline
                ? 'border-emerald-400/40 bg-emerald-900/80 text-lime-300'
                : 'border-rose-400/35 bg-rose-950/70 text-rose-300'
            }`}
          >
            <span
              className={`h-1.5 w-1.5 rounded-full ${
                modelOnline ? 'animate-pulse bg-lime-400' : 'bg-rose-400'
              }`}
            />
            {modelOnline ? t.aiOnline : t.aiOffline}
          </span>
        )}
        {isStandalone ? (
          <span className="hidden items-center gap-1 rounded-full border border-cyan-400/40 bg-cyan-950/75 px-2.5 py-0.5 text-[10px] font-extrabold text-cyan-200 sm:inline-flex">
            📱 {t.appModeBadge}
          </span>
        ) : (
          <button
            type="button"
            onClick={triggerInstall}
            className="inline-flex items-center gap-1 rounded-xl border border-cyan-400/40 bg-cyan-950/70 px-2.5 py-1 text-[11px] font-extrabold text-cyan-200 transition hover:bg-cyan-900/80"
          >
            📲 <span className="hidden sm:inline">{t.installAppBtn}</span>
          </button>
        )}
      </div>

      <div className="flex flex-wrap items-center gap-1.5">
        {navItems.map((item) => {
          const active = pathname === item.path
          return (
            <Link
              key={item.path}
              to={item.path}
              className={`relative isolate hidden rounded-xl px-3.5 py-1.5 text-sm font-semibold transition md:inline-block ${
                active
                  ? 'text-emerald-950'
                  : 'text-emerald-100/90 hover:bg-emerald-800/65 hover:text-white'
              }`}
            >
              {active && (
                <motion.span
                  layoutId="navActivePill"
                  transition={{ type: 'spring', stiffness: 380, damping: 28 }}
                  className="absolute inset-0 -z-10 rounded-xl bg-gradient-to-r from-emerald-400 via-lime-400 to-cyan-400 shadow-[0_0_20px_rgba(16,185,129,0.42)]"
                />
              )}
              {item.label}
            </Link>
          )
        })}

        <select
          value={activeFarm}
          onChange={(e) => setActiveFarm(e.target.value)}
          aria-label={t.farmLabel}
          className="hidden rounded-xl border border-emerald-400/30 bg-emerald-900/75 px-2.5 py-1.5 text-xs font-bold text-lime-200 focus:border-lime-400 focus:outline-none md:block"
        >
          {farms.map((f) => (
            <option key={f.id || f.name} value={f.name}>
              🌾 {f.name}
            </option>
          ))}
        </select>

        <Link
          to={userRole === 'admin' ? '/admin' : '/login'}
          title={
            userRole === 'admin'
              ? t.adminNavLabel
              : userRole === 'agronomist'
                ? t.farmRoleAgronomist
                : t.farmRoleFarmer
          }
          className={`hidden rounded-xl border px-2.5 py-1.5 text-[11px] font-extrabold transition sm:block ${
            userRole === 'admin'
              ? 'border-amber-400/50 bg-amber-950/75 text-amber-200'
              : userRole === 'agronomist'
                ? 'border-cyan-400/45 bg-cyan-950/75 text-cyan-200'
                : 'border-emerald-400/30 bg-emerald-900/60 text-emerald-100'
          }`}
        >
          {userRole === 'admin'
            ? `🛡️ ${t.adminNavLabel}`
            : userRole === 'agronomist'
              ? `🔬 ${t.farmRoleAgronomist}`
              : `🌱 ${t.farmRoleFarmer}`}
        </Link>

        {authUser ? (
          <div className="flex items-center gap-1.5">
            <Link
              to="/login"
              title={authUser.username ? `@${authUser.username}` : authUser.identifier}
              className="rounded-xl border border-emerald-400/35 bg-emerald-900/75 px-2.5 py-1.5 text-[11px] font-bold text-lime-200 hover:bg-emerald-800"
            >
              👤 {authUser.display_name || `@${authUser.username}` || authUser.identifier}
            </Link>
            <button
              type="button"
              onClick={logout}
              className="rounded-xl border border-rose-400/35 bg-rose-950/60 px-2.5 py-1.5 text-[11px] font-bold text-rose-200 hover:bg-rose-900/70"
            >
              {t.authLogoutBtn}
            </button>
          </div>
        ) : (
          <div className="flex items-center gap-1.5">
            <Link
              to="/login"
              className="rounded-xl border border-emerald-400/35 bg-emerald-900/75 px-2.5 py-1.5 text-[11px] font-bold text-lime-200 hover:bg-emerald-800"
            >
              🔑 {t.authSignInBtn}
            </Link>
            <Link
              to="/register"
              className="rounded-xl bg-gradient-to-r from-emerald-400 to-lime-400 px-2.5 py-1.5 text-[11px] font-extrabold text-emerald-950 hover:brightness-110"
            >
              {t.authRegisterBtn}
            </Link>
          </div>
        )}

        <select
          value={lang}
          onChange={(e) => setLang(e.target.value)}
          aria-label={t.chooseLanguageTitle}
          className="ml-1 rounded-xl border border-emerald-400/35 bg-emerald-900/80 px-2.5 py-1.5 text-xs font-bold text-emerald-50 shadow-sm focus:border-lime-400 focus:outline-none"
        >
          {LANGUAGES.map((item) => (
            <option key={item.code} value={item.code}>
              {item.label}
            </option>
          ))}
        </select>
      </div>
    </motion.nav>
  )
}
