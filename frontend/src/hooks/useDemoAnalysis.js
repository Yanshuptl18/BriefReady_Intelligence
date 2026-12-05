import { useRef, useState } from 'react'
import { demoAnalysis, SAMPLE_REQUEST } from '../data/demoData.js'

const INITIAL_DOMAIN = 'Web Development'
const DEMO_DELAY_MS = 850

export function useDemoAnalysis() {
  const [request, setRequest] = useState('')
  const [domain, setDomain] = useState(INITIAL_DOMAIN)
  const [isAnalyzing, setIsAnalyzing] = useState(false)
  const [analysis, setAnalysis] = useState(null)
  const [error, setError] = useState('')
  const runId = useRef(0)

  function updateRequest(value) {
    setRequest(value)
    if (error) setError('')
  }

  function loadExample() {
    setRequest(SAMPLE_REQUEST)
    setDomain(INITIAL_DOMAIN)
    setError('')
  }

  function reset() {
    runId.current += 1
    setRequest('')
    setDomain(INITIAL_DOMAIN)
    setIsAnalyzing(false)
    setAnalysis(null)
    setError('')
  }

  async function runAnalysis() {
    if (isAnalyzing) return false
    if (!request.trim()) {
      setError('Paste a client request or load the example before continuing.')
      document.getElementById('request-input')?.focus()
      return false
    }

    setError('')
    setAnalysis(null)
    setIsAnalyzing(true)
    const thisRun = ++runId.current
    await new Promise((resolve) => window.setTimeout(resolve, DEMO_DELAY_MS))
    if (thisRun !== runId.current) return false

    setAnalysis(demoAnalysis)
    setIsAnalyzing(false)
    return true
  }

  return { request, setRequest: updateRequest, domain, setDomain, isAnalyzing, analysis, error, runAnalysis, reset, loadExample }
}
