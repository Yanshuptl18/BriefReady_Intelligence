import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { exportBriefPdf } from '../../utils/exportBriefPdf.js'
vi.mock('../../utils/exportBriefPdf.js', () => ({ exportBriefPdf: vi.fn(() => 'briefready-project-brief-2026-12-05.pdf') }))
import App from '../../App.jsx'
import ClarificationQuestions from '../questions/ClarificationQuestions.jsx'
import DeliverablesChecklist from '../checklist/DeliverablesChecklist.jsx'
import { analysisResponse } from '../../testFixtures/analysisResponse.js'

function installBackend(response = analysisResponse) {
  vi.stubGlobal('fetch', vi.fn(async (url) => {
    if (String(url).endsWith('/api/health')) {
      return { ok: true, status: 200, text: async () => JSON.stringify({ status: 'healthy', application: 'BriefReady' }) }
    }
    return { ok: true, status: 200, text: async () => JSON.stringify(response) }
  }))
}

describe('Phase C workspace metrics, clarification copy, deliverables, and brief indicators', () => {
  beforeEach(() => {
    window.localStorage.clear()
    vi.restoreAllMocks()
    vi.stubGlobal('confirm', vi.fn(() => true))
  })

  it('displays complete summary metrics including flagged conflicts, open questions, and deliverables', async () => {
    installBackend({
      ...analysisResponse,
      requirements: [
        ...analysisResponse.requirements,
        {
          id: 'conflict-1',
          title: 'Access policy conflict',
          description: 'Conflicting access rules.',
          category: 'constraint',
          status: 'unclear',
          verification_outcome: 'contradicted',
          evidence_quote: 'Everyone can view pages',
          evidence_match_type: 'exact',
          needs_human_review: true,
        },
      ],
    })
    const user = userEvent.setup()
    render(<App />)

    await user.type(screen.getByLabelText('Paste the original client request'), 'Need website with public and restricted pages.')
    await user.click(screen.getByRole('button', { name: /Analyze request/i }))
    await screen.findByRole('heading', { name: 'Your brief, before the build.' })

    const overview = screen.getByLabelText('Requirement and scope overview')
    expect(within(overview).getByText('Flagged & conflicts')).toBeTruthy()
    expect(within(overview).getByText(/1 contradicted in source/i)).toBeTruthy()
    expect(within(overview).getByText('Open questions & deliverables')).toBeTruthy()
    expect(within(overview).getByText(/0\/1 deliverables done/i)).toBeTruthy()
  })

  it('copies clarification questions cleanly, falls back when clipboard blocked, and removes redundant Review badges', async () => {
    const user = userEvent.setup()
    const writeText = vi.spyOn(navigator.clipboard, 'writeText')
      .mockResolvedValueOnce(undefined)
      .mockRejectedValueOnce(new Error('blocked'))

    render(
      <ClarificationQuestions
        questions={analysisResponse.clarification_questions}
        requirements={analysisResponse.requirements}
      />
    )

    expect(screen.queryByText('Review', { selector: '.badge' })).toBeNull()
    expect(screen.getByRole('button', { name: 'Blocking' })).toBeTruthy()
    expect(screen.getByLabelText('Question counts by priority').textContent).toContain('Important: 1')

    await user.click(screen.getByRole('button', { name: 'Copy questions' }))
    expect(writeText).toHaveBeenCalledTimes(1)
    expect(writeText.mock.calls[0][0]).toContain('What budget range should we plan around?')
    expect(await screen.findByText(/Copied 1 question to clipboard/i)).toBeTruthy()

    await user.click(screen.getByRole('button', { name: 'Copy questions' }))
    expect(await screen.findByText(/Clipboard access is blocked/i)).toBeTruthy()

    await user.click(screen.getByRole('button', { name: 'Minor' }))
    expect(screen.getByText('No questions for this priority')).toBeTruthy()
    await user.click(screen.getByRole('button', { name: 'Show all questions' }))
    expect(screen.getByText('What budget range should we plan around?')).toBeTruthy()
  })

  it('updates deliverables progress immediately and describes browser-local persistence accurately', async () => {
    const user = userEvent.setup()
    const onChange = vi.fn()
    render(
      <DeliverablesChecklist
        items={analysisResponse.deliverables}
        completed={new Set()}
        onChange={onChange}
        requirements={analysisResponse.requirements}
      />
    )

    expect(screen.getByText(/Progress saves locally in this browser draft/i)).toBeTruthy()
    expect(screen.getByRole('progressbar').getAttribute('aria-valuenow')).toBe('0')

    await user.click(screen.getByRole('checkbox', { name: /Business website/i }))
    expect(onChange).toHaveBeenCalledTimes(1)
  })

  it('highlights manually edited Project Brief sections without altering existing brief field paragraphs', async () => {
    installBackend()
    const user = userEvent.setup()
    render(<App />)

    await user.type(screen.getByLabelText('Paste the original client request'), 'Website for a local studio.')
    await user.click(screen.getByRole('button', { name: /Analyze request/i }))
    await screen.findByRole('heading', { name: 'Project Brief' })

    expect(document.querySelectorAll('.brief-field-edited')).toHaveLength(0)

    await user.click(screen.getByRole('button', { name: /Edit brief/i }))
    const objectives = screen.getByLabelText('Objectives')
    await user.clear(objectives)
    await user.type(objectives, 'Launch a clear portfolio and contact experience.')
    await user.click(screen.getByRole('button', { name: /Save changes/i }))

    expect(screen.getByText('Locally edited')).toBeTruthy()
    const editedField = document.querySelector('.brief-field-objectives')
    expect(editedField?.classList.contains('brief-field-edited')).toBe(true)
    expect(within(editedField).getByText('Edited')).toBeTruthy()
    expect(editedField.querySelectorAll('p')).toHaveLength(1)
    expect(editedField.querySelector('p')?.textContent).toBe('Launch a clear portfolio and contact experience.')

    await user.click(screen.getByRole('button', { name: /Download PDF/i }))
    expect(exportBriefPdf).toHaveBeenCalledWith(
      expect.objectContaining({ objectives: 'Launch a clear portfolio and contact experience.' }),
      expect.objectContaining({
        executionMode: 'fallback',
        verificationMode: 'deterministic',
        requirements: analysisResponse.requirements,
        clarificationQuestions: analysisResponse.clarification_questions,
        deliverables: analysisResponse.deliverables,
        completedIds: [],
        hasManualBriefEdits: true,
        manualEditedFields: expect.arrayContaining(['objectives']),
      }),
    )
  })
})
