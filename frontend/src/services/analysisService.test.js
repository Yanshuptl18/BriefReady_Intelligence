import { beforeEach, describe, expect, it, vi } from 'vitest'
import { analyzeRequest } from './analysisService.js'
import { analysisResponse } from '../testFixtures/analysisResponse.js'

function response(body, status = 200, raw = null) {
  return {
    ok: status >= 200 && status < 300,
    status,
    text: async () => raw ?? JSON.stringify(body),
  }
}

describe('analysis service', () => {
  beforeEach(() => vi.stubGlobal('fetch', vi.fn()))

  it('sends the exact payload to the versioned FastAPI endpoint', async () => {
    fetch.mockResolvedValue(response(analysisResponse))
    const result = await analyzeRequest('  I need a website.  ', 'web_development')
    expect(result.analysis_id).toBe('analysis-test-01')
    expect(fetch).toHaveBeenCalledWith('/api/v1/analyze', expect.objectContaining({
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ original_text: '  I need a website.  ', domain: 'web_development' }),
    }))
  })

  it('rejects empty text, excessive text, and unsupported domains before fetch', async () => {
    await expect(analyzeRequest('  ', 'web_development')).rejects.toThrow('Paste a client request')
    await expect(analyzeRequest('x'.repeat(20_001), 'web_development')).rejects.toThrow('20,000-character')
    await expect(analyzeRequest('A request', 'marketing')).rejects.toThrow('project domains')
    expect(fetch).not.toHaveBeenCalled()
  })

  it.each([
    [400, {}, /could not accept/],
    [422, { detail: { errors: [{ location: ['body', 'original_text'] }] } }, /20,000 characters/],
    [429, {}, /rate-limited/],
    [500, {}, /could not complete/],
  ])('maps HTTP %i to a safe user-facing message', async (status, body, message) => {
    fetch.mockResolvedValue(response(body, status))
    await expect(analyzeRequest('A request', 'web_development')).rejects.toThrow(message)
  })

  it('handles network failure and malformed JSON without exposing response details', async () => {
    fetch.mockRejectedValue(new Error('private stack details'))
    await expect(analyzeRequest('A request', 'web_development')).rejects.toThrow('Could not reach')
    fetch.mockResolvedValue(response(null, 200, '<html>private server output</html>'))
    await expect(analyzeRequest('A request', 'web_development')).rejects.toThrow('could not be read')
  })

  it('rejects a structurally incomplete analysis response', async () => {
    fetch.mockResolvedValue(response({ success: true, analysis_id: 'partial' }))
    await expect(analyzeRequest('A request', 'web_development')).rejects.toThrow('incomplete or malformed')
  })

  it('rejects a project brief missing any required backend field', async () => {
    const malformed = structuredClone(analysisResponse)
    delete malformed.project_brief.user_roles_responsibilities
    fetch.mockResolvedValue(response(malformed))
    await expect(analyzeRequest('A request', 'web_development')).rejects.toThrow('incomplete or malformed')
  })
})
