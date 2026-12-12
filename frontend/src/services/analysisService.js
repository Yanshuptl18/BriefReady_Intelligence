import { postAnalysis } from './api.js'

const BRIEF_FIELDS = [
  'project_overview', 'objectives', 'functional_requirements', 'non_functional_requirements',
  'user_roles_responsibilities', 'technical_considerations', 'deliverables', 'timeline', 'budget', 'assumptions', 'open_questions',
]
const DOMAINS = new Set(['web_development', 'mobile_applications', 'ai_data_science'])

export async function analyzeRequest(originalText, domain) {
  const text = typeof originalText === 'string' ? originalText : ''
  if (!text.trim()) throw new Error('Paste a client request before analyzing it.')
  if (text.length > 20_000) throw new Error('The request is longer than the 20,000-character limit.')
  if (!DOMAINS.has(domain)) throw new Error('Choose one of the available project domains.')

  const response = await postAnalysis({ original_text: text, domain })
  if (!isAnalysisResponse(response)) {
    throw new Error('The backend response was incomplete or malformed. Please retry.')
  }
  return response
}

export function isAnalysisResponse(value) {
  return Boolean(
    value && typeof value === 'object'
    && value.success === true
    && typeof value.analysis_id === 'string'
    && DOMAINS.has(value.domain)
    && ['ai', 'fallback', 'demo'].includes(value.execution_mode)
    && typeof value.demo_mode === 'boolean'
    && (value.mode_warning == null || typeof value.mode_warning === 'string')
    && Array.isArray(value.requirements)
    && value.requirements.every((item) => item && typeof item.id === 'string' && typeof item.title === 'string'
      && typeof item.description === 'string' && ['confirmed', 'unclear', 'missing'].includes(item.status)
      && ['supported', 'partially_supported', 'contradicted', 'insufficient_evidence'].includes(item.verification_outcome)
      && (item.evidence_spans == null || (Array.isArray(item.evidence_spans) && item.evidence_spans.every((span) => (
        span && typeof span.start === 'number' && typeof span.end === 'number' && typeof span.quote === 'string'
      )))))
    && Array.isArray(value.clarification_questions)
    && value.clarification_questions.every((item) => item && typeof item.id === 'string' && typeof item.question === 'string'
      && ['blocking', 'important', 'minor'].includes(item.priority))
    && Array.isArray(value.deliverables)
    && value.deliverables.every((item) => item && typeof item.id === 'string' && typeof item.title === 'string'
      && typeof item.completed === 'boolean' && Array.isArray(item.related_requirement_ids))
    && value.project_brief && typeof value.project_brief === 'object'
    && BRIEF_FIELDS.every((field) => typeof value.project_brief[field] === 'string'),
  )
}
