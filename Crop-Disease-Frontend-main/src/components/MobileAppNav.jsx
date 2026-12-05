import { Link, useLocation } from 'react-router-dom'
import { useLanguage } from '../context/LanguageContext'

export default function MobileAppNav() {
  const { pathname } = useLocation()
  const { t } = useLanguage()

  const tabs = [
    { path: '/', icon: '🏠', label: t.appTabHome },
    { path: '/library', icon: '📚', label: t.navLibrary },
    { path: '/detect', icon: '📷', label: t.appTabScan, primary: true },
    { path: '/history', icon: '🕒', label: t.navHistory },
    { path: '/guide', icon: '📘', label: t.navGuide },
  ]

  return (
    <nav
      aria-label="Mobile App Navigation"
      className="no-print fixed inset-x-0 bottom-0 z-40 border-t border-emerald-400/25 bg-emerald-950/92 px-2 pb-[max(0.5rem,env(safe-area-inset-bottom))] pt-2 shadow-[0_-10px_30px_rgba(2,18,12,0.75)] backdrop-blur-2xl md:hidden"
    >
      <div className="mx-auto grid max-w-md grid-cols-5 items-end gap-1">
        {tabs.map((tab) => {
          const active = pathname === tab.path
          if (tab.primary) {
            return (
              <Link
                key={tab.path}
                to={tab.path}
                className={`-mt-4 flex flex-col items-center justify-center rounded-2xl border px-2 py-2 text-[11px] font-extrabold shadow-lg transition ${
                  active
                    ? 'border-lime-200 bg-gradient-to-br from-emerald-400 via-lime-400 to-cyan-400 text-emerald-950'
                    : 'border-emerald-300/60 bg-gradient-to-br from-emerald-500 to-lime-500 text-emerald-950'
                }`}
              >
                <span className="text-lg leading-none">{tab.icon}</span>
                <span className="mt-1 leading-none">{tab.label}</span>
              </Link>
            )
          }

          return (
            <Link
              key={tab.path}
              to={tab.path}
              className={`flex flex-col items-center justify-center rounded-xl py-1.5 text-[10px] font-bold transition ${
                active
                  ? 'bg-emerald-800/75 text-lime-300'
                  : 'text-emerald-200/80 hover:text-white'
              }`}
            >
              <span className="text-base leading-none">{tab.icon}</span>
              <span className="mt-1 truncate leading-none">{tab.label}</span>
            </Link>
          )
        })}
      </div>
    </nav>
  )
}
