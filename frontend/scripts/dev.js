const { spawn } = require('node:child_process')
const { existsSync } = require('node:fs')
const path = require('node:path')

const frontendDirectory = path.resolve(__dirname, '..')
const projectDirectory = path.resolve(frontendDirectory, '..')
const backendUrl = process.env.BACKEND_API_URL || `http://127.0.0.1:${process.env.API_PORT || '8000'}`
const backendPort = process.env.API_PORT || new URL(backendUrl).port || '8000'
const frontendPort = process.env.PORT || '3000'
const frontendOrigin = process.env.FRONTEND_ORIGIN || `http://localhost:${frontendPort}`
const pythonEnvironment = process.platform === 'win32'
  ? path.join(projectDirectory, '.venv', 'Scripts', 'python.exe')
  : path.join(projectDirectory, '.venv', 'bin', 'python')
const pythonCommand = process.env.PYTHON_EXECUTABLE
  || (existsSync(pythonEnvironment) ? pythonEnvironment : process.platform === 'win32' ? 'python' : 'python3')

let backendProcess
let frontendProcess
let stopping = false

const delay = (milliseconds) => new Promise((resolve) => setTimeout(resolve, milliseconds))

async function backendConfigIsReady() {
  try {
    const response = await fetch(`${backendUrl}/api/auth/config`, {
      signal: AbortSignal.timeout(2000),
    })
    return response.ok
  } catch {
    return false
  }
}

async function backendSupportsChatHistory() {
  try {
    const response = await fetch(`${backendUrl}/api/chat/sessions`, {
      signal: AbortSignal.timeout(2000),
    })
    return response.status === 401
  } catch {
    return false
  }
}

async function backendIsReady() {
  return await backendConfigIsReady() && await backendSupportsChatHistory()
}

async function waitForBackend() {
  const deadline = Date.now() + 90000
  let lastError = 'The backend did not become ready.'

  while (Date.now() < deadline) {
    if (backendProcess.error) throw backendProcess.error
    if (backendProcess.exitCode !== null) {
      throw new Error(`Backend exited with code ${backendProcess.exitCode}.`)
    }

    try {
      const response = await fetch(`${backendUrl}/api/auth/config`, {
        signal: AbortSignal.timeout(2000),
      })
      if (response.ok) {
        const historyResponse = await fetch(`${backendUrl}/api/chat/sessions`, {
          signal: AbortSignal.timeout(2000),
        })
        if (historyResponse.status === 401) return
        lastError = historyResponse.status === 404
          ? 'Backend is missing the persistent chat history API.'
          : `Chat history endpoint returned HTTP ${historyResponse.status}.`
      } else {
        lastError = `Backend returned HTTP ${response.status}.`
      }
    } catch (error) {
      lastError = error instanceof Error ? error.message : String(error)
    }
    await delay(500)
  }

  throw new Error(`Backend did not become ready: ${lastError}`)
}

function stopChildren() {
  if (stopping) return
  stopping = true
  frontendProcess?.kill()
  backendProcess?.kill()
}

function handleChildExit(name, code) {
  if (stopping) return
  console.error(`${name} exited${code === null ? '' : ` with code ${code}`}.`)
  process.exitCode = code || 1
  stopChildren()
}

process.on('SIGINT', stopChildren)
process.on('SIGTERM', stopChildren)

async function start() {
  if (!await backendIsReady()) {
    if (await backendConfigIsReady()) {
      throw new Error(
        `An outdated or unhealthy backend is responding at ${backendUrl}. ` +
        'Stop the existing backend terminal and restart the app.',
      )
    }

    const backendHost = new URL(backendUrl).hostname
    if (!['localhost', '127.0.0.1', '::1'].includes(backendHost)) {
      throw new Error(`Backend is unavailable at ${backendUrl}; it will not be started locally.`)
    }

    backendProcess = spawn(
      pythonCommand,
      ['-m', 'uvicorn', 'backend.main:app', '--host', '127.0.0.1', '--port', backendPort],
      {
        cwd: projectDirectory,
        env: {
          ...process.env,
          API_PORT: backendPort,
          BACKEND_API_URL: backendUrl,
          FRONTEND_ORIGIN: frontendOrigin,
        },
        stdio: 'inherit',
      },
    )
    backendProcess.on('error', (error) => {
      backendProcess.error = error
    })
    backendProcess.on('exit', (code) => handleChildExit('Backend', code))

    console.log(`Starting authenticated backend at ${backendUrl}...`)
    await waitForBackend()
  }

  const nextExecutable = path.join(frontendDirectory, 'node_modules', 'next', 'dist', 'bin', 'next')
  frontendProcess = spawn(
    process.execPath,
    [nextExecutable, 'dev', '--port', frontendPort],
    {
      cwd: frontendDirectory,
      env: {
        ...process.env,
        BACKEND_API_URL: backendUrl,
        FRONTEND_ORIGIN: frontendOrigin,
      },
      stdio: 'inherit',
    },
  )
  frontendProcess.on('error', (error) => {
    console.error(`Could not start Next.js: ${error.message}`)
    process.exitCode = 1
    stopChildren()
  })
  frontendProcess.on('exit', (code) => handleChildExit('Next.js', code))
}

start().catch((error) => {
  console.error(error instanceof Error ? error.message : String(error))
  process.exitCode = 1
  stopChildren()
})
