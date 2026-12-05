function formatUtcIcsDate(date) {
  const pad = (n) => String(n).padStart(2, '0')
  return (
    date.getUTCFullYear() +
    pad(date.getUTCMonth() + 1) +
    pad(date.getUTCDate()) +
    'T' +
    pad(date.getUTCHours()) +
    pad(date.getUTCMinutes()) +
    pad(date.getUTCSeconds()) +
    'Z'
  )
}

function escapeIcsText(text) {
  return String(text || '')
    .replace(/\\/g, '\\\\')
    .replace(/;/g, '\\;')
    .replace(/,/g, '\\,')
    .replace(/\r?\n/g, '\\n')
}

export function buildFollowUpIcs({
  diseaseName = 'Leaf Condition',
  crop = 'Crop',
  plotTag = '',
  farmName = 'Default Farm',
  followUpDays = [0, 7, 14],
  treatmentSummary = '',
  now = new Date(),
} = {}) {
  const dtStamp = formatUtcIcsDate(now)
  const plotLabel = plotTag ? ` [${plotTag}]` : ''
  const events = (followUpDays.length ? followUpDays : [0, 7, 14]).map((dayOffset, idx) => {
    const start = new Date(now.getTime() + Number(dayOffset) * 86400000)
    start.setHours(8, 0, 0, 0)
    const end = new Date(start.getTime() + 30 * 60000)

    const phaseLabel =
      dayOffset === 0
        ? 'Initial Treatment & Pruning'
        : dayOffset >= 14
        ? 'Recovery Verification Rescan'
        : `Follow-up Check (Day ${dayOffset})`

    const summary = `CropCare AI: ${phaseLabel} - ${crop} (${diseaseName})${plotLabel}`
    const description = [
      `Farm: ${farmName}`,
      plotTag ? `Plot: ${plotTag}` : null,
      `Condition: ${crop} - ${diseaseName}`,
      treatmentSummary ? `Guidance: ${treatmentSummary}` : null,
      'Note: Rotate FRAC/IRAC fungicide or bactericide groups between consecutive sprays.',
    ]
      .filter(Boolean)
      .join('\n')

    return [
      'BEGIN:VEVENT',
      `UID:cropcare-${now.getTime()}-${dayOffset}-${idx}@cropcare.local`,
      `DTSTAMP:${dtStamp}`,
      `DTSTART:${formatUtcIcsDate(start)}`,
      `DTEND:${formatUtcIcsDate(end)}`,
      `SUMMARY:${escapeIcsText(summary)}`,
      `DESCRIPTION:${escapeIcsText(description)}`,
      'END:VEVENT',
    ].join('\r\n')
  })

  return [
    'BEGIN:VCALENDAR',
    'VERSION:2.0',
    'PRODID:-//CropCare AI//Agri Spray Schedule//EN',
    'CALSCALE:GREGORIAN',
    'METHOD:PUBLISH',
    ...events,
    'END:VCALENDAR',
  ].join('\r\n')
}

export function downloadIcsFile(icsContent, filename = 'cropcare-spray-schedule.ics') {
  const blob = new Blob([icsContent], { type: 'text/calendar;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  document.body.removeChild(a)
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
