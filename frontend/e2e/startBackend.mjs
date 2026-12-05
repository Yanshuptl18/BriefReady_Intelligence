import { spawn } from 'node:child_process'
import { existsSync } from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const scriptDir = path.dirname(fileURLToPath(import.meta.url))
const frontendDir = path.resolve(scriptDir, '..')
const repoRoot = path.resolve(frontendDir, '..')
const backendDir = path.join(repoRoot, 'backend')
const localVenvPython = path.join(backendDir, '.venv', 'Scripts', 'python.exe')
const python = existsSync(localVenvPython) ? localVenvPython : (process.env.PYTHON || 'python')

const server = spawn(python, [
  '-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', '8001',
], {
  cwd: backendDir,
  stdio: 'inherit',
  env: {
    ...process.env,
    ANALYSIS_MODE: 'fallback',
    LLM_ENABLED: 'false',
    GEMINI_API_KEY: '',
    GEMINI_MODEL: '',
    FRONTEND_ALLOWED_ORIGINS: 'https://brief-ready-intelligence.vercel.app,http://localhost:5173,http://127.0.0.1:5173,https://briefready-example.vercel.app',
  },
})

server.on('error', (error) => {
  process.stderr.write(`Could not start the isolated fallback backend: ${error.message}\n`)
  process.exitCode = 1
})

for (const signal of ['SIGINT', 'SIGTERM']) {
  process.on(signal, () => server.kill(signal))
}

server.on('exit', (code) => { process.exitCode = code ?? 0 })
