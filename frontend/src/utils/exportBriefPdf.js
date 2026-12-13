import { BRIEF_FIELDS } from './formatBrief.js'
import { formatReviewSummaryLine, getReviewedRequirement } from './requirementReview.js'

const COLORS = {
  bg: [247, 249, 248],
  white: [255, 255, 255],
  emerald: [22, 118, 94],
  emeraldDark: [16, 91, 73],
  emeraldSoft: [237, 246, 241],
  emeraldBorder: [205, 225, 213],
  ink: [31, 45, 41],
  inkSecondary: [54, 71, 63],
  muted: [79, 94, 87],
  border: [224, 232, 228],
  borderStrong: [201, 216, 207],
  confirmedInk: [27, 94, 67],
  confirmedBg: [235, 246, 239],
  unclearInk: [117, 82, 27],
  unclearBg: [252, 246, 232],
  dangerInk: [140, 55, 44],
  dangerBg: [252, 239, 238],
  missingInk: [70, 84, 77],
  missingBg: [241, 244, 242],
}

const CATEGORY_LABELS = {
  functional: 'Functional',
  non_functional: 'Non-functional',
  integration: 'Integration',
  constraint: 'Constraint',
  platform: 'Platform',
  project_objective: 'Objective',
  user_role: 'User role',
  unclear: 'Unclear scope',
  timeline: 'Timeline',
  budget: 'Budget',
  deliverable: 'Deliverable',
  dependency_assumption: 'Dependency / risk',
  missing_information: 'Missing info',
}

const STATUS_LABELS = {
  confirmed: 'Confirmed',
  unclear: 'Unclear',
  missing: 'Missing',
}

const OUTCOME_LABELS = {
  supported: 'Supported',
  partially_supported: 'Partially supported',
  contradicted: 'Contradicted',
  insufficient_evidence: 'Insufficient evidence',
}

const REVIEW_LABELS = {
  accepted: 'Accepted',
  clarification: 'Clarification needed',
  rejected: 'Rejected',
}

const QUALITY_LABELS = {
  performance_response_time: 'Performance / response time',
  security_privacy: 'Security / privacy',
  reliability_fault_tolerance: 'Reliability / fault tolerance',
  availability_uptime: 'Availability / uptime',
  scalability_capacity: 'Scalability / capacity',
  usability_ux: 'Usability / UX',
  accessibility: 'Accessibility',
  compatibility_interoperability: 'Compatibility / interoperability',
  maintainability_extensibility: 'Maintainability / extensibility',
  compliance_auditability: 'Compliance / auditability',
}

const PRIORITY_ORDER = ['blocking', 'important', 'minor']

export async function exportBriefPdf(
  brief,
  {
    domain = '',
    executionMode = '',
    verificationMode = '',
    analysisSummary = '',
    isPreviewSession = false,
    reviewSummary = null,
    requirements = [],
    clarificationQuestions = [],
    deliverables = [],
    completedIds = undefined,
    requirementReviews = {},
    hasManualBriefEdits = false,
    manualEditedFields = [],
    originalBrief = null,
    date = new Date(),
  } = {},
) {
  const { jsPDF } = await import('jspdf')
  const doc = new jsPDF({ orientation: 'portrait', unit: 'mm', format: 'a4', compress: true })
  const pageWidth = doc.internal.pageSize.getWidth()
  const pageHeight = doc.internal.pageSize.getHeight()
  const margin = 16
  const contentWidth = pageWidth - margin * 2
  const pageTopY = 23
  const footerY = pageHeight - 13
  const contentBottomY = footerY - 5
  let y = 0

  const modeText = executionModeLabel(executionMode) || 'Unspecified mode'
  const effectiveReviewedCount = reviewSummary?.reviewedCount || 0
  const isDemoDoc = isPreviewSession || executionMode === 'demo'
  const documentStatus = isDemoDoc
    ? 'Demonstration sample'
    : effectiveReviewedCount > 0 || hasManualBriefEdits
      ? 'Reviewed scoping draft'
      : 'Draft (awaiting human review)'
  const hasExplicitCompletedIds = completedIds !== undefined
  const completedSet = new Set(Array.isArray(completedIds) ? completedIds : [])
  const isDeliverableDone = (item) => (
    hasExplicitCompletedIds ? completedSet.has(item.id) : Boolean(item.completed)
  )
  const editedFieldSet = new Set(manualEditedFields || [])
  for (const { key } of BRIEF_FIELDS) {
    if (originalBrief && String(brief?.[key] ?? '') !== String(originalBrief?.[key] ?? '')) {
      editedFieldSet.add(key)
    }
  }

  let unicodeSubstituted = false
  function safeText(raw) {
    const converted = pdfText(String(raw ?? ''))
    if (converted.includes('[Unicode text omitted from PDF; copy from the editable brief]')) {
      unicodeSubstituted = true
    }
    return converted
  }

  function setPdfFont(style = 'normal', size = 9.5, color = COLORS.ink) {
    doc.setFont('helvetica', style)
    doc.setFontSize(size)
    doc.setTextColor(...color)
  }

  function lineHeightFor(size, factor = 1.38) {
    return Math.max(3.6, Math.round(size * 0.352778 * factor * 10) / 10)
  }

  function wrapText(text, maxWidth, style = 'normal', size = 9.5) {
    doc.setFont('helvetica', style)
    doc.setFontSize(size)
    const clean = safeText(text)
    const rawLines = clean.split(/\r?\n/)
    const out = []
    for (const line of rawLines) {
      if (!line.trim()) {
        out.push('')
      } else {
        const split = doc.splitTextToSize(line, Math.max(20, maxWidth))
        for (const piece of split) out.push(piece)
      }
    }
    return out.length ? out : ['']
  }

  function drawWrappedLines(lines, x, startY, { style = 'normal', size = 9.5, color = COLORS.ink, lineHeight = lineHeightFor(size), emptyGap = lineHeight * 0.55 } = {}) {
    setPdfFont(style, size, color)
    let cursor = startY
    for (const line of lines) {
      if (line === '') {
        cursor += emptyGap
      } else {
        doc.text(line, x, cursor)
        cursor += lineHeight
      }
    }
    return cursor
  }

  function measureLinesHeight(lines, lineHeight, emptyGap = lineHeight * 0.55) {
    return lines.reduce((sum, line) => sum + (line === '' ? emptyGap : lineHeight), 0)
  }

  function newPage(isFirst = false) {
    if (!isFirst) doc.addPage()
    doc.setFillColor(...COLORS.emeraldDark)
    doc.rect(0, 0, pageWidth, isFirst ? 26 : 14, 'F')
    doc.setTextColor(...COLORS.white)
    doc.setFont('helvetica', 'bold')
    doc.setFontSize(isFirst ? 10 : 8.5)
    doc.text('BRIEFREADY INTELLIGENCE', margin, isFirst ? 9.5 : 9)
    if (isFirst) {
      doc.setFontSize(17.5)
      doc.text('Project Scoping Brief', margin, 18.5)
      doc.setFont('helvetica', 'normal')
      doc.setFontSize(8.5)
      doc.text(safeText(documentStatus), pageWidth - margin, 18.5, { align: 'right' })
      y = 31
    } else {
      doc.setFont('helvetica', 'normal')
      doc.setFontSize(8)
      if (domain) {
        doc.text(safeText(`${domain}  |  ${modeText}`), pageWidth - margin, 9, { align: 'right' })
      }
      y = pageTopY
    }
    doc.setTextColor(...COLORS.ink)
    doc.setFont('helvetica', 'normal')
    doc.setFontSize(9.5)
  }

  function ensureSpace(requiredHeight, onBreak) {
    if (y + requiredHeight > contentBottomY) {
      newPage(false)
      if (onBreak) onBreak()
      return true
    }
    return false
  }

  function drawSectionBar(title, { continued = false, rightTag = '' } = {}) {
    doc.setFillColor(...COLORS.emeraldSoft)
    doc.setDrawColor(...COLORS.emeraldBorder)
    doc.setLineWidth?.(0.25)
    doc.roundedRect(margin, y, contentWidth, 7.5, 1.5, 1.5, 'FD')
    doc.setFillColor(...COLORS.emerald)
    doc.rect(margin, y, 2, 7.5, 'F')
    doc.setTextColor(...COLORS.emeraldDark)
    doc.setFont('helvetica', 'bold')
    doc.setFontSize(8.5)
    doc.text(safeText(title), margin + 4, y + 5.1)
    const metaRight = [rightTag, continued ? '(continued)' : ''].filter(Boolean).join('  ')
    if (metaRight) {
      doc.setFont('helvetica', 'normal')
      doc.setFontSize(7.8)
      doc.setTextColor(...COLORS.muted)
      doc.text(safeText(metaRight), pageWidth - margin - 3, y + 5, { align: 'right' })
    }
    y += 10.5
    doc.setTextColor(...COLORS.ink)
    doc.setFont('helvetica', 'normal')
    doc.setFontSize(9.5)
  }

  function drawMajorHeading(title, rightMeta = '', minFollowingSpace = 24) {
    ensureSpace(10 + minFollowingSpace)
    doc.setDrawColor(...COLORS.borderStrong)
    doc.setLineWidth?.(0.35)
    doc.line(margin, y, pageWidth - margin, y)
    y += 4.5
    doc.setFont('helvetica', 'bold')
    doc.setFontSize(11.5)
    doc.setTextColor(...COLORS.emeraldDark)
    doc.text(safeText(title), margin, y)
    if (rightMeta) {
      doc.setFont('helvetica', 'normal')
      doc.setFontSize(8.5)
      doc.setTextColor(...COLORS.muted)
      doc.text(safeText(rightMeta), pageWidth - margin, y, { align: 'right' })
    }
    y += 5.5
    doc.setTextColor(...COLORS.ink)
    doc.setFont('helvetica', 'normal')
    doc.setFontSize(9.5)
  }

  doc.setProperties?.({
    title: 'BriefReady Intelligence — Project Scoping Brief',
    subject: domain ? `${domain} project brief` : 'Evidence-linked project brief',
    creator: 'BriefReady Intelligence',
  })

  // Page 1 Header & Document Metadata Card
  newPage(true)

  const reviewLine = formatReviewSummaryLine(reviewSummary)
  const metaParts = [
    domain ? `Domain: ${domain}` : '',
    `Mode: ${modeText}`,
    verificationMode ? `Verification: ${verificationMode}` : '',
    `Generated: ${date.toISOString().slice(0, 10)}`,
  ].filter(Boolean)
  const metaText = safeText(metaParts.join('  |  '))
  const metaLh = lineHeightFor(8.3, 1.38)
  const metaLines = wrapText(metaText, contentWidth - 8, 'bold', 8.3)
  const statusLineText = safeText(`Status: ${documentStatus}${reviewLine ? `  |  ${reviewLine}` : ''}`)
  const statusLines = wrapText(statusLineText, contentWidth - 8, 'normal', 8.3)
  const metaCardHeight = 5.5 + measureLinesHeight(metaLines, metaLh) + measureLinesHeight(statusLines, metaLh) + 1.5

  doc.setFillColor(...COLORS.bg)
  doc.setDrawColor(...COLORS.border)
  doc.setLineWidth?.(0.25)
  doc.roundedRect(margin, y, contentWidth, metaCardHeight, 1.5, 1.5, 'FD')
  let metaY = y + 5
  metaY = drawWrappedLines(metaLines, margin + 4, metaY, { style: 'bold', size: 8.3, color: COLORS.inkSecondary, lineHeight: metaLh })
  drawWrappedLines(statusLines, margin + 4, metaY, { style: 'normal', size: 8.3, color: COLORS.muted, lineHeight: metaLh })
  y += metaCardHeight + 4

  if (executionMode === 'fallback' || isDemoDoc) {
    const noticeMsg = isDemoDoc
      ? 'Demonstration sample: Pre-authored illustrative dataset, not generated from a submitted client request.'
      : 'Local fallback analysis: Deterministic pattern extraction and checks were used without remote LLM inference.'
    const noticeLh = lineHeightFor(8.2, 1.38)
    const noticeLines = wrapText(noticeMsg, contentWidth - 8, 'normal', 8.2)
    const noticeH = 4.5 + measureLinesHeight(noticeLines, noticeLh) + 1.2
    doc.setFillColor(...(isDemoDoc ? COLORS.missingBg : COLORS.unclearBg))
    doc.setDrawColor(...(isDemoDoc ? COLORS.borderStrong : [234, 219, 185]))
    doc.roundedRect(margin, y, contentWidth, noticeH, 1.2, 1.2, 'FD')
    drawWrappedLines(noticeLines, margin + 4, y + 4.4, {
      style: 'normal',
      size: 8.2,
      color: isDemoDoc ? COLORS.missingInk : COLORS.unclearInk,
      lineHeight: noticeLh,
    })
    y += noticeH + 4.5
  }

  // Analysis Overview KPI Cards (when requirements or questions are present)
  if (requirements.length > 0 || clarificationQuestions.length > 0) {
    const confirmedCount = requirements.filter((item) => item.status === 'confirmed').length
    const reviewNeededCount = requirements.filter(
      (item) => item.needs_human_review || item.verification_outcome === 'contradicted' || item.status === 'unclear',
    ).length
    const blockingCount = clarificationQuestions.filter((q) => q.priority === 'blocking').length

    const cards = [
      { label: 'TOTAL REQUIREMENTS', value: String(requirements.length), sub: domain || 'Analyzed scope', accent: COLORS.emerald },
      { label: 'CONFIRMED', value: String(confirmedCount), sub: 'Verified scope', accent: COLORS.confirmedInk },
      { label: 'NEEDS REVIEW', value: String(reviewNeededCount), sub: 'Unclear / flagged / conflict', accent: COLORS.unclearInk },
      { label: 'OPEN QUESTIONS', value: String(clarificationQuestions.length), sub: `${blockingCount} blocking`, accent: blockingCount ? COLORS.dangerInk : COLORS.missingInk },
    ]
    const gap = 3
    const cardW = (contentWidth - gap * 3) / 4
    const subLh = lineHeightFor(7.1, 1.3)
    const wrappedCards = cards.map((card) => ({
      ...card,
      subLines: wrapText(card.sub, cardW - 6, 'normal', 7.1),
    }))
    const maxSubH = Math.max(...wrappedCards.map((c) => measureLinesHeight(c.subLines, subLh)))
    const cardH = Math.max(19.5, 14.5 + maxSubH + 1.5)
    ensureSpace(cardH + 5)

    wrappedCards.forEach((card, idx) => {
      const cx = margin + idx * (cardW + gap)
      doc.setFillColor(...COLORS.white)
      doc.setDrawColor(...COLORS.border)
      doc.setLineWidth?.(0.25)
      doc.roundedRect(cx, y, cardW, cardH, 1.5, 1.5, 'FD')
      doc.setFillColor(...card.accent)
      doc.rect(cx, y, cardW, 1.6, 'F')

      setPdfFont('bold', 6.8, COLORS.muted)
      const labelLines = wrapText(card.label, cardW - 6, 'bold', 6.8)
      doc.text(labelLines[0], cx + 3, y + 5.5)

      setPdfFont('bold', 13, COLORS.ink)
      doc.text(safeText(card.value), cx + 3, y + 11.8)

      drawWrappedLines(card.subLines, cx + 3, y + 16, { style: 'normal', size: 7.1, color: COLORS.muted, lineHeight: subLh })
    })
    y += cardH + 5
  }

  // Executive Summary (always synced to active brief fields with font-accurate measurement & pagination)
  const briefOverviewRaw = String(brief?.project_overview || '').trim()
  const fallbackSummaryClean = String(analysisSummary || '')
    .replace(/\s*Objective:\s*.+$/i, '')
    .trim()
  const overviewRaw = briefOverviewRaw && briefOverviewRaw !== 'To be confirmed.'
    ? briefOverviewRaw
    : fallbackSummaryClean
  const objectiveRaw = String(brief?.objectives || '').trim()
  const timelineRaw = String(brief?.timeline || 'To be confirmed.').trim()
  const budgetRaw = String(brief?.budget || 'To be confirmed.').trim()

  function truncateExecutiveExcerpt(text, maxChars) {
    const clean = String(text || '').trim()
    if (clean.length <= maxChars) return clean
    const slice = clean.slice(0, maxChars)
    const lastSpace = Math.max(slice.lastIndexOf(' '), slice.lastIndexOf('\n'))
    const cut = lastSpace > Math.floor(maxChars * 0.55) ? slice.slice(0, lastSpace) : slice
    return `${cut.trimEnd()}...`
  }

  const execParagraphs = []
  if (overviewRaw && overviewRaw !== 'To be confirmed.') {
    execParagraphs.push({ label: 'Overview', text: truncateExecutiveExcerpt(overviewRaw, 550) })
  }
  if (
    objectiveRaw
    && objectiveRaw !== 'To be confirmed.'
    && objectiveRaw.toLowerCase() !== overviewRaw.toLowerCase()
  ) {
    execParagraphs.push({ label: 'Primary objective', text: truncateExecutiveExcerpt(objectiveRaw, 420) })
  }
  if (timelineRaw !== 'To be confirmed.' || budgetRaw !== 'To be confirmed.') {
    execParagraphs.push({ label: 'Timeline & budget', text: `Timeline: ${timelineRaw}  |  Budget: ${budgetRaw}` })
  }

  if (execParagraphs.length > 0) {
    const execTextWidth = contentWidth - 8
    const execLabelLh = lineHeightFor(8.3, 1.32)
    const execBodyLh = lineHeightFor(8.6, 1.4)
    const execEmptyGap = execBodyLh * 0.55
    const blockGap = 2.2

    const measuredBlocks = execParagraphs.map((para) => {
      const labelLines = wrapText(`${para.label}:`, execTextWidth, 'bold', 8.3)
      const bodyLines = wrapText(para.text, execTextWidth, 'normal', 8.6)
      const blockHeight = measureLinesHeight(labelLines, execLabelLh) + measureLinesHeight(bodyLines, execBodyLh, execEmptyGap)
      return { labelLines, bodyLines, blockHeight }
    })

    const totalBlocksHeight = measuredBlocks.reduce(
      (sum, blk, idx) => sum + blk.blockHeight + (idx > 0 ? blockGap : 0),
      0,
    )
    const execCardHeight = 9.5 + totalBlocksHeight + 2.5
    const maxSinglePageHeight = contentBottomY - pageTopY - 4

    if (execCardHeight <= maxSinglePageHeight) {
      ensureSpace(execCardHeight + 5)
      doc.setFillColor(...COLORS.white)
      doc.setDrawColor(...COLORS.border)
      doc.setLineWidth?.(0.25)
      doc.roundedRect(margin, y, contentWidth, execCardHeight, 1.5, 1.5, 'FD')
      doc.setFillColor(...COLORS.emeraldSoft)
      doc.rect(margin, y, contentWidth, 6.5, 'F')
      setPdfFont('bold', 8, COLORS.emeraldDark)
      doc.text('EXECUTIVE SUMMARY', margin + 4, y + 4.5)

      let ey = y + 10
      measuredBlocks.forEach((blk, idx) => {
        if (idx > 0) ey += blockGap
        ey = drawWrappedLines(blk.labelLines, margin + 4, ey, {
          style: 'bold',
          size: 8.3,
          color: COLORS.ink,
          lineHeight: execLabelLh,
        })
        ey = drawWrappedLines(blk.bodyLines, margin + 4, ey, {
          style: 'normal',
          size: 8.6,
          color: COLORS.inkSecondary,
          lineHeight: execBodyLh,
          emptyGap: execEmptyGap,
        })
      })
      y += execCardHeight + 5
    } else {
      ensureSpace(24)
      const drawExecContinuation = () => {
        drawSectionBar('EXECUTIVE SUMMARY', { continued: true })
      }
      drawSectionBar('EXECUTIVE SUMMARY')
      measuredBlocks.forEach((blk, idx) => {
        if (idx > 0) y += blockGap
        if (y + execLabelLh + execBodyLh > contentBottomY) {
          newPage(false)
          drawExecContinuation()
        }
        y = drawWrappedLines(blk.labelLines, margin + 2, y, {
          style: 'bold',
          size: 8.5,
          color: COLORS.ink,
          lineHeight: execLabelLh,
        })
        setPdfFont('normal', 8.8, COLORS.inkSecondary)
        for (const line of blk.bodyLines) {
          if (line === '') {
            y += execEmptyGap
            continue
          }
          if (y + execBodyLh > contentBottomY) {
            newPage(false)
            drawExecContinuation()
            setPdfFont('normal', 8.8, COLORS.inkSecondary)
          }
          doc.text(line, margin + 2, y)
          y += execBodyLh
        }
      })
      y += 4
    }
  }

  // Project Brief: All 11 Sections
  for (let i = 0; i < BRIEF_FIELDS.length; i += 1) {
    const field = BRIEF_FIELDS[i]
    const nextField = BRIEF_FIELDS[i + 1]

    // Compact 2-column layout for short Timeline + Budget when both fit cleanly on the current page
    if (field.key === 'timeline' && nextField?.key === 'budget') {
      const tBody = String(brief?.timeline || 'To be confirmed.')
      const bBody = String(brief?.budget || 'To be confirmed.')
      const tIsTbc = tBody.trim() === 'To be confirmed.'
      const bIsTbc = bBody.trim() === 'To be confirmed.'
      const colGap = 5
      const colW = (contentWidth - colGap) / 2
      const colLh = lineHeightFor(9.2, 1.4)
      const tLines = wrapText(tBody, colW - 7, tIsTbc ? 'italic' : 'normal', 9.2)
      const bLines = wrapText(bBody, colW - 7, bIsTbc ? 'italic' : 'normal', 9.2)

      if (tLines.length <= 6 && bLines.length <= 6) {
        const boxH = 10.5 + Math.max(measureLinesHeight(tLines, colLh), measureLinesHeight(bLines, colLh)) + 2.5
        ensureSpace(boxH + 4)

        const cols = [
          { label: 'TIMELINE', key: 'timeline', lines: tLines, x: margin, isTbc: tIsTbc },
          { label: 'BUDGET', key: 'budget', lines: bLines, x: margin + colW + colGap, isTbc: bIsTbc },
        ]
        cols.forEach((col) => {
          doc.setFillColor(...COLORS.white)
          doc.setDrawColor(...COLORS.border)
          doc.roundedRect(col.x, y, colW, boxH, 1.5, 1.5, 'FD')
          doc.setFillColor(...COLORS.emeraldSoft)
          doc.rect(col.x, y, colW, 7, 'F')
          setPdfFont('bold', 8, COLORS.emeraldDark)
          doc.text(col.label, col.x + 3.5, y + 4.8)
          if (editedFieldSet.has(col.key)) {
            setPdfFont('normal', 7.2, COLORS.muted)
            doc.text('[Edited]', col.x + colW - 3.5, y + 4.8, { align: 'right' })
          }
          drawWrappedLines(col.lines, col.x + 3.5, y + 11.4, {
            style: col.isTbc ? 'italic' : 'normal',
            size: 9.2,
            color: col.isTbc ? COLORS.muted : COLORS.ink,
            lineHeight: colLh,
          })
        })
        y += boxH + 4.5
        i += 1
        continue
      }
    }

    const title = field.label.toUpperCase()
    const rawBody = String(brief?.[field.key] || 'To be confirmed.')
    const isTbc = rawBody.trim() === 'To be confirmed.'
    const bodyStyle = isTbc ? 'italic' : 'normal'
    const bodyLh = lineHeightFor(9.5, 1.42)
    const emptyGap = bodyLh * 0.55
    const lines = wrapText(rawBody, contentWidth - 6, bodyStyle, 9.5)
    const editTag = editedFieldSet.has(field.key) ? '[Edited]' : ''

    ensureSpace(19)
    drawSectionBar(title, { rightTag: editTag })
    setPdfFont(bodyStyle, 9.5, isTbc ? COLORS.muted : COLORS.ink)

    for (const line of lines) {
      if (line === '') {
        y += emptyGap
        continue
      }
      if (y + bodyLh > contentBottomY) {
        newPage(false)
        drawSectionBar(title, { continued: true, rightTag: editTag })
        setPdfFont(bodyStyle, 9.5, isTbc ? COLORS.muted : COLORS.ink)
      }
      const isBullet = /^\s*([-*]|FR-\d+|NFR-\d+|OBJ-\d+)\s/.test(line)
      doc.text(line, margin + (isBullet ? 4 : 2), y)
      y += bodyLh
    }
    y += 4
  }

  // Requirement and Evidence Register
  if (requirements.length > 0) {
    drawMajorHeading('REQUIREMENT & EVIDENCE REGISTER', `${requirements.length} requirements`, 58)

    const drawRegisterContinuation = () => {
      drawSectionBar('REQUIREMENT & EVIDENCE REGISTER', { continued: true })
    }

    for (let idx = 0; idx < requirements.length; idx += 1) {
      const item = requirements[idx]
      const reviewed = getReviewedRequirement(item, requirementReviews?.[item.id])
      const isContradicted = item.verification_outcome === 'contradicted'
      const category = CATEGORY_LABELS[item.category] || item.category || ''
      const statusLabel = STATUS_LABELS[item.status] || item.status || ''
      const outcomeLabel = OUTCOME_LABELS[item.verification_outcome] || item.verification_outcome || ''
      const reviewLabel = reviewed.decision ? REVIEW_LABELS[reviewed.decision] : ''

      const metaBadges = [
        category,
        statusLabel,
        outcomeLabel,
        reviewLabel ? `Review: ${reviewLabel}` : '',
        reviewed.edited ? 'Edited by reviewer' : '',
        item.needs_human_review ? 'Needs human review' : '',
        item.non_functional_attribute ? (QUALITY_LABELS[item.non_functional_attribute] || item.non_functional_attribute) : '',
        item.confidence != null ? `Confidence: ${Number(item.confidence).toFixed(2)}` : '',
      ].filter(Boolean)

      const conflictQuotes = isContradicted
        ? requirements
            .filter((cand) => cand.verification_outcome === 'contradicted' && (
              (item.id?.startsWith('conflict-') && cand.id?.startsWith('conflict-') && item.id.replace(/-[12]$/, '') === cand.id.replace(/-[12]$/, ''))
              || (!item.id?.startsWith('conflict-') && cand.category === item.category)
            ))
            .map((cand) => cand.evidence_quote)
            .filter(Boolean)
        : []
      const spanQuotes = Array.isArray(item.evidence_spans) && item.evidence_spans.length > 0
        ? item.evidence_spans.map((span) => span?.quote).filter(Boolean)
        : []
      const quotes = Array.from(new Set(
        isContradicted
          ? (conflictQuotes.length ? conflictQuotes : spanQuotes.length ? spanQuotes : [item.evidence_quote].filter(Boolean))
          : (spanQuotes.length ? spanQuotes : [item.evidence_quote].filter(Boolean)),
      ))

      const titleLh = lineHeightFor(9.5, 1.38)
      const badgeLh = lineHeightFor(7.6, 1.34)
      const descLh = lineHeightFor(9.0, 1.38)
      const origLh = lineHeightFor(8.0, 1.34)
      const expLh = lineHeightFor(8.0, 1.34)
      const quoteLh = lineHeightFor(8.2, 1.38)

      const titleLines = wrapText(`${idx + 1}. ${reviewed.title}`, contentWidth - 9, 'bold', 9.5)
      const badgeLines = wrapText(metaBadges.join('  |  '), contentWidth - 9, 'bold', 7.6)
      const descLines = wrapText(reviewed.description, contentWidth - 9, 'normal', 9.0)
      const origLines = reviewed.edited
        ? wrapText(`Original extracted wording: ${item.title} - ${item.description}`, contentWidth - 9, 'italic', 8.0)
        : []
      const explanationLines = item.verification_explanation
        ? wrapText(`Verification note: ${item.verification_explanation}`, contentWidth - 9, 'normal', 8.0)
        : []
      const quoteStyle = quotes.length ? 'normal' : 'italic'
      const quoteLines = quotes.length
        ? quotes.flatMap((q) => wrapText(`"${q}"`, contentWidth - 15, 'normal', 8.2))
        : wrapText(
            isContradicted
              ? 'Conflicting directions identified; exact wording unverified.'
              : item.status === 'missing'
                ? 'Not specified in the original request.'
                : 'No verified supporting quote available.',
            contentWidth - 15,
            'italic',
            8.2,
          )

      const evidenceBoxHeight = 6.5 + measureLinesHeight(quoteLines, quoteLh) + 2
      const estimatedHeight =
        5.5 +
        measureLinesHeight(titleLines, titleLh) +
        measureLinesHeight(badgeLines, badgeLh) +
        0.8 +
        measureLinesHeight(descLines, descLh) +
        (origLines.length ? 1 + measureLinesHeight(origLines, origLh) : 0) +
        (explanationLines.length ? 0.8 + measureLinesHeight(explanationLines, expLh) : 0) +
        1.5 +
        evidenceBoxHeight +
        3.5

      const accentColor = isContradicted
        ? COLORS.dangerInk
        : item.status === 'confirmed'
          ? COLORS.confirmedInk
          : item.status === 'unclear'
            ? COLORS.unclearInk
            : COLORS.missingInk

      const maxCardHeight = contentBottomY - pageTopY - 4
      if (estimatedHeight <= maxCardHeight && y + estimatedHeight > contentBottomY) {
        newPage(false)
        drawRegisterContinuation()
      }

      if (estimatedHeight <= maxCardHeight) {
        doc.setFillColor(...COLORS.white)
        doc.setDrawColor(...COLORS.border)
        doc.setLineWidth?.(0.25)
        doc.roundedRect(margin, y, contentWidth, estimatedHeight, 1.5, 1.5, 'FD')
        doc.setFillColor(...accentColor)
        doc.rect(margin, y, 1.6, estimatedHeight, 'F')

        let cy = y + 5.2
        cy = drawWrappedLines(titleLines, margin + 4.5, cy, { style: 'bold', size: 9.5, color: COLORS.ink, lineHeight: titleLh })
        cy = drawWrappedLines(badgeLines, margin + 4.5, cy, { style: 'bold', size: 7.6, color: accentColor, lineHeight: badgeLh })
        cy += 0.8
        cy = drawWrappedLines(descLines, margin + 4.5, cy, { style: 'normal', size: 9, color: COLORS.inkSecondary, lineHeight: descLh })

        if (origLines.length) {
          cy += 1
          cy = drawWrappedLines(origLines, margin + 4.5, cy, { style: 'italic', size: 8, color: COLORS.muted, lineHeight: origLh })
        }

        if (explanationLines.length) {
          cy += 0.8
          cy = drawWrappedLines(explanationLines, margin + 4.5, cy, { style: 'normal', size: 8, color: COLORS.muted, lineHeight: expLh })
        }

        cy += 1.5
        const evBg = isContradicted ? COLORS.dangerBg : quotes.length ? COLORS.emeraldSoft : COLORS.missingBg
        doc.setFillColor(...evBg)
        doc.rect(margin + 4.5, cy, contentWidth - 9, evidenceBoxHeight, 'F')
        doc.setFillColor(...accentColor)
        doc.rect(margin + 4.5, cy, 1.2, evidenceBoxHeight, 'F')

        setPdfFont('bold', 7.2, COLORS.inkSecondary)
        doc.text(isContradicted ? 'CONFLICTING EVIDENCE' : quotes.length ? 'SOURCE EVIDENCE' : 'EVIDENCE STATUS', margin + 7.5, cy + 4)

        drawWrappedLines(quoteLines, margin + 7.5, cy + 7.8, {
          style: quoteStyle,
          size: 8.2,
          color: quotes.length ? COLORS.inkSecondary : COLORS.muted,
          lineHeight: quoteLh,
        })

        y += estimatedHeight + 3.5
      } else {
        ensureSpace(16, drawRegisterContinuation)
        const printChunk = (lines, x, style, size, color, lh) => {
          setPdfFont(style, size, color)
          for (const line of lines) {
            if (line === '') {
              y += lh * 0.5
              continue
            }
            if (y + lh > contentBottomY) {
              newPage(false)
              drawRegisterContinuation()
              setPdfFont(style, size, color)
            }
            doc.text(line, x, y)
            y += lh
          }
        }
        printChunk(titleLines, margin + 2, 'bold', 9.5, COLORS.ink, titleLh)
        printChunk(badgeLines, margin + 2, 'bold', 7.6, accentColor, badgeLh)
        printChunk(descLines, margin + 2, 'normal', 9, COLORS.inkSecondary, descLh)
        if (origLines.length) printChunk(origLines, margin + 2, 'italic', 8, COLORS.muted, origLh)
        if (explanationLines.length) printChunk(explanationLines, margin + 2, 'normal', 8, COLORS.muted, expLh)
        printChunk(quoteLines, margin + 5, quoteStyle, 8.2, quotes.length ? COLORS.inkSecondary : COLORS.muted, quoteLh)
        y += 4
      }
    }
  }

  // Clarification Questions
  if (clarificationQuestions.length > 0) {
    drawMajorHeading('CLARIFICATION QUESTIONS', `${clarificationQuestions.length} open decisions`, 38)
    const titleByReqId = new Map(requirements.map((item) => [item.id, item.title]))
    const sortedQuestions = [...clarificationQuestions].sort((a, b) => {
      const ia = PRIORITY_ORDER.indexOf(a.priority)
      const ib = PRIORITY_ORDER.indexOf(b.priority)
      return (ia === -1 ? 99 : ia) - (ib === -1 ? 99 : ib)
    })

    const drawQuestionsContinuation = () => {
      drawSectionBar('CLARIFICATION QUESTIONS', { continued: true })
    }

    sortedQuestions.forEach((question, idx) => {
      const p = String(question.priority || 'important').toLowerCase()
      const priorityLabel = p.toUpperCase()
      const pColor = p === 'blocking' ? COLORS.dangerInk : p === 'important' ? COLORS.unclearInk : COLORS.missingInk
      const pBg = p === 'blocking' ? COLORS.dangerBg : p === 'important' ? COLORS.unclearBg : COLORS.missingBg

      const qLh = lineHeightFor(9.0, 1.38)
      const qSubLh = lineHeightFor(8.2, 1.36)
      const qLines = wrapText(`${idx + 1}. [${priorityLabel}] ${question.question}`, contentWidth - 9, 'bold', 9.0)
      const reasonLines = question.reason ? wrapText(`Rationale: ${question.reason}`, contentWidth - 9, 'normal', 8.2) : []
      const expectedLines = question.expected_clarification
        ? wrapText(`Expected clarification: ${question.expected_clarification}`, contentWidth - 9, 'normal', 8.2)
        : []
      const relatedTitle = question.related_requirement_id
        ? (titleByReqId.get(question.related_requirement_id) || question.related_requirement_id)
        : ''
      const relLines = relatedTitle ? wrapText(`Related requirement: ${relatedTitle}`, contentWidth - 9, 'normal', 8.2) : []

      const cardH =
        4.8 +
        measureLinesHeight(qLines, qLh) +
        measureLinesHeight(reasonLines, qSubLh) +
        measureLinesHeight(expectedLines, qSubLh) +
        measureLinesHeight(relLines, qSubLh) +
        2.5
      const maxQCardH = contentBottomY - pageTopY - 4

      if (cardH <= maxQCardH && y + cardH > contentBottomY) {
        newPage(false)
        drawQuestionsContinuation()
      }

      if (cardH <= maxQCardH) {
        doc.setFillColor(...pBg)
        doc.setDrawColor(...COLORS.border)
        doc.roundedRect(margin, y, contentWidth, cardH, 1.5, 1.5, 'FD')
        doc.setFillColor(...pColor)
        doc.rect(margin, y, 1.5, cardH, 'F')

        let qy = y + 4.8
        qy = drawWrappedLines(qLines, margin + 4.5, qy, { style: 'bold', size: 9, color: COLORS.ink, lineHeight: qLh })
        qy = drawWrappedLines(reasonLines, margin + 4.5, qy, { style: 'normal', size: 8.2, color: COLORS.inkSecondary, lineHeight: qSubLh })
        qy = drawWrappedLines(expectedLines, margin + 4.5, qy, { style: 'normal', size: 8.2, color: COLORS.inkSecondary, lineHeight: qSubLh })
        if (relLines.length) {
          drawWrappedLines(relLines, margin + 4.5, qy, { style: 'normal', size: 8.2, color: COLORS.muted, lineHeight: qSubLh })
        }
        y += cardH + 3
      } else {
        ensureSpace(14, drawQuestionsContinuation)
        const printQuestionChunk = (lines, style, size, color, lh) => {
          setPdfFont(style, size, color)
          for (const line of lines) {
            if (y + lh > contentBottomY) {
              newPage(false)
              drawQuestionsContinuation()
              setPdfFont(style, size, color)
            }
            doc.text(line, margin + 3, y)
            y += lh
          }
        }
        printQuestionChunk(qLines, 'bold', 9, COLORS.ink, qLh)
        if (reasonLines.length) printQuestionChunk(reasonLines, 'normal', 8.2, COLORS.inkSecondary, qSubLh)
        if (expectedLines.length) printQuestionChunk(expectedLines, 'normal', 8.2, COLORS.inkSecondary, qSubLh)
        if (relLines.length) printQuestionChunk(relLines, 'normal', 8.2, COLORS.muted, qSubLh)
        y += 3
      }
    })
    y += 2
  }

  // Deliverables Checklist (compact structured checklist rows with progress bar)
  if (deliverables.length > 0) {
    const doneCount = deliverables.filter((d) => isDeliverableDone(d)).length
    const pct = Math.round((doneCount / deliverables.length) * 100)
    drawMajorHeading('DELIVERABLES CHECKLIST', `${doneCount} of ${deliverables.length} completed (${pct}%)`, 38)
    const titleByReqId = new Map(requirements.map((item) => [item.id, item.title]))

    // Visual completion bar
    doc.setFillColor(...COLORS.missingBg)
    doc.setDrawColor(...COLORS.border)
    doc.roundedRect(margin, y, contentWidth, 2.4, 1.1, 1.1, 'FD')
    if (pct > 0) {
      doc.setFillColor(...COLORS.emerald)
      doc.roundedRect(margin, y, Math.max(3, (contentWidth * pct) / 100), 2.4, 1.1, 1.1, 'F')
    }
    y += 5.2

    const drawDeliverablesContinuation = () => {
      drawSectionBar('DELIVERABLES CHECKLIST', { continued: true, rightTag: `${doneCount}/${deliverables.length} completed (${pct}%)` })
    }

    const delTitleLh = lineHeightFor(8.8, 1.32)
    const delDescLh = lineHeightFor(7.9, 1.32)
    const delMetaLh = lineHeightFor(7.5, 1.3)

    for (const del of deliverables) {
      const isDone = isDeliverableDone(del)
      const statusTag = isDone ? '[DONE]' : '[OPEN]'
      const stateBadgeText = isDone ? 'COMPLETED' : 'OPEN'
      const badgeColor = isDone ? COLORS.confirmedInk : del.priority === 'blocking' ? COLORS.dangerInk : COLORS.muted
      const badgeBg = isDone ? COLORS.confirmedBg : del.priority === 'blocking' ? COLORS.dangerBg : COLORS.missingBg
      const badgeWidth = 22
      const headerWidth = contentWidth - 10 - badgeWidth

      const headerLine = `${statusTag} ${del.title}`
      const titleLines = wrapText(headerLine, headerWidth, 'bold', 8.8)
      const descLines = del.description ? wrapText(del.description, contentWidth - 12, 'normal', 7.9) : []
      const metaParts = []
      if (del.priority) metaParts.push(`Priority: ${String(del.priority).toUpperCase()}`)
      if (del.needs_confirmation) metaParts.push('Requires client confirmation')
      if (Array.isArray(del.related_requirement_ids) && del.related_requirement_ids.length) {
        metaParts.push(`Related: ${del.related_requirement_ids.map((id) => titleByReqId.get(id) || id).join(', ')}`)
      }
      const metaLines = metaParts.length ? wrapText(metaParts.join('  |  '), contentWidth - 12, 'normal', 7.5) : []
      const rowH =
        3.8 +
        measureLinesHeight(titleLines, delTitleLh) +
        measureLinesHeight(descLines, delDescLh) +
        measureLinesHeight(metaLines, delMetaLh) +
        1.8
      const maxRowH = contentBottomY - pageTopY - 4

      if (rowH <= maxRowH && y + rowH > contentBottomY) {
        newPage(false)
        drawDeliverablesContinuation()
      }

      if (rowH <= maxRowH) {
        const accentColor = isDone ? COLORS.confirmedInk : del.priority === 'blocking' ? COLORS.dangerInk : COLORS.emerald
        doc.setFillColor(...(isDone ? COLORS.confirmedBg : COLORS.white))
        doc.setDrawColor(...COLORS.border)
        doc.setLineWidth?.(0.25)
        doc.roundedRect(margin, y, contentWidth, rowH, 1.2, 1.2, 'FD')
        doc.setFillColor(...accentColor)
        doc.rect(margin, y, 1.4, rowH, 'F')

        // Compact status pill on top right
        doc.setFillColor(...badgeBg)
        doc.roundedRect(pageWidth - margin - badgeWidth - 2.5, y + 2, badgeWidth, 4.4, 1, 1, 'F')
        setPdfFont('bold', 6.8, badgeColor)
        doc.text(stateBadgeText, pageWidth - margin - 2.5 - badgeWidth / 2, y + 5, { align: 'center' })

        let dy = y + 4.4
        dy = drawWrappedLines(titleLines, margin + 4, dy, {
          style: 'bold',
          size: 8.8,
          color: isDone ? COLORS.confirmedInk : COLORS.ink,
          lineHeight: delTitleLh,
        })
        if (descLines.length) {
          dy = drawWrappedLines(descLines, margin + 6, dy, {
            style: 'normal',
            size: 7.9,
            color: COLORS.inkSecondary,
            lineHeight: delDescLh,
          })
        }
        if (metaLines.length) {
          drawWrappedLines(metaLines, margin + 6, dy, {
            style: 'normal',
            size: 7.5,
            color: COLORS.muted,
            lineHeight: delMetaLh,
          })
        }
        y += rowH + 1.8
      } else {
        ensureSpace(12, drawDeliverablesContinuation)
        const printDelLines = (lines, x, style, size, color, lh) => {
          setPdfFont(style, size, color)
          for (const line of lines) {
            if (y + lh > contentBottomY) {
              newPage(false)
              drawDeliverablesContinuation()
              setPdfFont(style, size, color)
            }
            doc.text(line, x, y)
            y += lh
          }
        }
        printDelLines(titleLines, margin + 2, 'bold', 8.8, isDone ? COLORS.confirmedInk : COLORS.ink, delTitleLh)
        if (descLines.length) printDelLines(descLines, margin + 4, 'normal', 7.9, COLORS.inkSecondary, delDescLh)
        if (metaLines.length) printDelLines(metaLines, margin + 4, 'normal', 7.5, COLORS.muted, delMetaLh)
        y += 2
      }
    }
  }

  // Honest Unicode encoding limitation notice (only appended if non-Latin characters required substitution)
  if (unicodeSubstituted) {
    const noteLh = lineHeightFor(7.8, 1.35)
    const noteLines = wrapText(
      'Encoding note: Standard PDF Helvetica fonts do not support certain non-Latin scripts or emoji. Unsupported sequences are marked visibly; copy or export Markdown/JSON for complete UTF-8 text.',
      contentWidth - 8,
      'italic',
      7.8,
    )
    const noteH = 4.5 + measureLinesHeight(noteLines, noteLh) + 1.5
    ensureSpace(noteH + 2)
    doc.setFillColor(...COLORS.bg)
    doc.setDrawColor(...COLORS.border)
    doc.roundedRect(margin, y, contentWidth, noteH, 1.2, 1.2, 'FD')
    drawWrappedLines(noteLines, margin + 4, y + 4.2, {
      style: 'italic',
      size: 7.8,
      color: COLORS.muted,
      lineHeight: noteLh,
    })
  }

  // High-contrast Footer Across All Pages
  const pages = doc.getNumberOfPages()
  for (let page = 1; page <= pages; page += 1) {
    doc.setPage(page)
    doc.setDrawColor(...COLORS.border)
    doc.setLineWidth?.(0.25)
    doc.line(margin, footerY - 3, pageWidth - margin, footerY - 3)
    doc.setFont('helvetica', 'normal')
    doc.setFontSize(8)
    doc.setTextColor(...COLORS.muted)
    doc.text('BriefReady Intelligence  -  Clarity before commitment. Evidence before assumptions.', margin, footerY + 2)
    doc.text(`Page ${page} of ${pages}`, pageWidth - margin, footerY + 2, { align: 'right' })
  }

  const fileDate = [date.getFullYear(), String(date.getMonth() + 1).padStart(2, '0'), String(date.getDate()).padStart(2, '0')].join('-')
  const filename = `briefready-project-brief-${fileDate}.pdf`
  doc.save(filename)
  return filename
}

export function pdfText(value) {
  const text = String(value ?? '')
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
    .replace(/→/g, '->')
    .replace(/←/g, '<-')
    .replace(/≥/g, '>=')
    .replace(/≤/g, '<=')
    .replace(/×/g, 'x')
    .replace(/[✓✔]/g, '[x]')
  const asciiFriendly = text.normalize('NFKD').replace(/\p{M}/gu, '')
  return asciiFriendly.replace(/[\u0100-\uFFFF\u{10000}-\u{10FFFF}]+/gu, '[Unicode text omitted from PDF; copy from the editable brief]')
}

function executionModeLabel(mode) {
  return ({ ai: 'AI-assisted', fallback: 'Local fallback', demo: 'Demonstration data' })[mode] || ''
}
