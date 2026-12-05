const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || ''

export async function getHealth() {
  const response = await fetch(`${API_BASE_URL}/api/health`)
  if (!response.ok) {
    throw new Error(`Backend health check failed (${response.status})`)
  }
  return response.json()
}
