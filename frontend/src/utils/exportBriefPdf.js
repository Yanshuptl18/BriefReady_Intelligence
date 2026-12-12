import { BRIEF_FIELDS } from './formatBrief.js'
import { formatReviewSummaryLine } from './requirementReview.js'

export async function exportBriefPdf(brief, { domain = '', executionMode = '', reviewSummary = null, date = new Date() } = {}) {
  const { jsPDF } = await import('jspdf')
  const doc = new jsPDF({ orientation: 'portrait', unit: 'mm', format: 'a4', compress: true })
  const pageWidth = doc.internal.pageSize.getWidth()
  const pageHeight = doc.internal.pageSize.getHeight()
  const margin = 18
  const contentWidth = pageWidth - margin * 2
  const footerY = pageHeight - 12
  let y = 0

  function newPage(first = false) {
    if (!first) doc.addPage()
    doc.setFillColor(24, 66, 52)
    doc.rect(0, 0, pageWidth, first ? 38 : 18, 'F')
    doc.setTextColor(255, 255, 255)
    doc.setFont('helvetica', 'bold')
    doc.setFontSize(first ? 11 : 9)
    doc.text('BRIEFREADY INTELLIGENCE', margin, 11)
    if (first) {
      doc.setFontSize(20)
      doc.text('Project brief', margin, 22)
      doc.setFont('helvetica', 'normal')
      doc.setFontSize(9)
      doc.text('Human-reviewed draft', margin, 27.5)
      const metadata = [domain, executionModeLabel(executionMode), date.toLocaleDateString()].filter(Boolean).join('  |  ')
      doc.text(pdfText(metadata), margin, 33)
      y = 50
    } else {
      y = 27
    }
    doc.setTextColor(42, 58, 50)
    doc.setFont('helvetica', 'normal')
    doc.setFontSize(10)
  }

  newPage(true)
  const reviewLine = formatReviewSummaryLine(reviewSummary)
  if (reviewLine) {
    doc.setFont('helvetica', 'italic')
    doc.setFontSize(9)
    doc.setTextColor(72, 102, 86)
    const reviewLines = doc.splitTextToSize(pdfText(reviewLine), contentWidth)
    doc.text(reviewLines, margin, y - 4, { maxWidth: contentWidth })
    doc.setFont('helvetica', 'normal')
    doc.setFontSize(10)
    doc.setTextColor(42, 58, 50)
    y += Math.max(5, reviewLines.length * 4.5)
  }
  for (const field of BRIEF_FIELDS) {
    const title = field.label.toUpperCase()
    const body = pdfText(String(brief?.[field.key] || 'To be confirmed.'))
    const lines = body.split(/\r?\n/).flatMap((line) => doc.splitTextToSize(line || ' ', contentWidth - 8))
    const drawSectionHeading = () => {
      doc.setFillColor(239, 245, 241)
      doc.roundedRect(margin, y, contentWidth, 8, 1.5, 1.5, 'F')
      doc.setTextColor(43, 105, 78)
      doc.setFont('helvetica', 'bold')
      doc.setFontSize(8.5)
      doc.text(title, margin + 4, y + 5.4)
      y += 12.5
      doc.setTextColor(48, 62, 54)
      doc.setFont('helvetica', 'normal')
      doc.setFontSize(10)
    }
    if (y + 24 > footerY) newPage()
    drawSectionHeading()
    for (const line of lines) {
      if (y + 6 > footerY) {
        newPage()
        drawSectionHeading()
      }
      const isListItem = /^\s*[-*]\s/.test(line)
      doc.text(line, margin + (isListItem ? 2 : 3), y, { maxWidth: contentWidth - 6 })
      y += 5.2
    }
    y += 4.5
  }

  const pages = doc.getNumberOfPages()
  for (let page = 1; page <= pages; page += 1) {
    doc.setPage(page)
    doc.setDrawColor(224, 232, 227)
    doc.line(margin, footerY - 3, pageWidth - margin, footerY - 3)
    doc.setFont('helvetica', 'normal')
    doc.setFontSize(8)
    doc.setTextColor(115, 128, 120)
    doc.text('Clarity before commitment. Evidence before assumptions.', margin, footerY + 2)
    doc.text(`Page ${page} of ${pages}`, pageWidth - margin, footerY + 2, { align: 'right' })
  }

  const fileDate = [date.getFullYear(), String(date.getMonth() + 1).padStart(2, '0'), String(date.getDate()).padStart(2, '0')].join('-')
  const filename = `briefready-project-brief-${fileDate}.pdf`
  doc.save(filename)
  return filename
}

export function pdfText(value) {
  const text = value
    .replace(/[₹]/g, 'INR ')
    .replace(/[€]/g, 'EUR ')
    .replace(/[£]/g, 'GBP ')
    .replace(/[¥]/g, 'JPY ')
    .replace(/[₩]/g, 'KRW ')
    .replace(/[₽]/g, 'RUB ')
    .replace(/[“”]/g, '"')
    .replace(/[‘’]/g, "'")
    .replace(/[–—]/g, '-')
    .replace(/…/g, '...')
    .replace(/[•▪◦]/g, '-')
  const asciiFriendly = text.normalize('NFKD').replace(/\p{M}/gu, '')
  return asciiFriendly.replace(/[\u0100-\uFFFF\u{10000}-\u{10FFFF}]+/gu, '[Unicode text omitted from PDF; copy from the editable brief]')
}

function executionModeLabel(mode) {
  return ({ ai: 'AI-assisted', fallback: 'Local fallback', demo: 'Demonstration data' })[mode] || ''
}
