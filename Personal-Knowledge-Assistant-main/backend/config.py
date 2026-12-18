"""
Configuration Management
Centralized configuration for the application
"""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

class Settings:
    """Application Settings"""
    
    # Application Info
    APP_NAME = "Personal Knowledge Assistant"
    VERSION = "2.0.0"
    
    # LLM Provider: "cohere", "groq", "openai"
    LLM_PROVIDER = os.getenv("LLM_PROVIDER", "cohere")
    
    # Self-Reflection for better answers
    ENABLE_REFLECTION = os.getenv("ENABLE_REFLECTION", "false").lower() == "true"
    
    # API Keys
    COHERE_API_KEY = os.getenv("COHERE_API_KEY")
    GROQ_API_KEY = os.getenv("GROQ_API_KEY")
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    
    # Paths
    BASE_DIR = Path(__file__).parent.parent
    KNOWLEDGE_BASE_PATH = BASE_DIR / "data" / "knowledge_base"
    VECTOR_DB_PATH = BASE_DIR / "data" / "vector_db"
    USER_DATA_PATH = BASE_DIR / "data" / "users"
    AUTH_DB_PATH = BASE_DIR / "data" / "auth.sqlite3"

    # Authentication
    GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "").strip()
    FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "http://localhost:3000").rstrip("/")
    AUTH_COOKIE_SECURE = os.getenv("AUTH_COOKIE_SECURE", "false").lower() == "true"
    AUTH_SESSION_TTL_SECONDS = int(os.getenv("AUTH_SESSION_TTL_SECONDS", "604800"))
    
    # OCR Settings
    TESSERACT_PATH = os.getenv("TESSERACT_PATH", None)
    OCR_LANGUAGE = "eng"
    
    # Document Processing Settings
    CHUNK_SIZE = 1000
    CHUNK_OVERLAP = 200
    
    # Parallel Processing Settings
    ENABLE_PARALLEL_PROCESSING = os.getenv("ENABLE_PARALLEL_PROCESSING", "true").lower() == "true"
    MAX_WORKERS = int(os.getenv("MAX_WORKERS", "0")) or None  # 0 or None = CPU count
    
    # Vector Search Settings
    TOP_K_RESULTS = 2
    SIMILARITY_THRESHOLD = float(os.getenv("SIMILARITY_THRESHOLD", "0.05"))
    
    # LLM Settings
    LLM_TEMPERATURE = 0.3
    MAX_CHAT_HISTORY = 5
    
    # API Settings
    API_HOST = os.getenv("API_HOST", "0.0.0.0")
    API_PORT = int(os.getenv("API_PORT", "8000"))
    
    # Redis Cache Settings
    REDIS_ENABLED = os.getenv("REDIS_ENABLED", "true").lower() == "true"
    REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
    REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
    REDIS_DB = int(os.getenv("REDIS_DB", "0"))
    REDIS_PASSWORD = os.getenv("REDIS_PASSWORD", None)
    CACHE_TTL = int(os.getenv("CACHE_TTL", "3600"))  # 1 hour default
    
    @classmethod
    def ensure_directories(cls):
        """Ensure required directories exist"""
        cls.KNOWLEDGE_BASE_PATH.mkdir(parents=True, exist_ok=True)
        cls.VECTOR_DB_PATH.mkdir(parents=True, exist_ok=True)
        cls.USER_DATA_PATH.mkdir(parents=True, exist_ok=True)
        cls.AUTH_DB_PATH.parent.mkdir(parents=True, exist_ok=True)


settings = Settings()
