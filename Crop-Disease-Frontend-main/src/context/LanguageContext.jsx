/* eslint-disable react-refresh/only-export-components */
import { createContext, useContext, useEffect, useState } from 'react'
import { LANGUAGES, TRANSLATIONS } from '../i18n/translations'

const LanguageContext = createContext({
  lang: 'en',
  setLang: () => {},
  t: TRANSLATIONS.en,
  speechLang: 'en-IN',
})

export function LanguageProvider({ children }) {
  const [lang, setLangState] = useState(() => {
    try {
      const saved = localStorage.getItem('cropcare_lang')
      return saved && TRANSLATIONS[saved] ? saved : 'en'
    } catch {
      return 'en'
    }
  })

  useEffect(() => {
    document.documentElement.lang = lang
    document.title = TRANSLATIONS[lang]?.pageTitle || TRANSLATIONS.en.pageTitle
  }, [lang])

  const setLang = (code) => {
    if (!TRANSLATIONS[code]) return
    setLangState(code)
    try {
      localStorage.setItem('cropcare_lang', code)
    } catch {
      // Ignore storage failures
    }
  }

  const langObj = LANGUAGES.find((item) => item.code === lang) || LANGUAGES[0]

  return (
    <LanguageContext.Provider
      value={{
        lang,
        setLang,
        t: TRANSLATIONS[lang],
        speechLang: langObj.speechLang,
      }}
    >
      {children}
    </LanguageContext.Provider>
  )
}

export function useLanguage() {
  return useContext(LanguageContext)
}
