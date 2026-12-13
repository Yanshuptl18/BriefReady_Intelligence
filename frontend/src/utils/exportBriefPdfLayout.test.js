import { beforeEach, describe, expect, it, vi } from 'vitest'
import { DEMO_ANALYSIS_RESPONSE } from '../data/demoData.js'
import { analysisResponse } from '../testFixtures/analysisResponse.js'

const captured = {
  events: [],
  savedBytes: null,
}

vi.mock('jspdf', async () => {
  const actual = await vi.importActual('jspdf')
  const RealJsPdf = actual.jsPDF
  function InstrumentedJsPdf(...args) {
    const doc = new RealJsPdf(...args)
    const origText = doc.text.bind(doc)
    const origSave = doc.save.bind(doc)
    doc.text = (text, x, y, opts) => {
      const pageInfo = doc.internal.getCurrentPageInfo?.()
      const pageNumber = pageInfo ? pageInfo.pageNumber : 1
      const fontSize = doc.getFontSize()
      const lines = Array.isArray(text) ? text : [String(text)]
      lines.forEach((line, idx) => {
        if (typeof line !== 'string') return
        const width = doc.getTextWidth(line)
        captured.events.push({
          page: pageNumber,
          x,
          y: y + idx * (fontSize * 0.352778 * 1.2),
          fontSize,
          width,
          text: line,
          align: opts?.align || 'left',
        })
      })
      return origText(text, x, y, opts)
    }
    doc.save = () => {
      captured.savedBytes = Buffer.from(doc.output('arraybuffer'))
      return doc
    }
    return doc
  }
  return { ...actual, jsPDF: InstrumentedJsPdf }
})

const { exportBriefPdf } = await import('./exportBriefPdf.js')

async function captureRealPdfLayout(brief, options = {}) {
  captured.events.length = 0
  captured.savedBytes = null
  const filename = await exportBriefPdf(brief, options)
  return {
    filename,
    events: [...captured.events],
    savedBytes: captured.savedBytes,
  }
}

function assertNoOverlapsOrClippedText(events, label = 'PDF') {
  const pageFooterLineY = 297 - 13 - 3 // 281mm
  const bodyEvents = events.filter((e) => e.y >= 20 && e.y < 282)

  for (const ev of bodyEvents) {
    expect(ev.y, `${label}: text "${ev.text}" below footer boundary`).toBeLessThanOrEqual(pageFooterLineY - 2)
    if (ev.align === 'left') {
      expect(ev.x, `${label}: x too small for "${ev.text}"`).toBeGreaterThanOrEqual(15.5)
      expect(ev.x + ev.width, `${label}: text overflows right margin: "${ev.text}"`).toBeLessThanOrEqual(195.5)
    }
  }

  const byPage = new Map()
  for (const ev of bodyEvents.filter((e) => e.align === 'left')) {
    if (!byPage.has(ev.page)) byPage.set(ev.page, [])
    byPage.get(ev.page).push(ev)
  }

  for (const [page, list] of byPage.entries()) {
    for (let i = 0; i < list.length; i += 1) {
      for (let j = i + 1; j < list.length; j += 1) {
        const a = list[i]
        const b = list[j]
        const xOverlaps = a.x < b.x + b.width + 1 && b.x < a.x + a.width + 1
        const yDiff = Math.abs(a.y - b.y)
        if (xOverlaps && yDiff < 2.2) {
          throw new Error(
            `${label} page ${page}: overlapping text detected ("${a.text}" @ y=${a.y.toFixed(2)} vs "${b.text}" @ y=${b.y.toFixed(2)})`,
          )
        }
      }
    }
  }
}

describe('Real jsPDF layout, wrapping, spacing, and content isolation regressions', () => {
  beforeEach(() => {
    captured.events.length = 0
    captured.savedBytes = null
  })

  it('renders short and long Executive Summaries with multiple paragraphs and long unbroken words without vertical overlap', async () => {
    const shortRun = await captureRealPdfLayout(
      {
        ...analysisResponse.project_brief,
        project_overview: 'Short bakery storefront summary.',
        objectives: 'Publish hours and menu items online.',
        timeline: '3 weeks',
        budget: '$3,500',
      },
      { domain: 'Web Development', executionMode: 'fallback', date: new Date('2026-12-13T12:00:00Z') },
    )
    assertNoOverlapsOrClippedText(shortRun.events, 'Short Executive Summary')
    expect(shortRun.events.some((e) => e.text.includes('Short bakery storefront summary.'))).toBe(true)

    const longOverview = [
      'Build a multi-tenant compliance workflow spanning encrypted ingestion, clause attribution, CRM webhook dispatch, and deterministic verification reports.',
      'Second paragraph: ensure external links like https://compliance-gateway.internal.example.org/api/v2/contracts/obligations/audit-trail-verification wrap cleanly without horizontal clipping or overlapping Primary objective lines.',
    ].join('\n\n')
    const longObjectives = 'Primary target: deliver zero-training-retention extraction under 2.5 seconds per PDF with verifiable citation offsets across multi-page regulatory agreements.'

    const longRun = await captureRealPdfLayout(
      {
        ...analysisResponse.project_brief,
        project_overview: longOverview,
        objectives: longObjectives,
        timeline: 'Target Phase 1 pilot by March 31, 2027',
        budget: '$45,000 fixed cap',
      },
      {
        domain: 'AI / Data Science',
        executionMode: 'ai',
        analysisSummary: 'AI-assisted candidate extraction completed. Objective: Legacy duplicated boilerplate.',
        requirements: DEMO_ANALYSIS_RESPONSE.requirements,
        date: new Date('2026-12-13T12:00:00Z'),
      },
    )

    assertNoOverlapsOrClippedText(longRun.events, 'Long Executive Summary')
    const allJoined = longRun.events.map((e) => e.text).join(' ')
    expect(allJoined).toContain('Build a multi-tenant compliance workflow')
    expect(allJoined).toContain('Primary target: deliver zero-training-retention extraction')
    expect(allJoined).not.toContain('Legacy duplicated boilerplate')

    const execStartIdx = longRun.events.findIndex((e) => e.text === 'EXECUTIVE SUMMARY')
    const projectOverviewIdx = longRun.events.findIndex((e) => e.text === 'PROJECT OVERVIEW')
    expect(execStartIdx).toBeGreaterThan(-1)
    expect(projectOverviewIdx).toBeGreaterThan(execStartIdx)
    const execSlice = longRun.events.slice(execStartIdx + 1, projectOverviewIdx)
    for (let k = 1; k < execSlice.length; k += 1) {
      expect(execSlice[k].y - execSlice[k - 1].y).toBeGreaterThanOrEqual(2.4)
    }
  })

  it('renders 5+ and 12+ deliverables with compact rows, accurate progress percentage, and clean pagination', async () => {
    const manyDeliverables = Array.from({ length: 12 }, (_, idx) => ({
      id: `del-${idx + 1}`,
      title: `Deliverable ${idx + 1}: Encrypted service module and integration contract verification`,
      description: `Verify end-to-end compliance milestone ${idx + 1} with deterministic regression checks.`,
      completed: idx < 3,
      priority: idx % 3 === 0 ? 'blocking' : idx % 3 === 1 ? 'important' : 'minor',
      needs_confirmation: idx % 2 === 0,
      related_requirement_ids: [`req-${(idx % 4) + 1}`],
    }))
    const reqs = Array.from({ length: 18 }, (_, idx) => ({
      id: `req-${idx + 1}`,
      title: `Requirement ${idx + 1}`,
      description: `Detailed requirement specification ${idx + 1} with explicit acceptance rules and security controls.`,
      category: ['functional', 'non_functional', 'integration', 'constraint'][idx % 4],
      status: idx % 4 === 0 ? 'unclear' : 'confirmed',
      verification_outcome: idx % 4 === 0 ? 'partially_supported' : 'supported',
      evidence_quote: `Client explicitly asked for capability ${idx + 1} in the incoming scoping message.`,
      verification_explanation: 'Matched against source request sentence.',
      confidence: 0.91,
      needs_human_review: idx % 4 === 0,
    }))
    const questions = Array.from({ length: 8 }, (_, idx) => ({
      id: `q-${idx + 1}`,
      question: `What measurable threshold and owner sign-off govern milestone ${idx + 1}?`,
      priority: idx < 3 ? 'blocking' : idx < 6 ? 'important' : 'minor',
      reason: `Required before starting sprint ${idx + 1}.`,
      expected_clarification: 'Numeric SLA or role matrix.',
      related_requirement_id: `req-${(idx % 4) + 1}`,
    }))

    const richRun = await captureRealPdfLayout(
      {
        ...analysisResponse.project_brief,
        project_overview: 'Comprehensive 18-requirement platform scope with multi-page deliverables checklist.',
      },
      {
        domain: 'AI / Data Science',
        executionMode: 'ai',
        requirements: reqs,
        clarificationQuestions: questions,
        deliverables: manyDeliverables,
        completedIds: ['del-1', 'del-2', 'del-3'],
        date: new Date('2026-12-13T12:00:00Z'),
      },
    )

    assertNoOverlapsOrClippedText(richRun.events, '18 Reqs & 12 Deliverables Multi-Page')
    const joined = richRun.events.map((e) => e.text).join(' ')
    expect(joined).toContain('3 of 12 completed (25%)')
    expect(joined).toContain('[DONE] Deliverable 1:')
    expect(joined).toContain('[OPEN] Deliverable 4:')
    expect(joined).toContain('COMPLETED')
    expect(joined).toContain('OPEN')
    expect(joined).toContain('Requirement 18')
    expect(joined).toContain('Page 1 of ')

    const maxPage = Math.max(...richRun.events.map((e) => e.page))
    expect(maxPage).toBeGreaterThanOrEqual(4)
  })

  it('keeps Preview Demo PDF strictly isolated from Web Development clothing-store content', async () => {
    const demoRun = await captureRealPdfLayout(DEMO_ANALYSIS_RESPONSE.project_brief, {
      domain: 'AI / Data Science',
      executionMode: DEMO_ANALYSIS_RESPONSE.execution_mode,
      verificationMode: DEMO_ANALYSIS_RESPONSE.verification_mode,
      isPreviewSession: true,
      requirements: DEMO_ANALYSIS_RESPONSE.requirements,
      clarificationQuestions: DEMO_ANALYSIS_RESPONSE.clarification_questions,
      deliverables: DEMO_ANALYSIS_RESPONSE.deliverables,
      completedIds: ['demo-del-1'],
      date: new Date('2026-12-13T12:00:00Z'),
    })

    assertNoOverlapsOrClippedText(demoRun.events, 'Preview Demo PDF')
    const demoText = demoRun.events.map((e) => e.text).join(' ')
    expect(demoText).toContain('Demonstration sample')
    expect(demoText).toContain('Confirm PDF & Word ingestion formats with compliance team')
    expect(demoText).toContain('1 of 5 completed (20%)')
    expect(demoText).not.toContain('Product browsing')
    expect(demoText).not.toContain('Order placement')
    expect(demoText).not.toContain('clothing business')
  })
})
