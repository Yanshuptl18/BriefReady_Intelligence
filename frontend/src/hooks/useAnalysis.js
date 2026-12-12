import { useCallback, useEffect, useRef, useState } from 'react'
import { DEMO_ANALYSIS_RESPONSE, SAMPLE_REQUEST } from '../data/demoData.js'
import { analyzeRequest } from '../services/analysisService.js'
import { clearDraft, loadDraft, saveDraft } from '../utils/draftStorage.js'

export const INITIAL_DOMAIN = 'web_development'
const EMPTY_WORKSPACE_DRAFT = {
  requirementReviews: {},
  completedIds: [],
  manualBrief: null,
  hasManualBriefEdits: false,
}

export function useAnalysis() {
  const initialRef = useRef(null)
  if (initialRef.current === null) {
    initialRef.current = loadDraft()
  }
  const initial = initialRef.current

  const [request, setRequest] = useState(() => initial.draft?.request ?? '')
  const [domain, setDomain] = useState(() => initial.draft?.domain ?? INITIAL_DOMAIN)
  const [isAnalyzing, setIsAnalyzing] = useState(false)
  const [analysis, setAnalysis] = useState(() => initial.draft?.analysis ?? null)
  const [sourceRequest, setSourceRequest] = useState(() => initial.draft?.sourceRequest ?? '')
  const [workspaceDraft, setWorkspaceDraft] = useState(() => (
    initial.draft
      ? {
          requirementReviews: initial.draft.requirementReviews || {},
          completedIds: initial.draft.completedIds || [],
          manualBrief: initial.draft.manualBrief || null,
          hasManualBriefEdits: Boolean(initial.draft.hasManualBriefEdits),
        }
      : EMPTY_WORKSPACE_DRAFT
  ))
  const [error, setError] = useState('')
  const [draftNotice, setDraftNotice] = useState(() => (
    initial.recoveredFromCorruption
      ? 'Previous saved browser draft data was corrupted or outdated and was safely cleared.'
      : ''
  ))
  const activeRun = useRef(false)
  const runId = useRef(0)

  const hasSavedDraft = Boolean(
    request.trim()
    || analysis
    || Object.keys(workspaceDraft.requirementReviews || {}).length
    || (workspaceDraft.completedIds && workspaceDraft.completedIds.length)
    || workspaceDraft.hasManualBriefEdits,
  )

  useEffect(() => {
    saveDraft({
      request,
      domain,
      analysis,
      sourceRequest,
      ...workspaceDraft,
    })
  }, [request, domain, analysis, sourceRequest, workspaceDraft])

  function updateRequest(value) {
    setRequest(value)
    if (error) setError('')
  }

  function updateDomain(value) {
    setDomain(value)
    if (error) setError('')
  }

  function loadExample() {
    setRequest(SAMPLE_REQUEST)
    setDomain(INITIAL_DOMAIN)
    setError('')
  }

  function loadDemoPreview() {
    runId.current += 1
    activeRun.current = false
    setRequest(SAMPLE_REQUEST)
    setDomain(INITIAL_DOMAIN)
    setIsAnalyzing(false)
    setError('')
    setSourceRequest(SAMPLE_REQUEST)
    setWorkspaceDraft(EMPTY_WORKSPACE_DRAFT)
    setAnalysis(DEMO_ANALYSIS_RESPONSE)
    return true
  }

  function reset() {
    runId.current += 1
    activeRun.current = false
    clearDraft()
    setRequest('')
    setDomain(INITIAL_DOMAIN)
    setIsAnalyzing(false)
    setAnalysis(null)
    setSourceRequest('')
    setWorkspaceDraft(EMPTY_WORKSPACE_DRAFT)
    setError('')
    setDraftNotice('')
  }

  const clearSavedDraft = useCallback(() => {
    reset()
    setDraftNotice('Saved browser draft cleared.')
  }, [])

  async function runAnalysis() {
    if (activeRun.current) return false
    if (!request.trim()) {
      setError('Paste a client request or load the example before continuing.')
      document.getElementById('request-input')?.focus()
      return false
    }
    if (request.length > 20_000) {
      setError('The request must be 20,000 characters or fewer.')
      document.getElementById('request-input')?.focus()
      return false
    }

    const submittedText = request
    const thisRun = ++runId.current
    activeRun.current = true
    setError('')
    setIsAnalyzing(true)
    try {
      const result = await analyzeRequest(submittedText, domain)
      if (!activeRun.current || thisRun !== runId.current) return false
      setWorkspaceDraft(EMPTY_WORKSPACE_DRAFT)
      setAnalysis(result)
      setSourceRequest(submittedText)
      return true
    } catch (requestError) {
      if (thisRun === runId.current) {
        setError(requestError.message || 'Analysis failed. Please retry.')
      }
      return false
    } finally {
      if (thisRun === runId.current) {
        activeRun.current = false
        setIsAnalyzing(false)
      }
    }
  }

  return {
    request, setRequest: updateRequest, domain, setDomain: updateDomain,
    isAnalyzing, analysis, sourceRequest, error, runAnalysis, reset, loadExample, loadDemoPreview,
    workspaceDraft, setWorkspaceDraft, hasSavedDraft, clearSavedDraft,
    draftNotice, dismissDraftNotice: () => setDraftNotice(''),
  }
}
