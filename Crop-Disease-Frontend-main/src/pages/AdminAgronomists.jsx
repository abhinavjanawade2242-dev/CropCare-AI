import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import Navbar from '../components/Navbar'
import {
  fetchAdminAgronomists,
  openAdminAgronomistDocument,
  rejectAdminAgronomist,
  verifyAdminAgronomist,
} from '../api/client'
import { useFarm } from '../context/FarmContext'
import { useLanguage } from '../context/LanguageContext'

export default function AdminAgronomists() {
  const { authUser } = useFarm()
  const { t } = useLanguage()

  const isAdmin = authUser?.role === 'admin'

  const [agronomists, setAgronomists] = useState([])
  const [busyId, setBusyId] = useState(null)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  const reloadApplicants = useCallback(async () => {
    const data = await fetchAdminAgronomists()
    setAgronomists(Array.isArray(data?.agronomists) ? data.agronomists : [])
  }, [])

  useEffect(() => {
    if (!isAdmin) return undefined
    let cancelled = false
    fetchAdminAgronomists()
      .then((data) => {
        if (cancelled) return
        setAgronomists(Array.isArray(data?.agronomists) ? data.agronomists : [])
      })
      .catch((err) => {
        if (cancelled) return
        setError(err.message || 'Could not load registered agronomists.')
      })
    return () => {
      cancelled = true
    }
  }, [isAdmin])

  const handleConfirm = async (item) => {
    setError('')
    setNotice('')
    setBusyId(item.id)
    try {
      await verifyAdminAgronomist(item.id)
      setNotice(
        `Confirmed @${item.username || item.identifier} (${item.license_id}) as a verified Agronomist.`
      )
      await reloadApplicants()
    } catch (err) {
      setError(err.message || 'Could not verify agronomist.')
      await reloadApplicants().catch(() => {})
    } finally {
      setBusyId(null)
    }
  }

  const handleReject = async (item) => {
    setError('')
    setNotice('')
    setBusyId(item.id)
    try {
      await rejectAdminAgronomist(item.id)
      setNotice(
        `Removed agronomist account ${item.display_name || item.username || item.identifier} (@${item.username || 'user'}).`
      )
      await reloadApplicants()
    } catch (err) {
      setError(err.message || 'Could not remove agronomist.')
      await reloadApplicants().catch(() => {})
    } finally {
      setBusyId(null)
    }
  }

  const handleViewDocument = async (item) => {
    setError('')
    try {
      await openAdminAgronomistDocument(item.id)
    } catch (err) {
      setError(err.message || 'Unable to load credential document.')
    }
  }

  const pendingCount = agronomists.filter((a) => !a.is_verified).length
  const verifiedCount = agronomists.filter((a) => a.is_verified).length

  return (
    <div className="min-h-screen px-4 pb-12 pt-2 text-emerald-50">
      <Navbar />

      <div className="mx-auto mt-6 max-w-4xl space-y-6">
        <div className="rounded-2xl border border-emerald-400/30 bg-emerald-950/80 p-6 shadow-2xl backdrop-blur-2xl">
          <div className="text-center">
            <h1 className="text-2xl font-extrabold text-white">🛡️ {t.adminTitle}</h1>
            <p className="mt-1 text-xs text-emerald-200/80">{t.adminSubtitle}</p>
          </div>

          {!isAdmin ? (
            <div className="mt-6 rounded-xl border border-amber-400/40 bg-amber-950/50 p-5 text-center text-xs">
              <p className="font-bold text-amber-200">{t.adminRestricted}</p>
              <Link
                to="/login"
                className="mt-4 inline-block rounded-xl bg-gradient-to-r from-emerald-500 to-lime-400 px-5 py-2.5 font-extrabold text-emerald-950 shadow-lg hover:brightness-110"
              >
                {t.navLogin || 'Sign In'}
              </Link>
            </div>
          ) : (
            <div className="mt-6 space-y-5">
              {error && (
                <p className="rounded-lg border border-rose-400/40 bg-rose-950/60 px-3 py-2 text-xs text-rose-200">
                  {error}
                </p>
              )}
              {notice && (
                <p className="rounded-lg border border-lime-400/40 bg-lime-950/50 px-3 py-2 text-xs text-lime-200">
                  {notice}
                </p>
              )}

              <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-emerald-400/20 bg-emerald-900/35 px-4 py-3 text-xs">
                <span className="font-extrabold text-white">
                  Registered Agronomists ({agronomists.length})
                </span>
                <div className="flex items-center gap-2">
                  <span className="rounded-full border border-amber-400/40 bg-amber-950/60 px-2.5 py-0.5 font-bold text-amber-200">
                    ⏳ Pending: {pendingCount}
                  </span>
                  <span className="rounded-full border border-lime-400/40 bg-lime-950/50 px-2.5 py-0.5 font-bold text-lime-200">
                    ✓ Confirmed: {verifiedCount}
                  </span>
                  <button
                    type="button"
                    onClick={() => reloadApplicants().catch((err) => setError(err.message))}
                    className="rounded-lg border border-emerald-400/35 bg-emerald-950/70 px-2.5 py-0.5 font-bold text-emerald-100 hover:bg-emerald-800"
                  >
                    ↻ Refresh
                  </button>
                </div>
              </div>

              {agronomists.length === 0 ? (
                <p className="rounded-xl border border-emerald-400/20 bg-emerald-900/30 p-5 text-center text-xs text-emerald-200/75">
                  {t.adminEmptyApplicants}
                </p>
              ) : (
                <div className="space-y-3">
                  {agronomists.map((item) => {
                    const isBusy = busyId === item.id
                    const fullName = item.display_name || item.username || item.identifier
                    return (
                      <div
                        key={item.id}
                        className="flex flex-col justify-between gap-3 rounded-xl border border-emerald-400/25 bg-emerald-900/50 p-4 text-xs sm:flex-row sm:items-center"
                      >
                        <div className="space-y-1">
                          <div className="flex flex-wrap items-center gap-2">
                            <span className="text-sm font-extrabold text-white">
                              👤 {fullName}
                            </span>
                            {item.username && (
                              <span className="font-mono text-emerald-200/80">
                                @{item.username}
                              </span>
                            )}
                            <span
                              className={`rounded-full px-2.5 py-0.5 text-[10px] font-extrabold ${
                                item.is_verified
                                  ? 'border border-lime-400/45 bg-lime-950/60 text-lime-200'
                                  : 'border border-amber-400/45 bg-amber-950/60 text-amber-200'
                              }`}
                            >
                              {item.is_verified
                                ? `✓ ${t.adminStatusVerified}`
                                : `⏳ ${t.adminStatusPending}`}
                            </span>
                          </div>

                          <p className="text-[11px] text-emerald-100/85">
                            <span className="font-mono font-bold text-cyan-200">
                              {item.license_id || '—'}
                            </span>{' '}
                            • {item.qualification || '—'}
                            {item.issuing_body ? ` • ${item.issuing_body}` : ''}
                            {item.dob ? ` • DOB: ${item.dob}` : ''}
                          </p>

                          <div className="flex flex-wrap items-center gap-3 text-[11px] text-emerald-200/75">
                            <span>{item.identifier}</span>
                            {item.document_url && (
                              <button
                                type="button"
                                onClick={() => handleViewDocument(item)}
                                className="font-bold text-cyan-300 underline hover:text-cyan-200"
                              >
                                📄 {t.adminViewDocBtn} ↗
                              </button>
                            )}
                          </div>
                        </div>

                        <div className="flex shrink-0 items-center gap-2">
                          {!item.is_verified && (
                            <button
                              type="button"
                              disabled={isBusy}
                              onClick={() => handleConfirm(item)}
                              className="rounded-lg bg-gradient-to-r from-emerald-400 to-lime-400 px-3 py-1.5 font-extrabold text-emerald-950 hover:brightness-110 disabled:opacity-50"
                            >
                              {isBusy ? '...' : `✓ ${t.adminConfirmBtn}`}
                            </button>
                          )}
                          <button
                            type="button"
                            disabled={isBusy}
                            onClick={() => handleReject(item)}
                            className="rounded-lg border border-rose-400/50 bg-rose-950/70 px-3 py-1.5 font-bold text-rose-200 hover:bg-rose-900/80 disabled:opacity-50"
                          >
                            {isBusy
                              ? '...'
                              : item.is_verified
                                ? t.adminRemoveBtn
                                : t.adminRejectBtn}
                          </button>
                        </div>
                      </div>
                    )
                  })}
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
