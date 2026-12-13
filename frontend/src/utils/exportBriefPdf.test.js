import { beforeEach, describe, expect, it, vi } from 'vitest'
import { exportBriefPdf, pdfText } from './exportBriefPdf.js'
import { analysisResponse } from '../testFixtures/analysisResponse.js'

const calls = []
class FakePdf {
  constructor() {
    this.internal = { pageSize: { getWidth: () => 210, getHeight: () => 297 } }
    this.page = 1
    this.pages = 1
    calls.length = 0
  }
  setProperties(...args) { calls.push(['properties', ...args]) }
  setLineWidth(...args) { calls.push(['lineWidth', ...args]) }
  setFillColor(...args) { calls.push(['fill', ...args]) }
  rect(...args) { calls.push(['rect', ...args]) }
  setTextColor(...args) { calls.push(['color', ...args]) }
  setFont(...args) { calls.push(['font', ...args]) }
  setFontSize(...args) { calls.push(['size', ...args]) }
  text(...args) { calls.push(['text', ...args, this.page]) }
  splitTextToSize(text) {
    return String(text)
      .split(/\s+/)
      .reduce((lines, word) => {
        const last = lines.at(-1)
        if (last && `${last} ${word}`.length < 70) lines[lines.length - 1] += ` ${word}`
        else lines.push(word)
        return lines
      }, [])
  }
  addPage() { this.pages += 1; this.page = this.pages }
  roundedRect(...args) { calls.push(['roundedRect', ...args]) }
  getNumberOfPages() { return this.pages }
  setPage(page) { this.page = page }
  setDrawColor(...args) { calls.push(['drawColor', ...args]) }
  line(...args) { calls.push(['line', ...args]) }
  save(filename) { calls.push(['save', filename]) }
}

vi.mock('jspdf', () => ({ jsPDF: FakePdf }))

function textCalls() {
  return calls.filter(([kind]) => kind === 'text').map(([, text]) => String(text))
}

describe('client-side PDF export', () => {
  beforeEach(() => calls.splice(0))

  it('creates a paginated PDF with all brief fields, metadata, branding, and a safe filename', async () => {
    const brief = { ...analysisResponse.project_brief, project_overview: 'A long overview. '.repeat(250) }
    const filename = await exportBriefPdf(brief, {
      domain: 'Web Development',
      executionMode: 'fallback',
      date: new Date('2026-12-05T12:00:00Z'),
    })

    expect(filename).toBe('briefready-project-brief-2026-12-05.pdf')
    const texts = textCalls()
    expect(texts).toContain('BRIEFREADY INTELLIGENCE')
    expect(texts.some((text) => text.includes('Local fallback'))).toBe(true)
    expect(texts).toContain('PROJECT OVERVIEW')
    expect(texts).toContain('OPEN QUESTIONS')
    expect(calls.some(([kind, saved]) => kind === 'save' && saved === 'briefready-project-brief-2026-12-05.pdf')).toBe(true)
    expect(calls.filter(([kind]) => kind === 'line').length).toBeGreaterThan(1)
    expect(texts.some((text) => /Page \d+ of \d+/.test(text))).toBe(true)
    expect(calls.some((call) => call[0] === 'text' && call[1] === 'PROJECT OVERVIEW' && call[4] === 1)).toBe(true)
    expect(calls.filter(([kind, text]) => kind === 'text' && text === 'PROJECT OVERVIEW').length).toBeGreaterThan(1)
    expect(texts.some((text) => text.includes('(continued)'))).toBe(true)
  })

  it('includes KPI counts, requirements with evidence, grouped questions, deliverables status, and manual edit tags', async () => {
    const requirements = [
      {
        id: 'req-confirmed',
        title: 'Product catalog',
        description: 'Customers can browse products.',
        category: 'functional',
        status: 'confirmed',
        verification_outcome: 'supported',
        evidence_quote: 'Customers can browse products.',
        evidence_match_type: 'exact',
        confidence: 0.92,
        needs_human_review: false,
      },
      {
        id: 'req-conflict',
        title: 'Restricted admin panel',
        description: 'Public access conflicts with admin restriction.',
        category: 'constraint',
        status: 'unclear',
        verification_outcome: 'contradicted',
        evidence_quote: 'Only admins may view reports.',
        evidence_match_type: 'exact',
        needs_human_review: true,
      },
    ]
    const questions = [
      {
        id: 'q-minor',
        question: 'Preferred accent theme?',
        priority: 'minor',
        reason: 'Visual styling detail.',
        related_requirement_id: 'req-confirmed',
      },
      {
        id: 'q-block',
        question: 'Resolve public vs admin report visibility.',
        priority: 'blocking',
        reason: 'Access control rules conflict directly.',
        expected_clarification: 'Confirm role-based permissions.',
        related_requirement_id: 'req-conflict',
      },
    ]
    const deliverables = [
      { id: 'del-1', title: 'Storefront catalog module', description: 'Browse & filter', priority: 'important', needs_confirmation: false, related_requirement_ids: ['req-confirmed'] },
      { id: 'del-2', title: 'Role access policy sign-off', priority: 'blocking', needs_confirmation: true, related_requirement_ids: ['req-conflict'] },
    ]

    await exportBriefPdf(
      { ...analysisResponse.project_brief, timeline: 'Launch Q3 2027', budget: '$8,000 approved' },
      {
        domain: 'Web Development',
        executionMode: 'ai',
        verificationMode: 'semantic',
        requirements,
        clarificationQuestions: questions,
        deliverables,
        completedIds: ['del-1'],
        requirementReviews: {
          'req-confirmed': { decision: 'accepted', title: 'Edited catalog title', description: 'Edited catalog description.' },
        },
        reviewSummary: { total: 2, reviewedCount: 1, accepted: 1, edited: 1, clarification: 0, rejected: 0 },
        hasManualBriefEdits: true,
        manualEditedFields: ['timeline'],
        date: new Date('2026-12-05T12:00:00Z'),
      },
    )

    const texts = textCalls()
    expect(texts.some((t) => t.includes('AI-assisted'))).toBe(true)
    expect(texts.some((t) => t.includes('Reviewed scoping draft'))).toBe(true)
    expect(texts).toContain('TOTAL REQUIREMENTS')
    expect(texts).toContain('NEEDS REVIEW')
    expect(texts).toContain('REQUIREMENT & EVIDENCE REGISTER')
    expect(texts.some((t) => t.includes('Edited catalog title'))).toBe(true)
    expect(texts.some((t) => t.includes('Original extracted wording: Product catalog'))).toBe(true)
    expect(texts.some((t) => t.includes('CONFLICTING EVIDENCE'))).toBe(true)
    expect(texts.some((t) => t.includes('Only admins may view reports.'))).toBe(true)
    expect(texts.some((t) => t.includes('[Edited]'))).toBe(true)
    expect(texts).toContain('CLARIFICATION QUESTIONS')
    // Blocking question appears before minor question
    const blockingIndex = texts.findIndex((t) => t.includes('[BLOCKING] Resolve public vs admin'))
    const minorIndex = texts.findIndex((t) => t.includes('[MINOR] Preferred accent theme'))
    expect(blockingIndex).toBeGreaterThan(-1)
    expect(minorIndex).toBeGreaterThan(blockingIndex)
    expect(texts.some((t) => t.includes('Related requirement: Restricted admin panel'))).toBe(true)
    expect(texts).toContain('DELIVERABLES CHECKLIST')
    expect(texts.some((t) => t.includes('1 of 2 completed (50%)'))).toBe(true)
    expect(texts.some((t) => t.includes('[DONE] Storefront catalog module'))).toBe(true)
    expect(texts.some((t) => t.includes('[OPEN] Role access policy sign-off'))).toBe(true)
  })

  it('uses honest Draft and Demonstration sample status labels instead of hardcoding Human-reviewed draft', async () => {
    await exportBriefPdf(analysisResponse.project_brief, {
      domain: 'Mobile Applications',
      executionMode: 'fallback',
      requirements: analysisResponse.requirements,
      reviewSummary: { total: 2, reviewedCount: 0, accepted: 0, edited: 0, clarification: 0, rejected: 0 },
      hasManualBriefEdits: false,
      date: new Date('2026-12-05T12:00:00Z'),
    })
    let texts = textCalls()
    expect(texts.some((t) => t.includes('Draft (awaiting human review)'))).toBe(true)
    expect(texts.some((t) => t.includes('Human-reviewed draft'))).toBe(false)

    calls.splice(0)
    await exportBriefPdf(analysisResponse.project_brief, {
      domain: 'Web Development',
      executionMode: 'demo',
      isPreviewSession: true,
      requirements: [],
      clarificationQuestions: [],
      deliverables: [],
      date: new Date('2026-12-05T12:00:00Z'),
    })
    texts = textCalls()
    expect(texts.some((t) => t.includes('Demonstration sample'))).toBe(true)
    expect(texts.some((t) => t.includes('Demonstration data'))).toBe(true)
    expect(texts.some((t) => t.includes('Human-reviewed draft'))).toBe(false)
  })

  it('marks unsupported Unicode visibly instead of silently turning it into question marks', () => {
    const result = pdfText('नमस्ते 中文 café 😀 ₹ → ✓')
    expect(result).toContain('[Unicode text omitted from PDF; copy from the editable brief]')
    expect(result).toContain('cafe')
    expect(result).toContain('INR')
    expect(result).toContain('->')
    expect(result).toContain('[x]')
    expect(result).not.toContain('?')
  })

  it('preserves common currency amounts with readable currency codes', () => {
    expect(pdfText('₹500 €20 £10 ¥300 ₩400 ₽50')).toBe('INR 500 EUR 20 GBP 10 JPY 300 KRW 400 RUB 50')
  })

  it('respects explicit empty completedIds even when deliverable objects carry completed: true', async () => {
    await exportBriefPdf(analysisResponse.project_brief, {
      domain: 'AI / Data Science',
      executionMode: 'demo',
      isPreviewSession: true,
      deliverables: [
        { id: 'del-1', title: 'Document ingestion spec', completed: true, priority: 'important' },
        { id: 'del-2', title: 'RBAC policy sign-off', completed: false, priority: 'blocking' },
      ],
      completedIds: [],
      date: new Date('2026-12-13T12:00:00Z'),
    })
    const texts = textCalls()
    expect(texts.some((t) => t.includes('0 of 2 completed (0%)'))).toBe(true)
    expect(texts.some((t) => t.includes('[OPEN] Document ingestion spec'))).toBe(true)
    expect(texts.some((t) => t.includes('[DONE] Document ingestion spec'))).toBe(false)
  })

  it('uses active brief project_overview in Executive Summary instead of stale analysisSummary boilerplate', async () => {
    await exportBriefPdf(
      {
        ...analysisResponse.project_brief,
        project_overview: 'Edited clinic booking portal scope with HIPAA audit trail.',
        objectives: 'Deliver encrypted patient scheduling and clinician calendar sync.',
      },
      {
        domain: 'Web Development',
        executionMode: 'ai',
        analysisSummary: 'AI-assisted candidate extraction completed. Objective: Legacy unedited store website.',
        date: new Date('2026-12-13T12:00:00Z'),
      },
    )
    const texts = textCalls()
    expect(texts.some((t) => t.includes('Edited clinic booking portal scope with HIPAA audit trail.'))).toBe(true)
    expect(texts.some((t) => t.includes('Legacy unedited store website'))).toBe(false)
  })
})
