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

test('CORS allows the configured frontend origin without wildcard or credentials', async ({ request }) => {
  const response = await request.fetch(`${backendUrl}/api/v1/analyze`, {
    method: 'OPTIONS',
    headers: {
      Origin: 'https://briefready-example.vercel.app',
      'Access-Control-Request-Method': 'POST',
      'Access-Control-Request-Headers': 'content-type',
    },
  })
  expect(response.status()).toBe(200)
  expect(response.headers()['access-control-allow-origin']).toBe('https://briefready-example.vercel.app')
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
