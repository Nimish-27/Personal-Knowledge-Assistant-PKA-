# Separate Frontend and Backend Startup

Run each service in its own PowerShell terminal.

## Terminal 1: backend

From the repository root:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8001
```

Run this command from the repository root so Python can import `backend.main`.

## Terminal 2: frontend

```powershell
Set-Location .\frontend
$env:API_PORT = '8001'
npm run dev:frontend
```

Set `API_PORT` before starting Next.js and use the same port for Uvicorn. Changing the environment variable after the frontend has started does not reconfigure the running process.

The existing `npm run dev` command in `frontend` remains available to start the combined development setup. Separate startup instructions are also in the root `README.md`, `INSTALLATION.md`, and `frontend/README.md`.
