export function buildShareableReportText(result, t) {
  if (!result) return ''

  const lines = [
    t?.reportHeader || 'CropCare AI - Leaf Diagnosis Report',
    `${t?.reportDate || 'Date'}: ${new Date().toLocaleString()}`,
    `${t?.crop || 'Crop'}: ${result.crop}`,
    `${t?.condition || 'Condition'}: ${result.disease_name}`,
    `${t?.reportCause || 'Cause'}: ${result.cause_type || result.treatment?.cause || 'N/A'}`,
    `${t?.reportConfidence || 'Confidence'}: ${Number(result.confidence).toFixed(2)}%`,
    `${t?.reportSeverity || 'Estimated Severity'}: ${result.severity_level || 'Unknown'}${
      result.severity_percent > 0 ? ` (${result.severity_percent}%)` : ''
    }`,
    '',
  ]

  const summary = result.condition_summary || result.treatment?.summary
  if (summary) {
    lines.push(`${t?.inSimpleWords || 'In Simple Words'}: ${summary}`, '')
  }

  const tr = result.treatment || {}
  if (tr.cultural?.length) {
    lines.push(
      `${t?.culturalTitle || 'Cultural Management'}:`,
      ...tr.cultural.map((x) => `- ${x}`),
      ''
    )
  }
  if (tr.chemical?.length) {
    lines.push(
      `${t?.chemicalTitle || 'Chemical Management'}:`,
      ...tr.chemical.map((x) => `- ${x}`),
      ''
    )
  }
  if (tr.prevention?.length) {
    lines.push(
      `${t?.preventionTitle || 'Prevention'}:`,
      ...tr.prevention.map((x) => `- ${x}`),
      ''
    )
  }

  lines.push(
    t?.reportFooter ||
      'Note: Decision-support tool only. Confirm severe cases with your local KVK / agricultural officer.'
  )
  return lines.join('\n')
}

export async function shareOrCopyReport(result, t) {
  const text = buildShareableReportText(result, t)
  if (!text) return false

  if (navigator.share) {
    try {
      await navigator.share({
        title: `${t?.brand || 'CropCare AI'}: ${result.disease_name}`,
        text,
      })
      return 'shared'
    } catch {
      // Fall back to clipboard if user cancels or share fails
    }
  }

  if (navigator.clipboard?.writeText) {
    await navigator.clipboard.writeText(text)
    return 'copied'
  }
  return false
}
