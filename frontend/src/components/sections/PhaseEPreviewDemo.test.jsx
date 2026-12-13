import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import App from '../../App.jsx'
import { DEMO_ANALYSIS_RESPONSE, SAMPLE_REQUEST } from '../../data/demoData.js'
import { BRIEF_FIELDS } from '../../utils/formatBrief.js'
import { DRAFT_STORAGE_KEY } from '../../utils/draftStorage.js'

describe('Phase E sample demo quality, evidence grounding, and Preview Demo isolation', () => {
  beforeEach(() => {
    window.localStorage.clear()
    vi.restoreAllMocks()
    vi.stubGlobal('confirm', vi.fn(() => true))
  })

  it('aligns every sample quote and evidence_spans offset directly with SAMPLE_REQUEST', () => {
    expect(DEMO_ANALYSIS_RESPONSE.domain).toBe('ai_data_science')

    const statuses = new Set(DEMO_ANALYSIS_RESPONSE.requirements.map((item) => item.status))
    expect(statuses.has('confirmed')).toBe(true)
    expect(statuses.has('unclear')).toBe(true)
    expect(statuses.has('missing')).toBe(true)
    expect(DEMO_ANALYSIS_RESPONSE.requirements.some((item) => item.verification_outcome === 'contradicted')).toBe(true)

    for (const req of DEMO_ANALYSIS_RESPONSE.requirements) {
      if (req.evidence_quote) {
        expect(SAMPLE_REQUEST.includes(req.evidence_quote)).toBe(true)
      }
      for (const span of req.evidence_spans || []) {
        expect(SAMPLE_REQUEST.slice(span.start, span.end)).toBe(span.quote)
      }
    }

    const qPriorities = new Set(DEMO_ANALYSIS_RESPONSE.clarification_questions.map((q) => q.priority))
    expect(qPriorities.has('blocking')).toBe(true)
    expect(qPriorities.has('important')).toBe(true)
    expect(qPriorities.has('minor')).toBe(true)

    const completedCount = DEMO_ANALYSIS_RESPONSE.deliverables.filter((d) => d.completed).length
    const incompleteCount = DEMO_ANALYSIS_RESPONSE.deliverables.filter((d) => !d.completed).length
    expect(completedCount).toBeGreaterThanOrEqual(1)
    expect(incompleteCount).toBeGreaterThanOrEqual(1)

    for (const { key } of BRIEF_FIELDS) {
      expect(typeof DEMO_ANALYSIS_RESPONSE.project_brief[key]).toBe('string')
      expect(DEMO_ANALYSIS_RESPONSE.project_brief[key].trim().length).toBeGreaterThan(0)
    }
  })

  it('displays clear Preview Demo sandbox banner, mixed deliverables, and multi-span conflict highlighting without saving to localStorage', async () => {
    const user = userEvent.setup()
    render(<App />)

    await user.click(screen.getByRole('button', { name: /Preview demo/i }))

    expect(await screen.findByText('Preview Demo Mode — Sample AI Document Analysis Workspace')).toBeTruthy()
    expect(screen.getByLabelText(/Project domain/i).value).toBe('ai_data_science')
    expect(window.localStorage.getItem(DRAFT_STORAGE_KEY)).toBeNull()

    const checklist = screen.getByRole('region', { name: /Deliverables checklist/i })
    expect(within(checklist).getByText(/1 of 5 deliverables completed · 20%/i)).toBeTruthy()

    const conflictHeading = screen.getByText('Public auditor access without login', { selector: '.requirement-title-row h4' })
    const conflictCard = conflictHeading.closest('.requirement-card')
    await user.click(within(conflictCard).getByRole('button', { name: 'Show in source' }))

    const marks = document.querySelectorAll('.source-card blockquote mark.source-highlight')
    expect(marks.length).toBe(2)
    expect(screen.getByText('2 spans highlighted')).toBeTruthy()
  })
})
