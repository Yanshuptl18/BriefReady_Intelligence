import { useRef, useState } from 'react'
import { DEMO_ANALYSIS_RESPONSE, SAMPLE_REQUEST } from '../data/demoData.js'
import { analyzeRequest } from '../services/analysisService.js'

export const INITIAL_DOMAIN = 'web_development'

export function useAnalysis() {
  const [request, setRequest] = useState('')
  const [domain, setDomain] = useState(INITIAL_DOMAIN)
  const [isAnalyzing, setIsAnalyzing] = useState(false)
  const [analysis, setAnalysis] = useState(null)
  const [sourceRequest, setSourceRequest] = useState('')
  const [error, setError] = useState('')
  const activeRun = useRef(false)
  const runId = useRef(0)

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
    setAnalysis(DEMO_ANALYSIS_RESPONSE)
    return true
  }

  function reset() {
    runId.current += 1
    activeRun.current = false
    setRequest('')
    setDomain(INITIAL_DOMAIN)
    setIsAnalyzing(false)
    setAnalysis(null)
    setSourceRequest('')
    setError('')
  }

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
    setAnalysis(null)
    setIsAnalyzing(true)
    try {
      const result = await analyzeRequest(submittedText, domain)
      if (!activeRun.current || thisRun !== runId.current) return false
      setAnalysis(result)
      setSourceRequest(submittedText)
      return true
    } catch (requestError) {
      if (activeRun.current && thisRun === runId.current) setError(requestError.message || 'Analysis failed. Please retry.')
      return false
    } finally {
      if (activeRun.current && thisRun === runId.current) {
        activeRun.current = false
        setIsAnalyzing(false)
      }
    }
  }

  return {
    request, setRequest: updateRequest, domain, setDomain: updateDomain,
    isAnalyzing, analysis, sourceRequest, error, runAnalysis, reset, loadExample, loadDemoPreview,
  }
}
