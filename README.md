# 🧠 Personal Knowledge Assistant

AI-powered knowledge base assistant with RAG (Retrieval-Augmented Generation). Ask questions about your documents or get answers from general knowledge - all in a beautiful ChatGPT-style interface.

![Version](https://img.shields.io/badge/version-2.0.0-blue)
![Python](https://img.shields.io/badge/python-3.10+-green)
![Next.js](https://img.shields.io/badge/next.js-14.2.0-black)
![License](https://img.shields.io/badge/license-MIT-orange)

## ✨ Features

- 🎯 **Hybrid Intelligence**: Automatically routes questions to knowledge base OR general AI knowledge
- 🧠 **Model Selection**: Choose Auto, Cohere, Groq, or OpenAI for each prompt
- ⚖️ **Fair-Share Limits**: Redis-backed provider quotas, daily credits, and per-user request limits
- 📚 **RAG (Retrieval-Augmented Generation)**: Get accurate answers grounded in your documents
- 💬 **ChatGPT-Style Interface**: Modern, dark-themed chat UI with smooth animations
- 🔍 **Smart Search**: ChromaDB vector search with semantic understanding
- 📄 **OCR Support**: Process both digital and scanned PDFs (Tesseract/EasyOCR)
- 🔐 **Account Isolation**: Keep each user's documents, vector index, cache, and chat history scoped to their account
- 💾 **Persistent Chat History**: Conversations saved per account in SQLite
- 📊 **Source Citations**: See exactly which documents were used for answers
- ⚙️ **Settings**: Configure send shortcuts and answer-source labels under General and Safety & wellbeing
- ⚡ **Fast Responses**: Optimized for 2-3 second response times
- 🔄 **Self-Reflection**: Optional AI quality checking for improved answers
- 🎨 **Clean UI**: Professional grey color scheme, no branding

## 🚀 Quick Start

### Prerequisites

Make sure you have the following installed:

```bash
# Python 3.10 or higher
python --version

# Node.js 18 or higher
node --version

# npm or yarn
npm --version

# Docker (for containerized deployment)
docker --version
docker-compose --version
```

### Step 1: Clone the Repository

```bash
git clone https://github.com/Nimish-27/Personal-Knowledge-Assistant.git
cd Personal-Knowledge-Assistant
```

### Step 2: Set Up Environment

```bash
# Copy the example environment file
cp .env.example .env

# Edit .env and add your API keys
nano .env  # or use your preferred editor
```

**Required: Get your API keys**

1. **Cohere** (Recommended - Free tier available)
   - Visit: https://dashboard.cohere.com/api-keys
   - Sign up and copy your API key
   - Paste in `.env`: `COHERE_API_KEY=your-key-here`

2. **Groq** (Optional - 10x faster but needs valid key)
   - Visit: https://console.groq.com/keys
   - Sign up and copy your API key
   - Paste in `.env`: `GROQ_API_KEY=your-key-here`

### Step 3: Install Dependencies (Local Development)

```bash
# Install Python dependencies
pip install -r requirements.txt

# Install frontend dependencies
cd frontend
npm install
cd ..
```

### Step 4: Configure Google Sign-In (Optional)

For Google sign-in, complete the OAuth branding setup in Google Cloud Console, choose the **External** audience for public sign-ups, and add your account as a test user while the app is in Testing. Create an OAuth 2.0 **Web application** client and add `http://localhost:3000` as an authorized JavaScript origin. This app uses Google's credential callback, so it does not need an authorized redirect URI. Set the client ID in `.env`:

```env
GOOGLE_CLIENT_ID=your-client-id.apps.googleusercontent.com
FRONTEND_ORIGIN=http://localhost:3000
AUTH_COOKIE_SECURE=false
```

Email/password sign-up is available even when Google sign-in is not configured. For production, set `FRONTEND_ORIGIN` to your HTTPS site and `AUTH_COOKIE_SECURE=true`.

### Step 5: Add Your Documents

Sign in and use **Add Knowledge** in the dashboard. Uploaded files, vector indexes, and query caches are stored separately for each account.

### Step 6: Start the Application (Choose One Method)

#### Option A: Local Development (No Docker)

Start both services together:

```bash
cd frontend
npm run dev
```

To run them in separate PowerShell terminals, start the backend from the repository root in Terminal 1:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8001
```

Then start only the frontend in Terminal 2:

```powershell
Set-Location .\frontend
$env:API_PORT = '8001'
npm run dev:frontend
```

Use the same port in both commands. Stop each service with `Ctrl+C` in its own terminal.

#### Option B: Docker Deployment (Recommended for Production)

```bash
# Build and start containers
docker-compose up -d --build

# Wait for services to initialize (check logs)
docker-compose logs -f

# Access the application:
```

**Access the application:**
- 🌐 **Frontend**: http://localhost:3000
- 🔧 **API**: http://localhost:8000
- 📖 **API Docs**: http://localhost:8000/docs

### Docker Management Commands

```bash
# Start services
docker-compose up -d

# Stop services
docker-compose down

# View logs
docker-compose logs -f

# Rebuild containers
docker-compose up -d --build

# Clean up (remove containers, networks, volumes)
docker-compose down -v
```

### Step 7: Use the Assistant

1. Open http://localhost:3000 in your browser and create an account or sign in.
2. The backend starts initializing existing users' isolated assistants in the background, and schedules initialization after sign-up or sign-in. Session checks remain available while assistants warm up.
3. Upload documents or start chatting. If initialization fails for one account, other accounts remain available; check that user's status and the backend logs.

**Example questions:**
- "What is data warehousing?" (from your docs)
- "Explain the main concepts" (from your docs)
- "What is Python?" (general knowledge)

### Stop the Application

```bash
./stop.sh
```

## 📁 Project Structure

```
Personal-Knowledge-Assistant/
├── backend/                    # Backend application
│   ├── core/                  # Core business logic
│   │   ├── llm/              # LLM providers and factory
│   │   ├── vector_store/     # Vector database management
│   │   └── document_processing/  # PDF and text processing
│   ├── services/             # Business services
│   ├── api/                  # API routes and endpoints
│   ├── models/               # Data models
│   ├── utils/                # Utility functions
│   ├── config.py             # Configuration management
│   └── main.py               # Application entry point
│
├── frontend/                  # Next.js frontend application
│   ├── app/                  # Next.js app directory
│   ├── src/                  # Source code
│   │   ├── components/       # React components
│   │   ├── lib/             # Utility libraries
│   │   ├── types/           # TypeScript types
│   │   └── hooks/           # Custom React hooks
│   └── public/               # Static assets
│
├── data/                      # Data directory
│   ├── auth.sqlite3          # Local account and session database
│   └── users/                # Per-account uploads and vector indexes
│
├── docs/                      # Documentation
├── scripts/                   # Utility scripts
├── tests/                     # Test files
│
├── .env                       # Environment variables
├── requirements.txt           # Python dependencies
├── pyproject.toml            # Python project configuration
└── README.md                 # This file
```

## Technology Stack

### Backend
- **Framework**: FastAPI
- **LLM Provider**: Cohere (command-r-plus-08-2024)
- **Vector Database**: ChromaDB
- **Embeddings**: HuggingFace (sentence-transformers/all-MiniLM-L6-v2)
- **Document Processing**: PyPDF, Tesseract OCR, EasyOCR
- **Language**: Python 3.10+

### Frontend
- **Framework**: Next.js 14.2.0
- **Language**: TypeScript
- **Styling**: Tailwind CSS
- **Animations**: Framer Motion
- **HTTP Client**: Axios

## 🛠️ Technology Stack

### Backend
- **Framework**: FastAPI - Modern, fast web framework
- **LLM Provider**: Cohere (command-r-plus-08-2024) - Powerful language model
- **Vector Database**: ChromaDB - Efficient similarity search
- **Embeddings**: HuggingFace (sentence-transformers/all-MiniLM-L6-v2)
- **Document Processing**: PyPDF, Tesseract OCR, EasyOCR
- **Language**: Python 3.10+

### Frontend
- **Framework**: Next.js 14.2.0 - React framework
- **Language**: TypeScript - Type-safe JavaScript
- **Styling**: Tailwind CSS - Utility-first CSS
- **Animations**: Framer Motion - Smooth UI animations
- **HTTP Client**: Axios - Promise-based HTTP client
- **Markdown**: react-markdown - Render formatted responses

## ⚙️ Configuration

### Environment Variables (.env)

```bash
# Choose your LLM provider
LLM_PROVIDER=cohere          # Options: cohere, groq, openai

# API Keys (get from respective platforms)
COHERE_API_KEY=your-key-here
GROQ_API_KEY=your-key-here   # Optional, for faster responses

# Self-Reflection (improves quality but adds 2-3 seconds)
ENABLE_REFLECTION=false      # Set to 'true' for better answers

# OCR Path (optional, if tesseract not in system PATH)
# TESSERACT_PATH=/usr/bin/tesseract
```

### Performance Tuning

Edit `config.py` to adjust performance:

```python
# Vector Search Settings
CHUNK_SIZE = 500              # Smaller = faster, larger = more context
CHUNK_OVERLAP = 50            # Overlap between chunks
TOP_K_RESULTS = 1             # Number of docs to retrieve (1 = fastest)
SIMILARITY_THRESHOLD = 0.15   # Lower = more results, higher = more selective

# LLM Settings
temperature = 0.1             # Lower = focused, higher = creative
max_tokens = 400              # Output is capped to conserve provider quotas
```

## 📚 Usage Guide

### Adding Documents

Sign in and use **Add Knowledge** in the dashboard. Uploaded files and vector indexes are scoped to your account and do not require a backend restart.

### Using Self-Reflection

Self-reflection improves answer quality by validating responses:

```bash
# Enable in .env
ENABLE_REFLECTION=true

# Restart services
./stop.sh && ./start.sh
```

**Trade-offs:**
- ✅ Better, more accurate answers
- ✅ Catches incomplete responses
- ⚠️ Adds 2-3 seconds to response time
- ⚠️ Doubles LLM API usage

### Switching LLM Providers

Choose **Auto**, **Cohere**, **Groq**, or **OpenAI** from the Model selector in the chat composer. Auto tries configured providers in Cohere, Groq, then OpenAI order. Explicit selections stay locked to that provider and show availability/retry information before sending.

**Provider Comparison:**
- **Cohere**: Best balance, reliable, good free tier
- **Groq**: 10x faster, requires valid API key
- **OpenAI**: Most capable, costs more

## 📚 Feature Guides

- [Authentication and account management](Docs/AUTHENTICATION_AND_ACCOUNTS.md)
- [Per-user data isolation](Docs/PER_USER_DATA_ISOLATION.md)
- [Automatic assistant initialization](Docs/AUTOMATIC_ASSISTANT_INITIALIZATION.md)
- [Multi-provider rate limits](Docs/MULTI_PROVIDER_RATE_LIMITS.md)
- [Persistent chat history](Docs/PERSISTENT_CHAT_HISTORY.md)
- [Separate frontend and backend startup](Docs/SEPARATE_FRONTEND_BACKEND_STARTUP.md)
- [Suggested expansions disabled](Docs/SUGGESTED_EXPANSIONS_DISABLED.md)

## 🔧 API Reference

### Authentication

Email/password and Google sign-in create an HttpOnly session cookie. Assistant, status, and upload endpoints require that session; `/api/auth/config` is public and returns the configured Google client ID.

Chat sessions are saved in SQLite and scoped to the signed-in user, so they remain available after logout or from another browser. Existing browser-only chat history is migrated to the account the first time the dashboard loads after this update.

The composer polls `GET /api/models/status` every 20 seconds to show provider availability, retry times, and the current daily credit balance. Explicit provider selections are never silently switched; Auto tries configured providers in Cohere, Groq, then OpenAI order. Redis is required for model quota enforcement.
The answer-source controls support **My documents** (retrieval-only) and **General knowledge** (LLM-only); older clients may omit `source_mode` to retain automatic routing.

Application-side limits are intentionally conservative: Cohere is paced at 18 requests/minute, 33/day, and 1,000/month; Groq at 28 requests/minute, 14,000/day, 5,400 estimated tokens/minute, and 500,000/day; OpenAI uses the design's Provider 3 defaults of 25 requests/minute, 1,000/day, and 10,000 estimated tokens/minute. These are app limits, not guarantees of vendor quotas. Daily fair-share credits scale from 20 down to a floor of 5 based on active users; Cohere costs 10 credits and Groq/OpenAI cost 1.

```text
POST /api/auth/signup     { "email": "...", "password": "...", "password_confirm": "..." }
POST /api/auth/login      { "email": "...", "password": "..." }
POST /api/auth/google     { "credential": "<Google ID token>" }
GET  /api/auth/me
POST /api/auth/logout
GET  /api/status
GET  /api/models/status
GET  /api/chat/sessions
GET  /api/chat/sessions/{session_id}
PUT  /api/chat/sessions/{session_id}  { "messages": [...] }
DELETE /api/chat/sessions/{session_id}
```

### Initialize Assistant
```bash
POST /api/initialize
```
Idempotently loads the signed-in user's knowledge base and prepares their assistant. Existing users are initialized in the background at backend startup; sign-up and sign-in schedule initialization after the response. `GET /api/status` reports whether the current user's assistant is initializing or initialized; a failed initialization is reported there and in the backend logs.

**Response:**
```json
{
  "status": "initialized",
  "stats": {
    "documents": 1819,
    "pdfs": 3
  }
}
```

### Send Message
```bash
POST /api/chat
Content-Type: application/json

{
  "message": "What is a data warehouse?",
  "source_mode": "documents",
  "provider": "auto"
}
```

`source_mode` accepts `documents`, `general`, or `auto`. The default for API clients is `auto`.

**Response:**
```json
{
  "answer": "A data warehouse is...",
  "source_type": "knowledge_base",
  "sources": [
    {
      "title": "Source: document.pdf",
      "page": "Page 38",
      "content": "...",
      "relevance_score": "53.78%",
      "extraction_method": "DIRECT"
    }
  ]
}
```

### Clear Chat History
```bash
POST /api/clear
```
Requires an authenticated session and only clears that account's server-side conversation memory.

### Get Status
```bash
GET /api/status
```
Requires an authenticated session and reports only that account's data.

## 🐛 Troubleshooting

### Backend won't start

```bash
# Check if port 8000 is already in use
lsof -i :8000

# Kill existing process
kill -9 <PID>

# Restart
./start.sh
```

### Frontend won't start

```bash
# Check if port 3000 is in use
lsof -i :3000

# Kill and restart
cd frontend
npm run dev
```

### No documents found

Sign in and upload documents with **Add Knowledge**. Each account has its own files and vector index.

### OCR not working

```bash
# Install Tesseract (Ubuntu/Debian)
sudo apt-get install tesseract-ocr

# Install Tesseract (macOS)
brew install tesseract

# Install Tesseract (Windows)
# Download from: https://github.com/UB-Mannheim/tesseract/wiki
```

### API key errors

```bash
# Verify .env file exists
ls -la .env

# Check API key is set correctly
grep COHERE_API_KEY .env

# Make sure no extra spaces or quotes
# Correct: COHERE_API_KEY=abc123
# Wrong: COHERE_API_KEY = "abc123"
```

## 📊 Logs

View application logs:

```bash
# All logs
tail -f logs/app.log

# Errors only
tail -f logs/error.log

# API logs
tail -f api.log

# Follow logs in real-time
tail -f logs/app.log | grep -E "(ERROR|WARNING|Question)"
```

## 🐳 Docker Deployment

The application is fully containerized for easy deployment.

### Docker Files

- `Dockerfile`: Main backend container with Python, FastAPI, and all dependencies
- `Dockerfile.frontend`: Frontend container with Next.js production build
- `docker-compose.yml`: Orchestrates both backend and frontend services

### Docker Configuration

```yaml
# Services
backend:
  - Port: 8000 (FastAPI)
  - Environment variables from .env
  - Persistent volumes for data and logs
  
frontend:
  - Port: 3000 (Next.js)
  - Connects to backend service
  - Production-optimized build
```

### Docker Benefits

✅ **Isolated Environment**: No dependency conflicts
✅ **Easy Deployment**: Single command to start everything
✅ **Portable**: Runs anywhere Docker is available
✅ **Scalable**: Easy to scale services independently
✅ **Production-Ready**: Optimized for production use

### Docker Troubleshooting

```bash
# Build and start containers
docker-compose up -d --build

# Stop services
docker-compose down

# Clean up completely
docker-compose down -v

# Check container status
docker-compose ps

# View specific service logs
docker-compose logs backend
docker-compose logs frontend

# Restart specific service
docker-compose restart backend

# Enter container for debugging
docker-compose exec backend bash
```

## 🎯 Development

### Running Tests

```bash
# Run Python tests
pytest tests/

# Run with coverage
pytest --cov=backend tests/
```

### Code Quality

```bash
# Format Python code
black backend/

# Lint Python code
pylint backend/

# Type check
mypy backend/

# Format frontend code
cd frontend
npm run lint
```

### Project Architecture

```
┌─────────────┐
│  Frontend   │  Next.js + React
│   (Port     │  
│   3000)     │
└──────┬──────┘
       │ HTTP/REST
       ↓
┌─────────────┐
│  Backend    │  FastAPI
│   (Port     │  
│   8000)     │
└──────┬──────┘
       │
   ┌───┴────┬────────┬─────────┐
   ↓        ↓        ↓         ↓
┌──────┐ ┌─────┐ ┌──────┐ ┌────────┐
│ LLM  │ │Vector│ │ OCR  │ │  PDF   │
│Cohere│ │ DB   │ │Tess. │ │Process │
└──────┘ └─────┘ └──────┘ └────────┘
```

## 🤝 Contributing

Contributions welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

MIT License - see LICENSE file for details

## 🙏 Acknowledgments

- **Cohere** - For the powerful LLM API
- **LangChain** - For the RAG framework
- **ChromaDB** - For vector storage
- **Vercel** - For Next.js framework

## 📞 Support

- **Issues**: https://github.com/Nimish-27/Personal-Knowledge-Assistant/issues
- **Documentation**: See the [feature guides](Docs/) and [installation instructions](INSTALLATION.md)
- **Logs**: Check `logs/app.log` for debugging

## 🗺️ Roadmap

- [x] Multi-user support with authentication ✅
- [x] Document upload via web interface ✅
- [ ] Support for more file types (DOCX, TXT, MD)
- [ ] Advanced filtering and search
- [ ] Export conversations
- [ ] Mobile-responsive design improvements
- [x] Docker containerization ✅
- [ ] Cloud deployment guides

---

**Made with ❤️ by [Nimish](https://github.com/Nimish-27)**

*Star ⭐ this repo if you find it helpful!*
