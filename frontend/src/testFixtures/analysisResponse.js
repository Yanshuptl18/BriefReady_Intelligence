export const analysisResponse = {
  success: true,
  analysis_id: 'analysis-test-01',
  domain: 'web_development',
  demo_mode: false,
  execution_mode: 'fallback',
  mode_warning: 'Gemini is unavailable; local fallback was used.',
  verification_mode: 'deterministic',
  requirements: [
    {
      id: 'website', title: 'Business website', description: 'A website for a small business.', category: 'project_objective',
      status: 'confirmed', evidence_quote: 'I need a website for my business.', evidence_match_type: 'exact',
      verification_outcome: 'supported', verification_explanation: 'The request explicitly asks for a website.',
      confidence: null, needs_human_review: false,
    },
    {
      id: 'budget', title: 'Budget range', description: 'Budget range was not provided.', category: 'missing_information',
      status: 'missing', evidence_quote: null, evidence_match_type: 'none',
      verification_outcome: 'insufficient_evidence', verification_explanation: 'No budget was stated.',
      confidence: null, needs_human_review: true,
    },
  ],
  clarification_questions: [
    {
      id: 'question-budget', question: 'What budget range should we plan around?', priority: 'important',
      related_requirement_id: 'budget', reason: 'The budget is missing.', expected_clarification: 'An approximate budget range.', needs_human_review: true,
    },
  ],
  deliverables: [
    {
      id: 'deliverable-website', title: 'Business website', description: 'Build the requested website.', completed: false,
      related_requirement_ids: ['website'], priority: 'important', needs_confirmation: false, needs_human_review: false,
      evidence_quote: 'I need a website for my business.', source_status: 'confirmed', verification_outcome: 'supported',
    },
  ],
  project_brief: {
    project_overview: 'A website for a small business.', objectives: 'I need a website for my business.',
    functional_requirements: '[Confirmed / supported; website] Business website.',
    non_functional_requirements: 'To be confirmed.', technical_considerations: 'To be confirmed.',
    user_roles_responsibilities: 'Customers can browse products.',
    deliverables: 'Business website.', timeline: 'To be confirmed.', budget: 'To be confirmed.',
    assumptions: 'No assumptions are treated as confirmed.', open_questions: 'What budget range should we plan around?',
  },
  summary: 'Local deterministic fallback analysis completed.',
}
