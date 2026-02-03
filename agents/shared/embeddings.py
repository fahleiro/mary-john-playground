"""Modulo de embeddings usando LangChain com Ollama"""

from langchain_ollama import OllamaEmbeddings
from typing import List

OLLAMA_URL = "http://localhost:11434"
EMBEDDING_MODEL = "nomic-embed-text:latest"

# Instancia do modelo de embeddings
_embeddings = OllamaEmbeddings(
    model=EMBEDDING_MODEL,
    base_url=OLLAMA_URL
)


async def get_embedding(text: str) -> List[float]:
    """Gera embedding para um texto usando OllamaEmbeddings"""
    try:
        return await _embeddings.aembed_query(text)
    except Exception as e:
        print(f"[EMBEDDING] Erro ao gerar embedding: {e}")
        return []


def get_embedding_sync(text: str) -> List[float]:
    """Versao sincrona do get_embedding"""
    try:
        return _embeddings.embed_query(text)
    except Exception as e:
        print(f"[EMBEDDING] Erro ao gerar embedding: {e}")
        return []


async def get_embeddings_batch(texts: List[str]) -> List[List[float]]:
    """Gera embeddings para multiplos textos"""
    try:
        return await _embeddings.aembed_documents(texts)
    except Exception as e:
        print(f"[EMBEDDING] Erro ao gerar embeddings em batch: {e}")
        return []


def get_embeddings() -> OllamaEmbeddings:
    """Retorna instancia do modelo de embeddings para uso com vectorstore"""
    return _embeddings
