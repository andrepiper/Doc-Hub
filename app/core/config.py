import os
from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "AI-Powered RAG API"
    VERSION: str = "0.7.0"
    
    OPENAI_API_KEY: Optional[str] = None
    GEMINI_API_KEY: Optional[str] = None  # Google Gemini API key
    
    # Model Configuration
    EMBEDDING_MODEL: str = "text-embedding-ada-002"
    CHAT_MODEL: str = "gpt-4o"
    GEMINI_MODEL: str = "gemini-2.0-flash-exp"  # Gemini model for synthesis
    
    # RAG Configuration
    TEXT_CHUNK_SIZE: int = 500
    TOP_K_RESULTS: int = 3
    MIN_TEXT_FOR_OCR_THRESHOLD: int = 100
    
    # Security
    API_KEY: Optional[str] = None  # Set in .env to enable auth
    
    # ChromaDB
    CHROMA_PERSIST_DIR: str = "./chroma_data"
    
    # Offline Mode
    OFFLINE_RAG: bool = False  # Set to true in .env for local-only mode
    LOCAL_EMBED_MODEL: str = "all-MiniLM-L6-v2"  # SentenceTransformers model
    
    # Ollama (Local LLM)
    OLLAMA_BASE_URL: str = "http://localhost:11434"  # Default Ollama server
    OLLAMA_MODEL: str = "llama3.2"  # Default model (change to mistral, phi, etc.)

    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"  # Allow extra env vars

settings = Settings()
