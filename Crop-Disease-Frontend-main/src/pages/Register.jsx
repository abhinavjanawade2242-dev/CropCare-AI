import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import Navbar from '../components/Navbar'
import PasswordInput from '../components/PasswordInput'
import { useFarm } from '../context/FarmContext'
import { useLanguage } from '../context/LanguageContext'

const QUALIFICATIONS = [
  'M.Sc. (Plant Pathology)',
  'Ph.D. (Agronomy)',
  'B.Sc. (Agriculture)',
  'M.Sc. (Agronomy)',
  'State Agricultural Officer Certificate',
]

const USERNAME_RE = /^[A-Za-z0-9_]{3,30}$/

export default function Register() {
  const { t } = useLanguage()
  const { requestOtp, verifyOtp, register } = useFarm()
  const navigate = useNavigate()

  // Stage flow: 'email' -> 'otp' -> 'credentials'
  const [stage, setStage] = useState('email')
  const [contactChannel, setContactChannel] = useState('email') // 'email' | 'whatsapp'
  const [email, setEmail] = useState('')
  const [otpChallenge, setOtpChallenge] = useState(null)
  const [otpCode, setOtpCode] = useState('')
  const [verificationToken, setVerificationToken] = useState('')

  // Step 2: Set username, password, role & expert documents
  const [username, setUsername] = useState('')
  const [displayName, setDisplayName] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [role, setRole] = useState('farmer')
  const [licenseId, setLicenseId] = useState('')
  const [dob, setDob] = useState('')
  const [qualification, setQualification] = useState(QUALIFICATIONS[0])
  const [issuingBody, setIssuingBody] = useState('')
  const [docFile, setDocFile] = useState(null)

  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [loading, setLoading] = useState(false)

  const handleSendOtp = async (e) => {
    e.preventDefault()
    setError('')
    setNotice('')
    setLoading(true)
    try {
      const res = await requestOtp({
        identifier: email,
        channel: contactChannel,
        purpose: 'register',
      })
      setOtpChallenge(res)
      setStage('otp')
      const viaLabel = res.channel === 'whatsapp' ? 'WhatsApp' : 'your email inbox'
      setNotice(`Verification OTP sent to ${res.masked_target} via ${viaLabel}.`)
    } catch (err) {
      setError(err.message || `Could not send ${contactChannel === 'whatsapp' ? 'WhatsApp' : 'email'} OTP.`)
    } finally {
      setLoading(false)
    }
  }

  const handleVerifyOtp = async (e) => {
    e.preventDefault()
    if (!otpChallenge?.challenge_id) return
    setError('')
    setLoading(true)
    try {
      const res = await verifyOtp({
        challenge_id: otpChallenge.challenge_id,
        identifier: email,
        otp_code: otpCode.trim(),
        purpose: 'register',
      })
      if (res.identifier || res.email) {
        setEmail(res.identifier || res.email)
      }
      setVerificationToken(res.verification_token)
      setStage('credentials')
      setNotice(
        `${res.channel === 'whatsapp' ? 'WhatsApp mobile' : 'Email'} verified! Now set your unique username and password.`
      )
    } catch (err) {
      setError(err.message || 'OTP verification failed.')
    } finally {
      setLoading(false)
    }
  }

  const handleCompleteRegistration = async (e) => {
    e.preventDefault()
    setError('')
    if (!USERNAME_RE.test(username.trim())) {
      setError(t.usernameRuleHint)
      return
    }
    if (password.length < 8 || !/[A-Za-z]/.test(password) || !/\d/.test(password)) {
      setError('Password must be at least 8 characters and include a letter and a number.')
      return
    }
    if (password !== confirmPassword) {
      setError('Passwords do not match.')
      return
    }
    if (role === 'agronomist' && !docFile) {
      setError(t.expertDocRequiredErr)
      return
    }
    setLoading(true)
    try {
      await register({
        email,
        verification_token: verificationToken,
        username: username.trim(),
        password,
        display_name: displayName.trim(),
        role,
        license_id: role === 'agronomist' ? licenseId.trim() : '',
        dob: role === 'agronomist' ? dob : '',
        qualification: role === 'agronomist' ? qualification : '',
        issuing_body: role === 'agronomist' ? issuingBody.trim() : '',
        document: role === 'agronomist' ? docFile : null,
      })
      navigate(role === 'agronomist' ? '/login' : '/detect')
    } catch (err) {
      setError(err.message || 'Registration failed.')
    } finally {
      setLoading(false)
    }
  }

  const usernameValid = !username || USERNAME_RE.test(username.trim())

  return (
    <div className="min-h-screen px-4 pb-12 pt-2 text-emerald-50">
      <Navbar />

      <div className="mx-auto mt-6 max-w-lg rounded-2xl border border-emerald-400/30 bg-emerald-950/80 p-6 shadow-2xl backdrop-blur-2xl">
        <div className="mb-5 text-center">
          <h1 className="text-2xl font-extrabold text-white">🌱 {t.registerPageTitle}</h1>
          <p className="mt-1 text-xs text-emerald-200/80">{t.registerPageSubtitle}</p>
        </div>

        {/* Stepper Header */}
        <div className="mb-5 grid grid-cols-2 gap-2 text-center text-[11px] font-bold">
          <div
            className={`rounded-lg border px-2 py-1.5 ${
              stage !== 'credentials'
                ? 'border-lime-400 bg-lime-400/20 text-lime-200'
                : 'border-emerald-500/40 bg-emerald-900/50 text-emerald-300'
            }`}
          >
            1. {contactChannel === 'whatsapp' ? t.registerStepMobile : t.registerStepEmail}{' '}
            {stage === 'credentials' ? '✓' : ''}
          </div>
          <div
            className={`rounded-lg border px-2 py-1.5 ${
              stage === 'credentials'
                ? 'border-lime-400 bg-lime-400/20 text-lime-200'
                : 'border-emerald-500/20 bg-emerald-900/30 text-emerald-200/55'
            }`}
          >
            2. {t.registerStepAccount}
          </div>
        </div>

        {stage === 'email' && (
          <form onSubmit={handleSendOtp} className="space-y-4 text-xs">
            <div className="grid grid-cols-2 gap-2 rounded-xl border border-emerald-400/25 bg-emerald-900/40 p-1">
              <button
                type="button"
                onClick={() => {
                  setContactChannel('email')
                  setEmail('')
                  setError('')
                  setNotice('')
                }}
                className={`rounded-lg px-3 py-2 font-bold transition ${
                  contactChannel === 'email'
                    ? 'bg-emerald-500 text-emerald-950 shadow'
                    : 'text-emerald-200/80 hover:bg-emerald-800/40'
                }`}
              >
                ✉️ {t.authMethodEmail}
              </button>
              <button
                type="button"
                onClick={() => {
                  setContactChannel('whatsapp')
                  setEmail('')
                  setError('')
                  setNotice('')
                }}
                className={`rounded-lg px-3 py-2 font-bold transition ${
                  contactChannel === 'whatsapp'
                    ? 'bg-lime-400 text-emerald-950 shadow'
                    : 'text-emerald-200/80 hover:bg-emerald-800/40'
                }`}
              >
                💬 {t.authMethodWhatsApp}
              </button>
            </div>

            <div>
              <label className="mb-1 block font-bold text-emerald-200">
                {contactChannel === 'whatsapp' ? t.authMobileLabel : t.authIdentifierLabel}
              </label>
              <input
                type={contactChannel === 'whatsapp' ? 'tel' : 'email'}
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder={
                  contactChannel === 'whatsapp' ? '+91 98765 43210' : 'name@example.com'
                }
                className="w-full rounded-xl border border-emerald-400/30 bg-emerald-900/70 px-3 py-2.5 text-white placeholder-emerald-200/40"
              />
              {contactChannel === 'whatsapp' && (
                <p className="mt-1.5 text-[11px] font-medium text-lime-200/85">
                  💬 {t.authWhatsappOnlyHint}
                </p>
              )}
            </div>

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
              {loading
                ? '...'
                : contactChannel === 'whatsapp'
                  ? t.authSendWhatsAppOtpBtn
                  : t.authSendOtpBtn}
            </button>
          </form>
        )}

        {stage === 'otp' && (
          <form onSubmit={handleVerifyOtp} className="space-y-4 text-xs">
            <div className="rounded-xl border border-lime-400/35 bg-emerald-900/50 p-3">
              <p className="font-bold text-lime-300">
                {otpChallenge?.channel === 'whatsapp' ? '💬' : '📩'} {t.authOtpSentLabel}:{' '}
                {otpChallenge?.masked_target || email}
              </p>
              <p className="mt-1 text-[11px] text-emerald-100/80">
                {otpChallenge?.channel === 'whatsapp'
                  ? 'Enter the 6-digit verification code sent to your WhatsApp messages.'
                  : 'Enter the 6-digit verification code sent exclusively to your inbox.'}
              </p>
            </div>

            <div>
              <label className="mb-1 block font-bold text-emerald-200">
                {t.authOtpInputLabel}
              </label>
              <input
                type="text"
                required
                maxLength={6}
                value={otpCode}
                onChange={(e) => setOtpCode(e.target.value.replace(/\D/g, '').slice(0, 6))}
                placeholder="6-digit OTP"
                className="w-full rounded-xl border border-lime-400/45 bg-emerald-950 px-3 py-2.5 text-center font-mono text-base tracking-[0.35em] text-lime-300"
              />
            </div>

            {error && (
              <p className="rounded-lg border border-rose-400/40 bg-rose-950/60 px-3 py-2 text-rose-200">
                {error}
              </p>
            )}

            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => {
                  setStage('email')
                  setOtpCode('')
                  setError('')
                }}
                className="rounded-xl border border-emerald-400/35 px-4 py-2.5 font-bold text-emerald-200"
              >
                ↺ {t.authChangeDetailsBtn}
              </button>
              <button
                type="submit"
                disabled={loading || otpCode.length !== 6}
                className="flex-1 rounded-xl bg-gradient-to-r from-emerald-500 to-lime-400 py-2.5 font-extrabold text-emerald-950 disabled:opacity-60"
              >
                {loading ? '...' : t.authVerifyOtpBtn}
              </button>
            </div>
          </form>
        )}

        {stage === 'credentials' && (
          <form onSubmit={handleCompleteRegistration} className="space-y-3.5 text-xs">
            {notice && (
              <p className="rounded-lg border border-lime-400/40 bg-emerald-900/60 px-3 py-2 text-lime-200">
                ✓ {notice}
              </p>
            )}

            <div>
              <label className="mb-1 block font-bold text-emerald-200">
                {t.usernameLabel}
              </label>
              <input
                type="text"
                required
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="e.g. kisan_ravi_01"
                className="w-full rounded-xl border border-emerald-400/30 bg-emerald-900/70 px-3 py-2 font-mono text-white"
              />
              <p className={`mt-1 text-[11px] ${usernameValid ? 'text-emerald-200/70' : 'text-rose-300 font-bold'}`}>
                {t.usernameRuleHint}
              </p>
            </div>

            <div>
              <label className="mb-1 block font-bold text-emerald-200">
                {t.authDisplayNameLabel}{role === 'agronomist' ? ' *' : ''}
              </label>
              <input
                type="text"
                required={role === 'agronomist'}
                value={displayName}
                onChange={(e) => setDisplayName(e.target.value)}
                placeholder="Full Name (e.g. Dr. Kavitha Rao)"
                className="w-full rounded-xl border border-emerald-400/30 bg-emerald-900/70 px-3 py-2 text-white"
              />
            </div>

            <div>
              <label className="mb-1 block font-bold text-emerald-200">
                Role
              </label>
              <select
                value={role}
                onChange={(e) => setRole(e.target.value)}
                className="w-full rounded-xl border border-emerald-400/30 bg-emerald-900/90 px-3 py-2 text-white"
              >
                <option value="farmer">{t.farmRoleFarmer}</option>
                <option value="agronomist">{t.farmRoleAgronomist}</option>
              </select>
            </div>

            {role === 'agronomist' && (
              <div className="space-y-2.5 rounded-xl border border-cyan-400/35 bg-cyan-950/40 p-3.5">
                <p className="font-extrabold text-cyan-300">
                  🎓 {t.authOfficerCredsTitle}
                </p>
                <div>
                  <label className="mb-1 block text-[11px] font-bold text-cyan-100">
                    {t.authLicenseIdLabel}
                  </label>
                  <input
                    type="text"
                    required
                    value={licenseId}
                    onChange={(e) => setLicenseId(e.target.value)}
                    placeholder="e.g. ICAR-KAR-2021-4092"
                    className="w-full rounded-lg border border-cyan-400/30 bg-emerald-950 px-2.5 py-1.5 font-mono text-white"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-[11px] font-bold text-cyan-100">
                    {t.authDobLabel}
                  </label>
                  <input
                    type="date"
                    required
                    value={dob}
                    onChange={(e) => setDob(e.target.value)}
                    className="w-full rounded-lg border border-cyan-400/30 bg-emerald-950 px-2.5 py-1.5 font-mono text-white"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-[11px] font-bold text-cyan-100">
                    {t.authQualificationLabel}
                  </label>
                  <select
                    value={qualification}
                    onChange={(e) => setQualification(e.target.value)}
                    className="w-full rounded-lg border border-cyan-400/30 bg-emerald-950 px-2.5 py-1.5 text-white"
                  >
                    {QUALIFICATIONS.map((q) => (
                      <option key={q} value={q}>
                        {q}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="mb-1 block text-[11px] font-bold text-cyan-100">
                    Issuing Body / Agricultural Board
                  </label>
                  <input
                    type="text"
                    value={issuingBody}
                    onChange={(e) => setIssuingBody(e.target.value)}
                    placeholder="e.g. ICAR / State Dept. of Agriculture"
                    className="w-full rounded-lg border border-cyan-400/30 bg-emerald-950 px-2.5 py-1.5 text-white"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-[11px] font-bold text-cyan-100">
                    📄 {t.expertDocUploadLabel}
                  </label>
                  <input
                    type="file"
                    required
                    accept=".pdf,image/jpeg,image/png"
                    onChange={(e) => setDocFile(e.target.files?.[0] || null)}
                    className="w-full rounded-lg border border-cyan-400/30 bg-emerald-950 px-2.5 py-1.5 text-[11px] text-cyan-100 file:mr-2 file:rounded file:border-0 file:bg-cyan-400 file:px-2 file:py-1 file:font-bold file:text-emerald-950"
                  />
                  <p className="mt-1.5 text-[10px] text-amber-200/85">
                    ⏳ {t.pendingVerificationHint}
                  </p>
                </div>
              </div>
            )}

            <div className="grid gap-3 sm:grid-cols-2">
              <div>
                <label className="mb-1 block font-bold text-emerald-200">
                  {t.authPasswordLabel}
                </label>
                <PasswordInput
                  minLength={8}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  ariaLabel={t.authPasswordLabel}
                  className="w-full rounded-xl border border-emerald-400/30 bg-emerald-900/70 px-3 py-2 pr-11 text-white focus:outline-none focus:ring-1 focus:ring-lime-400"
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
                  className="w-full rounded-xl border border-emerald-400/30 bg-emerald-900/70 px-3 py-2 pr-11 text-white focus:outline-none focus:ring-1 focus:ring-lime-400"
                />
              </div>
            </div>

            {error && (
              <p className="rounded-lg border border-rose-400/40 bg-rose-950/60 px-3 py-2 text-rose-200">
                {error}
              </p>
            )}

            <button
              type="submit"
              disabled={loading || !usernameValid}
              className="w-full rounded-xl bg-gradient-to-r from-emerald-500 to-lime-400 py-2.5 font-extrabold text-emerald-950 shadow-lg hover:brightness-110 disabled:opacity-60"
            >
              {loading ? '...' : t.completeRegistrationBtn}
            </button>
          </form>
        )}

        <p className="mt-5 text-center text-xs text-emerald-200/80">
          {t.registerHaveAccountPrompt}{' '}
          <Link to="/login" className="font-extrabold text-lime-300 hover:underline">
            {t.authSignInBtn} →
          </Link>
        </p>
      </div>
    </div>
  )
}
