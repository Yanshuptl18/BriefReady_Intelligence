import { isAnalysisResponse } from '../services/analysisService.js'

export const DRAFT_STORAGE_KEY = 'briefready.workspaceDraft.v1'
export const DRAFT_SCHEMA_VERSION = 1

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
      || parsed.version !== DRAFT_SCHEMA_VERSION
      || typeof parsed.request !== 'string'
      || typeof parsed.domain !== 'string'
      || (parsed.analysis !== null && !isAnalysisResponse(parsed.analysis))
    ) {
      window.localStorage.removeItem(DRAFT_STORAGE_KEY)
      return { draft: null, recoveredFromCorruption: true }
    }

    return {
      draft: {
        version: DRAFT_SCHEMA_VERSION,
        savedAt: typeof parsed.savedAt === 'string' ? parsed.savedAt : null,
        request: parsed.request,
        domain: parsed.domain,
        analysis: parsed.analysis,
        sourceRequest: typeof parsed.sourceRequest === 'string' ? parsed.sourceRequest : '',
        requirementReviews:
          parsed.requirementReviews && typeof parsed.requirementReviews === 'object' && !Array.isArray(parsed.requirementReviews)
            ? parsed.requirementReviews
            : {},
        completedIds: Array.isArray(parsed.completedIds)
          ? parsed.completedIds.filter((id) => typeof id === 'string')
          : [],
        manualBrief: parsed.manualBrief && typeof parsed.manualBrief === 'object' ? parsed.manualBrief : null,
        manualEditedFields: Array.isArray(parsed.manualEditedFields)
          ? parsed.manualEditedFields.filter((field) => typeof field === 'string')
          : [],
        hasManualBriefEdits: Boolean(parsed.hasManualBriefEdits && parsed.manualBrief),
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
  try {
    if (typeof window === 'undefined' || !window.localStorage) return false
    const hasContent = Boolean(
      (state.request && state.request.trim())
      || state.analysis
      || Object.keys(state.requirementReviews || {}).length
      || (state.completedIds && state.completedIds.length)
      || state.hasManualBriefEdits,
    )
    if (!hasContent) {
      window.localStorage.removeItem(DRAFT_STORAGE_KEY)
      return true
    }
    const safePayload = {
      version: DRAFT_SCHEMA_VERSION,
      savedAt: new Date().toISOString(),
      request: typeof state.request === 'string' ? state.request : '',
      domain: typeof state.domain === 'string' ? state.domain : 'web_development',
      analysis: state.analysis || null,
      sourceRequest: typeof state.sourceRequest === 'string' ? state.sourceRequest : '',
      requirementReviews: state.requirementReviews && typeof state.requirementReviews === 'object' ? state.requirementReviews : {},
      completedIds: Array.isArray(state.completedIds) ? state.completedIds : [],
      manualBrief: state.hasManualBriefEdits && state.manualBrief ? state.manualBrief : null,
      manualEditedFields: Array.isArray(state.manualEditedFields) ? state.manualEditedFields : [],
      hasManualBriefEdits: Boolean(state.hasManualBriefEdits && state.manualBrief),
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
