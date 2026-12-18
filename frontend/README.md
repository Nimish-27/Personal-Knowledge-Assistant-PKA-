# Knowledge Assistant Frontend

Beautiful Next.js frontend for the Personal Knowledge Assistant.

## Features

- 🎨 Modern, attractive UI with Tailwind CSS
- ✨ Smooth animations with Framer Motion
- 💬 Real-time chat interface
- 📚 Source tracking and display
- 🌈 Gradient backgrounds and effects
- 📱 Responsive design

## Setup

1. Install dependencies:
```bash
cd frontend
npm install
```

2. Start backend from the repository root in one terminal:
```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8001
```

3. In a second terminal, start only the frontend:
```powershell
cd frontend
$env:API_PORT = '8001'
npm run dev:frontend
```

Open [http://localhost:3000](http://localhost:3000). Set `API_PORT` to the same port used by Uvicorn. The `npm run dev` command starts both services together.

## Building for Production

```bash
npm run build
npm start
```
