import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import ClarificationQuestions from './ClarificationQuestions.jsx'

describe('ClarificationQuestions display and wrapping safety', () => {
  it('renders complete long technical questions, priority badges, and requirement references without truncation', async () => {
    const longQuestion =
      'What exact conditions, rules, or acceptance criteria apply to "Users can download analytics reports only if an administrator approves their request, and telemetry archives retain immutable GDPR audit logs for 365 days"?'

    const requirements = [
      {
        id: 'req-long-1',
        title: 'Users can download analytics reports only if an administrator approves their request',
      },
      {
        id: 'req-missing-2',
        title: 'Missing information: Payment provider',
      },
    ]

    const questions = [
      {
        id: 'question-1',
        question: longQuestion,
        priority: 'blocking',
        related_requirement_id: 'req-long-1',
        reason: 'Conditional access and compliance retention must be verified before scope confirmation.',
        expected_clarification: 'Approved admin workflow and retention period.',
        needs_human_review: true,
      },
      {
        id: 'question-2',
        question: 'Which payment provider should process checkout transactions?',
        priority: 'important',
        related_requirement_id: 'req-missing-2',
        reason: 'Payment integration cannot proceed until a provider is chosen.',
        expected_clarification: 'Named payment gateway.',
        needs_human_review: true,
      },
    ]

    render(<ClarificationQuestions questions={questions} requirements={requirements} />)

    expect(screen.getByText(longQuestion)).toBeTruthy()
    expect(screen.getByText('Blocking', { selector: '.badge' })).toBeTruthy()
    expect(screen.getByText('Important', { selector: '.badge' })).toBeTruthy()
    expect(
      screen.getByText('Related requirement: Users can download analytics reports only if an administrator approves their request'),
    ).toBeTruthy()

    const user = userEvent.setup()
    await user.click(screen.getByRole('button', { name: 'Blocking' }))
    expect(screen.getByText(longQuestion)).toBeTruthy()
    expect(screen.queryByText('Which payment provider should process checkout transactions?')).toBeNull()
  })
})
