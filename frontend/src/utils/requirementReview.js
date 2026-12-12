export function getReviewedRequirement(requirement, review) {
  if (!review) {
    return {
      title: requirement.title,
      description: requirement.description,
      decision: null,
      edited: false,
      hasReview: false,
    }
  }
  const nextTitle = typeof review.title === 'string' && review.title.trim() ? review.title.trim() : requirement.title
  const nextDescription = typeof review.description === 'string' && review.description.trim()
    ? review.description.trim()
    : requirement.description
  const edited = nextTitle !== requirement.title || nextDescription !== requirement.description
  const decision = review.decision || null
  return {
    title: nextTitle,
    description: nextDescription,
    decision,
    edited,
    hasReview: Boolean(decision || edited),
  }
}

export function summarizeReviews(requirements = [], reviews = {}) {
  const counts = {
    total: requirements.length,
    reviewedCount: 0,
    accepted: 0,
    clarification: 0,
    rejected: 0,
    edited: 0,
  }
  for (const requirement of requirements) {
    const state = getReviewedRequirement(requirement, reviews[requirement.id])
    if (state.hasReview) counts.reviewedCount += 1
    if (state.decision === 'accepted') counts.accepted += 1
    if (state.decision === 'clarification') counts.clarification += 1
    if (state.decision === 'rejected') counts.rejected += 1
    if (state.edited) counts.edited += 1
  }
  return counts
}

export function formatReviewSummaryLine(summary) {
  if (!summary || !summary.reviewedCount) return ''
  const parts = []
  if (summary.accepted) parts.push(`${summary.accepted} accepted`)
  if (summary.edited) parts.push(`${summary.edited} edited`)
  if (summary.clarification) parts.push(`${summary.clarification} clarification needed`)
  if (summary.rejected) parts.push(`${summary.rejected} rejected`)
  return `Reviewer actions: ${summary.reviewedCount} of ${summary.total} reviewed (${parts.join(', ')})`
}

function dedupeLines(lines) {
  const seen = new Set()
  const out = []
  for (const line of lines) {
    const key = line.trim().toLowerCase()
    if (key && !seen.has(key)) {
      seen.add(key)
      out.push(line.trim())
    }
  }
  return out
}

export function applyReviewsToBrief(baseBrief, requirements = [], deliverables = [], questions = [], reviews = {}) {
  const summary = summarizeReviews(requirements, reviews)
  if (!summary.reviewedCount) return baseBrief

  const reviewedItems = requirements.map((req) => ({
    raw: req,
    ...getReviewedRequirement(req, reviews[req.id]),
  }))

  const activeItems = reviewedItems.filter((item) => item.decision !== 'rejected')
  const rejectedItems = reviewedItems.filter((item) => item.decision === 'rejected')
  const clarificationItems = activeItems.filter((item) => item.decision === 'clarification')

  const isConfirmedActive = (item) =>
    item.decision === 'accepted'
    || (item.decision !== 'clarification' && item.raw.status === 'confirmed' && item.raw.verification_outcome === 'supported')

  const objectives = activeItems.filter(
    (item) => item.raw.category === 'project_objective' && isConfirmedActive(item),
  )
  const functionalConfirmed = activeItems.filter(
    (item) =>
      (item.raw.category === 'functional' || item.raw.category === 'deliverable' || !item.raw.category)
      && isConfirmedActive(item),
  )
  const nonFunctionalConfirmed = activeItems.filter(
    (item) => item.raw.category === 'non_functional' && isConfirmedActive(item),
  )
  const rolesConfirmed = activeItems.filter(
    (item) => item.raw.category === 'user_role' && isConfirmedActive(item),
  )
  const technicalConfirmed = activeItems.filter(
    (item) =>
      ['integration', 'constraint', 'platform', 'dependency_assumption'].includes(item.raw.category)
      && isConfirmedActive(item),
  )
  const openFunctional = activeItems.filter(
    (item) =>
      (item.raw.category === 'functional' || item.raw.category === 'deliverable' || item.raw.category === 'unclear' || !item.raw.category)
      && !isConfirmedActive(item),
  )
  const openNonFunctional = activeItems.filter(
    (item) => item.raw.category === 'non_functional' && !isConfirmedActive(item),
  )
  const openTechnical = activeItems.filter(
    (item) =>
      ['integration', 'constraint', 'platform', 'missing_information', 'dependency_assumption'].includes(item.raw.category)
      && !isConfirmedActive(item),
  )

  const functionalLines = functionalConfirmed.map(
    (item, idx) => `FR-${String(idx + 1).padStart(2, '0')} — ${item.description}`,
  )
  if (openFunctional.length) {
    functionalLines.push(
      '',
      'Unclear or needing clarification (To be confirmed)',
      ...openFunctional.map((item) => `- ${item.title}: To be confirmed.`),
    )
  }

  const nfrLines = nonFunctionalConfirmed.map(
    (item, idx) => `NFR-${String(idx + 1).padStart(2, '0')} — ${item.description}`,
  )
  if (openNonFunctional.length) {
    nfrLines.push(
      '',
      'Unclear quality expectations (To be confirmed)',
      ...openNonFunctional.map((item) => `- ${item.title}: To be confirmed.`),
    )
  }

  const technicalLines = [
    ...technicalConfirmed.map((item) => item.description),
    ...openTechnical.map((item) => `${item.title}: To be confirmed.`),
  ]

  const rejectedIds = new Set(rejectedItems.map((item) => item.raw.id))
  const byId = new Map(reviewedItems.map((item) => [item.raw.id, item]))
  const deliverableLines = []
  for (const del of deliverables) {
    const related = del.related_requirement_ids || []
    if (related.length > 0 && related.every((id) => rejectedIds.has(id))) {
      continue
    }
    if (related.length === 1 && byId.has(related[0])) {
      const reviewed = byId.get(related[0])
      if (reviewed.edited) {
        deliverableLines.push(`- ${reviewed.title}`)
        continue
      }
    }
    deliverableLines.push(`- ${del.title}`)
  }
  for (const item of activeItems) {
    if (item.decision === 'accepted' && !deliverables.some((d) => (d.related_requirement_ids || []).includes(item.raw.id))) {
      if (['functional', 'deliverable', 'non_functional'].includes(item.raw.category)) {
        deliverableLines.push(`- ${item.title}`)
      }
    }
  }

  const assumptionLines = [baseBrief.assumptions || 'No client-approved assumptions were identified.']
  if (rejectedItems.length) {
    assumptionLines.push(
      '',
      'Excluded by user review',
      ...rejectedItems.map((item) => `- ${item.title} (marked out of scope by reviewer)`),
    )
  }

  const questionBlocks = []
  if (Array.isArray(questions) && questions.length > 0) {
    const activeQuestions = questions.filter((q) => !rejectedIds.has(q.related_requirement_id))
    if (activeQuestions.length > 0) {
      questionBlocks.push(
        activeQuestions
          .map((q) => {
            const p = String(q.priority || 'important')
            const tag = p.charAt(0).toUpperCase() + p.slice(1).toLowerCase()
            return `- [${tag}] ${q.question}`
          })
          .join('\n'),
      )
    }
  } else if (baseBrief.open_questions && baseBrief.open_questions !== 'No unresolved questions were generated.') {
    questionBlocks.push(baseBrief.open_questions)
  }
  if (clarificationItems.length) {
    const extraQuestions = dedupeLines(
      clarificationItems.map((item) => `- Clarify "${item.title}": ${item.description}`),
    )
    questionBlocks.push(`Marked for clarification during review\n${extraQuestions.join('\n')}`)
  }

  const overview = objectives[0]?.description || baseBrief.project_overview || 'To be confirmed.'
  const objectivesText = objectives.length
    ? objectives.map((item, idx) => `OBJ-${String(idx + 1).padStart(2, '0')} — ${item.description}`).join('\n')
    : (baseBrief.objectives || 'To be confirmed.')

  const hasRoleRequirements = requirements.some((req) => req.category === 'user_role')
  const roleLines = rolesConfirmed.map((item) => {
    const label = item.title.replace(/^(?:user\s+role|role):\s*/i, '').trim()
    const desc = (item.description || '').trim()
    if (desc && desc.toLowerCase() !== label.toLowerCase() && desc.split(/\s+/).length >= 2) {
      return `- ${label ? `${label}: ${desc}` : desc}`
    }
    return `- ${label || desc}`
  })
  const userRolesText = hasRoleRequirements
    ? (dedupeLines(roleLines).join('\n') || 'To be confirmed.')
    : (baseBrief.user_roles_responsibilities || 'To be confirmed.')

  return {
    ...baseBrief,
    project_overview: overview,
    objectives: objectivesText,
    functional_requirements: functionalLines.join('\n').trim() || 'To be confirmed.',
    non_functional_requirements: nfrLines.join('\n').trim() || 'To be confirmed.',
    user_roles_responsibilities: userRolesText,
    technical_considerations: dedupeLines(technicalLines).join('\n') || 'To be confirmed.',
    deliverables: dedupeLines(deliverableLines).join('\n') || 'To be confirmed.',
    assumptions: assumptionLines.join('\n').trim(),
    open_questions: questionBlocks.join('\n\n').trim() || 'No unresolved questions were generated.',
  }
}

export function mergeBriefFields(reviewedBrief, manualBrief = null, manualEditedFields = []) {
  if (!manualBrief) return reviewedBrief
  const locked = Array.isArray(manualEditedFields) && manualEditedFields.length > 0
    ? new Set(manualEditedFields)
    : null
  if (!locked) return reviewedBrief
  const merged = { ...reviewedBrief }
  for (const key of Object.keys(reviewedBrief || {})) {
    if (locked.has(key) && typeof manualBrief[key] === 'string') {
      merged[key] = manualBrief[key]
    }
  }
  return merged
}
