import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { exportBriefPdf } from './utils/exportBriefPdf.js'
vi.mock('./utils/exportBriefPdf.js', () => ({ exportBriefPdf: vi.fn(() => 'briefready-project-brief-2026-12-05.pdf') }))
import App from './App.jsx'
import { analysisResponse } from './testFixtures/analysisResponse.js'
import { BRIEF_FIELDS } from './utils/formatBrief.js'

function jsonResponse(body, status = 200) {
  return { ok: status >= 200 && status < 300, status, text: async () => JSON.stringify(body) }
}

function installBackend(response = analysisResponse) {
  const requests = []
  vi.stubGlobal('fetch', vi.fn(async (url, options = {}) => {
    if (String(url).endsWith('/api/health')) return jsonResponse({ status: 'healthy', application: 'BriefReady', version: '0.1.0' })
    requests.push({ url, options })
    return jsonResponse(response)
  }))
  return requests
}

async function submitRequest(user, request = 'I need a website for my business.') {
  await user.type(screen.getByLabelText('Paste the original client request'), request)
  await user.click(screen.getByRole('button', { name: /Analyze request/ }))
}

describe('BriefReady analysis workflow', () => {
  beforeEach(() => {
    vi.stubGlobal('confirm', vi.fn(() => true))
    Object.defineProperty(navigator, 'clipboard', {
      configurable: true,
      value: { writeText: vi.fn().mockResolvedValue(undefined) },
    })
  })

  it('submits request and selected domain, displays fallback mode, source evidence, and separate statuses', async () => {
    const requests = installBackend()
    const user = userEvent.setup()
    render(<App />)
    await user.type(screen.getByLabelText('Paste the original client request'), 'I need a website for my business.')
    await user.selectOptions(screen.getByLabelText(/Project domain/), 'mobile_applications')
    await user.click(screen.getByRole('button', { name: /Analyze request/ }))

    expect(await screen.findByText('Local fallback', { selector: '.badge' })).toBeTruthy()
    expect(screen.getByText(/deterministic local analysis was used/i)).toBeTruthy()
    expect(document.querySelector('.source-card blockquote').textContent).toBe('I need a website for my business.')
    expect(screen.getByText('This detail was not provided in the original request.')).toBeTruthy()
    expect(screen.getByText('Insufficient evidence')).toBeTruthy()
    const sent = requests[0]
    expect(sent.url).toBe('/api/v1/analyze')
    expect(JSON.parse(sent.options.body)).toEqual({ original_text: 'I need a website for my business.', domain: 'mobile_applications' })
  })

  it('keeps entered text and shows a useful network error without silently showing demo data', async () => {
    vi.stubGlobal('fetch', vi.fn(async (url) => {
      if (String(url).endsWith('/api/health')) return jsonResponse({ status: 'healthy' })
      throw new TypeError('private network diagnostic')
    }))
    const user = userEvent.setup()
    render(<App />)
    const input = screen.getByLabelText('Paste the original client request')
    await user.type(input, 'Private request that should remain in the form.')
    await user.click(screen.getByRole('button', { name: /Analyze request/ }))
    expect((await screen.findByRole('alert')).textContent).toMatch(/Could not reach the BriefReady backend/)
    expect(input.value).toBe('Private request that should remain in the form.')
    expect(screen.queryByText('DEMONSTRATION DATA')).toBeNull()
  })

  it('prevents an empty request and preserves input during loading', async () => {
    const user = userEvent.setup()
    let resolveAnalysis
    vi.stubGlobal('fetch', vi.fn((url) => {
      if (String(url).endsWith('/api/health')) return Promise.resolve(jsonResponse({ status: 'healthy' }))
      return new Promise((resolve) => { resolveAnalysis = () => resolve(jsonResponse(analysisResponse)) })
    }))
    render(<App />)
    await user.click(screen.getByRole('button', { name: /Analyze request/ }))
    expect(screen.getByRole('alert').textContent).toMatch(/Paste a client request/)
    const input = screen.getByLabelText('Paste the original client request')
    await user.type(input, 'A request to analyze.')
    await user.click(screen.getByRole('button', { name: /Analyze request/ }))
    expect(await screen.findByText('Connecting to the BriefReady backend. A hosted service may take a moment to wake.')).toBeTruthy()
    expect(input.value).toBe('A request to analyze.')
    resolveAnalysis()
    expect(await screen.findByRole('heading', { name: 'Your brief, before the build.' })).toBeTruthy()
  })

  it('prevents duplicate submissions while the backend request is still pending', async () => {
    let resolveAnalysis
    const requests = installBackend()
    fetch.mockImplementation(async (url) => {
      if (String(url).endsWith('/api/health')) return jsonResponse({ status: 'healthy' })
      requests.push(url)
      return new Promise((resolve) => { resolveAnalysis = () => resolve(jsonResponse(analysisResponse)) })
    })
    const user = userEvent.setup()
    render(<App />)
    await user.type(screen.getByLabelText('Paste the original client request'), 'One request only.')
    const submit = screen.getByRole('button', { name: /Analyze request/ })
    await user.click(submit)
    expect(await screen.findByText('Analyzing the request')).toBeTruthy()
    expect(submit.disabled).toBe(true)
    expect(requests).toHaveLength(1)
    resolveAnalysis()
    expect(await screen.findByRole('heading', { name: 'Your brief, before the build.' })).toBeTruthy()
  })

  it('renders AI and demo modes using the actual response', async () => {
    for (const [executionMode, expected] of [['ai', 'AI analysis'], ['demo', 'Demonstration data']]) {
      const response = { ...analysisResponse, execution_mode: executionMode, demo_mode: executionMode === 'demo', mode_warning: executionMode === 'demo' ? 'Pre-authored demonstration only.' : null }
      installBackend(response)
      const user = userEvent.setup()
      const view = render(<App />)
      await submitRequest(user)
      expect(await screen.findByText(expected, { selector: '.badge' })).toBeTruthy()
      if (executionMode === 'demo') expect(screen.getByText(/pre-authored demonstration data/i)).toBeTruthy()
      view.unmount()
    }
  })

  it('filters requirements and questions and updates checklist progress', async () => {
    installBackend()
    const user = userEvent.setup()
    render(<App />)
    await submitRequest(user)
    await screen.findByText('Business website', { selector: '.requirement-title-row h4' })
    await user.click(screen.getByRole('button', { name: /^Missing/ }))
    expect(screen.getByText('Budget range')).toBeTruthy()
    expect(screen.queryByText('Business website', { selector: '.requirement-title-row h4' })).toBeNull()
    await user.click(screen.getByRole('button', { name: 'All', exact: true }))
    await user.click(screen.getByRole('button', { name: 'Important', exact: true }))
    expect(screen.getByText('What budget range should we plan around?', { selector: '.question-content p' })).toBeTruthy()
    const checklist = screen.getByRole('region', { name: /Deliverables checklist/ })
    await user.click(within(checklist).getByRole('checkbox', { name: /Business website/ }))
    expect(within(checklist).getByRole('progressbar').getAttribute('aria-valuenow')).toBe('1')
    expect(within(checklist).getByText(/1 of 1 deliverables completed/)).toBeTruthy()
  })

  it('edits, cancels, saves, resets, copies, and downloads the current brief', async () => {
    installBackend()
    const user = userEvent.setup()
    render(<App />)
    await submitRequest(user)
    await screen.findByText('Business website', { selector: '.requirement-title-row h4' })
    const clipboardWrite = vi.fn().mockResolvedValue(undefined)
    Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: clipboardWrite } })

    await user.click(screen.getByRole('button', { name: /Edit brief/ }))
    const objective = screen.getByLabelText('Objectives')
    await user.clear(objective)
    await user.type(objective, 'Customers need a simple business website.')
    await user.click(screen.getByRole('button', { name: /Cancel edits/ }))
    expect(screen.getByText('I need a website for my business.', { selector: '.brief-field p' })).toBeTruthy()

    await user.click(screen.getByRole('button', { name: /Edit brief/ }))
    await user.clear(screen.getByLabelText('Objectives'))
    await user.type(screen.getByLabelText('Objectives'), 'Customers need a simple business website.')
    await user.click(screen.getByRole('button', { name: /Save changes/ }))
    expect(await screen.findByText('Customers need a simple business website.', { selector: '.brief-field p' })).toBeTruthy()
    expect(document.querySelector('.copy-feedback').textContent).toMatch(/saved in this page/i)

    await user.click(screen.getByRole('button', { name: /Copy brief/ }))
    await waitFor(() => expect(clipboardWrite).toHaveBeenCalled())
    expect(clipboardWrite.mock.calls.at(-1)[0]).toContain('Customers need a simple business website.')

    await user.click(screen.getByRole('button', { name: /Download PDF/ }))
    expect(exportBriefPdf).toHaveBeenCalledWith(expect.objectContaining({ objectives: 'Customers need a simple business website.' }), expect.objectContaining({ executionMode: 'fallback' }))

    await user.click(screen.getByRole('button', { name: /Reset to generated/ }))
    expect(window.confirm).toHaveBeenCalled()
    expect(await screen.findByText('I need a website for my business.', { selector: '.brief-field p' })).toBeTruthy()
  })

  it('gives all brief editor fields unique ids, names, and associated labels', async () => {
    installBackend()
    const user = userEvent.setup()
    render(<App />)
    await submitRequest(user)
    await screen.findByRole('heading', { name: 'Project Brief' })
    await user.click(screen.getByRole('button', { name: /Edit brief/ }))

    const fields = BRIEF_FIELDS.map(({ key, label }) => {
      const textarea = screen.getByLabelText(label)
      expect(textarea.id).toBe(`brief-editor-${key}`)
      expect(textarea.name).toBe(key)
      return textarea
    })
    expect(new Set(fields.map((field) => field.id)).size).toBe(11)
    expect(new Set(fields.map((field) => field.name)).size).toBe(11)
  })

  it('shows both original statements for a contradiction and distinguishes missing evidence', async () => {
    const conflictResponse = {
      ...analysisResponse,
      requirements: [
        { ...analysisResponse.requirements[0], id: 'conflict-access-1', title: 'Public access', status: 'unclear', verification_outcome: 'contradicted', evidence_quote: 'The website must be completely public', evidence_match_type: 'none' },
        { ...analysisResponse.requirements[0], id: 'conflict-access-2', title: 'Member access', status: 'unclear', verification_outcome: 'contradicted', evidence_quote: 'only approved members can access any page', evidence_match_type: 'none' },
        analysisResponse.requirements[1],
      ],
    }
    installBackend(conflictResponse)
    const user = userEvent.setup()
    render(<App />)
    await submitRequest(user)
    const contradictionCards = document.querySelectorAll('.requirement-card')
    expect(contradictionCards[0].querySelector('.evidence-label').textContent).toBe('CONFLICTING SOURCE STATEMENTS')
    expect(contradictionCards[0].querySelectorAll('blockquote')).toHaveLength(2)
    expect(contradictionCards[0].textContent).toContain('only approved members can access any page')
    expect(contradictionCards[2].querySelector('.evidence-label').textContent).toBe('NOT SPECIFIED IN REQUEST')
  })

  it('pairs contradicted requirements by category even when backend IDs do not end in -1/-2', async () => {
    const conflictResponse = {
      ...analysisResponse,
      requirements: [
        { ...analysisResponse.requirements[0], id: 'requirement-3', category: 'constraint', title: 'Public access', status: 'unclear', verification_outcome: 'contradicted', evidence_quote: 'Every page must be public to visitors without login', evidence_match_type: 'exact' },
        { ...analysisResponse.requirements[0], id: 'requirement-4', category: 'constraint', title: 'Member access', status: 'unclear', verification_outcome: 'contradicted', evidence_quote: 'only approved members can access pages', evidence_match_type: 'exact' },
      ],
    }
    installBackend(conflictResponse)
    const user = userEvent.setup()
    render(<App />)
    await submitRequest(user)
    const contradictionCards = document.querySelectorAll('.requirement-card')
    expect(contradictionCards[0].querySelector('.evidence-label').textContent).toBe('CONFLICTING SOURCE STATEMENTS')
    expect(contradictionCards[0].querySelectorAll('blockquote')).toHaveLength(2)
  })

  it('provides manual copy text when clipboard permission is unavailable', async () => {
    installBackend()
    const user = userEvent.setup()
    Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: vi.fn().mockRejectedValue(new Error('blocked')) } })
    render(<App />)
    await submitRequest(user)
    await screen.findByText('Business website', { selector: '.requirement-title-row h4' })
    await user.click(screen.getByRole('button', { name: /Copy brief/ }))
    const manualCopy = await screen.findByLabelText('Brief text for manual copying')
    expect(manualCopy.value).toContain('PROJECT BRIEF')
    expect(document.querySelector('.copy-feedback').textContent).toMatch(/select and copy/i)
  })

  it('confirms before losing saved local edits when starting a new analysis', async () => {
    installBackend()
    const user = userEvent.setup()
    render(<App />)
    await submitRequest(user)
    await screen.findByText('Business website', { selector: '.requirement-title-row h4' })
    await user.click(screen.getByRole('button', { name: /Edit brief/ }))
    await user.clear(screen.getByLabelText('Objectives'))
    await user.type(screen.getByLabelText('Objectives'), 'A local edit.')
    await user.click(screen.getByRole('button', { name: /Save changes/ }))
    window.confirm.mockReturnValueOnce(false)
    await user.click(screen.getAllByRole('button', { name: /Start new analysis/ })[0])
    expect(screen.getByRole('heading', { name: 'Your brief, before the build.' })).toBeTruthy()
    window.confirm.mockReturnValueOnce(true)
    await user.click(screen.getAllByRole('button', { name: /Start new analysis/ })[0])
    expect(screen.queryByRole('heading', { name: 'Your brief, before the build.' })).toBeNull()
    expect(screen.getByLabelText('Paste the original client request').value).toBe('')
  })

  it('opens a clearly labelled demo preview without calling the backend', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValue({
      ok: true,
      json: async () => ({ status: 'ok', llm_enabled: false, analysis_mode: 'fallback', llm_provider: 'gemini', model: 'fallback' }),
    })
    const user = userEvent.setup()
    render(<App />)

    await user.click(screen.getByRole('button', { name: /Preview demo/ }))

    expect(await screen.findByText('Demonstration data', { selector: '.badge' })).toBeTruthy()
    expect(screen.getAllByText(/pre-authored demonstration data/i).length).toBeGreaterThanOrEqual(1)
    const analyzeCalls = fetchSpy.mock.calls.filter(([url]) => String(url).includes('/analyze'))
    expect(analyzeCalls).toHaveLength(0)
  })

  it('supports requirement review, source quote highlighting, and brief sync while preserving source evidence', async () => {
    installBackend()
    const user = userEvent.setup()
    render(<App />)
    await submitRequest(user)

    const cards = await waitFor(() => {
      const nodes = document.querySelectorAll('.requirement-card')
      expect(nodes.length).toBeGreaterThanOrEqual(2)
      return nodes
    })

    const sourceBlockquote = document.querySelector('.source-card blockquote')
    const originalSourceText = sourceBlockquote.textContent

    const firstCard = cards[0]
    await user.click(within(firstCard).getByRole('button', { name: 'Show in source' }))
    expect(document.querySelector('mark.source-highlight')?.textContent).toBe('I need a website for my business.')
    expect(document.querySelector('.source-card blockquote').textContent).toBe(originalSourceText)

    await user.click(within(firstCard).getByRole('button', { name: 'Edit wording' }))
    const editBoxes = firstCard.querySelectorAll('.req-edit-form input, .req-edit-form textarea')
    await user.clear(editBoxes[1])
    await user.type(editBoxes[1], 'Client needs a responsive 5-page business website.')
    await user.click(within(firstCard).getByRole('button', { name: 'Save edit' }))

    expect(within(firstCard).getByText(/Original extracted wording:/)).toBeTruthy()
    expect(firstCard.querySelector('.evidence-box blockquote').textContent).toContain('I need a website for my business.')
    expect(document.querySelector('.review-summary-bar')?.textContent).toMatch(/1 of 2 reviewed/)
    expect(screen.getAllByText(/Client needs a responsive 5-page business website\./).length).toBeGreaterThanOrEqual(1)

    await user.click(screen.getByRole('button', { name: /Download PDF/ }))
    expect(exportBriefPdf).toHaveBeenCalledWith(
      expect.objectContaining({ objectives: expect.stringContaining('responsive 5-page business website') }),
      expect.objectContaining({ reviewSummary: expect.objectContaining({ reviewedCount: 1, edited: 1 }) }),
    )
  })

  it('maintains sequential heading levels across input and empty filter views and makes source region focusable', async () => {
    installBackend()
    const user = userEvent.setup()
    render(<App />)

    const inputHeadings = Array.from(document.querySelectorAll('h1, h2, h3, h4, h5, h6')).map((el) => Number(el.tagName[1]))
    expect(inputHeadings.length).toBeGreaterThanOrEqual(4)
    for (let index = 1; index < inputHeadings.length; index += 1) {
      expect(inputHeadings[index] - inputHeadings[index - 1]).toBeLessThanOrEqual(1)
    }
    expect(document.querySelector('.empty-results .empty-state h3')?.textContent).toContain('Your review starts with the source')

    await submitRequest(user)
    const sourceRegion = await screen.findByRole('region', { name: 'Original client request' })
    expect(sourceRegion.classList.contains('source-card')).toBe(true)
    expect(sourceRegion.getAttribute('tabindex')).toBe('0')

    await user.type(screen.getByLabelText('Search requirements'), 'zzzz-nonexistent-term')
    expect(document.querySelector('.empty-filter-wrapper .empty-state h4')?.textContent).toContain('No requirements match these filters')
  })
})
