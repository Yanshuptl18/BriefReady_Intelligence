const configuredBase = import.meta.env.VITE_API_BASE_URL || ''
const API_BASE_URL = configuredBase.replace(/\/$/, '')
const REQUEST_TIMEOUT_MS = 90_000

export class ApiError extends Error {
  constructor(message, { status = null, code = 'request_error' } = {}) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
  }
}

export async function getHealth() {
  const health = await requestJson('/api/health', { method: 'GET', timeoutMs: 12_000 })
  if (health?.status !== 'healthy') {
    throw new ApiError('The analysis service did not report a healthy status.', { code: 'unhealthy' })
  }
  return health
}

export async function postAnalysis(payload) {
  return requestJson('/api/v1/analyze', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
    timeoutMs: REQUEST_TIMEOUT_MS,
  })
}

async function requestJson(path, options = {}) {
  const controller = new AbortController()
  const timeoutMs = options.timeoutMs ?? REQUEST_TIMEOUT_MS
  const timer = window.setTimeout(() => controller.abort(), timeoutMs)
  try {
    const response = await fetch(`${API_BASE_URL}${path}`, {
      ...options,
      signal: controller.signal,
    })
    const bodyText = await response.text()
    let body
    try {
      body = bodyText ? JSON.parse(bodyText) : null
    } catch {
      throw new ApiError('The backend returned a response that could not be read. Please retry.', {
        status: response.status,
        code: 'invalid_json',
      })
    }
    if (!response.ok) throw fromHttpResponse(response.status, body)
    return body
  } catch (error) {
    if (error instanceof ApiError) throw error
    if (error?.name === 'AbortError') {
      throw new ApiError('The analysis took too long. Your request is still here; please retry.', { code: 'timeout' })
    }
    throw new ApiError('Could not reach the BriefReady backend. Check that it is running, then retry.', {
      code: 'network_error',
    })
  } finally {
    window.clearTimeout(timer)
  }
}

function fromHttpResponse(status, body) {
  if (status === 400) return new ApiError('The backend could not accept this request. Review the request and try again.', { status, code: 'bad_request' })
  if (status === 422) {
    const locations = body?.detail?.errors?.map((item) => item.location?.at(-1)).filter(Boolean) ?? []
    const hint = locations.includes('original_text')
      ? 'Enter a non-empty request of no more than 20,000 characters.'
      : 'Check the selected project domain and request fields.'
    return new ApiError(`The request needs a correction. ${hint}`, { status, code: 'validation_error' })
  }
  if (status === 429) return new ApiError('The backend is busy or rate-limited. Your text is preserved; wait a moment and retry.', { status, code: 'rate_limited' })
  if (status >= 500) return new ApiError('The backend could not complete the analysis. Your text is preserved; please retry.', { status, code: 'server_error' })
  return new ApiError(`The backend returned an unexpected response (${status}). Please retry.`, { status, code: 'http_error' })
}
