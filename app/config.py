"""Configuración leída desde el archivo .env (ver .env.example)."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

MONGODB_URI = os.getenv("MONGODB_URI", "")
DB_NAME = os.getenv("DB_NAME", "rag_fallas")

# Embeddings de texto: multilingüe, 384 dimensiones, hasta 512 tokens.
TEXT_MODEL = os.getenv("TEXT_MODEL", "intfloat/multilingual-e5-small")
TEXT_DIM = 384
# CLIP: el codificador de imágenes y un codificador de texto multilingüe alineado con él (512 dimensiones).
CLIP_IMAGE_MODEL = os.getenv("CLIP_IMAGE_MODEL", "clip-ViT-B-32")
CLIP_TEXT_MODEL = os.getenv("CLIP_TEXT_MODEL", "sentence-transformers/clip-ViT-B-32-multilingual-v1")
IMAGE_DIM = 512

# Chunking
ESTRATEGIAS = ["fixed-size", "sentence-aware", "semantic"]
ESTRATEGIA_POR_DEFECTO = os.getenv("ESTRATEGIA_POR_DEFECTO", "sentence-aware")
FIXED_SIZE_TOKENS = int(os.getenv("FIXED_SIZE_TOKENS", "256"))
FIXED_OVERLAP_TOKENS = int(os.getenv("FIXED_OVERLAP_TOKENS", "32"))
SENTENCE_MAX = int(os.getenv("SENTENCE_MAX", "5"))
SENTENCE_OVERLAP = int(os.getenv("SENTENCE_OVERLAP", "1"))
SEMANTIC_THRESHOLD = float(os.getenv("SEMANTIC_THRESHOLD", "0.80"))
SEMANTIC_MAX_TOKENS = int(os.getenv("SEMANTIC_MAX_TOKENS", "400"))
SEMANTIC_MIN_TOKENS = int(os.getenv("SEMANTIC_MIN_TOKENS", "60"))

# Índices de Atlas Vector Search
VECTOR_INDEX_CHUNKS = "vector_index"
VECTOR_INDEX_IMAGENES = "vector_index_img"

# LLM: gemini | openai | ollama | ninguno (respuesta extractiva sin LLM)
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "gemini").lower()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-flash-latest")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")

HISTORIAL_MAX = 20
