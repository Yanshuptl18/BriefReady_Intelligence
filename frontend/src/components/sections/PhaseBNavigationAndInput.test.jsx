import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import App from '../../App.jsx'
import Navbar from '../layout/Navbar.jsx'
import HeroSection from './HeroSection.jsx'
import { analysisResponse } from '../../testFixtures/analysisResponse.js'

function installBackend(response = analysisResponse) {
  vi.stubGlobal('fetch', vi.fn(async (url) => {
    if (String(url).endsWith('/api/health')) {
      return { ok: true, status: 200, text: async () => JSON.stringify({ status: 'healthy', application: 'BriefReady' }) }
    }
    return { ok: true, status: 200, text: async () => JSON.stringify(response) }
  }))
}

describe('Phase B shell navigation, hero streamlining, and clear-input separation', () => {
  beforeEach(() => {
    window.localStorage.clear()
    vi.restoreAllMocks()
    vi.stubGlobal('confirm', vi.fn(() => true))
  })

  it('shows contextual navigation links once results exist and closes menu on Escape', async () => {
    installBackend()
    const user = userEvent.setup()
    const onMenuClose = vi.fn()
    const { rerender } = render(
      <Navbar
        menuOpen
        onMenuToggle={vi.fn()}
        onMenuClose={onMenuClose}
        onStart={vi.fn()}
        executionMode={null}
        hasResults={false}
      />
    )

    expect(screen.queryByRole('link', { name: 'Results' })).toBeNull()
    expect(screen.getByLabelText('Analysis mode: Backend analysis').tagName).toBe('SPAN')

    await user.keyboard('{Escape}')
    expect(onMenuClose).toHaveBeenCalledTimes(1)

    rerender(
      <Navbar
        menuOpen={false}
        onMenuToggle={vi.fn()}
        onMenuClose={onMenuClose}
        onStart={vi.fn()}
        executionMode="ai"
        hasResults
      />
    )

    expect(screen.getByRole('link', { name: 'Results' }).getAttribute('href')).toBe('#analysis-results')
    expect(screen.getByRole('link', { name: 'Brief' }).getAttribute('href')).toBe('#brief-title')
    expect(screen.getByLabelText('Analysis mode: AI-assisted').textContent).toContain('AI-assisted')
  })

  it('renders a non-orbital hero preview card and adapts secondary link when results exist', () => {
    const { container, rerender } = render(<HeroSection onStart={vi.fn()} hasResults={false} />)
    expect(container.querySelector('.visual-orbit')).toBeNull()
    expect(screen.getByRole('link', { name: /See how it works/i }).getAttribute('href')).toBe('#how-it-works')

    rerender(<HeroSection onStart={vi.fn()} hasResults />)
    expect(screen.getByRole('link', { name: /Jump to analysis results/i }).getAttribute('href')).toBe('#analysis-results')
  })

  it('clears only the textarea with Clear input while preserving active results and saved draft', async () => {
    installBackend()
    const user = userEvent.setup()
    render(<App />)

    const input = screen.getByLabelText('Paste the original client request')
    await user.type(input, 'Build a web portal with user accounts.')
    await user.click(screen.getByRole('button', { name: /Analyze request/i }))
    await screen.findByRole('heading', { name: 'Your brief, before the build.' })

    expect(screen.getByText(/Clear input empties only the text box/i)).toBeTruthy()

    await user.click(screen.getByRole('button', { name: 'Clear input' }))
    expect(input.value).toBe('')
    expect(screen.getByRole('heading', { name: 'Your brief, before the build.' })).toBeTruthy()

    await user.click(screen.getAllByRole('button', { name: 'Clear saved draft' })[0])
    await waitFor(() => {
      expect(screen.queryByRole('heading', { name: 'Your brief, before the build.' })).toBeNull()
    })
  })
})
