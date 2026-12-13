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
    completedIds = [],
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
  let y = 0

  const modeText = executionModeLabel(executionMode) || 'Unspecified mode'
  const effectiveReviewedCount = reviewSummary?.reviewedCount || 0
  const isDemoDoc = isPreviewSession || executionMode === 'demo'
  const documentStatus = isDemoDoc
    ? 'Demonstration sample'
    : effectiveReviewedCount > 0 || hasManualBriefEdits
      ? 'Reviewed scoping draft'
      : 'Draft (awaiting human review)'
  const completedSet = new Set(completedIds || [])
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

  function wrapLines(text, maxWidth) {
    const clean = safeText(text)
    const rawLines = clean.split(/\r?\n/)
    const out = []
    for (const line of rawLines) {
      if (!line.trim()) {
        out.push('')
      } else {
        const split = doc.splitTextToSize(line, maxWidth)
        for (const piece of split) out.push(piece)
      }
    }
    return out.length ? out : ['']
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
    if (y + requiredHeight > footerY) {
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

  function drawMajorHeading(title, rightMeta = '') {
    ensureSpace(24)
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
  const metaLines = wrapLines(metaText, contentWidth - 8)
  const statusLineText = safeText(`Status: ${documentStatus}${reviewLine ? `  |  ${reviewLine}` : ''}`)
  const statusLines = wrapLines(statusLineText, contentWidth - 8)
  const metaCardHeight = 6 + (metaLines.length + statusLines.length) * 4.2

  doc.setFillColor(...COLORS.bg)
  doc.setDrawColor(...COLORS.border)
  doc.setLineWidth?.(0.25)
  doc.roundedRect(margin, y, contentWidth, metaCardHeight, 1.5, 1.5, 'FD')
  let metaY = y + 5
  doc.setFont('helvetica', 'bold')
  doc.setFontSize(8.3)
  doc.setTextColor(...COLORS.inkSecondary)
  for (const line of metaLines) {
    doc.text(line, margin + 4, metaY, { maxWidth: contentWidth - 8 })
    metaY += 4.2
  }
  doc.setFont('helvetica', 'normal')
  doc.setTextColor(...COLORS.muted)
  for (const line of statusLines) {
    doc.text(line, margin + 4, metaY, { maxWidth: contentWidth - 8 })
    metaY += 4.2
  }
  y += metaCardHeight + 4

  if (executionMode === 'fallback' || isDemoDoc) {
    const noticeMsg = isDemoDoc
      ? 'Demonstration sample: Pre-authored illustrative dataset, not generated from a submitted client request.'
      : 'Local fallback analysis: Deterministic pattern extraction and checks were used without remote LLM inference.'
    const noticeLines = wrapLines(noticeMsg, contentWidth - 10)
    const noticeH = 4.5 + noticeLines.length * 4
    doc.setFillColor(...(isDemoDoc ? COLORS.missingBg : COLORS.unclearBg))
    doc.setDrawColor(...(isDemoDoc ? COLORS.borderStrong : [234, 219, 185]))
    doc.roundedRect(margin, y, contentWidth, noticeH, 1.2, 1.2, 'FD')
    doc.setFont('helvetica', 'normal')
    doc.setFontSize(8.2)
    doc.setTextColor(...(isDemoDoc ? COLORS.missingInk : COLORS.unclearInk))
    let ny = y + 4.3
    for (const line of noticeLines) {
      doc.text(line, margin + 4, ny, { maxWidth: contentWidth - 8 })
      ny += 4
    }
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
    const cardH = 19
    ensureSpace(cardH + 5)

    cards.forEach((card, idx) => {
      const cx = margin + idx * (cardW + gap)
      doc.setFillColor(...COLORS.white)
      doc.setDrawColor(...COLORS.border)
      doc.setLineWidth?.(0.25)
      doc.roundedRect(cx, y, cardW, cardH, 1.5, 1.5, 'FD')
      doc.setFillColor(...card.accent)
      doc.rect(cx, y, cardW, 1.6, 'F')

      doc.setFont('helvetica', 'bold')
      doc.setFontSize(6.8)
      doc.setTextColor(...COLORS.muted)
      doc.text(safeText(card.label), cx + 3, y + 5.5, { maxWidth: cardW - 6 })

      doc.setFontSize(13)
      doc.setTextColor(...COLORS.ink)
      doc.text(safeText(card.value), cx + 3, y + 12)

      doc.setFont('helvetica', 'normal')
      doc.setFontSize(7.2)
      doc.setTextColor(...COLORS.muted)
      doc.text(safeText(card.sub), cx + 3, y + 16.5, { maxWidth: cardW - 6 })
    })
    y += cardH + 5
  }

  // Executive Summary (concise snapshot when structured data exists)
  const overviewRaw = String(analysisSummary || brief?.project_overview || '').trim()
  const objectiveRaw = String(brief?.objectives || '').trim()
  const timelineRaw = String(brief?.timeline || 'To be confirmed.').trim()
  const budgetRaw = String(brief?.budget || 'To be confirmed.').trim()
  const hasRealExecDetails = Boolean(
    requirements.length > 0
    || (overviewRaw && overviewRaw !== 'To be confirmed.' && overviewRaw.length <= 260),
  )

  if (hasRealExecDetails) {
    const execItems = []
    if (overviewRaw && overviewRaw !== 'To be confirmed.') {
      const snippet = overviewRaw.length > 220 ? `${overviewRaw.slice(0, 217).trimEnd()}...` : overviewRaw
      execItems.push(`Overview: ${snippet}`)
    }
    if (objectiveRaw && objectiveRaw !== 'To be confirmed.' && objectiveRaw !== overviewRaw) {
      const objSnippet = objectiveRaw.length > 180 ? `${objectiveRaw.slice(0, 177).trimEnd()}...` : objectiveRaw
      execItems.push(`Primary objective: ${objSnippet}`)
    }
    if (timelineRaw !== 'To be confirmed.' || budgetRaw !== 'To be confirmed.') {
      execItems.push(`Timeline: ${timelineRaw}  |  Budget: ${budgetRaw}`)
    }
    if (execItems.length > 0) {
      const execLines = execItems.flatMap((item) => wrapLines(item, contentWidth - 8))
      const execHeight = 10 + execLines.length * 4.2
      if (y + execHeight + 28 < footerY) {
        doc.setFillColor(...COLORS.white)
        doc.setDrawColor(...COLORS.border)
        doc.roundedRect(margin, y, contentWidth, execHeight, 1.5, 1.5, 'FD')
        doc.setFont('helvetica', 'bold')
        doc.setFontSize(8)
        doc.setTextColor(...COLORS.emeraldDark)
        doc.text('EXECUTIVE SUMMARY', margin + 4, y + 5)
        let ey = y + 9.5
        doc.setFont('helvetica', 'normal')
        doc.setFontSize(8.5)
        doc.setTextColor(...COLORS.inkSecondary)
        for (const line of execLines) {
          doc.text(line, margin + 4, ey, { maxWidth: contentWidth - 8 })
          ey += 4.2
        }
        y += execHeight + 5
      }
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
      const colGap = 5
      const colW = (contentWidth - colGap) / 2
      const tLines = wrapLines(tBody, colW - 8)
      const bLines = wrapLines(bBody, colW - 8)

      if (tLines.length <= 6 && bLines.length <= 6) {
        const boxH = 12 + Math.max(tLines.length, bLines.length) * 4.6
        ensureSpace(boxH + 4)

        const cols = [
          { label: 'TIMELINE', key: 'timeline', lines: tLines, x: margin, isTbc: tBody.trim() === 'To be confirmed.' },
          { label: 'BUDGET', key: 'budget', lines: bLines, x: margin + colW + colGap, isTbc: bBody.trim() === 'To be confirmed.' },
        ]
        cols.forEach((col) => {
          doc.setFillColor(...COLORS.white)
          doc.setDrawColor(...COLORS.border)
          doc.roundedRect(col.x, y, colW, boxH, 1.5, 1.5, 'FD')
          doc.setFillColor(...COLORS.emeraldSoft)
          doc.rect(col.x, y, colW, 7, 'F')
          doc.setFont('helvetica', 'bold')
          doc.setFontSize(8)
          doc.setTextColor(...COLORS.emeraldDark)
          doc.text(col.label, col.x + 3.5, y + 4.8)
          if (editedFieldSet.has(col.key)) {
            doc.setFont('helvetica', 'normal')
            doc.setFontSize(7.2)
            doc.setTextColor(...COLORS.muted)
            doc.text('[Edited]', col.x + colW - 3.5, y + 4.8, { align: 'right' })
          }
          let cy = y + 11.5
          doc.setFont('helvetica', col.isTbc ? 'italic' : 'normal')
          doc.setFontSize(9.2)
          doc.setTextColor(...(col.isTbc ? COLORS.muted : COLORS.ink))
          for (const line of col.lines) {
            doc.text(line, col.x + 3.5, cy, { maxWidth: colW - 7 })
            cy += 4.6
          }
        })
        y += boxH + 4.5
        i += 1
        continue
      }
    }

    const title = field.label.toUpperCase()
    const rawBody = String(brief?.[field.key] || 'To be confirmed.')
    const isTbc = rawBody.trim() === 'To be confirmed.'
    const lines = wrapLines(rawBody, contentWidth - 8)
    const editTag = editedFieldSet.has(field.key) ? '[Edited]' : ''

    ensureSpace(22)
    drawSectionBar(title, { rightTag: editTag })

    doc.setFont('helvetica', isTbc ? 'italic' : 'normal')
    doc.setFontSize(9.5)
    doc.setTextColor(...(isTbc ? COLORS.muted : COLORS.ink))

    for (const line of lines) {
      if (y + 5.5 > footerY) {
        newPage(false)
        drawSectionBar(title, { continued: true, rightTag: editTag })
        doc.setFont('helvetica', isTbc ? 'italic' : 'normal')
        doc.setFontSize(9.5)
        doc.setTextColor(...(isTbc ? COLORS.muted : COLORS.ink))
      }
      const isBullet = /^\s*([-*]|FR-\d+|NFR-\d+)\s/.test(line)
      doc.text(line, margin + (isBullet ? 4 : 2), y, { maxWidth: contentWidth - 6 })
      y += 4.9
    }
    y += 4
  }

  // Requirement and Evidence Register
  if (requirements.length > 0) {
    drawMajorHeading('REQUIREMENT & EVIDENCE REGISTER', `${requirements.length} requirements`)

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

      const titleLines = wrapLines(`${idx + 1}. ${reviewed.title}`, contentWidth - 10)
      const badgeLines = wrapLines(metaBadges.join('  |  '), contentWidth - 10)
      const descLines = wrapLines(reviewed.description, contentWidth - 10)
      const origLines = reviewed.edited
        ? wrapLines(`Original extracted wording: ${item.title} - ${item.description}`, contentWidth - 10)
        : []
      const explanationLines = item.verification_explanation
        ? wrapLines(`Verification note: ${item.verification_explanation}`, contentWidth - 10)
        : []
      const quoteLines = quotes.length
        ? quotes.flatMap((q) => wrapLines(`"${q}"`, contentWidth - 16))
        : wrapLines(
            isContradicted
              ? 'Conflicting directions identified; exact wording unverified.'
              : item.status === 'missing'
                ? 'Not specified in the original request.'
                : 'No verified supporting quote available.',
            contentWidth - 16,
          )

      const evidenceBoxHeight = 6 + quoteLines.length * 4.2
      const estimatedHeight =
        6 +
        titleLines.length * 4.8 +
        badgeLines.length * 3.8 +
        descLines.length * 4.4 +
        (origLines.length ? origLines.length * 4 + 2 : 0) +
        (explanationLines.length ? explanationLines.length * 4 + 1 : 0) +
        evidenceBoxHeight +
        5

      const accentColor = isContradicted
        ? COLORS.dangerInk
        : item.status === 'confirmed'
          ? COLORS.confirmedInk
          : item.status === 'unclear'
            ? COLORS.unclearInk
            : COLORS.missingInk

      if (estimatedHeight <= footerY - pageTopY - 6 && y + estimatedHeight > footerY) {
        newPage(false)
        drawRegisterContinuation()
      }

      if (estimatedHeight <= footerY - pageTopY - 6) {
        doc.setFillColor(...COLORS.white)
        doc.setDrawColor(...COLORS.border)
        doc.setLineWidth?.(0.25)
        doc.roundedRect(margin, y, contentWidth, estimatedHeight, 1.5, 1.5, 'FD')
        doc.setFillColor(...accentColor)
        doc.rect(margin, y, 1.6, estimatedHeight, 'F')

        let cy = y + 5.2
        doc.setFont('helvetica', 'bold')
        doc.setFontSize(9.5)
        doc.setTextColor(...COLORS.ink)
        for (const line of titleLines) {
          doc.text(line, margin + 4.5, cy, { maxWidth: contentWidth - 9 })
          cy += 4.8
        }

        doc.setFont('helvetica', 'bold')
        doc.setFontSize(7.6)
        doc.setTextColor(...accentColor)
        for (const line of badgeLines) {
          doc.text(line, margin + 4.5, cy, { maxWidth: contentWidth - 9 })
          cy += 3.8
        }

        cy += 0.8
        doc.setFont('helvetica', 'normal')
        doc.setFontSize(9)
        doc.setTextColor(...COLORS.inkSecondary)
        for (const line of descLines) {
          doc.text(line, margin + 4.5, cy, { maxWidth: contentWidth - 9 })
          cy += 4.4
        }

        if (origLines.length) {
          cy += 1
          doc.setFont('helvetica', 'italic')
          doc.setFontSize(8)
          doc.setTextColor(...COLORS.muted)
          for (const line of origLines) {
            doc.text(line, margin + 4.5, cy, { maxWidth: contentWidth - 9 })
            cy += 4
          }
        }

        if (explanationLines.length) {
          cy += 0.8
          doc.setFont('helvetica', 'normal')
          doc.setFontSize(8)
          doc.setTextColor(...COLORS.muted)
          for (const line of explanationLines) {
            doc.text(line, margin + 4.5, cy, { maxWidth: contentWidth - 9 })
            cy += 4
          }
        }

        cy += 1.5
        const evBg = isContradicted ? COLORS.dangerBg : quotes.length ? COLORS.emeraldSoft : COLORS.missingBg
        doc.setFillColor(...evBg)
        doc.rect(margin + 4.5, cy, contentWidth - 9, evidenceBoxHeight, 'F')
        doc.setFillColor(...accentColor)
        doc.rect(margin + 4.5, cy, 1.2, evidenceBoxHeight, 'F')

        doc.setFont('helvetica', 'bold')
        doc.setFontSize(7.2)
        doc.setTextColor(...COLORS.inkSecondary)
        doc.text(isContradicted ? 'CONFLICTING EVIDENCE' : quotes.length ? 'SOURCE EVIDENCE' : 'EVIDENCE STATUS', margin + 7.5, cy + 4)

        let qy = cy + 7.8
        doc.setFont('helvetica', quotes.length ? 'normal' : 'italic')
        doc.setFontSize(8.2)
        doc.setTextColor(...(quotes.length ? COLORS.inkSecondary : COLORS.muted))
        for (const line of quoteLines) {
          doc.text(line, margin + 7.5, qy, { maxWidth: contentWidth - 15 })
          qy += 4.2
        }

        y += estimatedHeight + 3.5
      } else {
        // Fallback line-by-line pagination for oversized requirements exceeding a full page height
        ensureSpace(16, drawRegisterContinuation)
        doc.setFont('helvetica', 'bold')
        doc.setFontSize(9.5)
        doc.setTextColor(...COLORS.ink)
        for (const line of titleLines) {
          if (y + 5 > footerY) { newPage(false); drawRegisterContinuation() }
          doc.text(line, margin + 2, y, { maxWidth: contentWidth - 4 })
          y += 4.8
        }
        doc.setFont('helvetica', 'normal')
        doc.setFontSize(9)
        for (const line of descLines) {
          if (y + 5 > footerY) { newPage(false); drawRegisterContinuation() }
          doc.text(line, margin + 2, y, { maxWidth: contentWidth - 4 })
          y += 4.5
        }
        doc.setFont('helvetica', 'italic')
        doc.setFontSize(8.3)
        for (const line of quoteLines) {
          if (y + 5 > footerY) { newPage(false); drawRegisterContinuation() }
          doc.text(line, margin + 5, y, { maxWidth: contentWidth - 10 })
          y += 4.3
        }
        y += 4
      }
    }
  }

  // Clarification Questions
  if (clarificationQuestions.length > 0) {
    drawMajorHeading('CLARIFICATION QUESTIONS', `${clarificationQuestions.length} open decisions`)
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

      const qLines = wrapLines(`${idx + 1}. [${priorityLabel}] ${question.question}`, contentWidth - 10)
      const reasonLines = question.reason ? wrapLines(`Rationale: ${question.reason}`, contentWidth - 10) : []
      const expectedLines = question.expected_clarification
        ? wrapLines(`Expected clarification: ${question.expected_clarification}`, contentWidth - 10)
        : []
      const relatedTitle = question.related_requirement_id
        ? (titleByReqId.get(question.related_requirement_id) || question.related_requirement_id)
        : ''
      const relLines = relatedTitle ? wrapLines(`Related requirement: ${relatedTitle}`, contentWidth - 10) : []

      const cardH =
        5 +
        qLines.length * 4.5 +
        reasonLines.length * 4 +
        expectedLines.length * 4 +
        relLines.length * 4 +
        3

      if (cardH <= footerY - pageTopY - 4 && y + cardH > footerY) {
        newPage(false)
        drawQuestionsContinuation()
      }

      doc.setFillColor(...pBg)
      doc.setDrawColor(...COLORS.border)
      doc.roundedRect(margin, y, contentWidth, cardH, 1.5, 1.5, 'FD')
      doc.setFillColor(...pColor)
      doc.rect(margin, y, 1.5, cardH, 'F')

      let qy = y + 4.8
      doc.setFont('helvetica', 'bold')
      doc.setFontSize(9)
      doc.setTextColor(...COLORS.ink)
      for (const line of qLines) {
        doc.text(line, margin + 4.5, qy, { maxWidth: contentWidth - 9 })
        qy += 4.5
      }

      doc.setFont('helvetica', 'normal')
      doc.setFontSize(8.2)
      doc.setTextColor(...COLORS.inkSecondary)
      for (const line of reasonLines) {
        doc.text(line, margin + 4.5, qy, { maxWidth: contentWidth - 9 })
        qy += 4
      }
      for (const line of expectedLines) {
        doc.text(line, margin + 4.5, qy, { maxWidth: contentWidth - 9 })
        qy += 4
      }
      if (relLines.length) {
        doc.setTextColor(...COLORS.muted)
        for (const line of relLines) {
          doc.text(line, margin + 4.5, qy, { maxWidth: contentWidth - 9 })
          qy += 4
        }
      }
      y += cardH + 3
    })
    y += 2
  }

  // Deliverables Checklist
  if (deliverables.length > 0) {
    const doneCount = deliverables.filter((d) => completedSet.has(d.id) || d.completed).length
    const pct = Math.round((doneCount / deliverables.length) * 100)
    drawMajorHeading('DELIVERABLES CHECKLIST', `${doneCount} of ${deliverables.length} completed (${pct}%)`)
    const titleByReqId = new Map(requirements.map((item) => [item.id, item.title]))

    const drawDeliverablesContinuation = () => {
      drawSectionBar('DELIVERABLES CHECKLIST', { continued: true, rightTag: `${doneCount}/${deliverables.length} done` })
    }

    for (const del of deliverables) {
      const isDone = Boolean(completedSet.has(del.id) || del.completed)
      const statusTag = isDone ? '[DONE]' : '[OPEN]'
      const headerLine = `${statusTag} ${del.title}`
      const titleLines = wrapLines(headerLine, contentWidth - 10)
      const descLines = del.description ? wrapLines(del.description, contentWidth - 12) : []
      const metaParts = []
      if (del.priority) metaParts.push(`Priority: ${del.priority}`)
      if (del.needs_confirmation) metaParts.push('Requires client confirmation')
      if (Array.isArray(del.related_requirement_ids) && del.related_requirement_ids.length) {
        metaParts.push(`Related: ${del.related_requirement_ids.map((id) => titleByReqId.get(id) || id).join(', ')}`)
      }
      const metaLines = metaParts.length ? wrapLines(metaParts.join('  |  '), contentWidth - 12) : []
      const rowH = 5 + titleLines.length * 4.5 + descLines.length * 4 + metaLines.length * 3.8 + 2.5

      if (rowH <= footerY - pageTopY - 4 && y + rowH > footerY) {
        newPage(false)
        drawDeliverablesContinuation()
      }

      doc.setFillColor(...(isDone ? COLORS.confirmedBg : COLORS.white))
      doc.setDrawColor(...COLORS.border)
      doc.roundedRect(margin, y, contentWidth, rowH, 1.3, 1.3, 'FD')

      let dy = y + 4.8
      doc.setFont('helvetica', 'bold')
      doc.setFontSize(9)
      doc.setTextColor(...(isDone ? COLORS.confirmedInk : COLORS.ink))
      for (const line of titleLines) {
        doc.text(line, margin + 4, dy, { maxWidth: contentWidth - 8 })
        dy += 4.5
      }
      doc.setFont('helvetica', 'normal')
      doc.setFontSize(8.2)
      doc.setTextColor(...COLORS.inkSecondary)
      for (const line of descLines) {
        doc.text(line, margin + 6, dy, { maxWidth: contentWidth - 10 })
        dy += 4
      }
      if (metaLines.length) {
        doc.setFontSize(7.8)
        doc.setTextColor(...COLORS.muted)
        for (const line of metaLines) {
          doc.text(line, margin + 6, dy, { maxWidth: contentWidth - 10 })
          dy += 3.8
        }
      }
      y += rowH + 2.5
    }
  }

  // Honest Unicode encoding limitation notice (only appended if non-Latin characters required substitution)
  if (unicodeSubstituted) {
    const noteLines = wrapLines(
      'Encoding note: Standard PDF Helvetica fonts do not support certain non-Latin scripts or emoji. Unsupported sequences are marked visibly; copy or export Markdown/JSON for complete UTF-8 text.',
      contentWidth - 8,
    )
    const noteH = 5 + noteLines.length * 3.8
    ensureSpace(noteH + 2)
    doc.setFillColor(...COLORS.bg)
    doc.setDrawColor(...COLORS.border)
    doc.roundedRect(margin, y, contentWidth, noteH, 1.2, 1.2, 'FD')
    doc.setFont('helvetica', 'italic')
    doc.setFontSize(7.8)
    doc.setTextColor(...COLORS.muted)
    let ny = y + 4.2
    for (const line of noteLines) {
      doc.text(line, margin + 4, ny, { maxWidth: contentWidth - 8 })
      ny += 3.8
    }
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
