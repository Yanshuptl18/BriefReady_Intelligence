import { afterEach, vi } from 'vitest'
import { cleanup } from '@testing-library/react'

afterEach(() => {
  cleanup()
  try {
    window.localStorage?.clear?.()
  } catch {
    // Ignore storage cleanup restrictions.
  }
})
afterEach(() => vi.unstubAllGlobals())

if (!window.requestAnimationFrame) {
  window.requestAnimationFrame = (callback) => window.setTimeout(callback, 0)
}
if (!Element.prototype.scrollIntoView) Element.prototype.scrollIntoView = () => {}
