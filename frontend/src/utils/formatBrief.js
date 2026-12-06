import { formatReviewSummaryLine } from './requirementReview.js'

export const BRIEF_FIELDS = [
  { key: 'project_overview', label: 'Project overview' },
  { key: 'objectives', label: 'Objectives' },
  { key: 'functional_requirements', label: 'Functional requirements' },
  { key: 'non_functional_requirements', label: 'Non-functional requirements' },
  { key: 'user_roles_responsibilities', label: 'User roles and responsibilities' },
  { key: 'technical_considerations', label: 'Technical considerations' },
  { key: 'deliverables', label: 'Deliverables' },
  { key: 'timeline', label: 'Timeline' },
  { key: 'budget', label: 'Budget' },
  { key: 'assumptions', label: 'Assumptions' },
  { key: 'open_questions', label: 'Open questions' },
]

export function formatBrief(brief, { domain = '', executionMode = '', reviewSummary = null, date = new Date() } = {}) {
  const lines = [
    'BRIEFREADY INTELLIGENCE',
    'PROJECT BRIEF',
    `Generated: ${date.toLocaleDateString()}`,
  ]
  if (domain) lines.push(`Project domain: ${domain}`)
  if (executionMode) lines.push(`Analysis mode: ${executionModeLabel(executionMode)}`)
  const reviewLine = formatReviewSummaryLine(reviewSummary)
  if (reviewLine) lines.push(reviewLine)
  for (const { key, label } of BRIEF_FIELDS) {
    lines.push('', label.toUpperCase(), String(brief?.[key] || 'To be confirmed.'))
  }
  return lines.join('\n')
}

export function executionModeLabel(mode) {
  return ({ ai: 'AI-assisted', fallback: 'Local deterministic fallback', demo: 'Demonstration data' })[mode] || 'Analysis mode unavailable'
}
