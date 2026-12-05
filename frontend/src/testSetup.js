import { afterEach, vi } from 'vitest'
import { cleanup } from '@testing-library/react'

afterEach(() => cleanup())
afterEach(() => vi.unstubAllGlobals())

if (!window.requestAnimationFrame) {
  window.requestAnimationFrame = (callback) => window.setTimeout(callback, 0)
}
if (!Element.prototype.scrollIntoView) Element.prototype.scrollIntoView = () => {}
