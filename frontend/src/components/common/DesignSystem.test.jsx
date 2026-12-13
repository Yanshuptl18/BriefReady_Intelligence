import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import Badge from './Badge.jsx'
import Button from './Button.jsx'
import EmptyState from './EmptyState.jsx'
import NoticeBanner from './NoticeBanner.jsx'
import SectionHeader from './SectionHeader.jsx'
import SegmentedControl from './SegmentedControl.jsx'

describe('Phase A design system shared components', () => {
  it('renders Button variants, sizes, and disabled state without breaking defaults', async () => {
    const user = userEvent.setup()
    const onClick = vi.fn()
    render(
      <div>
        <Button onClick={onClick}>Primary action</Button>
        <Button variant="secondary" size="sm">Compact secondary</Button>
        <Button variant="danger" disabled>Delete item</Button>
      </div>
    )

    const primary = screen.getByRole('button', { name: 'Primary action' })
    expect(primary.className).toContain('button')
    expect(primary.className).toContain('button-primary')
    await user.click(primary)
    expect(onClick).toHaveBeenCalledTimes(1)

    const secondary = screen.getByRole('button', { name: 'Compact secondary' })
    expect(secondary.className).toContain('button-secondary')
    expect(secondary.className).toContain('button-sm')

    const danger = screen.getByRole('button', { name: 'Delete item' })
    expect(danger.className).toContain('button-danger')
    expect(danger.disabled).toBe(true)
  })

  it('renders semantic Badge tones and neutral default', () => {
    render(
      <div>
        <Badge>Default</Badge>
        <Badge tone="confirmed">Confirmed</Badge>
        <Badge tone="contradicted">Contradicted</Badge>
        <Badge tone="review">Human review</Badge>
      </div>
    )

    expect(screen.getByText('Default').className).toContain('badge-neutral')
    expect(screen.getByText('Confirmed').className).toContain('badge-confirmed')
    expect(screen.getByText('Contradicted').className).toContain('badge-contradicted')
    expect(screen.getByText('Human review').className).toContain('badge-review')
  })

  it('renders EmptyState with configurable heading hierarchy and optional actions', () => {
    const { container } = render(
      <div>
        <EmptyState title="No brief yet" text="Submit a request to generate results." />
        <EmptyState
          title="No matches"
          text="Try clearing filters."
          headingLevel={4}
          actions={<Button variant="quiet" size="sm">Reset filter</Button>}
        />
      </div>
    )

    expect(container.querySelector('h3.empty-state-title')?.textContent).toBe('No brief yet')
    expect(container.querySelector('h4.empty-state-title')?.textContent).toBe('No matches')
    expect(screen.getByRole('button', { name: 'Reset filter' })).toBeTruthy()
  })

  it('renders SectionHeader with optional eyebrow, subtitle, and actions', () => {
    const { container } = render(
      <SectionHeader
        eyebrow="Requirements"
        title="Extracted scope"
        titleId="scope-heading"
        subtitle="Review status and source evidence."
        actions={<Button variant="secondary" size="sm">Reset filters</Button>}
      />
    )

    const heading = screen.getByRole('heading', { level: 2, name: 'Extracted scope' })
    expect(heading.getAttribute('id')).toBe('scope-heading')
    expect(screen.getByText('Requirements')).toBeTruthy()
    expect(container.querySelector('.eyebrow .eyebrow-rule')).toBeTruthy()
    expect(screen.getByText('Review status and source evidence.')).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Reset filters' })).toBeTruthy()
  })

  it('renders NoticeBanner with accessible role, title, body, and actions', () => {
    render(
      <NoticeBanner
        tone="fallback"
        role="alert"
        title="Local fallback active"
        actions={<Button variant="quiet" size="sm">Retry</Button>}
      >
        Deterministic extraction was used.
      </NoticeBanner>
    )

    const banner = screen.getByRole('alert')
    expect(banner.className).toContain('notice-banner')
    expect(banner.className).toContain('notice-banner-fallback')
    expect(screen.getByText('Local fallback active')).toBeTruthy()
    expect(screen.getByText('Deterministic extraction was used.')).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Retry' })).toBeTruthy()
  })

  it('renders SegmentedControl with aria-pressed state and triggers onChange', async () => {
    const user = userEvent.setup()
    const onChange = vi.fn()
    render(
      <SegmentedControl
        label="Filter requirements"
        activeValue="all"
        onChange={onChange}
        items={[
          { value: 'all', label: 'All', count: 5 },
          { value: 'unclear', label: 'Unclear', count: 2 },
        ]}
      />
    )

    const group = screen.getByRole('group', { name: 'Filter requirements' })
    expect(group).toBeTruthy()

    const allButton = screen.getByRole('button', { name: /All/i })
    const unclearButton = screen.getByRole('button', { name: /Unclear/i })
    expect(allButton.getAttribute('aria-pressed')).toBe('true')
    expect(unclearButton.getAttribute('aria-pressed')).toBe('false')

    await user.click(unclearButton)
    expect(onChange).toHaveBeenCalledWith('unclear')
  })
})
