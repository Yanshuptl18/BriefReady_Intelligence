import { BRIEF_FIELDS } from '../data/demoData.js'

export function formatBrief(brief) {
  return [
    'BRIEFREADY INTELLIGENCE — PROJECT BRIEF (DEMO)',
    ...BRIEF_FIELDS.flatMap(({ key, label }) => ['', label.toUpperCase(), brief[key] || 'To be confirmed.']),
  ].join('\n')
}
