# PROJECT SCOPE
## Personal Knowledge Assistant with RAG

---

## 1. PROJECT TITLE
**Personal Knowledge Assistant: AI-Powered Document Intelligence System with Retrieval-Augmented Generation (RAG)**

---

## 2. ABSTRACT

The Personal Knowledge Assistant is an intelligent document management and question-answering system that leverages Retrieval-Augmented Generation (RAG) technology to provide accurate, context-aware responses from user-uploaded documents. The system combines the power of Large Language Models (LLMs) with vector database search to create a hybrid AI assistant capable of answering both document-specific and general knowledge questions through an intuitive ChatGPT-style web interface.

---

## 3. PROBLEM STATEMENT

### Current Challenges:
- **Information Overload**: Users struggle to extract relevant information from large document collections
- **Time-Consuming Manual Search**: Finding specific information across multiple PDFs is tedious and inefficient
- **Loss of Context**: Traditional search tools provide isolated results without contextual understanding
- **Accessibility Issues**: Scanned documents (OCR) are not easily searchable
- **Knowledge Silos**: Information remains locked in individual documents without cross-referencing capabilities

### Proposed Solution:
An intelligent assistant that:
- Automatically processes and indexes documents using vector embeddings
- Provides natural language question-answering interface
- Intelligently routes queries between knowledge base and general AI knowledge
- Handles both digital and scanned documents with OCR support
- Offers source citations for transparency and verification

---

## 4. OBJECTIVES

### Primary Objectives:
1. **Develop a Hybrid RAG System** that combines document retrieval with LLM generation
2. **Create an Intuitive User Interface** with ChatGPT-style conversational experience
3. **Implement Multi-Format Document Processing** (PDF, DOCX, TXT, Images, Markdown)
4. **Build Intelligent Query Routing** to determine knowledge base vs. general queries
5. **Ensure Scalability and Performance** with asynchronous processing and vector search

### Secondary Objectives:
1. Support multiple LLM providers (Cohere, Groq, OpenAI)
2. Implement OCR for scanned documents
3. Provide source citations and relevance scoring
4. Enable persistent chat history
5. Create containerized deployment with Docker

---

## 5. SCOPE OF THE PROJECT

### 5.1 In Scope

#### Backend Components:
- **Document Processing Engine**
  - Multi-format document ingestion (PDF, DOCX, TXT, MD, Images)
  - OCR processing for scanned documents (Tesseract/EasyOCR)
  - Intelligent text chunking with overlap
  - Asynchronous background workers for document processing
  
- **Vector Store Management**
  - ChromaDB integration for semantic search
  - Embedding generation using sentence transformers
  - Similarity search with configurable thresholds
  - Persistent vector database storage

- **RAG Implementation**
  - Hybrid query routing (knowledge base vs. general)
  - Context-aware prompt engineering
  - Multi-document retrieval and ranking
  - Source citation generation
  - Query expansion for better retrieval

- **LLM Integration**
  - Factory pattern for multiple providers
  - Support for Cohere, Groq, and OpenAI
  - Chat history management
  - Temperature control for response quality

- **RESTful API**
  - FastAPI framework
  - Asynchronous endpoints
  - File upload handling
  - Status tracking for ingestion
  - Health monitoring

#### Frontend Components:
- **Modern Web Interface**
  - Next.js 14 with App Router
  - TypeScript for type safety
  - Tailwind CSS for styling
  - Framer Motion for animations

- **User Features**
  - Real-time chat interface
  - Message history with persistence
  - Source display with citations
  - File upload with progress tracking
  - Session management
  - Dark mode support

- **Interactive Elements**
  - Query suggestions
  - Copy to clipboard
  - Message feedback system
  - Status indicators

#### Infrastructure:
- **Containerization**
  - Docker multi-stage builds
  - Docker Compose orchestration
  - Volume management for persistence
  - Health checks and restart policies

- **Configuration Management**
  - Environment variable support
  - Centralized settings
  - Multiple deployment modes

### 5.2 Out of Scope (Future Enhancements)

1. **Advanced Features**
   - Multi-user authentication and authorization
   - Cloud storage integration (S3, Google Drive)
   - Real-time collaborative editing
   - Mobile application development

2. **Additional Formats**
   - Excel/CSV structured data processing
   - Audio transcription and processing
   - Video content analysis

3. **Advanced Analytics**
   - Usage statistics dashboard
   - Document insights and summaries
   - Query pattern analysis

4. **Enterprise Features**
   - Role-based access control
   - Audit logging
   - API rate limiting
   - Advanced security features

---

## 6. SYSTEM ARCHITECTURE

### 6.1 High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Client Browser                           │
│                  (Next.js Frontend)                          │
└────────────────────┬────────────────────────────────────────┘
                     │ HTTP/REST API
                     ▼
┌─────────────────────────────────────────────────────────────┐
│                  FastAPI Backend                             │
│  ┌─────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │   Routes    │  │   Services   │  │   Core       │       │
│  │  (API Layer)│──▶   (Business  │──▶  (Domain    │       │
│  │             │  │     Logic)   │  │   Logic)     │       │
│  └─────────────┘  └──────────────┘  └──────────────┘       │
└─────────┬───────────────┬────────────────┬─────────────────┘
          │               │                │
          ▼               ▼                ▼
  ┌───────────┐   ┌──────────────┐  ┌─────────────┐
  │   LLM     │   │  ChromaDB    │  │  Background │
  │ Providers │   │ Vector Store │  │   Workers   │
  │(Cohere/   │   │ (Embeddings) │  │ (Ingestion) │
  │Groq/      │   │              │  │             │
  │OpenAI)    │   │              │  │             │
  └───────────┘   └──────────────┘  └─────────────┘
```

### 6.2 Technology Stack

#### Backend:
- **Framework**: FastAPI (Python 3.10+)
- **Vector Database**: ChromaDB
- **Embeddings**: all-MiniLM-L6-v2 (SentenceTransformers)
- **LLM Integration**: LangChain
- **LLM Providers**: Cohere, Groq, OpenAI
- **OCR**: Tesseract, EasyOCR
- **PDF Processing**: PyPDF2, pdfplumber
- **Document Processing**: python-docx, python-magic
- **Async Tasks**: Threading with queue system

#### Frontend:
- **Framework**: Next.js 14 (React 18)
- **Language**: TypeScript
- **Styling**: Tailwind CSS
- **Animations**: Framer Motion
- **HTTP Client**: Axios
- **Markdown**: react-markdown

#### Infrastructure:
- **Containerization**: Docker, Docker Compose
- **Web Server**: Uvicorn (ASGI)
- **Process Management**: Docker restart policies

#### Development Tools:
- **Package Manager**: uv, npm
- **Version Control**: Git
- **Environment Management**: python-dotenv

### 6.3 Clean Architecture Layers

```
┌────────────────────────────────────────────┐
│         Presentation Layer                 │
│  - FastAPI Routes (API endpoints)          │
│  - Request/Response models                 │
│  - Next.js Components (UI)                 │
└──────────────┬─────────────────────────────┘
               │
┌──────────────▼─────────────────────────────┐
│         Service Layer                      │
│  - HybridAssistant (Main service)          │
│  - Business logic orchestration            │
│  - Query routing                           │
└──────────────┬─────────────────────────────┘
               │
┌──────────────▼─────────────────────────────┐
│         Core/Domain Layer                  │
│  - Document Processing                     │
│  - Vector Store Management                 │
│  - LLM Factory                             │
│  - Text Chunking                           │
└──────────────┬─────────────────────────────┘
               │
┌──────────────▼─────────────────────────────┐
│      Infrastructure Layer                  │
│  - ChromaDB                                │
│  - File System                             │
│  - External APIs (LLM providers)           │
└────────────────────────────────────────────┘
```

---

## 7. MODULES AND FEATURES

### 7.1 Document Processing Module

**Responsibility**: Handle document upload, extraction, and preparation

**Components**:
- **PDF Processor** (`pdf_processor.py`)
  - Digital PDF text extraction
  - OCR for scanned documents
  - Page-wise content extraction
  - Metadata extraction

- **DOCX Processor** (`docx_processor.py`)
  - Word document parsing
  - Style preservation
  - Structure extraction

- **Image Processor** (`image_processor.py`)
  - OCR text extraction
  - Multiple OCR engine support
  - Image preprocessing

- **Text Chunker** (`text_chunker.py`)
  - Semantic chunking with overlap
  - Token counting
  - Metadata attachment

- **Dispatcher** (`dispatcher.py`)
  - File type detection
  - Processor routing
  - Format validation

**Key Features**:
- Automatic file type detection using python-magic
- Fallback OCR processing for unreadable PDFs
- Configurable chunk size and overlap
- Progress tracking for large files

### 7.2 Vector Store Module

**Responsibility**: Manage vector database and semantic search

**Components**:
- **Vector Store Manager** (`manager.py`)
  - ChromaDB initialization
  - Collection management
  - Document embedding and storage
  - Similarity search
  - Relevance threshold filtering

**Key Features**:
- Persistent vector database
- Efficient semantic search
- Configurable similarity thresholds (default: 0.2)
- Top-K document retrieval (default: 2)
- Metadata storage and filtering

### 7.3 LLM Integration Module

**Responsibility**: Interface with Large Language Models

**Components**:
- **LLM Factory** (`factory.py`)
  - Provider abstraction
  - Configuration management
  - Model-specific settings

**Supported Providers**:
1. **Cohere** (command-r-plus-08-2024)
   - Fast and free tier
   - Good for general use

2. **Groq** (llama3-8b-8192)
   - 10x faster inference
   - High throughput

3. **OpenAI** (gpt-3.5-turbo)
   - Best quality responses
   - Paid service

**Key Features**:
- Factory pattern for easy provider switching
- Temperature control (default: 0.3)
- Token management
- Error handling and fallbacks

### 7.4 RAG and Query Processing Module

**Responsibility**: Implement Retrieval-Augmented Generation logic

**Components**:
- **Hybrid Assistant Service** (`assistant_service.py`)
  - Query routing logic
  - RAG chain implementation
  - Source citation generation
  - Query expansion

**Key Features**:

1. **Intelligent Query Routing**
   - Relevance scoring to determine knowledge base match
   - Automatic routing between RAG and general knowledge
   - Confidence threshold-based decisions

2. **RAG Pipeline**
   - Context retrieval from vector store
   - Prompt construction with retrieved documents
   - LLM generation with grounding
   - Source attribution

3. **Query Expansion**
   - Alternative query generation
   - Improved retrieval coverage
   - User suggestions for better results

4. **Conversation Memory**
   - Chat history tracking
   - Context-aware follow-up questions
   - Configurable history length (default: 5 messages)

**RAG Prompt Template**:
```
You are a helpful AI assistant with access to a knowledge base.

Context from Knowledge Base:
{context}

Chat History:
{history}

Question: {question}

Provide a detailed answer based primarily on the context.
```

### 7.5 Background Ingestion Module

**Responsibility**: Asynchronous document processing

**Components**:
- **Ingestion Worker** (`worker.py`)
  - Background task queue
  - Parallel processing
  - Status tracking

- **Status Tracker** (`status_tracker.py`)
  - JSON-based status persistence
  - Progress monitoring
  - Error logging

**Key Features**:
- Non-blocking document upload
- Multiple worker threads
- Real-time status updates
- Error recovery

### 7.6 API Module

**Responsibility**: Expose RESTful endpoints

**Main Endpoints**:

1. **Chat & Query**
   - `POST /api/chat` - Send questions
   - `POST /api/expand-query` - Get query suggestions

2. **Document Management**
   - `POST /api/upload` - Upload documents
   - `GET /api/status/{file_id}` - Check processing status
   - `GET /api/documents` - List all documents
   - `DELETE /api/documents/{file_id}` - Remove documents

3. **Search**
   - `POST /api/search` - Direct vector search

4. **System**
   - `GET /api/health` - Health check
   - `GET /api/stats` - System statistics

**Key Features**:
- Async/await for performance
- CORS middleware for frontend
- Request validation with Pydantic
- Error handling and logging
- OpenAPI documentation

### 7.7 Frontend Module

**Responsibility**: User interface and interaction

**Components**:

1. **Main Chat Interface** (`page.tsx`)
   - Message display
   - Input handling
   - Session management

2. **Upload Modal** (`UploadModal.tsx`)
   - Multi-file upload
   - Progress tracking
   - Format validation

**Key Features**:

1. **Chat Interface**
   - Real-time message streaming
   - Message history
   - Source citations display
   - Copy to clipboard
   - Feedback system

2. **Document Management**
   - Drag-and-drop upload
   - Multi-file support
   - Upload progress
   - Status indicators

3. **Session Management**
   - Multiple chat sessions
   - Local storage persistence
   - Session switching
   - History search

4. **UI/UX Features**
   - Dark mode
   - Smooth animations
   - Responsive design
   - Loading states
   - Error notifications

---

## 8. METHODOLOGY

### 8.1 Development Approach

**Agile Methodology** with iterative development cycles:

1. **Phase 1: Core RAG Implementation** (Completed)
   - Basic PDF processing
   - Vector store setup
   - Simple Q&A functionality

2. **Phase 2: Multi-Format Support** (Completed)
   - DOCX, TXT, Markdown, Image support
   - OCR integration
   - Dispatcher pattern

3. **Phase 3: Frontend Development** (Completed)
   - Next.js setup
   - Chat interface
   - Upload functionality

4. **Phase 4: Background Processing** (Completed)
   - Async ingestion
   - Status tracking
   - Worker threads

5. **Phase 5: Query Enhancement** (Completed)
   - Query expansion
   - Intelligent routing
   - Source citations

6. **Phase 6: Deployment & Optimization** (Completed)
   - Docker containerization
   - Performance tuning
   - Documentation

### 8.2 RAG Implementation Strategy

**Three-Step Process**:

1. **Retrieval Phase**
   - Convert user query to embedding
   - Perform similarity search in vector database
   - Rank and filter results by relevance threshold
   - Extract top-K most relevant chunks

2. **Augmentation Phase**
   - Construct context from retrieved documents
   - Format with source metadata
   - Include chat history for context
   - Build comprehensive prompt

3. **Generation Phase**
   - Send augmented prompt to LLM
   - Generate grounded response
   - Extract and format sources
   - Return structured answer with citations

### 8.3 Document Processing Pipeline

```
Upload → Detect Type → Process → Chunk → Embed → Store → Index
         │              │         │        │       │       │
         └─ Validation  └─ OCR    └─Meta   └─Trans └─DB   └─Ready
                           (if               └former        
                           needed)            (all-MiniLM)
```

**Steps**:
1. **Upload**: File received via API
2. **Validation**: Check file type and size
3. **Detection**: Identify format using python-magic
4. **Processing**: Extract text using appropriate processor
5. **OCR Fallback**: Apply OCR if text extraction fails
6. **Chunking**: Split into overlapping segments
7. **Embedding**: Generate vector representations
8. **Storage**: Save to ChromaDB
9. **Indexing**: Update search index
10. **Status Update**: Mark as complete

---

## 9. EXPECTED OUTCOMES

### 9.1 Functional Outcomes

1. **Document Intelligence**
   - Process and index 100+ documents
   - Support PDF, DOCX, TXT, MD, Images
   - Handle both digital and scanned documents
   - Achieve 2-3 second response times

2. **Question Answering**
   - Accurate answers from knowledge base
   - Fallback to general knowledge when appropriate
   - Source citations for verification
   - Context-aware follow-up questions

3. **User Experience**
   - ChatGPT-style interface
   - Real-time responses
   - Session persistence
   - Multi-session management

4. **System Performance**
   - Average response time: 2-3 seconds
   - Concurrent user support
   - Non-blocking document processing
   - 99% uptime with Docker

### 9.2 Technical Outcomes

1. **Scalable Architecture**
   - Clean separation of concerns
   - Modular components
   - Easy to extend and maintain

2. **Deployment Ready**
   - Docker containerization
   - Environment-based configuration
   - Health monitoring
   - Log management

3. **Code Quality**
   - Type hints throughout
   - Comprehensive logging
   - Error handling
   - Documentation

### 9.3 Learning Outcomes

1. **AI/ML Concepts**
   - Vector databases and embeddings
   - RAG architecture
   - LLM integration
   - Semantic search

2. **Software Engineering**
   - Clean architecture
   - RESTful API design
   - Asynchronous programming
   - Containerization

3. **Full-Stack Development**
   - Backend with FastAPI
   - Frontend with Next.js
   - State management
   - Real-time updates

---

## 10. LIMITATIONS

### 10.1 Current Limitations

1. **Document Formats**
   - No support for Excel/CSV structured data
   - Limited table extraction from PDFs
   - No PowerPoint support

2. **Language Support**
   - Primarily English language
   - OCR configured for English
   - No multi-language embeddings

3. **Scalability**
   - Single-server deployment
   - No load balancing
   - Limited concurrent user capacity
   - No distributed storage

4. **Security**
   - No user authentication
   - No document access control
   - API not rate-limited
   - No encryption at rest

5. **Advanced Features**
   - No document summarization
   - No automatic categorization
   - No advanced analytics
   - No API versioning

6. **Search Capabilities**
   - No complex boolean queries
   - No faceted search
   - No date/metadata filtering
   - No exact phrase matching

### 10.2 Technical Constraints

1. **Performance**
   - OCR processing is slow (10-30s per page)
   - Vector search limited by ChromaDB capacity
   - LLM API rate limits

2. **Storage**
   - Local file system only
   - No cloud storage integration
   - Limited backup options

3. **Monitoring**
   - Basic logging only
   - No application metrics
   - No error tracking dashboard

---

## 11. FUTURE ENHANCEMENTS

### 11.1 Short-Term Enhancements

1. **Authentication & Authorization**
   - User registration and login
   - JWT-based authentication
   - Role-based access control
   - Document-level permissions

2. **Advanced Document Processing**
   - Excel/CSV support
   - Better table extraction
   - PowerPoint support
   - HTML/Web page scraping

3. **Search Improvements**
   - Hybrid search (vector + keyword)
   - Filter by date/author/type
   - Search within specific documents
   - Advanced query syntax

4. **User Experience**
   - Document preview
   - Annotation and highlighting
   - Export conversations
   - Generate summaries

### 11.2 Medium-Term Enhancements

1. **Cloud Integration**
   - Google Drive integration
   - Dropbox support
   - OneDrive sync
   - S3 storage backend

2. **Collaboration Features**
   - Shared workspaces
   - Team chat rooms
   - Document sharing
   - Real-time collaboration

3. **Analytics Dashboard**
   - Usage statistics
   - Popular queries
   - Document insights
   - Performance metrics

4. **API Enhancements**
   - GraphQL API
   - Webhook support
   - Rate limiting
   - API versioning

### 11.3 Long-Term Vision

1. **Enterprise Features**
   - Multi-tenancy
   - SSO integration
   - Audit logging
   - Compliance features (GDPR, etc.)

2. **AI Enhancements**
   - Fine-tuned models
   - Custom embeddings
   - Multi-modal search (text + images)
   - Automatic summarization

3. **Mobile Applications**
   - iOS app
   - Android app
   - Mobile-optimized web
   - Push notifications

4. **Advanced RAG**
   - Multi-hop reasoning
   - Fact verification
   - Citation validation
   - Knowledge graph integration

5. **Integrations**
   - Slack bot
   - Microsoft Teams integration
   - Email digests
   - Browser extension

---

## 12. DELIVERABLES

### 12.1 Software Deliverables

1. **Source Code**
   - Complete backend (Python/FastAPI)
   - Complete frontend (Next.js/TypeScript)
   - Configuration files
   - Deployment scripts

2. **Docker Images**
   - Backend container
   - Frontend container
   - Docker Compose configuration

3. **Database**
   - Vector store schema
   - Sample data
   - Migration scripts

### 12.2 Documentation Deliverables

1. **Technical Documentation**
   - README.md (Setup instructions)
   - PROJECT_STRUCTURE.md (Architecture)
   - API documentation (OpenAPI/Swagger)
   - Code comments and docstrings

2. **User Documentation**
   - QUICKSTART.md (Getting started)
   - INSTALLATION.md (Detailed setup)
   - User guide
   - FAQ

3. **Project Reports**
   - Project scope (this document)
   - Research paper
   - Development summary
   - Testing report

---

## 13. TIMELINE & MILESTONES

### Development Timeline (Approximate)

| Phase | Duration | Key Milestones |
|-------|----------|----------------|
| **Phase 1**: Requirements & Design | Week 1-2 | System architecture, Technology selection |
| **Phase 2**: Core Backend Development | Week 3-5 | RAG implementation, Vector store setup |
| **Phase 3**: Document Processing | Week 6-7 | Multi-format support, OCR integration |
| **Phase 4**: Frontend Development | Week 8-9 | Chat UI, Upload interface |
| **Phase 5**: Integration & Testing | Week 10-11 | API integration, Bug fixes |
| **Phase 6**: Deployment & Documentation | Week 12 | Docker setup, Documentation |

---

## 14. SUCCESS CRITERIA

### 14.1 Functional Success Criteria

- ✅ Successfully process at least 5 different document formats
- ✅ Achieve >80% accuracy in answering document-based questions
- ✅ Provide source citations for all knowledge base answers
- ✅ Support asynchronous document processing
- ✅ Implement intelligent query routing with >90% accuracy

### 14.2 Non-Functional Success Criteria

- ✅ Average response time < 5 seconds
- ✅ Handle concurrent uploads without blocking
- ✅ Support at least 100 documents in knowledge base
- ✅ Mobile-responsive frontend
- ✅ 99% uptime with proper error handling

### 14.3 User Acceptance Criteria

- ✅ Intuitive user interface requiring no training
- ✅ Clear feedback on document processing status
- ✅ Helpful error messages and guidance
- ✅ Persistent chat history across sessions
- ✅ Easy document upload with drag-and-drop

---

## 15. CONCLUSION

The Personal Knowledge Assistant represents a comprehensive implementation of modern AI technologies including RAG, vector databases, and LLM integration. The project successfully demonstrates how advanced NLP techniques can be applied to create practical, user-friendly applications for knowledge management and retrieval.

### Key Achievements:

1. **Technical Excellence**
   - Clean, modular architecture following best practices
   - Scalable design with separation of concerns
   - Production-ready containerization

2. **Feature Completeness**
   - Multi-format document support
   - Intelligent query routing
   - Modern, responsive UI
   - Comprehensive API

3. **Practical Application**
   - Solves real-world information retrieval problems
   - Accessible through intuitive interface
   - Quick setup and deployment
   - Cost-effective with free LLM options

### Educational Value:

This project demonstrates proficiency in:
- Full-stack web development
- AI/ML integration
- RESTful API design
- Modern DevOps practices
- Software architecture principles

The system is production-ready, well-documented, and provides a solid foundation for future enhancements and research in the field of AI-powered knowledge management.

---

## 16. REFERENCES & RESOURCES

### Technical References:

1. **RAG (Retrieval-Augmented Generation)**
   - Lewis et al. (2020) - "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks"
   - Paper: https://arxiv.org/abs/2005.11401

2. **Vector Databases**
   - ChromaDB Documentation: https://docs.trychroma.com/
   - Sentence Transformers: https://www.sbert.net/

3. **LLM Integration**
   - LangChain Documentation: https://python.langchain.com/
   - OpenAI API: https://platform.openai.com/docs
   - Cohere API: https://docs.cohere.com/

4. **Web Frameworks**
   - FastAPI: https://fastapi.tiangolo.com/
   - Next.js: https://nextjs.org/docs

### Project Links:

- **GitHub Repository**: https://github.com/Nimish-27/Personal-Knowledge-Assistant
- **Live Demo**: [To be deployed]
- **Documentation**: [In repository]

---

**Project Version**: 2.0.0  
**Last Updated**: February 13, 2026  
**Document Prepared By**: [Your Name]  
**Academic Institution**: [Your Institution]  
**Course/Project**: Mini Project Submission  

---

