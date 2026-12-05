import { useState } from 'react'
import { useLanguage } from '../context/LanguageContext'

export default function PasswordInput({
  value,
  onChange,
  required = true,
  minLength,
  placeholder = '',
  className = 'w-full rounded-xl border border-emerald-400/30 bg-emerald-900/70 px-3 py-2.5 pr-11 text-white focus:outline-none focus:ring-1 focus:ring-lime-400',
  ariaLabel,
}) {
  const { t } = useLanguage()
  const [visible, setVisible] = useState(false)

  return (
    <div className="relative">
      <input
        type={visible ? 'text' : 'password'}
        required={required}
        minLength={minLength}
        value={value}
        onChange={onChange}
        placeholder={placeholder}
        aria-label={ariaLabel}
        className={className}
      />
      <button
        type="button"
        onClick={() => setVisible((prev) => !prev)}
        aria-label={visible ? t.hidePassword : t.showPassword}
        aria-pressed={visible}
        title={visible ? t.hidePassword : t.showPassword}
        className="absolute inset-y-0 right-1.5 my-auto flex h-7 items-center rounded-lg px-2 text-xs font-bold text-emerald-200/85 transition hover:bg-emerald-800/70 hover:text-lime-300"
      >
        {visible ? '🙈' : '👁️'}
      </button>
    </div>
  )
}
