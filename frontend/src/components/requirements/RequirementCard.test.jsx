import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import RequirementCard from './RequirementCard.jsx'

describe('RequirementCard quality-area display', () => {
  it('shows a mapped non-functional quality area without replacing the requirement category', () => {
    render(<RequirementCard requirement={{
      id: 'security-1', title: 'Encrypt stored data', description: 'Stored data must be encrypted.',
      category: 'non_functional', non_functional_attribute: 'security_privacy',
      status: 'confirmed', verification_outcome: 'supported', evidence_quote: 'Stored data must be encrypted.',
      evidence_match_type: 'exact', needs_human_review: false,
    }} />)

    expect(screen.getByText('Security / privacy')).toBeTruthy()
    expect(screen.getByText('Confirmed')).toBeTruthy()
    expect(screen.getByText('Supported')).toBeTruthy()
  })
})
