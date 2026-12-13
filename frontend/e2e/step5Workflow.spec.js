import { test, expect } from '@playwright/test'
import AxeBuilder from '@axe-core/playwright'
import { analysisResponse } from '../src/testFixtures/analysisResponse.js'

test('verifies select accessibility, scoped brief sync, and demo preview draft isolation in real browser', async ({ page }) => {
  await page.route('**/api/health', (route) => route.fulfill({
    status: 200,
    contentType: 'application/json',
    body: JSON.stringify({ status: 'healthy', application: 'BriefReady Intelligence', version: '0.1.0' }),
  }))

  await page.route('**/api/v1/analyze', (route) => route.fulfill({
    status: 200,
    contentType: 'application/json',
    body: JSON.stringify({
      ...analysisResponse,
      requirements: [
        {
          ...analysisResponse.requirements[0],
          id: 'fr-1',
          category: 'functional',
          title: 'Product browsing',
          description: 'Customers browse catalog.',
        },
        {
          ...analysisResponse.requirements[1],
          id: 'fr-2',
          category: 'functional',
          status: 'unclear',
          title: 'Optional loyalty widget',
          description: 'Customers earn loyalty points.',
        },
      ],
      clarification_questions: [
        {
          id: 'q1',
          question: 'Should optional loyalty rewards be included in v1?',
          priority: 'important',
          related_requirement_id: 'fr-2',
          reason: 'Scope boundary.',
          needs_human_review: true,
        },
      ],
      project_brief: {
        ...analysisResponse.project_brief,
        timeline: 'To be confirmed.',
        budget: 'To be confirmed.',
        open_questions: '- [Important] Should optional loyalty rewards be included in v1?',
      },
    }),
  }))

  await page.goto('/')

  // Verify domain select id and name
  const domainSelect = page.locator('#project-domain')
  await expect(domainSelect).toHaveAttribute('name', 'project_domain')

  // Opening Preview without a saved draft must leave localStorage empty after reload
  await page.getByRole('button', { name: /Preview demo/ }).click()
  await expect(page.locator('#requirement-category-filter')).toHaveAttribute('name', 'category_filter')
  await expect(page.locator('#requirement-review-filter')).toHaveAttribute('name', 'review_filter')
  expect(await page.evaluate(() => window.localStorage.getItem('briefready.workspaceDraft.v1'))).toBeNull()

  await page.reload()
  await expect(page.locator('#brief-title')).toHaveCount(0)

  // Submit real request, edit timeline manually, reject requirement, verify open_questions pruned and timeline kept
  await page.getByLabel('Paste the original client request').fill('Build clothing storefront with optional loyalty.')
  await page.getByRole('button', { name: /Analyze request/ }).click()
  await expect(page.locator('#brief-title')).toHaveText('Project Brief')

  await page.getByRole('button', { name: /Edit brief/ }).click()
  await page.getByLabel('Timeline').fill('Launch July 1, 2027')
  await page.getByRole('button', { name: /Save changes/ }).click()

  await page.getByRole('button', { name: 'Reject' }).nth(1).click()
  await expect(page.locator('.brief-panel')).toContainText('Launch July 1, 2027')
  await expect(page.locator('.brief-panel')).not.toContainText('Should optional loyalty rewards be included in v1?')

  // Opening Preview over an existing real draft preserves localStorage and restores via Back to saved draft
  await page.getByRole('button', { name: /Preview demo/ }).click()
  await expect(page.getByRole('heading', { name: 'Document ingestion, obligation extraction, and Q&A' })).toBeVisible()
  await page.getByRole('button', { name: /Edit brief/ }).click()
  await page.getByLabel('Timeline').fill('Demo temporary edit')
  await page.getByRole('button', { name: /Save changes/ }).click()

  await page.getByRole('button', { name: 'Back to saved draft' }).click()
  await expect(page.locator('.brief-panel')).toContainText('Launch July 1, 2027')
  await expect(page.locator('.brief-panel')).not.toContainText('Demo temporary edit')

  // Reloading after Preview confirms the real draft and manual edit stay intact
  await page.reload()
  await expect(page.locator('.brief-panel')).toContainText('Launch July 1, 2027')

  // Zero critical/serious Axe violations across interactive workspace
  const axe = await new AxeBuilder({ page }).analyze()
  const serious = axe.violations.filter((v) => ['critical', 'serious'].includes(v.impact))
  expect(serious, JSON.stringify(serious, null, 2)).toEqual([])
})
