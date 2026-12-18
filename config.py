import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # LLM Provider: "cohere", "groq", "openai"
    LLM_PROVIDER = os.getenv("LLM_PROVIDER", "groq")  # Groq is 10x faster
    
    # Self-Reflection for better answers
    ENABLE_REFLECTION = os.getenv("ENABLE_REFLECTION", "false").lower() == "true"
    
    # API Keys
    COHERE_API_KEY = os.getenv("COHERE_API_KEY")
    GROQ_API_KEY = os.getenv("GROQ_API_KEY")
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    
    # Paths
    KNOWLEDGE_BASE_PATH = "./data/knowledge_base"
    VECTOR_DB_PATH = "./data/vector_db"
    
    # OCR Settings
    TESSERACT_PATH = os.getenv("TESSERACT_PATH", None)  # Set if not in PATH
    OCR_LANGUAGE = "eng"  # Language for OCR
    
    # Chunking Settings
    CHUNK_SIZE = 500  # Smaller chunks for faster processing
    CHUNK_OVERLAP = 50  # Minimal overlap for speed
    
    # Parallel Processing Settings
    ENABLE_PARALLEL_PROCESSING = os.getenv("ENABLE_PARALLEL_PROCESSING", "true").lower() == "true"
    MAX_WORKERS = int(os.getenv("MAX_WORKERS", "0")) or None  # 0 or None = CPU count
    
    # Search Settings
    TOP_K_RESULTS = 1  # Single most relevant document for fastest response
    SIMILARITY_THRESHOLD = float(os.getenv("SIMILARITY_THRESHOLD", "0.05"))

    # Guardrails Settings
    ENABLE_GUARDRAILS = os.getenv("ENABLE_GUARDRAILS", "true").lower() == "true"
    INITIAL_RELEVANCE_THRESHOLD = float(os.getenv("INITIAL_RELEVANCE_THRESHOLD", "0.15"))
    VALIDATION_RELEVANCE_THRESHOLD = float(os.getenv("VALIDATION_RELEVANCE_THRESHOLD", "0.25"))
    MIN_TOP_SCORE_FOR_KB = float(os.getenv("MIN_TOP_SCORE_FOR_KB", "0.50"))
    OUTSIDE_KB_MESSAGE = os.getenv("OUTSIDE_KB_MESSAGE", "that information is outside my knowledge base.")
    KB_MESSAGE = os.getenv("KB_MESSAGE", "answered from knowledge base.")
    GENERAL_MESSAGE = os.getenv("GENERAL_MESSAGE", "answered using general knowledge.")