import { formatReviewSummaryLine, getReviewedRequirement } from './requirementReview.js'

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

export function formatBriefMarkdown(
  brief,
  {
    domain = '',
    executionMode = '',
    reviewSummary = null,
    requirements = [],
    clarificationQuestions = [],
    deliverables = [],
    completedIds = undefined,
    requirementReviews = {},
    date = new Date(),
  } = {},
) {
  const hasExplicitCompletedIds = completedIds !== undefined
  const completedSet = new Set(Array.isArray(completedIds) ? completedIds : [])
  const isDeliverableDone = (d) => (hasExplicitCompletedIds ? completedSet.has(d.id) : Boolean(d.completed))
  const lines = [
    '# BriefReady Intelligence — Project Brief',
    '',
    `- **Generated:** ${date.toISOString().slice(0, 10)}`,
  ]
  if (domain) lines.push(`- **Project domain:** ${domain}`)
  if (executionMode) lines.push(`- **Analysis mode:** ${executionModeLabel(executionMode)}`)
  const reviewLine = formatReviewSummaryLine(reviewSummary)
  if (reviewLine) lines.push(`- **Review status:** ${reviewLine}`)

  for (const { key, label } of BRIEF_FIELDS) {
    lines.push('', `## ${label}`, '', String(brief?.[key] || 'To be confirmed.'))
  }

  if (requirements.length) {
    lines.push('', '## Requirement Review Register', '')
    for (const item of requirements) {
      const reviewed = getReviewedRequirement(item, requirementReviews[item.id])
      const reviewTag = reviewed.decision ? reviewed.decision : 'unreviewed'
      const editNote = reviewed.edited ? ' *(edited by reviewer)*' : ''
      lines.push(`- **${reviewed.title}**${editNote} — Status: \`${item.status}\` | Verification: \`${item.verification_outcome}\` | Review: \`${reviewTag}\``)
      lines.push(`  - Wording: ${reviewed.description}`)
      if (item.evidence_quote) lines.push(`  - Original source evidence: "${item.evidence_quote}"`)
    }
  }

  if (clarificationQuestions.length) {
    lines.push('', '## Clarification Questions', '')
    for (const q of clarificationQuestions) {
      lines.push(`- **[${String(q.priority || '').toUpperCase()}]** ${q.question}`)
      if (q.reason) lines.push(`  - Reason: ${q.reason}`)
    }
  }

  if (deliverables.length) {
    lines.push('', '## Deliverables Checklist', '')
    for (const d of deliverables) {
      const mark = isDeliverableDone(d) ? 'x' : ' '
      lines.push(`- [${mark}] ${d.title}`)
    }
  }

  return `${lines.join('\n')}\n`
}

export function formatBriefJson(
  brief,
  {
    domain = '',
    executionMode = '',
    reviewSummary = null,
    requirements = [],
    clarificationQuestions = [],
    deliverables = [],
    completedIds = undefined,
    requirementReviews = {},
    date = new Date(),
  } = {},
) {
  const hasExplicitCompletedIds = completedIds !== undefined
  const completedSet = new Set(Array.isArray(completedIds) ? completedIds : [])
  const isDeliverableDone = (item) => (hasExplicitCompletedIds ? completedSet.has(item.id) : Boolean(item.completed))
  const payload = {
    application: 'BriefReady Intelligence',
    exported_at: date.toISOString(),
    domain,
    execution_mode: executionMode,
    execution_mode_label: executionModeLabel(executionMode),
    review_summary: reviewSummary,
    project_brief: Object.fromEntries(
      BRIEF_FIELDS.map(({ key }) => [key, String(brief?.[key] || 'To be confirmed.')]),
    ),
    requirements: requirements.map((item) => {
      const reviewed = getReviewedRequirement(item, requirementReviews[item.id])
      return {
        id: item.id,
        original_title: item.title,
        original_description: item.description,
        reviewed_title: reviewed.title,
        reviewed_description: reviewed.description,
        edited: reviewed.edited,
        review_decision: reviewed.decision,
        status: item.status,
        verification_outcome: item.verification_outcome,
        evidence_quote: item.evidence_quote ?? null,
        evidence_spans: item.evidence_spans ?? [],
      }
    }),
    clarification_questions: clarificationQuestions,
    deliverables: deliverables.map((item) => ({
      ...item,
      completed: isDeliverableDone(item),
    })),
  }
  return `${JSON.stringify(payload, null, 2)}\n`
}

export function buildExportFilename(extension, date = new Date()) {
  const fileDate = [
    date.getFullYear(),
    String(date.getMonth() + 1).padStart(2, '0'),
    String(date.getDate()).padStart(2, '0'),
  ].join('-')
  return `briefready-project-brief-${fileDate}.${extension}`
}

export function downloadTextFile(content, filename, mimeType) {
  const blob = new Blob([content], { type: mimeType })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  URL.revokeObjectURL(url)
  return filename
}

export function executionModeLabel(mode) {
  return ({ ai: 'AI-assisted', fallback: 'Local deterministic fallback', demo: 'Demonstration data' })[mode] || 'Analysis mode unavailable'
}
