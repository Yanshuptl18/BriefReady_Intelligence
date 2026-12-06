import { describe, expect, it } from 'vitest'
import {
  applyReviewsToBrief,
  formatReviewSummaryLine,
  getReviewedRequirement,
  summarizeReviews,
} from './requirementReview'

const sampleRequirements = [
  {
    id: 'obj-1',
    title: 'Clinic appointment portal',
    description: 'Build an online booking portal for clinic patients.',
    category: 'project_objective',
    status: 'confirmed',
    verification_outcome: 'supported',
    evidence_quote: 'need an online booking portal for our clinic patients',
  },
  {
    id: 'fr-1',
    title: 'Patient appointment booking',
    description: 'Patients can book clinic appointments online.',
    category: 'functional',
    status: 'confirmed',
    verification_outcome: 'supported',
    evidence_quote: 'Patients should book appointments online',
  },
  {
    id: 'nfr-1',
    title: 'Fast response times',
    description: 'Site should feel fast on mobile devices.',
    category: 'non_functional',
    status: 'unclear',
    verification_outcome: 'unsupported',
    evidence_quote: 'fast on mobile',
  },
  {
    id: 'fr-2',
    title: 'Doctor blog',
    description: 'Publish weekly articles written by doctors.',
    category: 'functional',
    status: 'confirmed',
    verification_outcome: 'supported',
    evidence_quote: 'weekly blog articles',
  },
]

const sampleDeliverables = [
  { title: 'Patient appointment booking module', related_requirement_ids: ['fr-1'] },
  { title: 'Doctor blog publishing section', related_requirement_ids: ['fr-2'] },
]

const sampleBaseBrief = {
  project_overview: 'Clinic portal overview.',
  objectives: 'OBJ-01 — Build an online booking portal for clinic patients.',
  scope_summary: 'Booking portal.',
  functional_requirements: 'FR-01 — Patients can book clinic appointments online.',
  non_functional_requirements: 'Unclear quality expectations (To be confirmed)\n- Fast response times: To be confirmed.',
  technical_considerations: 'To be confirmed.',
  deliverables: '- Patient appointment booking module\n- Doctor blog publishing section',
  timeline: 'To be confirmed.',
  budget: 'To be confirmed.',
  assumptions: 'No client-approved assumptions were identified.',
  open_questions: '- Which calendar system should be connected?',
}

describe('requirementReview utilities', () => {
  it('preserves immutable original wording when unchanged and detects edits', () => {
    const unchanged = getReviewedRequirement(sampleRequirements[1], undefined)
    expect(unchanged.hasReview).toBe(false)
    expect(unchanged.edited).toBe(false)
    expect(unchanged.title).toBe('Patient appointment booking')

    const edited = getReviewedRequirement(sampleRequirements[1], {
      decision: 'accepted',
      title: 'Verified appointment booking',
      description: 'Patients can book and reschedule clinic appointments online.',
    })
    expect(edited.hasReview).toBe(true)
    expect(edited.edited).toBe(true)
    expect(edited.decision).toBe('accepted')
    expect(edited.title).toBe('Verified appointment booking')
  })

  it('summarizes accepted, edited, clarification, and rejected actions', () => {
    const reviews = {
      'obj-1': { decision: 'accepted' },
      'fr-1': { decision: 'accepted', description: 'Updated booking description.' },
      'nfr-1': { decision: 'clarification' },
      'fr-2': { decision: 'rejected' },
    }
    const summary = summarizeReviews(sampleRequirements, reviews)
    expect(summary).toEqual({
      total: 4,
      reviewedCount: 4,
      accepted: 2,
      clarification: 1,
      rejected: 1,
      edited: 1,
    })
    expect(formatReviewSummaryLine(summary)).toBe(
      'Reviewer actions: 4 of 4 reviewed (2 accepted, 1 edited, 1 clarification needed, 1 rejected)',
    )
  })

  it('reflects accepted, edited, clarification, and rejected reviews in the brief without mutating source objects', () => {
    const originalCopy = structuredClone(sampleRequirements)
    const reviews = {
      'obj-1': { decision: 'accepted' },
      'fr-1': {
        decision: 'accepted',
        title: 'Online appointment scheduling',
        description: 'Patients can book and reschedule 30-minute clinic visits online.',
      },
      'nfr-1': { decision: 'clarification' },
      'fr-2': { decision: 'rejected' },
    }

    const updated = applyReviewsToBrief(
      sampleBaseBrief,
      sampleRequirements,
      sampleDeliverables,
      [],
      reviews,
    )

    expect(updated.functional_requirements).toContain(
      'FR-01 — Patients can book and reschedule 30-minute clinic visits online.',
    )
    expect(updated.deliverables).toContain('- Online appointment scheduling')
    expect(updated.deliverables).not.toContain('Doctor blog publishing section')
    expect(updated.assumptions).toContain('Excluded by user review')
    expect(updated.assumptions).toContain('- Doctor blog (marked out of scope by reviewer)')
    expect(updated.open_questions).toContain('Marked for clarification during review')
    expect(updated.open_questions).toContain('Clarify "Fast response times"')
    expect(sampleRequirements).toEqual(originalCopy)
  })

  it('syncs accepted, edited, and rejected user role requirements into user_roles_responsibilities', () => {
    const roleReqs = [
      {
        id: 'role-1',
        title: 'User Role: visitors',
        description: 'Visitors without login',
        category: 'user_role',
        status: 'confirmed',
        verification_outcome: 'supported',
      },
      {
        id: 'role-2',
        title: 'User Role: approved members',
        description: 'Approved members can view appointment records.',
        category: 'user_role',
        status: 'confirmed',
        verification_outcome: 'supported',
      },
    ]
    const updated = applyReviewsToBrief(
      { ...sampleBaseBrief, user_roles_responsibilities: '- visitors\n- approved members' },
      roleReqs,
      [],
      [],
      {
        'role-1': { decision: 'rejected' },
        'role-2': { decision: 'accepted', description: 'Approved clinic members can manage appointments.' },
      },
    )

    expect(updated.user_roles_responsibilities).toContain('Approved clinic members can manage appointments.')
    expect(updated.user_roles_responsibilities).not.toContain('Visitors without login')
  })
})
