import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import App from '../App.jsx'
import { analysisResponse } from '../testFixtures/analysisResponse.js'
import { DRAFT_STORAGE_KEY, loadDraft, saveDraft } from './draftStorage.js'
import { formatBriefJson, formatBriefMarkdown } from './formatBrief.js'

function jsonResponse(body, status = 200) {
  return { ok: status >= 200 && status < 300, status, text: async () => JSON.stringify(body) }
}

function buildFortyRequirementResponse() {
  const reqs = Array.from({ length: 40 }, (_, index) => {
    const id = `requirement-${index + 1}`
    const categories = ['functional', 'non_functional', 'integration', 'platform']
    const statuses = ['confirmed', 'unclear', 'missing']
    const category = categories[index % categories.length]
    const status = statuses[index % statuses.length]
    return {
      id,
      title: `Requirement ${index + 1} capability`,
      description: `Detailed specification item ${index + 1} for audit testing.`,
      category,
      status,
      evidence_quote: status === 'missing' ? null : `Source phrase ${index + 1}.`,
      evidence_spans: status === 'missing' ? [] : [{ start: index * 10, end: index * 10 + 14, quote: `Source phrase ${index + 1}.`, match_type: 'exact' }],
      evidence_match_type: status === 'missing' ? 'none' : 'exact',
      verification_outcome: status === 'confirmed' ? 'supported' : status === 'unclear' ? 'partially_supported' : 'insufficient_evidence',
      verification_explanation: 'Grounded explanation.',
      confidence: null,
      needs_human_review: status !== 'confirmed',
    }
  })
  return {
    ...analysisResponse,
    analysis_id: 'forty-req-run',
    requirements: reqs,
  }
}

describe('Stage 3 filters, recovery, persistence, spans, and structured exports', () => {
  beforeEach(() => {
    window.localStorage.clear()
    vi.stubGlobal('confirm', vi.fn(() => true))
  })

  it('supports combined search, category, status, review-state filters, 40 requirements, and clearing filters', async () => {
    const largeResponse = buildFortyRequirementResponse()
    vi.stubGlobal('fetch', vi.fn(async (url) => {
      if (String(url).endsWith('/api/health')) return jsonResponse({ status: 'healthy' })
      return jsonResponse(largeResponse)
    }))
    const user = userEvent.setup()
    render(<App />)

    await user.type(screen.getByLabelText('Paste the original client request'), 'Large 40-item request.')
    await user.click(screen.getByRole('button', { name: /Analyze request/ }))

    expect(await screen.findByText('Requirement 40 capability')).toBeTruthy()
    expect(document.querySelectorAll('.requirement-card')).toHaveLength(40)

    await user.type(screen.getByLabelText('Search requirements'), 'Requirement 1 capability')
    await user.selectOptions(screen.getByLabelText('Filter by category'), 'functional')
    await user.selectOptions(screen.getByLabelText('Filter by review state'), 'unreviewed')
    expect(screen.getByText('Showing 1 of 40 requirements')).toBeTruthy()
    expect(document.querySelectorAll('.requirement-card')).toHaveLength(1)

    await user.type(screen.getByLabelText('Search requirements'), 'zzzz-no-match')
    expect(await screen.findByText('No requirements match these filters')).toBeTruthy()

    await user.click(screen.getByRole('button', { name: 'Clear all filters' }))
    expect(document.querySelectorAll('.requirement-card')).toHaveLength(40)
  }, 15000)

  it('highlights multiple source spans on the read-only source text cleanly', async () => {
    const source = 'First clause is here. Middle filler text. Second clause is here.'
    const multiSpanResponse = {
      ...analysisResponse,
      analysis_id: 'multi-span-run',
      requirements: [
        {
          ...analysisResponse.requirements[0],
          evidence_quote: 'First clause is here. ... Second clause is here.',
          evidence_spans: [
            { start: 0, end: 21, quote: 'First clause is here.', match_type: 'exact' },
            { start: 42, end: 64, quote: 'Second clause is here.', match_type: 'exact' },
          ],
        },
      ],
    }
    vi.stubGlobal('fetch', vi.fn(async (url) => {
      if (String(url).endsWith('/api/health')) return jsonResponse({ status: 'healthy' })
      return jsonResponse(multiSpanResponse)
    }))

    const user = userEvent.setup()
    render(<App />)
    await user.type(screen.getByLabelText('Paste the original client request'), source)
    await user.click(screen.getByRole('button', { name: /Analyze request/ }))

    await user.click(await screen.findByRole('button', { name: 'Show in source' }))
    const marks = document.querySelectorAll('.source-card blockquote mark.source-highlight')
    expect(marks).toHaveLength(2)
    expect(marks[0].textContent).toBe('First clause is here.')
    expect(marks[1].textContent).toBe('Second clause is here.')
    expect(document.querySelector('.source-card blockquote').textContent).toBe(source)
  })

  it('preserves existing analysis when retry fails and allows successful retry', async () => {
    let calls = 0
    vi.stubGlobal('fetch', vi.fn(async (url) => {
      if (String(url).endsWith('/api/health')) return jsonResponse({ status: 'healthy' })
      calls += 1
      if (calls === 1) return jsonResponse(analysisResponse)
      if (calls === 2) return jsonResponse({ error: { message: 'Temporary upstream timeout' } }, 503)
      return jsonResponse({ ...analysisResponse, execution_mode: 'ai', mode_warning: null })
    }))

    const user = userEvent.setup()
    render(<App />)
    await user.type(screen.getByLabelText('Paste the original client request'), 'Build an online store.')
    await user.click(screen.getByRole('button', { name: /Analyze request/ }))

    expect(await screen.findByText(/Fallback stage: Extraction, evidence checks, and scope generation/)).toBeTruthy()
    await user.click(screen.getByRole('button', { name: 'Retry AI analysis' }))

    expect(await screen.findByText(/Retry failed while preserving your existing results/)).toBeTruthy()
    expect(screen.getByText('Business website', { selector: '.requirement-title-row h4' })).toBeTruthy()

    await user.click(screen.getByRole('button', { name: 'Retry AI analysis' }))
    expect(await screen.findByText('AI analysis', { selector: '.badge' })).toBeTruthy()
  })

  it('persists reviews, checklist, and brief edits in localStorage across reload and recovers from corruption', async () => {
    window.localStorage.setItem(DRAFT_STORAGE_KEY, '{corrupted-json')
    const corruptedResult = loadDraft()
    expect(corruptedResult.recoveredFromCorruption).toBe(true)
    expect(corruptedResult.draft).toBeNull()

    window.localStorage.setItem(DRAFT_STORAGE_KEY, '{corrupted-json')
    const user = userEvent.setup()
    const firstRender = render(<App />)
    expect(screen.getByText(/corrupted or outdated and was safely cleared/i)).toBeTruthy()

    vi.stubGlobal('fetch', vi.fn(async (url) => {
      if (String(url).endsWith('/api/health')) return jsonResponse({ status: 'healthy' })
      return jsonResponse(analysisResponse)
    }))
    await user.type(screen.getByLabelText('Paste the original client request'), 'Persistent project request.')
    await user.click(screen.getByRole('button', { name: /Analyze request/ }))
    await screen.findByText('Business website', { selector: '.requirement-title-row h4' })

    const acceptBtn = screen.getAllByRole('button', { name: 'Accept' })[0]
    await user.click(acceptBtn)
    const checklistBox = document.querySelector('.checklist-item input[type="checkbox"]')
    expect(checklistBox).toBeTruthy()
    await user.click(checklistBox)

    await waitFor(() => {
      const raw = window.localStorage.getItem(DRAFT_STORAGE_KEY)
      expect(raw).toBeTruthy()
      const saved = loadDraft().draft
      expect(saved?.requirementReviews?.website?.decision).toBe('accepted')
      expect(saved?.completedIds?.length).toBeGreaterThan(0)
    })

    firstRender.unmount()
    render(<App />)
    expect(screen.getByText('Business website', { selector: '.requirement-title-row h4' })).toBeTruthy()
    expect(document.querySelector('.checklist-item input[type="checkbox"]').checked).toBe(true)

    await user.click(screen.getAllByRole('button', { name: 'Clear saved draft' })[0])
    expect(loadDraft().draft).toBeNull()
    expect(screen.queryByRole('heading', { name: 'Project Brief' })).toBeNull()
  })

  it('generates structured Markdown and valid JSON exports reflecting latest reviewed and edited brief', () => {
    const editedBrief = {
      ...analysisResponse.project_brief,
      objectives: 'Updated reviewer objective for Stage 3.',
    }
    const reviews = {
      website: { decision: 'accepted', title: 'Reviewed Catalog Feature', description: 'Reviewed description text.' },
    }
    const completedIds = ['deliverable-website']
    const md = formatBriefMarkdown(editedBrief, {
      domain: 'Web Development',
      executionMode: 'fallback',
      requirements: analysisResponse.requirements,
      clarificationQuestions: analysisResponse.clarification_questions,
      deliverables: analysisResponse.deliverables,
      completedIds,
      requirementReviews: reviews,
      date: new Date('2026-12-12T00:00:00Z'),
    })
    const jsonRaw = formatBriefJson(editedBrief, {
      domain: 'Web Development',
      executionMode: 'fallback',
      requirements: analysisResponse.requirements,
      clarificationQuestions: analysisResponse.clarification_questions,
      deliverables: analysisResponse.deliverables,
      completedIds,
      requirementReviews: reviews,
      date: new Date('2026-12-12T00:00:00Z'),
    })
    const parsed = JSON.parse(jsonRaw)

    expect(md).toContain('# BriefReady Intelligence — Project Brief')
    expect(md).toContain('Updated reviewer objective for Stage 3.')
    expect(md).toContain('**Reviewed Catalog Feature** *(edited by reviewer)*')
    expect(md).toContain('- [x] ')
    expect(parsed.project_brief.objectives).toBe('Updated reviewer objective for Stage 3.')
    expect(parsed.requirements[0].reviewed_title).toBe('Reviewed Catalog Feature')
    expect(parsed.requirements[0].edited).toBe(true)
    expect(parsed.deliverables[0].completed).toBe(true)
  })
})
