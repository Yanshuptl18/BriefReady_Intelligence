import { useEffect, useState } from 'react'
import { getHealth } from '../services/api.js'

export default function HealthStatus() {
  const [status, setStatus] = useState('checking')

  useEffect(() => {
    let active = true
    getHealth()
      .then((health) => {
        if (active) setStatus(health.status === 'healthy' ? 'connected' : 'unavailable')
      })
      .catch(() => {
        if (active) setStatus('unavailable')
      })
    return () => { active = false }
  }, [])

  const label = {
    checking: 'Checking backend',
    connected: 'Backend connected',
    unavailable: 'Backend unavailable',
  }[status]

  return (
    <span className={`health health-${status}`} role="status" aria-live="polite">
      <span className="health-dot" aria-hidden="true" />
      {label}
    </span>
  )
}
