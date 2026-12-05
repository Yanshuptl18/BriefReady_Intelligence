import { test, expect } from '@playwright/test'

const backendUrl = 'http://127.0.0.1:8001'

test('versioned health endpoint is available without Gemini credentials', async ({ request }) => {
  const response = await request.get(`${backendUrl}/api/v1/health`)
  expect(response.status()).toBe(200)
  expect(await response.json()).toEqual({
    status: 'healthy',
    application: 'BriefReady Intelligence',
    version: '0.1.0',
  })
})

test('favicon is served as an SVG without a missing asset response', async ({ request }) => {
  const response = await request.get('/favicon.svg')
  expect(response.status()).toBe(200)
  expect(response.headers()['content-type']).toContain('image/svg+xml')
  expect(await response.text()).toContain('<svg')
})

test('CORS allows the configured frontend origin without wildcard or credentials', async ({ request }) => {
  const response = await request.fetch(`${backendUrl}/api/v1/analyze`, {
    method: 'OPTIONS',
    headers: {
      Origin: 'https://brief-ready-intelligence.vercel.app',
      'Access-Control-Request-Method': 'POST',
      'Access-Control-Request-Headers': 'content-type',
    },
  })
  expect(response.status()).toBe(200)
  expect(response.headers()['access-control-allow-origin']).toBe('https://brief-ready-intelligence.vercel.app')
  expect(response.headers()['access-control-allow-origin']).not.toBe('*')
  expect(response.headers()).not.toHaveProperty('access-control-allow-credentials')
})

test('CORS denies an origin outside the configured allowlist', async ({ request }) => {
  const response = await request.fetch(`${backendUrl}/api/v1/analyze`, {
    method: 'OPTIONS',
    headers: {
      Origin: 'https://untrusted.example',
      'Access-Control-Request-Method': 'POST',
      'Access-Control-Request-Headers': 'content-type',
    },
  })
  expect(response.headers()).not.toHaveProperty('access-control-allow-origin')
})

test('invalid and oversized client messages receive safe validation errors', async ({ request }) => {
  const empty = await request.post(`${backendUrl}/api/v1/analyze`, {
    data: { original_text: '   ', domain: 'web_development' },
  })
  expect(empty.status()).toBe(422)

  const privateMarker = 'oversized-private-marker'
  const oversized = await request.post(`${backendUrl}/api/v1/analyze`, {
    data: { original_text: `${privateMarker}${'x'.repeat(20_001)}`, domain: 'web_development' },
  })
  expect(oversized.status()).toBe(422)
  expect(await oversized.text()).not.toContain(privateMarker)
})

test('real analyze endpoint completes with deterministic fallback and no API key', async ({ request }) => {
  const response = await request.post(`${backendUrl}/api/v1/analyze`, {
    data: {
      original_text: 'I need a bakery website with opening hours.',
      domain: 'web_development',
    },
  })
  expect(response.status()).toBe(200)
  const body = await response.json()
  expect(body.success).toBe(true)
  expect(body.execution_mode).toBe('fallback')
  expect(body.demo_mode).toBe(false)
  expect(body.project_brief).toHaveProperty('project_overview')
})

test('clothing-store workflow returns distinct grounded requirements and unresolved provider and budget', async ({ request }) => {
  const response = await request.post(`${backendUrl}/api/v1/analyze`, {
    data: {
      original_text: 'Hi, I need a web application for my small online clothing business. Customers should be able to create accounts, browse products, add items to a cart, and place orders. I also need payment integration. The website should work well on mobile devices. I want an admin dashboard where I can manage products and orders. I would like it completed within two months. My budget is not finalized yet.',
      domain: 'web_development',
    },
  })
  expect(response.status()).toBe(200)
  const body = await response.json()
  expect(body.execution_mode).toBe('fallback')
  const details = body.requirements.map((item) => `${item.title} ${item.description}`).join(' ').toLowerCase()
  expect(details).toContain('create accounts')
  expect(details).toContain('browse products')
  expect(details).toContain('items to a cart')
  expect(details).toContain('place orders')
  expect(details).toContain('payment integration')
  expect(details).toContain('mobile devices')
  expect(details).toContain('admin dashboard')
  expect(details).toContain('two months')
  expect(body.clarification_questions.some((item) => /payment provider/i.test(item.question))).toBe(true)
  expect(body.clarification_questions.some((item) => /budget/i.test(item.question))).toBe(true)
  expect(body.requirements.some((item) => item.category === 'budget' && item.status === 'confirmed')).toBe(false)
  expect(JSON.stringify(body).toLowerCase()).not.toContain('stripe')
})

test('contradictory access request preserves both sides and asks a blocking question', async ({ request }) => {
  const response = await request.post(`${backendUrl}/api/v1/analyze`, {
    data: {
      original_text: 'The website must be completely public, but only approved members can access any page.',
      domain: 'web_development',
    },
  })
  expect(response.status()).toBe(200)
  const body = await response.json()
  const conflicts = body.requirements.filter((item) => item.verification_outcome === 'contradicted')
  expect(conflicts).toHaveLength(2)
  expect(conflicts.every((item) => item.status === 'unclear' && item.needs_human_review)).toBe(true)
  expect(conflicts.some((item) => item.evidence_quote.includes('completely public'))).toBe(true)
  expect(conflicts.some((item) => item.evidence_quote.includes('approved members'))).toBe(true)
  expect(body.clarification_questions.some((item) => item.priority === 'blocking' && /publicly accessible/i.test(item.question))).toBe(true)
})
