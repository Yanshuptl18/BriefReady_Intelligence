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
  setFillColor(...args) { calls.push(['fill', ...args]) }
  rect(...args) { calls.push(['rect', ...args]) }
  setTextColor(...args) { calls.push(['color', ...args]) }
  setFont(...args) { calls.push(['font', ...args]) }
  setFontSize(...args) { calls.push(['size', ...args]) }
  text(...args) { calls.push(['text', ...args, this.page]) }
  splitTextToSize(text) { return String(text).split(/\s+/).reduce((lines, word) => { const last = lines.at(-1); if (last && `${last} ${word}`.length < 70) lines[lines.length - 1] += ` ${word}`; else lines.push(word); return lines }, []) }
  addPage() { this.pages += 1; this.page = this.pages }
  roundedRect(...args) { calls.push(['roundedRect', ...args]) }
  getNumberOfPages() { return this.pages }
  setPage(page) { this.page = page }
  setDrawColor(...args) { calls.push(['drawColor', ...args]) }
  line(...args) { calls.push(['line', ...args]) }
  save(filename) { calls.push(['save', filename]) }
}

vi.mock('jspdf', () => ({ jsPDF: FakePdf }))

describe('client-side PDF export', () => {
  beforeEach(() => calls.splice(0))

  it('creates a paginated PDF with all brief fields, metadata, branding, and a safe filename', async () => {
    const brief = { ...analysisResponse.project_brief, project_overview: 'A long overview. '.repeat(250) }
    const filename = await exportBriefPdf(brief, {
      domain: 'Web Development', executionMode: 'fallback', date: new Date('2026-12-05T12:00:00Z'),
    })

    expect(filename).toBe('briefready-project-brief-2026-12-05.pdf')
    expect(calls.some(([kind, text]) => kind === 'text' && text === 'BRIEFREADY INTELLIGENCE')).toBe(true)
    expect(calls.some(([kind, text]) => kind === 'text' && text.includes('Local fallback'))).toBe(true)
    expect(calls.some(([kind, text]) => kind === 'text' && text === 'PROJECT OVERVIEW')).toBe(true)
    expect(calls.some(([kind, text]) => kind === 'text' && text === 'OPEN QUESTIONS')).toBe(true)
    expect(calls.some(([kind, filename]) => kind === 'save' && filename === 'briefready-project-brief-2026-12-05.pdf')).toBe(true)
    expect(calls.filter(([kind]) => kind === 'line').length).toBeGreaterThan(1)
    expect(calls.some(([kind, text]) => kind === 'text' && /Page \d of \d/.test(text))).toBe(true)
    expect(calls.some((call) => call[0] === 'text' && call[1] === 'PROJECT OVERVIEW' && call[4] === 1)).toBe(true)
    expect(calls.filter(([kind, text]) => kind === 'text' && text === 'PROJECT OVERVIEW').length).toBeGreaterThan(1)
  })

  it('marks unsupported Unicode visibly instead of silently turning it into question marks', () => {
    const result = pdfText('नमस्ते 中文 café 😀 ₹')
    expect(result).toContain('[Unicode text omitted from PDF; copy from the editable brief]')
    expect(result).toContain('cafe')
    expect(result).toContain('INR')
    expect(result).not.toContain('?')
  })

  it('preserves common currency amounts with readable currency codes', () => {
    expect(pdfText('₹500 €20 £10 ¥300 ₩400 ₽50')).toBe('INR 500 EUR 20 GBP 10 JPY 300 KRW 400 RUB 50')
  })
})
