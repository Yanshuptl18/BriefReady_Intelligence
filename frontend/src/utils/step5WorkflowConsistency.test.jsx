import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import App from '../App.jsx'
import { analysisResponse } from '../testFixtures/analysisResponse.js'
import { DRAFT_STORAGE_KEY, loadDraft, saveDraft } from './draftStorage.js'
import { applyReviewsToBrief, mergeBriefFields } from './requirementReview.js'

function jsonResponse(body, status = 200) {
  return { ok: status >= 200 && status < 300, status, text: async () => JSON.stringify(body) }
}

function installBackend(response = analysisResponse) {
  vi.stubGlobal('fetch', vi.fn(async (url) => {
    if (String(url).endsWith('/api/health')) return jsonResponse({ status: 'healthy', application: 'BriefReady' })
    return jsonResponse(response)
  }))
}

describe('Step 5: select accessibility, scoped brief sync, and preview isolation', () => {
  beforeEach(() => {
    window.localStorage.clear()
    vi.stubGlobal('confirm', vi.fn(() => true))
  })

  it('gives every native select control a unique stable id, explicit name, and accessible label', async () => {
    installBackend()
    const user = userEvent.setup()
    render(<App />)

    const domainSelect = screen.getByLabelText(/Project domain/)
    expect(domainSelect.tagName).toBe('SELECT')
    expect(domainSelect.id).toBe('project-domain')
    expect(domainSelect.name).toBe('project_domain')

    await user.click(screen.getByRole('button', { name: /Preview demo/ }))

    const categorySelect = screen.getByLabelText('Filter by category')
    const reviewSelect = screen.getByLabelText('Filter by review state')
    expect(categorySelect.id).toBe('requirement-category-filter')
    expect(categorySelect.name).toBe('category_filter')
    expect(reviewSelect.id).toBe('requirement-review-filter')
    expect(reviewSelect.name).toBe('review_filter')
    expect(new Set([domainSelect.id, categorySelect.id, reviewSelect.id]).size).toBe(3)
    expect(new Set([domainSelect.name, categorySelect.name, reviewSelect.name]).size).toBe(3)
  })

  it('removes rejected requirements from open_questions and preserves unrelated manual brief edits', async () => {
    const reqs = [
      {
        id: 'fr-1',
        title: 'Product catalog',
        description: 'Customers browse clothing items.',
        category: 'functional',
        status: 'confirmed',
        verification_outcome: 'supported',
      },
      {
        id: 'fr-2',
        title: 'Optional chat widget',
        description: 'Live customer support chat widget.',
        category: 'functional',
        status: 'unclear',
        verification_outcome: 'partially_supported',
      },
    ]
    const qs = [
      {
        id: 'q1',
        question: 'What categories should appear in the catalog?',
        priority: 'important',
        related_requirement_id: 'fr-1',
      },
      {
        id: 'q2',
        question: 'Which chat service should be embedded?',
        priority: 'blocking',
        related_requirement_id: 'fr-2',
      },
    ]
    const baseBrief = {
      ...analysisResponse.project_brief,
      timeline: 'To be confirmed.',
      budget: 'To be confirmed.',
      open_questions: '- [Important] What categories should appear in the catalog?\n- [Blocking] Which chat service should be embedded?',
    }

    const synced = applyReviewsToBrief(baseBrief, reqs, [], qs, {
      'fr-2': { decision: 'rejected' },
    })
    expect(synced.open_questions).not.toContain('Which chat service should be embedded?')
    expect(synced.open_questions).toContain('What categories should appear in the catalog?')
    expect(synced.assumptions).toContain('Optional chat widget (marked out of scope by reviewer)')

    const merged = mergeBriefFields(
      synced,
      { ...synced, timeline: 'Launch April 30', budget: '$12,500' },
      ['timeline', 'budget'],
    )
    expect(merged.timeline).toBe('Launch April 30')
    expect(merged.budget).toBe('$12,500')

    // End-to-end UI: edit timeline/budget manually, then accept/clarify/reject/edit/reset requirements.
    const multiReqResponse = {
      ...analysisResponse,
      requirements: [
        {
          ...analysisResponse.requirements[0],
          id: 'fr-1',
          category: 'functional',
          title: 'Product catalog',
          description: 'Customers browse catalog.',
        },
        {
          ...analysisResponse.requirements[1],
          id: 'fr-2',
          category: 'functional',
          status: 'unclear',
          title: 'Chat widget',
          description: 'Support chat widget.',
        },
      ],
      clarification_questions: qs,
      project_brief: baseBrief,
    }
    installBackend(multiReqResponse)
    const user = userEvent.setup()
    render(<App />)
    await user.type(screen.getByLabelText('Paste the original client request'), 'Catalog and optional chat.')
    await user.click(screen.getByRole('button', { name: /Analyze request/ }))
    await screen.findByText('Product catalog', { selector: '.requirement-title-row h4' })

    // Manual edit to timeline and budget only.
    await user.click(screen.getByRole('button', { name: /Edit brief/ }))
    await user.clear(screen.getByLabelText('Timeline'))
    await user.type(screen.getByLabelText('Timeline'), 'Target launch May 15')
    await user.clear(screen.getByLabelText('Budget'))
    await user.type(screen.getByLabelText('Budget'), '$9,000 fixed')
    await user.click(screen.getByRole('button', { name: /Save changes/ }))

    // Reject second requirement and verify its question vanishes while manual timeline & budget remain untouched.
    const rejectButtons = screen.getAllByRole('button', { name: 'Reject' })
    await user.click(rejectButtons[1])
    await waitFor(() => {
      const briefText = document.querySelector('.brief-panel').textContent
      expect(briefText).toContain('Target launch May 15')
      expect(briefText).toContain('$9,000 fixed')
      expect(briefText).not.toContain('Which chat service should be embedded?')
    })

    // Edit and accept first requirement while still preserving manual timeline & budget.
    const editButtons = screen.getAllByRole('button', { name: 'Edit wording' })
    await user.click(editButtons[0])
    const descField = document.getElementById('req-desc-fr-1')
    await user.clear(descField)
    await user.type(descField, 'Shoppers browse categorized clothing items.')
    await user.click(screen.getByRole('button', { name: 'Save edit' }))
    await waitFor(() => {
      const briefText = document.querySelector('.brief-panel').textContent
      expect(briefText).toContain('Shoppers browse categorized clothing items.')
      expect(briefText).toContain('Target launch May 15')
      expect(briefText).toContain('$9,000 fixed')
    })

    // Reset all reviews restores generated requirement sections while keeping unrelated manual timeline/budget.
    await user.click(screen.getByRole('button', { name: 'Reset all reviews' }))
    await waitFor(() => {
      const briefText = document.querySelector('.brief-panel').textContent
      expect(briefText).toContain('Target launch May 15')
      expect(briefText).toContain('$9,000 fixed')
      expect(briefText).toContain('Which chat service should be embedded?')
    })
  })

  it('keeps static Preview demo out of localStorage with or without an existing saved draft', async () => {
    installBackend()
    const user = userEvent.setup()

    // Case 1: No existing saved draft -> Preview does NOT create one in localStorage.
    const first = render(<App />)
    await user.click(screen.getByRole('button', { name: /Preview demo/ }))
    expect(await screen.findByText('Demonstration data', { selector: '.badge' })).toBeTruthy()
    expect(window.localStorage.getItem(DRAFT_STORAGE_KEY)).toBeNull()

    // Leaving Preview returns clean empty state.
    await user.click(screen.getByRole('button', { name: 'Exit demo preview' }))
    expect(screen.queryByRole('heading', { name: 'Project Brief' })).toBeNull()
    expect(screen.getByLabelText('Paste the original client request').value).toBe('')
    first.unmount()

    // Case 2: Existing real draft saved -> Preview does not overwrite it and leaving restores it.
    saveDraft({
      request: 'Saved bakery site request.',
      domain: 'web_development',
      analysis: analysisResponse,
      sourceRequest: 'Saved bakery site request.',
      requirementReviews: { website: { decision: 'accepted' } },
      completedIds: ['deliverable-website'],
      manualBrief: { ...analysisResponse.project_brief, budget: '$4,200' },
      manualEditedFields: ['budget'],
      hasManualBriefEdits: true,
    })

    const second = render(<App />)
    expect(screen.getByText('$4,200')).toBeTruthy()

    await user.click(screen.getByRole('button', { name: /Preview demo/ }))
    expect(await screen.findByText('Document ingestion, obligation extraction, and Q&A')).toBeTruthy()

    // Real localStorage draft remains intact underneath.
    const storedDuringPreview = loadDraft().draft
    expect(storedDuringPreview.request).toBe('Saved bakery site request.')
    expect(storedDuringPreview.manualBrief.budget).toBe('$4,200')

    // Return to real saved draft cleanly.
    await user.click(screen.getByRole('button', { name: 'Back to saved draft' }))
    expect(await screen.findByText('Business website', { selector: '.requirement-title-row h4' })).toBeTruthy()
    expect(screen.getByText('$4,200')).toBeTruthy()

    // Case 3: Running a new real analysis after Preview persists normally, and Clear saved draft wipes it.
    await user.clear(screen.getByLabelText('Paste the original client request'))
    await user.type(screen.getByLabelText('Paste the original client request'), 'Post-preview real project.')
    await user.click(screen.getByRole('button', { name: /Analyze request/ }))
    await waitFor(() => {
      expect(loadDraft().draft?.request).toBe('Post-preview real project.')
    })

    await user.click(screen.getAllByRole('button', { name: 'Clear saved draft' })[0])
    expect(loadDraft().draft).toBeNull()
    expect(window.localStorage.getItem(DRAFT_STORAGE_KEY)).toBeNull()
    second.unmount()
  })
})
