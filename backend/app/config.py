import os

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://rag:rag@localhost:5433/rag")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")

EMBED_MODEL = os.getenv("EMBED_MODEL", "nomic-embed-text")
EMBED_DIM = 768

# "ollama" (local, free) or "claude" (Anthropic API).
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "ollama").lower()
# gemma3:1b fits in ~1 GB of RAM; set OLLAMA_CHAT_MODEL=gemma3 (4B) for better answers if you have the memory.
OLLAMA_CHAT_MODEL = os.getenv("OLLAMA_CHAT_MODEL", "gemma3:1b")
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-opus-5-5")

CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "800"))  # characters
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "150"))
