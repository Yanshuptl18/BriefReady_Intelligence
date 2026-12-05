export const SAMPLE_REQUEST = 'Hi, I need a website for my small online clothing business. Customers should be able to browse products and place orders. I also want an admin dashboard to manage products. The website should be ready quickly. It should work well on mobile. I am not sure which payment provider to use yet.'

export const demoAnalysis = {
  label: 'DEMONSTRATION DATA',
  domain: 'Web Development',
  sourceRequest: SAMPLE_REQUEST,
  requirements: [
    { id: 'website', name: 'Clothing business website', description: 'A website for the client’s small online clothing business.', status: 'Confirmed', evidence: 'I need a website for my small online clothing business.', verificationOutcome: 'Supported', explanation: 'The request explicitly asks for a website for the clothing business.' },
    { id: 'browse-products', name: 'Product browsing', description: 'Customers should be able to browse products.', status: 'Confirmed', evidence: 'Customers should be able to browse products', verificationOutcome: 'Supported', explanation: 'The requested customer action is stated directly.' },
    { id: 'place-orders', name: 'Order placement', description: 'Customers should be able to place orders.', status: 'Confirmed', evidence: 'place orders', verificationOutcome: 'Supported', explanation: 'Order placement is explicitly requested; payment provider details remain open.' },
    { id: 'admin-dashboard', name: 'Product administration', description: 'An admin dashboard to manage products.', status: 'Confirmed', evidence: 'I also want an admin dashboard to manage products.', verificationOutcome: 'Supported', explanation: 'Both the dashboard and its stated purpose appear in the request.' },
    { id: 'timeline', name: 'Delivery timeframe', description: 'The client wants the website ready quickly, but no target date is given.', status: 'Unclear', evidence: 'The website should be ready quickly.', verificationOutcome: 'Supported', explanation: 'The urgency is stated, but “quickly” does not define a measurable deadline.' },
    { id: 'mobile-experience', name: 'Mobile experience', description: 'The client wants the website to work well on mobile, but the expected experience is not defined.', status: 'Unclear', evidence: 'It should work well on mobile.', verificationOutcome: 'Supported', explanation: 'The request supports mobile compatibility, but “work well” has no measurable acceptance criteria.' },
    { id: 'payment-provider', name: 'Payment provider', description: 'The provider for payment processing has not been selected.', status: 'Missing', evidence: 'I am not sure which payment provider to use yet.', verificationOutcome: 'Insufficient evidence', explanation: 'The quote confirms the provider is undecided; it does not identify a selected provider.' },
  ],
  questions: [
    { id: 'payment-question', text: 'Which payment provider would you like to use for customer orders?', priority: 'Blocking', reason: 'A provider choice is needed before payment processing can be scoped.' },
    { id: 'deadline-question', text: 'What launch date or target timeframe should the project plan around?', priority: 'Important', reason: '“Ready quickly” does not give the team a date to plan against.' },
    { id: 'mobile-question', text: 'Are there particular mobile devices or behaviors that “work well” should cover?', priority: 'Minor', reason: 'A little more detail could make mobile acceptance easier to review.' },
  ],
  deliverables: [
    { id: 'storefront', label: 'Online clothing business website' },
    { id: 'catalog', label: 'Customer product browsing' },
    { id: 'orders', label: 'Customer order placement' },
    { id: 'admin', label: 'Admin dashboard for product management' },
    { id: 'mobile', label: 'Mobile-friendly website experience' },
  ],
  brief: {
    projectOverview: 'Create a website for a small online clothing business.',
    objectives: 'Let customers browse products and place orders. Provide an admin dashboard for managing products.',
    functionalRequirements: 'Customer product browsing\nCustomer order placement\nAdmin dashboard for product management',
    nonFunctionalRequirements: 'The website should work well on mobile. Specific mobile acceptance criteria: To be confirmed.',
    technicalConsiderations: 'Payment provider: To be confirmed.',
    deliverables: 'Online clothing business website\nProduct browsing\nOrder placement\nAdmin dashboard for product management\nMobile-friendly experience',
    timeline: 'The client wants the website ready quickly. Target date: To be confirmed.',
    budget: 'To be confirmed.',
    assumptions: 'No additional assumptions are treated as confirmed. Clarify unresolved implementation choices with the client.',
    openQuestions: 'Which payment provider should be used?\nWhat launch date should the project plan around?\nWhat should “work well on mobile” mean for acceptance?',
  },
}

export const BRIEF_FIELDS = [
  { key: 'projectOverview', label: 'Project overview' },
  { key: 'objectives', label: 'Objectives' },
  { key: 'functionalRequirements', label: 'Functional requirements' },
  { key: 'nonFunctionalRequirements', label: 'Non-functional requirements' },
  { key: 'technicalConsiderations', label: 'Technical considerations' },
  { key: 'deliverables', label: 'Deliverables' },
  { key: 'timeline', label: 'Timeline' },
  { key: 'budget', label: 'Budget' },
  { key: 'assumptions', label: 'Assumptions' },
  { key: 'openQuestions', label: 'Open questions' },
]
