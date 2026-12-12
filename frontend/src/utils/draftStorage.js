import { isAnalysisResponse } from '../services/analysisService.js'

export const DRAFT_STORAGE_KEY = 'briefready.workspaceDraft.v1'
export const DRAFT_SCHEMA_VERSION = 1
const VALID_DOMAINS = new Set(['web_development', 'mobile_applications', 'ai_data_science'])

function sanitizeReviews(value) {
  if (!value || typeof value !== 'object' || Array.isArray(value)) return {}
  const clean = {}
  for (const [id, entry] of Object.entries(value)) {
    if (entry && typeof entry === 'object' && !Array.isArray(entry)) {
      clean[id] = entry
    }
  }
  return clean
}

function sanitizeBrief(value) {
  if (!value || typeof value !== 'object' || Array.isArray(value)) return null
  const clean = {}
  for (const [key, fieldValue] of Object.entries(value)) {
    if (typeof fieldValue === 'string') {
      clean[key] = fieldValue
    }
  }
  return Object.keys(clean).length ? clean : null
}

export function loadDraft() {
  try {
    if (typeof window === 'undefined' || !window.localStorage) {
      return { draft: null, recoveredFromCorruption: false }
    }
    const raw = window.localStorage.getItem(DRAFT_STORAGE_KEY)
    if (!raw) {
      return { draft: null, recoveredFromCorruption: false }
    }
    const parsed = JSON.parse(raw)
    if (
      !parsed
      || typeof parsed !== 'object'
      || Array.isArray(parsed)
      || parsed.version !== DRAFT_SCHEMA_VERSION
      || typeof parsed.request !== 'string'
      || typeof parsed.domain !== 'string'
      || !VALID_DOMAINS.has(parsed.domain)
      || (parsed.analysis !== null && !isAnalysisResponse(parsed.analysis))
    ) {
      window.localStorage.removeItem(DRAFT_STORAGE_KEY)
      return { draft: null, recoveredFromCorruption: true }
    }

    const cleanManualBrief = sanitizeBrief(parsed.manualBrief)

    return {
      draft: {
        version: DRAFT_SCHEMA_VERSION,
        savedAt: typeof parsed.savedAt === 'string' ? parsed.savedAt : null,
        request: parsed.request,
        domain: parsed.domain,
        analysis: parsed.analysis,
        sourceRequest: typeof parsed.sourceRequest === 'string' ? parsed.sourceRequest : '',
        requirementReviews: sanitizeReviews(parsed.requirementReviews),
        completedIds: Array.isArray(parsed.completedIds)
          ? parsed.completedIds.filter((id) => typeof id === 'string')
          : [],
        manualBrief: cleanManualBrief,
        manualEditedFields: Array.isArray(parsed.manualEditedFields)
          ? parsed.manualEditedFields.filter((field) => typeof field === 'string')
          : [],
        hasManualBriefEdits: Boolean(parsed.hasManualBriefEdits && cleanManualBrief),
      },
      recoveredFromCorruption: false,
    }
  } catch {
    try {
      window.localStorage?.removeItem?.(DRAFT_STORAGE_KEY)
    } catch {
      // Ignore storage access errors in restricted browser environments.
    }
    return { draft: null, recoveredFromCorruption: true }
  }
}

export function saveDraft(state) {
  const hasContent = Boolean(
    (state.request && state.request.trim())
    || state.analysis
    || Object.keys(state.requirementReviews || {}).length
    || (state.completedIds && state.completedIds.length)
    || state.hasManualBriefEdits,
  )
  try {
    if (typeof window === 'undefined' || !window.localStorage) return !hasContent
    if (!hasContent) {
      window.localStorage.removeItem(DRAFT_STORAGE_KEY)
      return true
    }
    const cleanDomain = typeof state.domain === 'string' && VALID_DOMAINS.has(state.domain)
      ? state.domain
      : 'web_development'
    const cleanManualBrief = state.hasManualBriefEdits ? sanitizeBrief(state.manualBrief) : null
    const safePayload = {
      version: DRAFT_SCHEMA_VERSION,
      savedAt: new Date().toISOString(),
      request: typeof state.request === 'string' ? state.request : '',
      domain: cleanDomain,
      analysis: state.analysis || null,
      sourceRequest: typeof state.sourceRequest === 'string' ? state.sourceRequest : '',
      requirementReviews: sanitizeReviews(state.requirementReviews),
      completedIds: Array.isArray(state.completedIds)
        ? state.completedIds.filter((id) => typeof id === 'string')
        : [],
      manualBrief: cleanManualBrief,
      manualEditedFields: Array.isArray(state.manualEditedFields)
        ? state.manualEditedFields.filter((field) => typeof field === 'string')
        : [],
      hasManualBriefEdits: Boolean(state.hasManualBriefEdits && cleanManualBrief),
    }
    window.localStorage.setItem(DRAFT_STORAGE_KEY, JSON.stringify(safePayload))
    return true
  } catch {
    return false
  }
}

export function clearDraft() {
  try {
    if (typeof window === 'undefined' || !window.localStorage) return false
    window.localStorage.removeItem(DRAFT_STORAGE_KEY)
    return true
  } catch {
    return false
  }
}
