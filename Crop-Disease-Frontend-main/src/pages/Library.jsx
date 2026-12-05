import { useEffect, useMemo, useState } from 'react'
import { motion } from 'framer-motion'
import {
  fetchSupportedClasses,
  fetchTreatmentByClass,
} from '../api/client'
import ConditionSummary from '../components/ConditionSummary'
import Navbar from '../components/Navbar'
import PageMotionBanner from '../components/PageMotionBanner'
import TreatmentCard from '../components/TreatmentCard'
import VoiceInputButton from '../components/VoiceInputButton'
import { useLanguage } from '../context/LanguageContext'

const ALL_CROPS_KEY = '__ALL__'

export default function Library() {
  const { lang, t } = useLanguage()
  const [classes, setClasses] = useState([])
  const [loadingList, setLoadingList] = useState(true)
  const [error, setError] = useState('')
  const [search, setSearch] = useState('')
  const [selectedCrop, setSelectedCrop] = useState(ALL_CROPS_KEY)

  const [activeKey, setActiveKey] = useState(null)
  const [treatment, setTreatment] = useState(null)
  const [loadingTreatment, setLoadingTreatment] = useState(false)

  useEffect(() => {
    let ignore = false

    async function loadClasses() {
      try {
        setLoadingList(true)
        setError('')
        const data = await fetchSupportedClasses(lang, true)
        if (!ignore) {
          setClasses(data.classes || [])
          setSelectedCrop(ALL_CROPS_KEY)
        }
      } catch (err) {
        if (!ignore) {
          setError(err.message || t.loadClassesError)
        }
      } finally {
        if (!ignore) {
          setLoadingList(false)
        }
      }
    }

    loadClasses()
    return () => {
      ignore = true
    }
  }, [lang, t.loadClassesError])

  useEffect(() => {
    if (!activeKey) return
    let ignore = false

    async function loadActiveTreatment() {
      try {
        setLoadingTreatment(true)
        const data = await fetchTreatmentByClass(activeKey, lang)
        if (!ignore) {
          setTreatment(data.treatment || null)
        }
      } catch (err) {
        if (!ignore) {
          setError(err.message || t.loadTreatmentError)
        }
      } finally {
        if (!ignore) {
          setLoadingTreatment(false)
        }
      }
    }

    loadActiveTreatment()
    return () => {
      ignore = true
    }
  }, [activeKey, lang, t.loadTreatmentError])

  const crops = useMemo(() => {
    const unique = Array.from(new Set(classes.map((c) => c.crop))).sort()
    return [ALL_CROPS_KEY, ...unique]
  }, [classes])

  const filteredClasses = useMemo(() => {
    const query = search.trim().toLowerCase()
    return classes.filter((item) => {
      const matchesCrop =
        selectedCrop === ALL_CROPS_KEY || item.crop === selectedCrop
      const matchesQuery =
        !query ||
        item.disease_name.toLowerCase().includes(query) ||
        item.crop.toLowerCase().includes(query) ||
        item.disease.toLowerCase().includes(query)
      return matchesCrop && matchesQuery
    })
  }, [classes, search, selectedCrop])

  const activeItem = useMemo(
    () => classes.find((c) => c.class_key === activeKey) || null,
    [classes, activeKey]
  )

  return (
    <div className="min-h-screen px-4 pb-12 pt-2 text-emerald-50">
      <Navbar />

      <div className="mx-auto max-w-6xl">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: -16 }}
          animate={{ opacity: 1, y: 0 }}
          className="text-center"
        >
          <h1 className="text-3xl font-extrabold tracking-tight text-white md:text-4xl">
            {t.libraryTitle}
          </h1>
          <p className="mt-2 text-emerald-200/80">{t.librarySubtitle}</p>
        </motion.div>

        <PageMotionBanner variant="library" compact />

        {error && (
          <div className="mx-auto mt-6 max-w-3xl rounded-xl border border-rose-400/40 bg-rose-950/60 p-4 text-sm text-rose-200">
            {error}
          </div>
        )}

        {/* Search & Filter Controls */}
        <div className="mt-8 rounded-2xl border border-emerald-400/25 bg-emerald-950/65 p-6 shadow-[0_14px_40px_rgba(0,0,0,0.35)] backdrop-blur-2xl">
          <div className="flex flex-wrap items-center gap-2.5">
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder={t.searchPlaceholder}
              className="flex-1 rounded-xl border border-emerald-400/30 bg-emerald-900/50 px-4 py-3 text-sm text-white placeholder-emerald-200/50 focus:border-lime-400 focus:outline-none"
            />
            <VoiceInputButton
              onTranscript={(spoken) => setSearch(spoken)}
              className="py-3"
            />
          </div>

          <div className="mt-4 flex flex-wrap gap-2">
            {crops.map((crop) => (
              <button
                key={crop}
                type="button"
                onClick={() => setSelectedCrop(crop)}
                className={`rounded-full px-3.5 py-1.5 text-xs font-semibold transition ${
                  selectedCrop === crop
                    ? 'bg-gradient-to-r from-emerald-400 to-lime-400 text-emerald-950 shadow'
                    : 'border border-emerald-400/20 bg-emerald-900/50 text-emerald-100 hover:bg-emerald-800/70'
                }`}
              >
                {crop === ALL_CROPS_KEY ? t.allCrops : crop}
              </button>
            ))}
          </div>
        </div>

        {/* Main Split Layout */}
        <div className="mt-8 grid gap-6 lg:grid-cols-12">
          {/* Disease List */}
          <div className="space-y-3 lg:col-span-5">
            {loadingList ? (
              <div className="rounded-xl border border-emerald-400/20 bg-emerald-950/60 p-6 text-center text-sm text-emerald-200/80">
                {t.loadingText}
              </div>
            ) : filteredClasses.length === 0 ? (
              <div className="rounded-xl border border-emerald-400/20 bg-emerald-950/60 p-6 text-center text-sm text-emerald-200/80">
                {t.noMatchingDiseases}
              </div>
            ) : (
              filteredClasses.map((item) => {
                const isSelected = activeKey === item.class_key
                return (
                  <motion.button
                    key={item.class_key}
                    type="button"
                    whileHover={{ x: 4, scale: 1.01 }}
                    whileTap={{ scale: 0.99 }}
                    onClick={() => setActiveKey(item.class_key)}
                    className={`w-full rounded-xl border p-4 text-left backdrop-blur-xl transition ${
                      isSelected
                        ? 'border-lime-300 bg-emerald-900/85 shadow-[0_0_24px_rgba(52,211,153,0.28)]'
                        : 'border-emerald-400/20 bg-emerald-950/60 hover:border-emerald-400/50'
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-bold uppercase tracking-wider text-lime-300">
                        {item.crop}
                      </span>
                      <span className="font-mono text-[11px] text-emerald-300/60">
                        #{item.disease_id}
                      </span>
                    </div>
                    <p className="mt-1 font-bold text-white">{item.disease}</p>
                  </motion.button>
                )
              })
            )}
          </div>

          {/* Treatment Detail Panel */}
          <div className="lg:col-span-7">
            <div className="sticky top-20 rounded-2xl border border-emerald-400/25 bg-emerald-950/70 p-6 shadow-[0_20px_50px_rgba(0,0,0,0.4)] backdrop-blur-2xl">
              {!activeItem ? (
                <div className="py-12 text-center text-emerald-200/75">
                  <p className="text-lg font-semibold text-white">
                    {t.selectCondition}
                  </p>
                  <p className="mt-1 text-sm">{t.selectConditionHint}</p>
                </div>
              ) : (
                <div>
                  <span className="rounded-full border border-emerald-400/35 bg-emerald-900/70 px-3 py-1 text-xs font-bold text-lime-300">
                    {activeItem.crop}
                  </span>
                  <h2 className="mt-3 text-2xl font-extrabold text-white">
                    {activeItem.disease_name}
                  </h2>

                  {loadingTreatment ? (
                    <p className="mt-6 text-sm text-emerald-200/75">
                      {t.loadingTreatment}
                    </p>
                  ) : (
                    <>
                      <ConditionSummary
                        cause={treatment?.cause}
                        summary={treatment?.summary}
                        title={activeItem.disease_name}
                      />
                      <TreatmentCard
                        key={activeItem.class_key}
                        treatment={treatment}
                        conditionKey={activeItem.class_key}
                      />
                    </>
                  )}
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
