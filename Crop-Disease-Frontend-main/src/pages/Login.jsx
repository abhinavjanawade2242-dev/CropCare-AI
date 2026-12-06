import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import Navbar from '../components/Navbar'
import PasswordInput from '../components/PasswordInput'
import { useFarm } from '../context/FarmContext'
import { useLanguage } from '../context/LanguageContext'

export default function Login() {
  const { t } = useLanguage()
  const { authUser, login, logout, requestOtp, verifyOtp, resetPassword } = useFarm()
  const navigate = useNavigate()

  const [identifier, setIdentifier] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [loading, setLoading] = useState(false)

  // Forgot password OTP reset state ('off' | 'email' | 'otp' | 'newpass')
  const [forgotStage, setForgotStage] = useState('off')
  const [resetEmail, setResetEmail] = useState('')
  const [resetChallenge, setResetChallenge] = useState(null)
  const [resetOtpCode, setResetOtpCode] = useState('')
  const [resetStageToken, setResetStageToken] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')

  const handleLoginSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setNotice('')
    setLoading(true)
    try {
      const loggedUser = await login({ identifier, password })
      navigate(loggedUser?.role === 'admin' ? '/admin' : '/detect')
    } catch (err) {
      setError(err.message || 'Sign in failed.')
    } finally {
      setLoading(false)
    }
  }

  const handleRequestResetOtp = async (e) => {
    e.preventDefault()
    setError('')
    setNotice('')
    setLoading(true)
    try {
      const res = await requestOtp({
        identifier: resetEmail,
        channel: 'auto',
        purpose: 'reset',
      })
      setResetChallenge(res)
      setForgotStage('otp')
      const via = res.channel === 'whatsapp' ? 'WhatsApp' : 'your email inbox'
      setNotice(`6-digit reset OTP sent to ${res.masked_target} via ${via}.`)
    } catch (err) {
      setError(err.message || 'Unable to send reset OTP.')
    } finally {
      setLoading(false)
    }
  }

  const handleVerifyResetOtp = async (e) => {
    e.preventDefault()
    if (!resetChallenge?.challenge_id) return
    setError('')
    setLoading(true)
    try {
      const res = await verifyOtp({
        challenge_id: resetChallenge.challenge_id,
        identifier: resetChallenge?.resolved_email || resetEmail,
        otp_code: resetOtpCode.trim(),
        purpose: 'reset',
      })
      setResetStageToken(res.verification_token)
      setForgotStage('newpass')
      setNotice(
        `${res.channel === 'whatsapp' ? 'WhatsApp' : 'Email'} OTP verified. Set your new password below.`
      )
    } catch (err) {
      setError(err.message || 'OTP verification failed.')
    } finally {
      setLoading(false)
    }
  }

  const handleResetPassword = async (e) => {
    e.preventDefault()
    setError('')
    if (newPassword.length < 8 || !/[A-Za-z]/.test(newPassword) || !/\d/.test(newPassword)) {
      setError('Password must be at least 8 characters and include a letter and a number.')
      return
    }
    if (newPassword !== confirmPassword) {
      setError('Passwords do not match.')
      return
    }
    setLoading(true)
    try {
      await resetPassword({
        email: resetChallenge?.resolved_email || resetEmail,
        reset_token: resetStageToken,
        new_password: newPassword,
      })
      setForgotStage('off')
      setIdentifier(resetEmail)
      setPassword('')
      setNewPassword('')
      setConfirmPassword('')
      setResetOtpCode('')
      setNotice('Password reset successful. Sign in with your username or email and new password.')
    } catch (err) {
      setError(err.message || 'Password reset failed.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen px-4 pb-12 pt-2 text-emerald-50">
      <Navbar />

      <div className="mx-auto mt-8 max-w-md rounded-2xl border border-emerald-400/30 bg-emerald-950/80 p-6 shadow-2xl backdrop-blur-2xl">
        <div className="mb-5 text-center">
          <h1 className="text-2xl font-extrabold text-white">🔐 {t.loginPageTitle}</h1>
          <p className="mt-1 text-xs text-emerald-200/80">{t.loginPageSubtitle}</p>
        </div>

        {authUser ? (
          <div className="space-y-4 text-xs">
            <div className="rounded-xl border border-emerald-400/30 bg-emerald-900/50 p-4">
              <p className="text-emerald-200/75">{t.authSignedInAs}</p>
              <p className="mt-1 text-base font-extrabold text-white">
                {authUser.display_name || authUser.username}
              </p>
              {authUser.username && (
                <p className="font-mono text-[11px] text-lime-200/90">@{authUser.username}</p>
              )}
              <p className="mt-0.5 text-emerald-100/80">{authUser.identifier}</p>
              <p className="mt-1 font-mono uppercase text-lime-300">
                Role: {authUser.role}
              </p>
              {authUser.role === 'agronomist' && (
                <div
                  className={`mt-2 rounded-lg border p-2.5 text-[11px] ${
                    authUser.is_verified
                      ? 'border-cyan-400/30 bg-cyan-950/50 text-cyan-200'
                      : 'border-amber-400/35 bg-amber-950/50 text-amber-200'
                  }`}
                >
                  <div className="font-bold">
                    {authUser.is_verified
                      ? `✓ ${t.authVerifiedOfficerBadge}`
                      : `⏳ ${t.pendingVerificationBadge}`}
                  </div>
                  <div>
                    ID: {authUser.license_id || '—'} · {authUser.qualification || '—'}
                  </div>
                  {!authUser.is_verified && (
                    <div className="mt-1 text-[10px] text-amber-100/80">
                      {t.pendingVerificationHint}
                    </div>
                  )}
                </div>
              )}
            </div>
            <div className="flex gap-2">
              <Link
                to={authUser.role === 'admin' ? '/admin' : '/detect'}
                className="flex-1 rounded-xl bg-gradient-to-r from-emerald-400 to-lime-400 py-2.5 text-center font-extrabold text-emerald-950"
              >
                {authUser.role === 'admin' ? `🛡️ ${t.adminNavLabel}` : t.navDetect}
              </Link>
              <button
                type="button"
                onClick={logout}
                className="flex-1 rounded-xl border border-rose-400/40 bg-rose-950/60 py-2.5 font-extrabold text-rose-200 hover:bg-rose-900/70"
              >
                {t.authLogoutBtn}
              </button>
            </div>
          </div>
        ) : forgotStage === 'off' ? (
          <form onSubmit={handleLoginSubmit} className="space-y-4 text-xs">
            <div>
              <label className="mb-1 block font-bold text-emerald-200">
                {t.loginUsernameOrEmailLabel}
              </label>
              <input
                type="text"
                required
                value={identifier}
                onChange={(e) => setIdentifier(e.target.value)}
                placeholder="username, name@example.com, or +91 98765 43210"
                className="w-full rounded-xl border border-emerald-400/30 bg-emerald-900/70 px-3 py-2.5 text-white placeholder-emerald-200/40 focus:outline-none focus:ring-1 focus:ring-lime-400"
              />
            </div>

            <div>
              <label className="mb-1 block font-bold text-emerald-200">
                {t.authPasswordLabel}
              </label>
              <PasswordInput
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                ariaLabel={t.authPasswordLabel}
              />
            </div>

            <div className="flex justify-end">
              <button
                type="button"
                onClick={() => {
                  setForgotStage('email')
                  setError('')
                  setNotice('')
                }}
                className="text-[11px] font-bold text-cyan-300 hover:underline"
              >
                {t.forgotPasswordBtn}
              </button>
            </div>

            {notice && (
              <p className="rounded-lg border border-lime-400/40 bg-emerald-900/60 px-3 py-2 text-lime-200">
                ✓ {notice}
              </p>
            )}
            {error && (
              <p className="rounded-lg border border-rose-400/40 bg-rose-950/60 px-3 py-2 text-rose-200">
                {error}
              </p>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-xl bg-gradient-to-r from-emerald-500 to-lime-400 py-2.5 font-extrabold text-emerald-950 shadow-lg hover:brightness-110 disabled:opacity-60"
            >
              {loading ? '...' : t.authSignInBtn}
            </button>

            <p className="pt-2 text-center text-xs text-emerald-200/80">
              {t.loginNoAccountPrompt}{' '}
              <Link to="/register" className="font-extrabold text-lime-300 hover:underline">
                {t.authRegisterBtn} →
              </Link>
            </p>
          </form>
        ) : (
          <div className="space-y-4 text-xs">
            <div className="flex items-center justify-between border-b border-emerald-500/20 pb-2">
              <span className="font-extrabold text-amber-300">🔑 {t.forgotPasswordTitle}</span>
              <button
                type="button"
                onClick={() => {
                  setForgotStage('off')
                  setError('')
                }}
                className="text-[11px] font-bold text-emerald-200 underline"
              >
                ← {t.authSignInBtn}
              </button>
            </div>

            {forgotStage === 'email' && (
              <form onSubmit={handleRequestResetOtp} className="space-y-3">
                <label className="block font-bold text-emerald-200">
                  {t.loginUsernameOrEmailLabel}
                </label>
                <input
                  type="text"
                  required
                  value={resetEmail}
                  onChange={(e) => setResetEmail(e.target.value)}
                  placeholder="username, name@example.com, or +91 98765 43210"
                  className="w-full rounded-xl border border-emerald-400/30 bg-emerald-900/70 px-3 py-2.5 text-white"
                />
                <button
                  type="submit"
                  disabled={loading}
                  className="w-full rounded-xl bg-amber-400 py-2.5 font-extrabold text-emerald-950"
                >
                  {loading ? '...' : t.authSendOtpBtn}
                </button>
              </form>
            )}

            {forgotStage === 'otp' && (
              <form onSubmit={handleVerifyResetOtp} className="space-y-3">
                <label className="block font-bold text-emerald-200">
                  {t.authOtpInputLabel}
                </label>
                <input
                  type="text"
                  required
                  maxLength={6}
                  value={resetOtpCode}
                  onChange={(e) => setResetOtpCode(e.target.value.replace(/\D/g, '').slice(0, 6))}
                  placeholder="6-digit OTP"
                  className="w-full rounded-xl border border-lime-400/45 bg-emerald-950 px-3 py-2.5 text-center font-mono text-base tracking-[0.35em] text-lime-300"
                />
                <button
                  type="submit"
                  disabled={loading}
                  className="w-full rounded-xl bg-gradient-to-r from-emerald-500 to-lime-400 py-2.5 font-extrabold text-emerald-950"
                >
                  {loading ? '...' : t.authVerifyOtpBtn}
                </button>
              </form>
            )}

            {forgotStage === 'newpass' && (
              <form onSubmit={handleResetPassword} className="space-y-3">
                <div>
                  <label className="mb-1 block font-bold text-emerald-200">
                    {t.newPasswordLabel}
                  </label>
                  <PasswordInput
                    minLength={8}
                    value={newPassword}
                    onChange={(e) => setNewPassword(e.target.value)}
                    ariaLabel={t.newPasswordLabel}
                  />
                </div>
                <div>
                  <label className="mb-1 block font-bold text-emerald-200">
                    {t.confirmPasswordLabel}
                  </label>
                  <PasswordInput
                    minLength={8}
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    ariaLabel={t.confirmPasswordLabel}
                  />
                </div>
                <button
                  type="submit"
                  disabled={loading}
                  className="w-full rounded-xl bg-gradient-to-r from-emerald-500 to-lime-400 py-2.5 font-extrabold text-emerald-950"
                >
                  {loading ? '...' : t.resetPasswordBtn}
                </button>
              </form>
            )}

            {notice && (
              <p className="rounded-lg border border-lime-400/40 bg-emerald-900/60 px-3 py-2 text-lime-200">
                ✓ {notice}
              </p>
            )}
            {error && (
              <p className="rounded-lg border border-rose-400/40 bg-rose-950/60 px-3 py-2 text-rose-200">
                {error}
              </p>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
