import { useMemo, useState } from 'react'
import { useLanguage } from '../context/LanguageContext'

const AREA_TO_ACRES = {
  acre: 1,
  hectare: 2.47105,
  gunta: 0.025,
  sqft: 1 / 43560,
}

function detectSuggestedDose(treatment) {
  const text = [
    ...(treatment?.chemical || []),
    ...(treatment?.biological || []),
  ].join(' ')
  const match = text.match(/(\d+(?:\.\d+)?)\s*(g\/l|ml\/l|g\/L|ml\/L)/i)
  if (match) {
    const val = parseFloat(match[1])
    const unit = match[2].toLowerCase().startsWith('ml') ? 'ml' : 'g'
    if (val > 0 && val <= 30) {
      return { ratePerLiter: val, unit }
    }
  }
  return { ratePerLiter: 2.0, unit: 'g' }
}

export default function DosageCalculator({ treatment }) {
  const { t } = useLanguage()
  const suggested = useMemo(() => detectSuggestedDose(treatment), [treatment])

  const [area, setArea] = useState(1)
  const [areaUnit, setAreaUnit] = useState('acre')
  const [tankSizeL, setTankSizeL] = useState(15)
  const [waterPerAcreL, setWaterPerAcreL] = useState(200)
  const [ratePerLiter, setRatePerLiter] = useState(suggested.ratePerLiter)
  const [doseUnit, setDoseUnit] = useState(suggested.unit)

  const calc = useMemo(() => {
    const acres = Math.max(0.01, (Number(area) || 0) * (AREA_TO_ACRES[areaUnit] || 1))
    const totalWater = Math.round(acres * Math.max(20, Number(waterPerAcreL) || 200) * 10) / 10
    const safeTank = Math.max(1, Number(tankSizeL) || 15)
    const tanks = Math.max(0.1, Math.round((totalWater / safeTank) * 10) / 10)
    const safeRate = Math.max(0.1, Number(ratePerLiter) || 2)
    const perTank = Math.round(safeTank * safeRate * 10) / 10
    const totalDose = Math.round(totalWater * safeRate * 10) / 10
    return { totalWater, tanks, perTank, totalDose }
  }, [area, areaUnit, tankSizeL, waterPerAcreL, ratePerLiter])

  return (
    <div className="no-print mt-5 rounded-xl border border-teal-400/25 bg-teal-950/35 p-4 text-left">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h4 className="text-sm font-extrabold text-teal-200">
          🧮 {t.dosageTitle}
        </h4>
        <span className="rounded-full border border-teal-400/30 bg-teal-900/60 px-2.5 py-0.5 font-mono text-[10px] text-teal-200">
          {waterPerAcreL} L/acre baseline
        </span>
      </div>

      <div className="mt-3 grid gap-3 sm:grid-cols-3">
        <div>
          <label className="block text-[11px] font-bold text-teal-200/80">
            {t.dosageAreaLabel}
          </label>
          <div className="mt-1 flex gap-1.5">
            <input
              type="number"
              min="0.05"
              step="0.25"
              value={area}
              onChange={(e) => setArea(e.target.value)}
              className="w-20 rounded-lg border border-teal-400/30 bg-emerald-950/80 px-2.5 py-1.5 text-xs text-white focus:border-lime-400 focus:outline-none"
            />
            <select
              value={areaUnit}
              onChange={(e) => setAreaUnit(e.target.value)}
              className="flex-1 rounded-lg border border-teal-400/30 bg-emerald-950/80 px-2 py-1.5 text-xs text-white focus:border-lime-400 focus:outline-none"
            >
              <option value="acre">Acres</option>
              <option value="hectare">Hectares</option>
              <option value="gunta">Guntas</option>
              <option value="sqft">Sq. Ft</option>
            </select>
          </div>
        </div>

        <div>
          <label className="block text-[11px] font-bold text-teal-200/80">
            {t.dosageTankLabel}
          </label>
          <div className="mt-1 flex gap-1.5">
            <input
              type="number"
              min="1"
              step="1"
              value={tankSizeL}
              onChange={(e) => setTankSizeL(e.target.value)}
              className="w-full rounded-lg border border-teal-400/30 bg-emerald-950/80 px-2.5 py-1.5 text-xs text-white focus:border-lime-400 focus:outline-none"
            />
            <input
              type="number"
              min="50"
              step="25"
              title="Liters per acre"
              value={waterPerAcreL}
              onChange={(e) => setWaterPerAcreL(e.target.value)}
              className="w-20 rounded-lg border border-teal-400/30 bg-emerald-950/80 px-2 py-1.5 text-xs text-white focus:border-lime-400 focus:outline-none"
            />
          </div>
        </div>

        <div>
          <label className="block text-[11px] font-bold text-teal-200/80">
            {t.dosageRateLabel}
          </label>
          <div className="mt-1 flex gap-1.5">
            <input
              type="number"
              min="0.1"
              step="0.5"
              value={ratePerLiter}
              onChange={(e) => setRatePerLiter(e.target.value)}
              className="w-20 rounded-lg border border-teal-400/30 bg-emerald-950/80 px-2.5 py-1.5 text-xs text-white focus:border-lime-400 focus:outline-none"
            />
            <select
              value={doseUnit}
              onChange={(e) => setDoseUnit(e.target.value)}
              className="flex-1 rounded-lg border border-teal-400/30 bg-emerald-950/80 px-2 py-1.5 text-xs text-white focus:border-lime-400 focus:outline-none"
            >
              <option value="g">g / L</option>
              <option value="ml">ml / L</option>
            </select>
          </div>
        </div>
      </div>

      <div className="mt-3 grid grid-cols-2 gap-2.5 sm:grid-cols-4">
        <div className="rounded-lg border border-teal-400/20 bg-emerald-950/70 p-2.5">
          <p className="text-[10px] text-teal-200/75">{t.dosageWaterTotal}</p>
          <p className="font-mono text-sm font-extrabold text-white">
            {calc.totalWater} L
          </p>
        </div>
        <div className="rounded-lg border border-teal-400/20 bg-emerald-950/70 p-2.5">
          <p className="text-[10px] text-teal-200/75">{t.dosageTanksNeeded}</p>
          <p className="font-mono text-sm font-extrabold text-lime-300">
            {calc.tanks}
          </p>
        </div>
        <div className="rounded-lg border border-teal-400/20 bg-emerald-950/70 p-2.5">
          <p className="text-[10px] text-teal-200/75">{t.dosagePerTank}</p>
          <p className="font-mono text-sm font-extrabold text-amber-300">
            {calc.perTank} {doseUnit}
          </p>
        </div>
        <div className="rounded-lg border border-teal-400/20 bg-emerald-950/70 p-2.5">
          <p className="text-[10px] text-teal-200/75">{t.dosageTotalFormulation}</p>
          <p className="font-mono text-sm font-extrabold text-cyan-300">
            {calc.totalDose >= 1000
              ? `${(calc.totalDose / 1000).toFixed(2)} ${doseUnit === 'g' ? 'kg' : 'L'}`
              : `${calc.totalDose} ${doseUnit}`}
          </p>
        </div>
      </div>

      <p className="mt-2.5 text-[11px] text-teal-200/75">
        ⚠️ {t.dosageSafetyNote}
      </p>
    </div>
  )
}
