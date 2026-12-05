import { test, expect } from '@playwright/test'

const cases = [
  { label: 'small', text: 'I need a website for a bakery.', limitMs: 5_000 },
  { label: 'medium', text: 'I need an accessible website for a bakery. '.repeat(25), limitMs: 5_000 },
  { label: 'large', text: 'I need an accessible website for a bakery. '.repeat(400), limitMs: 10_000 },
]

for (const sample of cases) {
  test(`fallback API handles ${sample.label} request within the local budget`, async ({ request }) => {
    const started = performance.now()
    const response = await request.post('http://127.0.0.1:8001/api/v1/analyze', {
      data: { original_text: sample.text, domain: 'web_development' },
      timeout: 15_000,
    })
    const elapsedMs = Math.round(performance.now() - started)
    expect(response.status()).toBe(200)
    const body = await response.json()
    expect(body.success).toBe(true)
    expect(body.execution_mode).toBe('fallback')
    expect(body.project_brief).toHaveProperty('project_overview')
    console.log(`Fallback performance (${sample.label}, ${sample.text.length} chars): ${elapsedMs} ms`)
    expect(elapsedMs, `${sample.label} fallback request took ${elapsedMs} ms`).toBeLessThan(sample.limitMs)
  })
}
