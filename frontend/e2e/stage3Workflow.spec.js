import { test, expect } from '@playwright/test'
import AxeBuilder from '@axe-core/playwright'
import { readFile } from 'node:fs/promises'
import { analysisResponse } from '../src/testFixtures/analysisResponse.js'

const fortyItems = Array.from({ length: 40 }, (_, i) => ({
  id: `req-${i + 1}`,
  title: `Requirement ${i + 1}`,
  description: `Specification detail for requirement ${i + 1}.`,
  category: ['functional', 'non_functional', 'integration', 'platform'][i % 4],
  status: ['confirmed', 'unclear', 'missing'][i % 3],
  evidence_quote: i % 3 === 2 ? null : `Source statement ${i + 1}.`,
  evidence_spans: i % 3 === 2 ? [] : [{ start: i * 5, end: i * 5 + 10, quote: `Source statement ${i + 1}.`, match_type: 'exact' }],
  evidence_match_type: i % 3 === 2 ? 'none' : 'exact',
  verification_outcome: i % 3 === 0 ? 'supported' : i % 3 === 1 ? 'partially_supported' : 'insufficient_evidence',
  verification_explanation: 'Grounded explanation.',
  confidence: null,
  needs_human_review: i % 3 !== 0,
}))

test('search, combined filters, 40 requirements, persistence across reload, exports, and retry recovery', async ({ page }) => {
  await page.route('**/api/health', (route) => route.fulfill({
    status: 200,
    contentType: 'application/json',
    body: JSON.stringify({ status: 'healthy', application: 'BriefReady Intelligence', version: '0.1.0' }),
  }))

  let calls = 0
  await page.route('**/api/v1/analyze', async (route) => {
    calls += 1
    if (calls === 1) {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ ...analysisResponse, analysis_id: 'large-e2e', requirements: fortyItems }),
      })
      return
    }
    await route.fulfill({
      status: 503,
      contentType: 'application/json',
      body: JSON.stringify({ error: { message: 'Temporary AI gateway timeout.' } }),
    })
  })

  await page.goto('/')
  await page.getByLabel('Paste the original client request').fill('Complex 40 requirement request.')
  await page.getByRole('button', { name: /Analyze request/ }).click()
  await expect(page.locator('.requirement-card')).toHaveCount(40)

  // Combined search + category + review filters
  await page.getByLabel('Search requirements').fill('Requirement 25')
  await page.getByLabel('Filter by category').selectOption('functional')
  await page.getByLabel('Filter by review state').selectOption('unreviewed')
  await expect(page.getByText('Showing 1 of 40 requirements')).toBeVisible()

  // Clear filters and verify count returns to 40
  await page.getByRole('button', { name: 'Clear filters' }).click()
  await expect(page.locator('.requirement-card')).toHaveCount(40)

  // Retry fails safely without discarding existing workspace results
  await page.getByRole('button', { name: 'Retry AI analysis' }).click()
  await expect(page.getByText(/Retry failed while preserving your existing results/)).toBeVisible()
  await expect(page.locator('.requirement-card')).toHaveCount(40)

  // Review + edit brief + reload persistence
  await page.getByRole('button', { name: 'Accept' }).first().click()
  await page.locator('.checklist-item input[type="checkbox"]').first().click()
  await page.getByRole('button', { name: /Edit brief/ }).click()
  await page.getByLabel('Objectives').fill('Persisted Stage 3 objective across reload.')
  await page.getByRole('button', { name: /Save changes/ }).click()

  await page.reload()
  await expect(page.getByText('Persisted Stage 3 objective across reload.')).toBeVisible()
  await expect(page.locator('.checklist-item input[type="checkbox"]').first()).toBeChecked()

  // Export Markdown & JSON reflecting reviewed/edited state
  const mdDownloadPromise = page.waitForEvent('download')
  await page.getByRole('button', { name: 'Export Markdown' }).click()
  const mdDownload = await mdDownloadPromise
  const mdContent = await readFile(await mdDownload.path(), 'utf-8')
  expect(mdContent).toContain('# BriefReady Intelligence — Project Brief')
  expect(mdContent).toContain('Persisted Stage 3 objective across reload.')

  const jsonDownloadPromise = page.waitForEvent('download')
  await page.getByRole('button', { name: 'Export JSON' }).click()
  const jsonDownload = await jsonDownloadPromise
  const jsonParsed = JSON.parse(await readFile(await jsonDownload.path(), 'utf-8'))
  expect(jsonParsed.project_brief.objectives).toBe('Persisted Stage 3 objective across reload.')
  expect(jsonParsed.requirements[0].review_decision).toBe('accepted')
  expect(jsonParsed.deliverables[0].completed).toBe(true)

  // Axe accessibility audit on Stage 3 expanded workspace
  const axe = await new AxeBuilder({ page }).analyze()
  const serious = axe.violations.filter((v) => ['critical', 'serious'].includes(v.impact))
  expect(serious, JSON.stringify(serious, null, 2)).toEqual([])

  // Clear saved draft and confirm clean fresh workspace
  page.once('dialog', (dialog) => dialog.accept())
  await page.getByRole('button', { name: 'Clear saved draft' }).first().click()
  await expect(page.locator('#brief-title')).toHaveCount(0)
})
