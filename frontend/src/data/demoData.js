export const SAMPLE_REQUEST =
  'Hi, we need an AI-powered document analysis platform for our compliance team. ' +
  'Analysts should be able to upload PDF and Word files, extract key obligations, and ask natural-language questions over those documents. ' +
  'We need client-facing dashboards and REST API integration with our internal CRM. ' +
  'Uploaded contracts include confidential client records, so stored files must be encrypted and must not be retained for external AI model training. ' +
  'External auditors should have public access without login, while only internal administrators may view uploaded documents. ' +
  'We expect high extraction accuracy and fast document processing, ideally ready by next month for an internal pilot, hosted in our cloud environment. ' +
  'Budget has not been finalized yet.'

function exactSpans(...quotes) {
  const spans = []
  for (const quote of quotes) {
    if (!quote) continue
    const start = SAMPLE_REQUEST.indexOf(quote)
    if (start >= 0) {
      spans.push({ start, end: start + quote.length, quote, match_type: 'exact' })
    }
  }
  return spans
}

export const DEMO_ANALYSIS_RESPONSE = {
  success: true,
  analysis_id: 'demo-preview',
  domain: 'ai_data_science',
  demo_mode: true,
  execution_mode: 'demo',
  verification_mode: 'demo',
  mode_warning: 'Pre-authored demonstration data showcasing BriefReady output; not generated from your own submitted text.',
  summary: 'Sample AI document analysis scoping preview demonstrating confirmed capabilities, security restrictions, access-control contradiction detection, unclear accuracy/hosting details, and missing budget and acceptance criteria.',
  requirements: [
    {
      id: 'demo-req-1',
      title: 'Document ingestion, obligation extraction, and Q&A',
      description: 'Allow compliance analysts to upload PDF and Word documents, extract contractual obligations, and ask natural-language questions over uploaded files.',
      category: 'functional',
      status: 'confirmed',
      evidence_quote: 'Analysts should be able to upload PDF and Word files, extract key obligations, and ask natural-language questions over those documents.',
      evidence_spans: exactSpans('Analysts should be able to upload PDF and Word files, extract key obligations, and ask natural-language questions over those documents.'),
      evidence_match_type: 'exact',
      verification_outcome: 'supported',
      verification_explanation: 'Sample: ingestion formats (PDF and Word) and core analyst workflows are explicitly requested.',
      confidence: 0.94,
      needs_human_review: false,
    },
    {
      id: 'demo-req-2',
      title: 'Client dashboards and CRM REST integration',
      description: 'Provide client-facing dashboards and integrate extracted data with the internal CRM via a REST API.',
      category: 'integration',
      status: 'confirmed',
      evidence_quote: 'We need client-facing dashboards and REST API integration with our internal CRM.',
      evidence_spans: exactSpans('We need client-facing dashboards and REST API integration with our internal CRM.'),
      evidence_match_type: 'exact',
      verification_outcome: 'supported',
      verification_explanation: 'Sample: dashboard visibility and REST CRM integration are directly specified, though CRM vendor endpoints still need documentation.',
      confidence: 0.9,
      needs_human_review: false,
    },
    {
      id: 'demo-req-3',
      title: 'Encryption and zero external AI training retention',
      description: 'Encrypt confidential uploaded contracts at rest and ensure files are never retained for external AI model training.',
      category: 'non_functional',
      non_functional_attribute: 'security_privacy',
      status: 'confirmed',
      evidence_quote: 'Uploaded contracts include confidential client records, so stored files must be encrypted and must not be retained for external AI model training.',
      evidence_spans: exactSpans('Uploaded contracts include confidential client records, so stored files must be encrypted and must not be retained for external AI model training.'),
      evidence_match_type: 'exact',
      verification_outcome: 'supported',
      verification_explanation: 'Sample: strict negative data-retention constraint and encryption obligation are verified in the source.',
      confidence: 0.95,
      needs_human_review: true,
    },
    {
      id: 'conflict-demo-access-1',
      title: 'Public auditor access without login',
      description: 'External auditors are described as needing public access to the platform without authentication.',
      category: 'constraint',
      status: 'unclear',
      evidence_quote: 'External auditors should have public access without login',
      evidence_spans: exactSpans('External auditors should have public access without login', 'only internal administrators may view uploaded documents.'),
      evidence_match_type: 'exact',
      verification_outcome: 'contradicted',
      verification_explanation: 'Sample conflict: public unauthenticated auditor access directly conflicts with restricting document viewing strictly to internal administrators.',
      confidence: 0.89,
      needs_human_review: true,
    },
    {
      id: 'conflict-demo-access-2',
      title: 'Internal administrator-only document access',
      description: 'Document viewing is simultaneously restricted exclusively to internal administrators.',
      category: 'user_role',
      status: 'unclear',
      evidence_quote: 'only internal administrators may view uploaded documents.',
      evidence_spans: exactSpans('only internal administrators may view uploaded documents.', 'External auditors should have public access without login'),
      evidence_match_type: 'exact',
      verification_outcome: 'contradicted',
      verification_explanation: 'Sample conflict: exclusive admin document viewing conflicts with unauthenticated public auditor access.',
      confidence: 0.89,
      needs_human_review: true,
    },
    {
      id: 'demo-req-6',
      title: 'Measurable AI accuracy and processing latency targets',
      description: 'High extraction accuracy and fast processing are requested without precision/recall benchmarks, latency SLAs, or document-size limits.',
      category: 'non_functional',
      non_functional_attribute: 'performance_response_time',
      status: 'unclear',
      evidence_quote: 'We expect high extraction accuracy and fast document processing',
      evidence_spans: exactSpans('We expect high extraction accuracy and fast document processing'),
      evidence_match_type: 'exact',
      verification_outcome: 'partially_supported',
      verification_explanation: 'Sample: "high accuracy" and "fast processing" are qualitative expectations that require measurable pilot thresholds.',
      confidence: 0.78,
      needs_human_review: true,
    },
    {
      id: 'demo-req-7',
      title: 'Pilot delivery window',
      description: 'Client aims for an internal pilot next month without specifying an exact launch date or readiness milestones.',
      category: 'timeline',
      status: 'unclear',
      evidence_quote: 'ideally ready by next month for an internal pilot',
      evidence_spans: exactSpans('ideally ready by next month for an internal pilot'),
      evidence_match_type: 'exact',
      verification_outcome: 'partially_supported',
      verification_explanation: 'Sample: relative timeframe ("next month") needs a concrete calendar target date and milestone plan.',
      confidence: 0.82,
      needs_human_review: true,
    },
    {
      id: 'demo-req-8',
      title: 'Cloud hosting and data residency expectations',
      description: 'Hosting in the client’s cloud environment is requested, without naming cloud provider, region, or private model endpoint requirements.',
      category: 'platform',
      status: 'unclear',
      evidence_quote: 'hosted in our cloud environment.',
      evidence_spans: exactSpans('hosted in our cloud environment.'),
      evidence_match_type: 'exact',
      verification_outcome: 'partially_supported',
      verification_explanation: 'Sample: cloud account ownership, VPC isolation, and managed vs. self-hosted LLM inference expectations remain unspecified.',
      confidence: 0.8,
      needs_human_review: true,
    },
    {
      id: 'demo-req-9',
      title: 'Missing information: Approved budget and monthly LLM ceiling',
      description: 'Project budget and ongoing AI API/infrastructure cost limits have not been determined.',
      category: 'missing_information',
      status: 'missing',
      evidence_quote: 'Budget has not been finalized yet.',
      evidence_spans: exactSpans('Budget has not been finalized yet.'),
      evidence_match_type: 'exact',
      verification_outcome: 'insufficient_evidence',
      verification_explanation: 'Sample: explicit budget note confirms pricing and token-cost limits remain unresolved.',
      confidence: 0.91,
      needs_human_review: true,
    },
    {
      id: 'demo-req-10',
      title: 'Missing information: Pilot acceptance criteria and UAT dataset',
      description: 'No formal evaluation dataset, human review workflow, or pilot sign-off criteria were provided.',
      category: 'missing_information',
      status: 'missing',
      evidence_quote: null,
      evidence_spans: [],
      evidence_match_type: 'none',
      verification_outcome: 'insufficient_evidence',
      verification_explanation: 'Sample: pilot exit metrics and golden benchmark contracts were omitted from the request.',
      confidence: 0.84,
      needs_human_review: true,
    },
  ],
  clarification_questions: [
    {
      id: 'demo-q-1',
      question: 'Should external auditors have scoped, authenticated read-only views or are all uploaded contracts restricted strictly to internal administrators?',
      priority: 'blocking',
      related_requirement_id: 'conflict-demo-access-1',
      reason: 'The request contains conflicting rules between public unauthenticated auditor access and internal-admin-only document viewing.',
      expected_clarification: 'Explicit RBAC matrix defining what each role can view without exposing confidential contracts.',
      needs_human_review: true,
    },
    {
      id: 'demo-q-2',
      question: 'Which zero-retention AI provider or private cloud VPC deployment satisfies your confidential contract policy?',
      priority: 'blocking',
      related_requirement_id: 'demo-req-3',
      reason: 'External AI training opt-out and cloud residency rules determine which inference backend can legally process uploaded files.',
      expected_clarification: 'Named cloud provider (AWS/Azure/GCP), data-residency region, and approved model hosting approach.',
      needs_human_review: true,
    },
    {
      id: 'demo-q-3',
      question: 'What minimum obligation extraction accuracy, latency target, and labeled benchmark documents define pilot acceptance?',
      priority: 'important',
      related_requirement_id: 'demo-req-6',
      reason: 'Qualitative goals like "high accuracy" and "fast processing" must become testable metrics before pilot sign-off.',
      expected_clarification: 'Target precision/recall benchmark, max processing seconds per PDF, and sample contract count for UAT.',
      needs_human_review: true,
    },
    {
      id: 'demo-q-4',
      question: 'What target calendar date for the internal pilot and approved budget range apply to Phase 1?',
      priority: 'important',
      related_requirement_id: 'demo-req-9',
      reason: 'Relative timing ("next month") and unfinalized budget prevent locking v1 deliverables and CRM integration scope.',
      expected_clarification: 'Fixed pilot launch date and estimated development plus monthly inference budget range.',
      needs_human_review: true,
    },
    {
      id: 'demo-q-5',
      question: 'Which CRM platform APIs exist today, and should OCR for scanned image-only PDFs be included in the pilot?',
      priority: 'minor',
      related_requirement_id: 'demo-req-2',
      reason: 'CRM webhook/REST schemas and scanned-PDF OCR support affect ingestion pipeline effort.',
      expected_clarification: 'CRM platform name plus whether pilot PDFs are text-based or scanned images.',
      needs_human_review: false,
    },
  ],
  deliverables: [
    {
      id: 'demo-del-1',
      title: 'Confirm PDF & Word ingestion formats with compliance team',
      description: 'Baseline text-based PDF and DOCX parser scope confirmed for analyst uploads.',
      completed: true,
      related_requirement_ids: ['demo-req-1'],
      priority: 'important',
      needs_confirmation: false,
      needs_human_review: false,
      evidence_quote: 'Analysts should be able to upload PDF and Word files',
      source_status: 'confirmed',
      verification_outcome: 'supported',
    },
    {
      id: 'demo-del-2',
      title: 'Resolve auditor vs. administrator RBAC policy',
      description: 'Eliminate the contradiction between unauthenticated auditor access and admin-only document viewing.',
      completed: false,
      related_requirement_ids: ['conflict-demo-access-1', 'conflict-demo-access-2'],
      priority: 'blocking',
      needs_confirmation: true,
      needs_human_review: true,
      evidence_quote: 'only internal administrators may view uploaded documents.',
      source_status: 'unclear',
      verification_outcome: 'contradicted',
    },
    {
      id: 'demo-del-3',
      title: 'Encrypted document store & AI obligation/Q&A pipeline',
      description: 'Zero-training-retention extraction and question-answering pipeline over uploaded contracts.',
      completed: false,
      related_requirement_ids: ['demo-req-1', 'demo-req-3'],
      priority: 'important',
      needs_confirmation: false,
      needs_human_review: false,
      evidence_quote: 'extract key obligations, and ask natural-language questions over those documents.',
      source_status: 'confirmed',
      verification_outcome: 'supported',
    },
    {
      id: 'demo-del-4',
      title: 'Client dashboard & CRM REST API connector',
      description: 'Expose compliance status summaries to client dashboards and sync structured obligations into internal CRM.',
      completed: false,
      related_requirement_ids: ['demo-req-2'],
      priority: 'important',
      needs_confirmation: false,
      needs_human_review: false,
      evidence_quote: 'We need client-facing dashboards and REST API integration with our internal CRM.',
      source_status: 'confirmed',
      verification_outcome: 'supported',
    },
    {
      id: 'demo-del-5',
      title: 'Finalize pilot accuracy SLA, cloud VPC specs, and budget',
      description: 'Document benchmark acceptance dataset, target latency, cloud environment, and approved budget.',
      completed: false,
      related_requirement_ids: ['demo-req-6', 'demo-req-8', 'demo-req-9', 'demo-req-10'],
      priority: 'blocking',
      needs_confirmation: true,
      needs_human_review: true,
      evidence_quote: 'Budget has not been finalized yet.',
      source_status: 'missing',
      verification_outcome: 'insufficient_evidence',
    },
  ],
  project_brief: {
    project_overview: 'Design and scope an AI-powered compliance document analysis platform supporting PDF and Word contract ingestion, obligation extraction, Q&A, CRM REST integration, and client dashboards without training external AI models on confidential files.',
    objectives: 'OBJ-01 — Enable compliance analysts to extract contractual obligations and query uploaded PDF/Word contracts, surface results in client dashboards, and sync structured records with the internal CRM.',
    functional_requirements:
      'FR-01 — Upload PDF and Word contracts, extract obligations, and support natural-language document Q&A.\n' +
      'FR-02 — Client-facing compliance dashboards and REST API integration with internal CRM.\n\n' +
      'Unclear or conflicting scope (To be confirmed)\n' +
      '- Public auditor access vs. internal-admin-only document viewing: Contradiction requires client resolution before RBAC build.',
    non_functional_requirements:
      'NFR-01 — Encrypt stored confidential contract files and guarantee zero data retention for external AI model training.\n\n' +
      'Unclear quality expectations (To be confirmed)\n' +
      '- Extraction accuracy thresholds and document processing latency SLAs: To be confirmed.',
    user_roles_responsibilities:
      '- Compliance Analysts: Upload contracts, trigger obligation extraction, and run document Q&A.\n' +
      '- Internal Administrators & External Auditors: Conflicting viewing permissions; To be confirmed pending RBAC sign-off.',
    technical_considerations:
      'Confidential files forbid external training retention; hosting cloud provider, VPC region, and zero-retention LLM architecture require confirmation alongside CRM REST specifications.',
    deliverables:
      '- Confirm PDF & Word ingestion formats with compliance team (Completed)\n' +
      '- Resolve auditor vs. administrator RBAC policy\n' +
      '- Encrypted document store & AI obligation/Q&A pipeline\n' +
      '- Client dashboard & CRM REST API connector\n' +
      '- Finalize pilot accuracy SLA, cloud VPC specs, and budget',
    timeline: 'Client requested an internal pilot "by next month"; exact calendar deadline: To be confirmed.',
    budget: 'To be confirmed (not yet finalized by client).',
    assumptions: 'No client-approved assumptions are treated as confirmed scope; OCR for scanned PDFs and CRM API schema details remain unverified.',
    open_questions:
      '- [Blocking] Should external auditors have scoped, authenticated read-only views or are all uploaded contracts restricted strictly to internal administrators?\n' +
      '- [Blocking] Which zero-retention AI provider or private cloud VPC deployment satisfies your confidential contract policy?\n' +
      '- [Important] What minimum obligation extraction accuracy, latency target, and labeled benchmark documents define pilot acceptance?\n' +
      '- [Important] What target calendar date for the internal pilot and approved budget range apply to Phase 1?\n' +
      '- [Minor] Which CRM platform APIs exist today, and should OCR for scanned image-only PDFs be included in the pilot?',
  },
}
