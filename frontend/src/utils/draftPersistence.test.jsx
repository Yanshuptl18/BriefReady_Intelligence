import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import App from '../App.jsx'
import { analysisResponse } from '../testFixtures/analysisResponse.js'
import { clearDraft, DRAFT_SCHEMA_VERSION, DRAFT_STORAGE_KEY, loadDraft, saveDraft } from './draftStorage.js'

function jsonResponse(body, status = 200) {
  return { ok: status >= 200 && status < 300, status, text: async () => JSON.stringify(body) }
}

function mockAnalyzeResponse(response) {
  vi.stubGlobal('fetch', vi.fn(async (url) => {
    if (String(url).endsWith('/api/health')) return jsonResponse({ status: 'healthy', application: 'BriefReady' })
    return jsonResponse(response)
  }))
}

describe('Draft persistence and explicit Preview Demo isolation', () => {
  beforeEach(() => {
    window.localStorage.clear()
    vi.stubGlobal('confirm', vi.fn(() => true))
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it.each([
    ['normal AI result', { ...analysisResponse, analysis_id: 'ai-1', execution_mode: 'ai', verification_mode: 'semantic', demo_mode: false, mode_warning: null }],
    ['deterministic fallback result', { ...analysisResponse, analysis_id: 'fb-1', execution_mode: 'fallback', verification_mode: 'deterministic', demo_mode: false }],
    ['partial fallback result', { ...analysisResponse, analysis_id: 'pf-1', execution_mode: 'ai', verification_mode: 'hybrid', demo_mode: false, mode_warning: 'Semantic verification used partial local checks.' }],
    ['backend response marked demo_mode outside explicit Preview Demo', { ...analysisResponse, analysis_id: 'be-demo-1', execution_mode: 'demo', verification_mode: 'demo', demo_mode: true, mode_warning: 'Server demo fallback.' }],
  ])('persists %s across simulated browser reload without treating it as Preview Demo', async (_label, fixture) => {
    mockAnalyzeResponse(fixture)
    const user = userEvent.setup()

    const first = render(<App />)
    await user.type(screen.getByLabelText('Paste the original client request'), 'Real client request text.')
    await user.click(screen.getByRole('button', { name: /Analyze request/ }))
    await screen.findByText('Business website', { selector: '.requirement-title-row h4' })
    expect(screen.queryByRole('button', { name: /Exit demo preview/ })).toBeNull()

    await waitFor(() => {
      const saved = loadDraft().draft
      expect(saved?.analysis?.analysis_id).toBe(fixture.analysis_id)
      expect(saved?.request).toBe('Real client request text.')
    })
    first.unmount()

    const reloaded = render(<App />)
    expect(await screen.findByText('Business website', { selector: '.requirement-title-row h4' })).toBeTruthy()
    expect(screen.getByLabelText('Paste the original client request').value).toBe('Real client request text.')
    reloaded.unmount()
  })

  it('restores edited requirements, review decisions, completed checklist IDs, and manual brief fields across reload and isolates Preview Demo edits', async () => {
    mockAnalyzeResponse({
      ...analysisResponse,
      analysis_id: 'real-analysis-99',
      execution_mode: 'fallback',
      demo_mode: false,
    })
    const user = userEvent.setup()

    // 1. Create a real analysis
    const session1 = render(<App />)
    await user.type(screen.getByLabelText('Paste the original client request'), 'Build real portal with timeline.')
    await user.click(screen.getByRole('button', { name: /Analyze request/ }))
    await screen.findByText('Business website', { selector: '.requirement-title-row h4' })

    // 2. Edit requirement wording
    await user.click(screen.getAllByRole('button', { name: 'Edit wording' })[0])
    const titleField = document.getElementById('req-title-website')
    await user.clear(titleField)
    await user.type(titleField, 'Real portal website (edited)')
    await user.click(screen.getByRole('button', { name: 'Save edit' }))

    // 3. Change review status + tick deliverable checklist item
    await user.click(screen.getAllByRole('button', { name: 'Needs clarification' })[1])
    const checklist = screen.getByRole('region', { name: /Deliverables checklist/ })
    await user.click(within(checklist).getByRole('checkbox', { name: /Business website/ }))

    // 4. Edit manual brief field
    await user.click(screen.getByRole('button', { name: /Edit brief/ }))
    const timelineInput = screen.getByLabelText('Timeline')
    await user.clear(timelineInput)
    await user.type(timelineInput, 'Target go-live October 2027')
    await user.click(screen.getByRole('button', { name: /Save changes/ }))

    await waitFor(() => {
      const saved = loadDraft().draft
      expect(saved?.requirementReviews?.website?.title).toBe('Real portal website (edited)')
      expect(saved?.requirementReviews?.budget?.decision).toBe('clarification')
      expect(saved?.completedIds).toContain('deliverable-website')
      expect(saved?.manualBrief?.timeline).toBe('Target go-live October 2027')
    })
    session1.unmount()

    // 5. Refresh and verify all edits return
    const session2 = render(<App />)
    expect(await screen.findByText('Real portal website (edited)', { selector: '.requirement-title-row h4' })).toBeTruthy()
    expect(document.querySelector('.brief-panel').textContent).toContain('Target go-live October 2027')
    const checklistAfterReload = screen.getByRole('region', { name: /Deliverables checklist/ })
    expect(within(checklistAfterReload).getByRole('checkbox', { name: /Business website/ }).checked).toBe(true)

    // 6. Activate Preview Demo & 7. Edit Preview Demo content
    await user.click(screen.getByRole('button', { name: /Preview demo/ }))
    expect(await screen.findByText('Document ingestion, obligation extraction, and Q&A', { selector: '.requirement-title-row h4' })).toBeTruthy()
    await user.click(screen.getByRole('button', { name: /Edit brief/ }))
    const previewTimeline = screen.getByLabelText('Timeline')
    await user.clear(previewTimeline)
    await user.type(previewTimeline, 'Temporary demo change')
    await user.click(screen.getByRole('button', { name: /Save changes/ }))

    // 8 & 9. Verify Preview Demo changes did NOT overwrite the real saved draft
    const savedUnderPreview = loadDraft().draft
    expect(savedUnderPreview.request).toBe('Build real portal with timeline.')
    expect(savedUnderPreview.manualBrief.timeline).toBe('Target go-live October 2027')
    expect(savedUnderPreview.requirementReviews.website.title).toBe('Real portal website (edited)')

    // 10. Return to real analysis and verify original edits remain
    await user.click(screen.getByRole('button', { name: 'Back to saved draft' }))
    expect(await screen.findByText('Real portal website (edited)', { selector: '.requirement-title-row h4' })).toBeTruthy()
    expect(document.querySelector('.brief-panel').textContent).toContain('Target go-live October 2027')

    // Simulated refresh while inside Preview Demo also reloads the real draft intact
    await user.click(screen.getByRole('button', { name: /Preview demo/ }))
    expect(await screen.findByText('Document ingestion, obligation extraction, and Q&A', { selector: '.requirement-title-row h4' })).toBeTruthy()
    session2.unmount()

    const session3 = render(<App />)
    expect(await screen.findByText('Real portal website (edited)', { selector: '.requirement-title-row h4' })).toBeTruthy()
    expect(document.querySelector('.brief-panel').textContent).toContain('Target go-live October 2027')

    // 11 & 12. Clear the real draft, refresh, and verify it does not reappear
    await user.click(screen.getAllByRole('button', { name: 'Clear saved draft' })[0])
    expect(loadDraft().draft).toBeNull()
    expect(window.localStorage.getItem(DRAFT_STORAGE_KEY)).toBeNull()
    session3.unmount()

    const session4 = render(<App />)
    expect(screen.queryByRole('heading', { name: 'Project Brief' })).toBeNull()
    expect(screen.getByLabelText('Paste the original client request').value).toBe('')
    session4.unmount()
  }, 15000)

  it('recovers safely from invalid JSON, outdated schema version, and storage quota/unavailable errors', async () => {
    // Invalid JSON
    window.localStorage.setItem(DRAFT_STORAGE_KEY, '{corrupted-json')
    expect(loadDraft()).toEqual({ draft: null, recoveredFromCorruption: true })
    expect(window.localStorage.getItem(DRAFT_STORAGE_KEY)).toBeNull()

    // Old / incompatible schema version
    window.localStorage.setItem(
      DRAFT_STORAGE_KEY,
      JSON.stringify({ version: DRAFT_SCHEMA_VERSION + 99, request: 'old', domain: 'web_development', analysis: null }),
    )
    expect(loadDraft()).toEqual({ draft: null, recoveredFromCorruption: true })
    expect(window.localStorage.getItem(DRAFT_STORAGE_KEY)).toBeNull()

    // Invalid domain rejected safely
    window.localStorage.setItem(
      DRAFT_STORAGE_KEY,
      JSON.stringify({ version: DRAFT_SCHEMA_VERSION, request: 'bad domain', domain: 'unknown', analysis: null }),
    )
    expect(loadDraft()).toEqual({ draft: null, recoveredFromCorruption: true })

    // Corrupted banner shown cleanly in UI on startup
    window.localStorage.setItem(DRAFT_STORAGE_KEY, 'not-json-at-all')
    const view = render(<App />)
    expect(await screen.findByText(/corrupted or outdated and was safely cleared/i)).toBeTruthy()
    view.unmount()

    // QuotaExceededError / localStorage unavailable never crashes saveDraft, clearDraft, or workflow
    const setItemSpy = vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => {
      throw new DOMException('Quota exceeded', 'QuotaExceededError')
    })
    expect(saveDraft({ request: 'Keep working in memory', domain: 'web_development', analysis: null })).toBe(false)
    setItemSpy.mockRestore()

    mockAnalyzeResponse(analysisResponse)
    vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => {
      throw new DOMException('Quota exceeded', 'QuotaExceededError')
    })
    const user = userEvent.setup()
    const quotaView = render(<App />)
    await user.type(screen.getByLabelText('Paste the original client request'), 'Quota safe text.')
    expect(await screen.findByText(/Browser storage is full or unavailable/i)).toBeTruthy()
    expect(clearDraft()).toBe(true)
    quotaView.unmount()

    // Completely missing localStorage
    const originalStorage = window.localStorage
    Object.defineProperty(window, 'localStorage', { configurable: true, value: undefined })
    expect(loadDraft()).toEqual({ draft: null, recoveredFromCorruption: false })
    expect(saveDraft({ request: '', domain: 'web_development', analysis: null })).toBe(true)
    expect(saveDraft({ request: 'Has text', domain: 'web_development', analysis: null })).toBe(false)
    expect(clearDraft()).toBe(false)
    Object.defineProperty(window, 'localStorage', { configurable: true, value: originalStorage })
  })

  it('keeps PDF exports isolated when switching from edited saved Web draft -> Preview Demo -> back to saved draft', async () => {
    const webFixture = {
      ...analysisResponse,
      analysis_id: 'web-clothing-1',
      domain: 'web_development',
      execution_mode: 'ai',
      verification_mode: 'semantic',
      demo_mode: false,
      mode_warning: null,
      summary: 'AI-assisted candidate extraction completed. Objective: Build a small online clothing store website.',
      deliverables: [
        { id: 'cloth-1', title: 'Product browsing', description: 'Storefront catalog navigation.', completed: false, priority: 'important', related_requirement_ids: ['website'] },
        { id: 'cloth-2', title: 'Order placement', description: 'Cart and checkout workflow.', completed: false, priority: 'blocking', related_requirement_ids: ['website'] },
        { id: 'cloth-3', title: 'Admin dashboard', description: 'Inventory and order console.', completed: false, priority: 'important', related_requirement_ids: ['website'] },
        { id: 'cloth-4', title: 'Mobile responsiveness', description: 'Clean display on mobile devices.', completed: false, priority: 'important', related_requirement_ids: ['website'] },
        { id: 'cloth-5', title: 'Payment gateway confirmation', description: 'Select payment provider.', completed: false, priority: 'blocking', related_requirement_ids: ['budget'] },
      ],
      project_brief: {
        ...analysisResponse.project_brief,
        project_overview: 'Edited Web clothing store storefront and admin platform.',
        objectives: 'Allow shoppers to browse products, place orders, and let staff manage inventory.',
      },
    }
    mockAnalyzeResponse(webFixture)

    const pdfMod = await import('./exportBriefPdf.js')
    const pdfCalls = []
    const pdfSpy = vi.spyOn(pdfMod, 'exportBriefPdf').mockImplementation(async (brief, opts) => {
      pdfCalls.push({ brief: { ...brief }, opts: { ...opts } })
      return 'briefready-project-brief-2026-12-13.pdf'
    })

    try {
      const user = userEvent.setup()
      render(<App />)

      // 1. Analyze Web clothing draft, check a deliverable, edit Overview, and export PDF
      await user.type(screen.getByLabelText('Paste the original client request'), 'Online clothing storefront with admin dashboard and mobile layout.')
      await user.click(screen.getByRole('button', { name: /Analyze request/i }))
      expect(await screen.findByRole('heading', { name: 'Project Brief' })).toBeTruthy()
      await user.click(screen.getByRole('checkbox', { name: /Product browsing/i }))
      await user.click(screen.getByRole('button', { name: /Edit brief/i }))
      const overviewBox = screen.getByLabelText('Project overview')
      await user.clear(overviewBox)
      await user.type(overviewBox, 'Custom clothing catalog & inventory portal edited by PM.')
      await user.click(screen.getByRole('button', { name: /Save changes/i }))

      await user.click(screen.getByRole('button', { name: /Download PDF/i }))
      await waitFor(() => expect(pdfCalls.length).toBe(1))
      const webCall = pdfCalls[0]
      expect(webCall.brief.project_overview).toBe('Custom clothing catalog & inventory portal edited by PM.')
      expect(webCall.opts.domain).toBe('Web Development')
      expect(webCall.opts.completedIds).toEqual(['cloth-1'])
      expect(webCall.opts.deliverables.map((d) => d.title)).toContain('Product browsing')
      expect(webCall.opts.deliverables.map((d) => d.title)).not.toContain('Confirm PDF & Word ingestion formats with compliance team')

      // 2. Switch into Preview Demo, uncheck its pre-completed item, export Demo PDF
      await user.click(screen.getByRole('button', { name: /Preview demo/i }))
      expect(await screen.findByText(/Preview Demo Mode — Sample AI Document Analysis Workspace/i)).toBeTruthy()
      await user.click(screen.getByRole('checkbox', { name: /Confirm PDF & Word ingestion formats/i }))
      await user.click(screen.getByRole('button', { name: /Download PDF/i }))
      await waitFor(() => expect(pdfCalls.length).toBe(2))
      const demoCall = pdfCalls[1]
      expect(demoCall.opts.isPreviewSession).toBe(true)
      expect(demoCall.opts.domain).toBe('AI / Data Science')
      expect(demoCall.opts.completedIds).toEqual([])
      expect(demoCall.opts.deliverables.map((d) => d.title)).toContain('Confirm PDF & Word ingestion formats with compliance team')
      expect(demoCall.opts.deliverables.map((d) => d.title)).not.toContain('Product browsing')
      expect(demoCall.brief.project_overview).not.toContain('Custom clothing catalog')

      // 3. Return to saved draft and re-export PDF — verify zero demo contamination & preserved edits
      await user.click(screen.getByRole('button', { name: /Back to saved draft/i }))
      expect(await screen.findByRole('heading', { name: 'Project Brief' })).toBeTruthy()
      await user.click(screen.getByRole('button', { name: /Download PDF/i }))
      await waitFor(() => expect(pdfCalls.length).toBe(3))
      const restoredCall = pdfCalls[2]
      expect(restoredCall.opts.isPreviewSession).toBe(false)
      expect(restoredCall.opts.domain).toBe('Web Development')
      expect(restoredCall.brief.project_overview).toBe('Custom clothing catalog & inventory portal edited by PM.')
      expect(restoredCall.opts.completedIds).toEqual(['cloth-1'])
      expect(restoredCall.opts.deliverables.map((d) => d.title)).not.toContain('Confirm PDF & Word ingestion formats with compliance team')
    } finally {
      pdfSpy.mockRestore()
    }
  }, 15000)
})
