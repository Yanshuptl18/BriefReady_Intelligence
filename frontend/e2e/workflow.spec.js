import { test, expect } from '@playwright/test'
import AxeBuilder from '@axe-core/playwright'
import { copyFile, readFile } from 'node:fs/promises'
import { inflateSync } from 'node:zlib'
import { analysisResponse } from '../src/testFixtures/analysisResponse.js'

const requestText = 'I need an accessible website for a neighborhood bakery. Customers should see opening hours.'

async function mockHealth(page) {
  await page.route('**/api/health', (route) => route.fulfill({
    status: 200,
    contentType: 'application/json',
    body: JSON.stringify({ status: 'healthy', application: 'BriefReady Intelligence', version: '0.1.0' }),
  }))
}

async function mockAnalysis(page, response = analysisResponse, delay = 0) {
  let submittedPayload
  await page.route('**/api/v1/analyze', async (route) => {
    submittedPayload = route.request().postDataJSON()
    if (delay) await new Promise((resolve) => setTimeout(resolve, delay))
    await route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(response) })
  })
  return () => submittedPayload
}

async function analyze(page, text = requestText) {
  await page.getByLabel('Paste the original client request').fill(text)
  await page.getByRole('button', { name: /Analyze request/ }).click()
  await expect(page.getByRole('heading', { name: 'Your brief, before the build.' })).toBeVisible()
}

function pdfTextContent(buffer) {
  const pdf = buffer.toString('latin1')
  const content = []
  let offset = 0
  while ((offset = pdf.indexOf('stream', offset)) !== -1) {
    const start = offset + 6 + (pdf[offset + 6] === '\r' ? 2 : 1)
    const end = pdf.indexOf('endstream', start)
    if (end < 0) break
    const header = pdf.slice(Math.max(0, offset - 300), offset)
    if (header.includes('/FlateDecode')) {
      try { content.push(inflateSync(buffer.subarray(start, end)).toString('latin1')) } catch { /* Non-content streams are ignored. */ }
    } else {
      content.push(pdf.slice(start, end))
    }
    offset = end + 9
  }
  return content.join('\n')
}

test.beforeEach(async ({ page }) => {
  await mockHealth(page)
})

test('completes API-backed review and labels AI, fallback, and demo responses accurately', async ({ page }) => {
  const getPayload = await mockAnalysis(page, { ...analysisResponse, execution_mode: 'ai', mode_warning: null }, 600)
  await page.goto('/')
  await page.getByLabel('Paste the original client request').fill(requestText)
  await page.getByLabel(/Project domain/).selectOption('web_development')
  await page.getByRole('button', { name: /Analyze request/ }).click()
  await expect(page.getByText('Analyzing the request')).toBeVisible()
  await expect(page.getByText('AI analysis', { exact: true }).first()).toBeVisible()
  expect(getPayload()).toEqual({ original_text: requestText, domain: 'web_development' })
  await expect(page.getByRole('heading', { name: 'Requirements', exact: true })).toBeVisible()
  await expect(page.getByText('Insufficient evidence')).toBeVisible()
  await expect(page.getByText('This detail was not provided in the original request.')).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Questions to ask' })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Deliverables checklist' })).toBeVisible()
  await expect(page.locator('#brief-title')).toHaveText('Project Brief')

  const fallback = { ...analysisResponse, execution_mode: 'fallback', mode_warning: 'Gemini quota is unavailable; deterministic fallback was used.' }
  await page.getByRole('button', { name: /Start new analysis/ }).first().click()
  await mockAnalysis(page, fallback)
  await analyze(page)
  await expect(page.getByText(/Gemini quota is unavailable/)).toBeVisible()
  await expect(page.getByText('Local fallback', { exact: true }).first()).toBeVisible()
  await expect(page.getByText('AI analysis', { exact: true })).toHaveCount(0)

  const demo = { ...analysisResponse, execution_mode: 'demo', demo_mode: true, mode_warning: 'Pre-authored demonstration only.' }
  await page.getByRole('button', { name: /Start new analysis/ }).first().click()
  await mockAnalysis(page, demo)
  await analyze(page)
  await expect(page.getByText('Demonstration data', { exact: true }).first()).toBeVisible()
  await expect(page.getByText(/not an analysis of the submitted request/i)).toBeVisible()
})

test('filters all requirement statuses and resets the working state for a new request', async ({ page }) => {
  const unclear = { ...analysisResponse.requirements[1], id: 'timeline', title: 'Target deadline', status: 'unclear', description: 'The request suggests a quick launch without a date.' }
  await mockAnalysis(page, { ...analysisResponse, requirements: [analysisResponse.requirements[0], unclear, analysisResponse.requirements[1]] })
  await page.goto('/')
  await analyze(page)
  await expect(page.locator('.requirement-card')).toHaveCount(3)

  await page.getByRole('button', { name: /^Confirmed/ }).click()
  await expect(page.locator('.requirement-card')).toHaveCount(1)
  await page.getByRole('button', { name: /^Unclear/ }).click()
  await expect(page.locator('.requirement-card')).toHaveCount(1)
  await expect(page.getByText('Target deadline')).toBeVisible()
  await page.getByRole('button', { name: /^Missing/ }).click()
  await expect(page.getByRole('heading', { name: 'Budget range', exact: true })).toBeVisible()
  await expect(page.getByText('This detail was not provided in the original request.')).toBeVisible()
  await page.getByRole('group', { name: 'Filter requirements by status' }).getByRole('button', { name: /^All/ }).click()
  await expect(page.locator('.requirement-card')).toHaveCount(3)

  const checklist = page.getByRole('region', { name: /Deliverables checklist/ })
  const checkbox = checklist.getByRole('checkbox')
  await checkbox.check()
  await expect(checklist.getByRole('progressbar')).toHaveAttribute('aria-valuenow', '1')
  await checkbox.uncheck()
  await expect(checklist.getByRole('progressbar')).toHaveAttribute('aria-valuenow', '0')
  await expect(checklist.getByText('Related: Business website')).toBeVisible()

  await page.getByRole('button', { name: /Start new analysis/ }).first().click()
  await expect(page.getByLabel('Paste the original client request')).toHaveValue('')
  await mockAnalysis(page, analysisResponse)
  await analyze(page, 'A second, clean request.')
  await expect(page.locator('.requirement-card')).toHaveCount(2)
  await expect(page.locator('.priority-filter-active')).toHaveText(/All/)
})

test('edits, saves, cancels, resets, copies, and exports the edited brief', async ({ page, context }) => {
  await context.grantPermissions(['clipboard-read', 'clipboard-write'])
  await mockAnalysis(page)
  await page.goto('/')
  await analyze(page)

  await page.getByRole('button', { name: /Edit brief/ }).click()
  await page.getByLabel('Objectives').fill('Unsaved text to discard.')
  await page.getByRole('button', { name: /Cancel edits/ }).click()
  await expect(page.locator('.brief-field p').nth(1)).toHaveText('I need a website for my business.')

  await page.getByRole('button', { name: /Edit brief/ }).click()
  await page.getByLabel('Objectives').fill('Customers need a clear bakery website.')
  await page.getByRole('button', { name: /Save changes/ }).click()
  await expect(page.locator('.brief-field p').nth(1)).toHaveText('Customers need a clear bakery website.')
  await expect(page.getByText(/saved in this page/i)).toBeVisible()

  await page.getByRole('button', { name: /Copy brief/ }).click()
  await expect(page.getByText(/Current brief copied to the clipboard/)).toBeVisible()
  await expect.poll(async () => page.evaluate(() => navigator.clipboard.readText())).toContain('Customers need a clear bakery website.')

  const downloadPromise = page.waitForEvent('download')
  await page.getByRole('button', { name: /Download PDF/ }).click()
  const download = await downloadPromise
  expect(download.suggestedFilename()).toMatch(/^briefready-project-brief-\d{4}-\d{2}-\d{2}\.pdf$/)
  const path = await download.path()
  expect(path).toBeTruthy()
  const pdf = await readFile(path)
  expect(pdf.subarray(0, 5).toString()).toBe('%PDF-')
  expect(pdf.toString('latin1')).toMatch(/\/Type \/Pages/)

  page.once('dialog', (dialog) => dialog.accept())
  await page.getByRole('button', { name: /Reset to generated/ }).click()
  await expect(page.locator('.brief-field p').nth(1)).toHaveText('I need a website for my business.')
  await expect(page.getByText(/Reset to generated/)).toBeVisible()
})

test('exports the currently visible unsaved long brief draft to a paginated PDF', async ({ page }, testInfo) => {
  await mockAnalysis(page)
  await page.goto('/')
  await analyze(page)
  await page.getByRole('button', { name: /Edit brief/ }).click()
  const marker = 'Unsaved PDF marker 8f17a3.'
  await page.getByLabel('Project overview').fill(`First page content marker. ${'Long project overview text for PDF pagination. '.repeat(90)} नमस्ते 中文 café 😀 ₹`)
  await page.getByLabel('Objectives').fill(marker)
  const downloadPromise = page.waitForEvent('download')
  await page.getByRole('button', { name: /Download PDF/ }).click()
  const download = await downloadPromise
  const path = await download.path()
  expect(path).toBeTruthy()
  const pdf = await readFile(path)
  expect(pdf.subarray(0, 5).toString()).toBe('%PDF-')
  expect(pdfTextContent(pdf)).toContain(marker)
  expect(pdfTextContent(pdf)).toContain('First page content marker.')
  expect(pdfTextContent(pdf)).toContain('Unicode text omitted from PDF')
  expect(pdfTextContent(pdf)).toContain('INR')
  expect(pdfTextContent(pdf).match(/PROJECT OVERVIEW/g)?.length).toBeGreaterThan(1)
  await copyFile(path, testInfo.outputPath('unsaved-long-brief.pdf'))
})

test('preserves input and reports backend errors without inventing analysis', async ({ page }) => {
  await page.route('**/api/v1/analyze', (route) => route.abort('failed'))
  await page.goto('/')
  const input = page.getByLabel('Paste the original client request')
  await input.fill('Private draft should stay in the form.')
  await page.getByRole('button', { name: /Analyze request/ }).click()
  await expect(page.getByRole('alert')).toContainText('Could not reach the BriefReady backend')
  await expect(input).toHaveValue('Private draft should stay in the form.')
  await expect(page.getByRole('heading', { name: 'Requirements' })).toHaveCount(0)
})

test('submits to a real local FastAPI process in fallback mode without credentials', async ({ page }) => {
  await page.unroute('**/api/health')
  await page.goto('/')
  await analyze(page, 'I need a website ready soon. Customers should be able to browse the menu. Budget is $5,000.')
  await expect(page.getByText('Local fallback', { exact: true }).first()).toBeVisible()
  await expect(page.getByText(/fallback/i).first()).toBeVisible()
  await expect(page.locator('#brief-title')).toHaveText('Project Brief')
  await expect(page.locator('.brief-field').filter({ has: page.getByRole('heading', { name: 'Budget' }) }).locator('p')).toContainText('$5,000')
})

test('has no critical or serious accessibility violations or heading-order issues on input and results screens', async ({ page }) => {
  await mockAnalysis(page)
  await page.goto('/')
  const inputResults = await new AxeBuilder({ page }).analyze()
  const summarize = (results) => results.violations
    .filter((item) => ['critical', 'serious'].includes(item.impact) || item.id === 'heading-order')
    .map((item) => ({ id: item.id, impact: item.impact, nodes: item.nodes.map((node) => ({ target: node.target, summary: node.failureSummary })) }))
  expect(summarize(inputResults), JSON.stringify(summarize(inputResults), null, 2)).toEqual([])

  await analyze(page)
  const resultsAudit = await new AxeBuilder({ page }).analyze()
  expect(summarize(resultsAudit), JSON.stringify(summarize(resultsAudit), null, 2)).toEqual([])
})

test('keyboard users can see focus on the first interactive control', async ({ page }) => {
  await page.goto('/')
  await page.keyboard.press('Tab')
  const focus = await page.evaluate(() => {
    const style = getComputedStyle(document.activeElement)
    return { tag: document.activeElement.tagName, outlineStyle: style.outlineStyle, outlineWidth: style.outlineWidth }
  })
  expect(focus.tag).not.toBe('BODY')
  expect(focus.outlineStyle).toBe('solid')
  expect(focus.outlineWidth).toBe('3px')
})

for (const width of [1440, 1280, 768, 390, 360]) {
  test(`keeps the review page within the ${width}px viewport`, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 })
    await mockAnalysis(page)
    await page.goto('/')
    await analyze(page)
    const dimensions = await page.evaluate(() => ({
      viewport: document.documentElement.clientWidth,
      document: document.documentElement.scrollWidth,
    }))
    expect(dimensions.document, `horizontal overflow at ${width}px`).toBeLessThanOrEqual(dimensions.viewport)
    await expect(page.locator('#brief-title')).toHaveText('Project Brief')
    await expect(page.getByRole('button', { name: /Download PDF/ })).toBeVisible()
  })
}

test('previews demo data without backend call, reviews requirements, highlights source, and exports reviewed PDF', async ({ page }) => {
  await page.route('**/api/v1/analyze', (route) => route.abort('failed'))
  await page.goto('/')
  await page.getByRole('button', { name: /Preview demo/ }).click()

  await expect(page.getByText('Demonstration data', { exact: true }).first()).toBeVisible()
  const cards = page.locator('.requirement-card')
  expect(await cards.count()).toBeGreaterThanOrEqual(2)

  const firstCard = cards.first()
  await firstCard.getByRole('button', { name: 'Show in source' }).click()
  await expect(page.locator('.source-card blockquote mark.source-highlight')).toBeVisible()

  await firstCard.getByRole('button', { name: 'Edit wording' }).click()
  const boxes = firstCard.locator('.req-edit-form input, .req-edit-form textarea')
  await boxes.nth(1).fill('Customers browse clothing products by category and size.')
  await firstCard.getByRole('button', { name: 'Save edit' }).click()

  await expect(firstCard.getByText(/Original extracted wording:/)).toBeVisible()
  await expect(page.locator('.brief-panel')).toContainText('Customers browse clothing products by category and size.')

  const downloadPromise = page.waitForEvent('download')
  await page.getByRole('button', { name: /Download PDF/ }).click()
  const download = await downloadPromise
  const path = await download.path()
  const pdf = await readFile(path)
  expect(pdfTextContent(pdf)).toContain('Customers browse clothing products by category and size.')
  expect(pdfTextContent(pdf)).toContain('Reviewer actions:')
})

test('long source card is keyboard-focusable, keyboard-scrollable, highlights spans, and passes Axe without violations', async ({ page }) => {
  const longSegment = 'Customers can filter catalog items by category and save favorite products. '
  const longRequest = `${requestText} ${longSegment.repeat(170)}`.slice(0, 12000)

  await mockAnalysis(page, {
    ...analysisResponse,
    execution_mode: 'fallback',
    verification_mode: 'deterministic',
    mode_warning: 'Local fallback was used.',
    requirements: [
      {
        ...analysisResponse.requirements[0],
        evidence_quote: requestText,
        evidence_spans: [
          { start: 0, end: requestText.length, quote: requestText, match_type: 'exact' },
        ],
      },
      ...analysisResponse.requirements.slice(1),
    ],
  })

  await page.setViewportSize({ width: 1280, height: 800 })
  await page.goto('/')
  await analyze(page, longRequest)

  const sourceCard = page.getByRole('region', { name: 'Original client request' })
  await expect(sourceCard).toBeVisible()
  await expect(sourceCard).toHaveAttribute('tabindex', '0')

  const isScrollable = await sourceCard.evaluate((el) => el.scrollHeight > el.clientHeight)
  expect(isScrollable).toBe(true)

  // Verify Axe reports zero violations (including scrollable-region-focusable and heading-order)
  const longAxe = await new AxeBuilder({ page }).analyze()
  expect(longAxe.violations, JSON.stringify(longAxe.violations, null, 2)).toEqual([])

  // Verify keyboard Tab reaches .source-card and PageDown scrolls it
  await page.getByRole('button', { name: /Retry AI analysis/ }).focus()
  let reachedSourceCard = false
  for (let step = 0; step < 12; step += 1) {
    await page.keyboard.press('Tab')
    if (await sourceCard.evaluate((el) => document.activeElement === el)) {
      reachedSourceCard = true
      break
    }
  }
  expect(reachedSourceCard).toBe(true)

  const beforeScroll = await sourceCard.evaluate((el) => el.scrollTop)
  await sourceCard.scrollIntoViewIfNeeded()
  await sourceCard.focus()
  await page.keyboard.press('ArrowDown')
  await page.keyboard.press('ArrowDown')
  await page.keyboard.press('PageDown')
  const afterScroll = await sourceCard.evaluate((el) => el.scrollTop)
  expect(afterScroll).toBeGreaterThan(beforeScroll)

  // Verify existing source highlighting and desktop/mobile layout remain intact
  await page.getByRole('button', { name: 'Show in source' }).first().click()
  await expect(page.locator('.source-card blockquote mark.source-highlight')).toHaveText(requestText)

  const desktopOverflow = await page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth)
  expect(desktopOverflow).toBe(true)

  await page.setViewportSize({ width: 390, height: 844 })
  const mobileOverflow = await page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth)
  expect(mobileOverflow).toBe(true)
})
