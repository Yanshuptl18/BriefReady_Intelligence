import { useCallback, useEffect, useRef, useState } from 'react'
import { DEMO_ANALYSIS_RESPONSE, SAMPLE_REQUEST } from '../data/demoData.js'
import { analyzeRequest } from '../services/analysisService.js'
import { clearDraft, loadDraft, saveDraft } from '../utils/draftStorage.js'

export const INITIAL_DOMAIN = 'web_development'
const EMPTY_WORKSPACE_DRAFT = {
  requirementReviews: {},
  completedIds: [],
  manualBrief: null,
  manualEditedFields: [],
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
          manualEditedFields: initial.draft.manualEditedFields || [],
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
  const preDemoSnapshot = useRef(null)
  const [hasSnapshotBehindPreview, setHasSnapshotBehindPreview] = useState(false)
  const [isPreviewSession, setIsPreviewSession] = useState(false)

  const hasSavedDraft = isPreviewSession
    ? hasSnapshotBehindPreview
    : Boolean(
        request.trim()
        || analysis
        || Object.keys(workspaceDraft.requirementReviews || {}).length
        || (workspaceDraft.completedIds && workspaceDraft.completedIds.length)
        || workspaceDraft.hasManualBriefEdits,
      )

  useEffect(() => {
    // Only explicit Preview Demo sessions are excluded from localStorage persistence.
    if (isPreviewSession) return
    const saved = saveDraft({
      request,
      domain,
      analysis,
      sourceRequest,
      ...workspaceDraft,
    })
    if (!saved) {
      setDraftNotice('Browser storage is full or unavailable; your current draft remains active in this session.')
    }
  }, [isPreviewSession, request, domain, analysis, sourceRequest, workspaceDraft])

  function updateRequest(value) {
    setRequest(value)
    if (error) setError('')
  }

  function updateDomain(value) {
    setDomain(value)
    if (error) setError('')
  }

  function loadExample() {
    if (isPreviewSession) {
      preDemoSnapshot.current = null
      setHasSnapshotBehindPreview(false)
      setIsPreviewSession(false)
      setAnalysis(null)
      setSourceRequest('')
      setWorkspaceDraft(EMPTY_WORKSPACE_DRAFT)
    }
    setRequest(SAMPLE_REQUEST)
    setDomain(DEMO_ANALYSIS_RESPONSE.domain || INITIAL_DOMAIN)
    setError('')
  }

  function loadDemoPreview() {
    runId.current += 1
    activeRun.current = false
    if (!isPreviewSession) {
      const hadRealWork = Boolean(
        request.trim()
        || analysis
        || Object.keys(workspaceDraft.requirementReviews || {}).length
        || (workspaceDraft.completedIds && workspaceDraft.completedIds.length)
        || workspaceDraft.hasManualBriefEdits,
      )
      preDemoSnapshot.current = {
        request,
        domain,
        analysis,
        sourceRequest,
        workspaceDraft,
      }
      setHasSnapshotBehindPreview(hadRealWork)
    }
    setIsPreviewSession(true)
    setRequest(SAMPLE_REQUEST)
    setDomain(DEMO_ANALYSIS_RESPONSE.domain || INITIAL_DOMAIN)
    setIsAnalyzing(false)
    setError('')
    setSourceRequest(SAMPLE_REQUEST)
    setWorkspaceDraft({
      ...EMPTY_WORKSPACE_DRAFT,
      completedIds: (DEMO_ANALYSIS_RESPONSE.deliverables || [])
        .filter((item) => item.completed)
        .map((item) => item.id),
    })
    setAnalysis(DEMO_ANALYSIS_RESPONSE)
    return true
  }

  function exitDemoPreview() {
    runId.current += 1
    activeRun.current = false
    const snapshot = preDemoSnapshot.current || loadDraft().draft
    preDemoSnapshot.current = null
    setHasSnapshotBehindPreview(false)
    setIsPreviewSession(false)
    setIsAnalyzing(false)
    setError('')
    if (snapshot) {
      setRequest(snapshot.request ?? '')
      setDomain(snapshot.domain ?? INITIAL_DOMAIN)
      setAnalysis(snapshot.analysis ?? null)
      setSourceRequest(snapshot.sourceRequest ?? '')
      setWorkspaceDraft(
        snapshot.workspaceDraft || {
          requirementReviews: snapshot.requirementReviews || {},
          completedIds: snapshot.completedIds || [],
          manualBrief: snapshot.manualBrief || null,
          manualEditedFields: snapshot.manualEditedFields || [],
          hasManualBriefEdits: Boolean(snapshot.hasManualBriefEdits),
        },
      )
      return true
    }
    setRequest('')
    setDomain(INITIAL_DOMAIN)
    setAnalysis(null)
    setSourceRequest('')
    setWorkspaceDraft(EMPTY_WORKSPACE_DRAFT)
    return true
  }

  function reset() {
    runId.current += 1
    activeRun.current = false
    preDemoSnapshot.current = null
    setHasSnapshotBehindPreview(false)
    setIsPreviewSession(false)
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
      preDemoSnapshot.current = null
      setHasSnapshotBehindPreview(false)
      setIsPreviewSession(false)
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
    isAnalyzing, analysis, sourceRequest, error, runAnalysis, reset, loadExample,
    loadDemoPreview, exitDemoPreview, hasSnapshotBehindPreview, isPreviewSession,
    workspaceDraft, setWorkspaceDraft, hasSavedDraft, clearSavedDraft,
    draftNotice, dismissDraftNotice: () => setDraftNotice(''),
  }
}
