import { Link } from 'react-router-dom'
import Navbar from '../components/Navbar'
import { useLanguage } from '../context/LanguageContext'

export default function NotFound() {
  const { t } = useLanguage()

  return (
    <div className="min-h-screen px-4 pb-12 pt-2 text-emerald-50">
      <Navbar />
      <div className="mx-auto mt-14 max-w-lg rounded-3xl border border-emerald-400/25 bg-emerald-950/75 p-10 text-center shadow-2xl backdrop-blur-2xl">
        <div className="text-5xl font-black text-lime-300">404</div>
        <h1 className="mt-3 text-2xl font-extrabold text-white">
          {t.notFoundTitle}
        </h1>
        <p className="mt-2 text-sm text-emerald-200/80">{t.notFoundDesc}</p>
        <div className="mt-6 flex flex-wrap justify-center gap-3">
          <Link
            to="/detect"
            className="rounded-xl bg-gradient-to-r from-emerald-400 to-lime-400 px-5 py-2.5 text-sm font-extrabold text-emerald-950"
          >
            📷 {t.startDetection}
          </Link>
          <Link
            to="/"
            className="rounded-xl border border-emerald-400/35 bg-emerald-900/60 px-5 py-2.5 text-sm font-bold text-emerald-100"
          >
            {t.backHomeBtn}
          </Link>
        </div>
      </div>
    </div>
  )
}
