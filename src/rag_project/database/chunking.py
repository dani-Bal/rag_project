"""Chunking strategies built on langchain-text-splitters.

Replaces the previous chonkie-based chunking.

Note: langchain 1.x no longer ships a `SemanticChunker`, so the SEMANTIC
strategy is implemented here on top of ``langchain_openai.OpenAIEmbeddings``
(classic percentile-breakpoint approach). The LATE strategy cannot be
implemented with an OpenAI-compatible text-embeddings API at all (late
chunking needs token-level model embeddings concatenated per chunk), so it
raises ``NotImplementedError``.
"""

import logging
import re
from dataclasses import dataclass
from enum import StrEnum
from functools import lru_cache

import numpy as np
import tiktoken
from langchain_openai import OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter, TokenTextSplitter

from rag_project.config import get_settings

logger = logging.getLogger(__name__)

# Sobald ein OpenAI-kompatibler Text-Embeddings-API-Endpunkt konfiguriert ist,
# zaehlt tiktoken die Token-Zahl fuer die Chunk-Groesse.
DEFAULT_TOKEN_ENCODING = "cl100k_base"
TOKEN_COUNT = 35
OVERLAP = 5
SEMANTIC_BREAKPOINT_PERCENTILE = 95.0

# Satzgrenzen inkl. deutscher/englischer Satzzeichen.
_SENTENCE_SPLIT_REGEX = re.compile(r"(?<=[.!?！？。])\s+")


@dataclass
class Chunk:
    """Ein fertiger Chunk mit Text, Tokenzahl und optionalem Embedding."""

    text: str
    token_count: int
    embedding: list[float] | None = None


class ChunkingStrategy(StrEnum):
    FIXED_SIZE = "fixed_size"
    RECURSIVE = "recursive"
    SEMANTIC = "semantic"
    LATE = "late"
    SENTENCE = "sentence"


@lru_cache(maxsize=1)
def _get_tokenizer() -> tiktoken.Encoding:
    return tiktoken.get_encoding(DEFAULT_TOKEN_ENCODING)


def _token_length(text: str) -> int:
    """Tokenzahl eines Textes als laengen-Funktion fuer die Splitter."""
    if not text:
        return 0
    return len(_get_tokenizer().encode(text))


@lru_cache(maxsize=1)
def get_embeddings() -> OpenAIEmbeddings:
    """Shared, gecachter OpenAI-kompatibler Embeddings-Client.

    Wird sowohl beim Indexing (chunk_text) als auch beim Retrieval
    (agent.tools.retrieve_most_relevant_documents) verwendet, damit die
    Vektoren aus derselben Quelle stammen.
    """
    settings = get_settings()
    return OpenAIEmbeddings(
        model=settings.embedding_model_name,
        api_key=settings.embedding_model_api_key,
        base_url=settings.embedding_model_provider_url,
        check_embedding_ctx_length=False,
    )


def _make_chunk(text: str) -> Chunk:
    return Chunk(text=text, token_count=_token_length(text))


def _chunk_fixed_size(content: str) -> list[Chunk]:
    splitter = TokenTextSplitter(
        encoding_name=DEFAULT_TOKEN_ENCODING,
        chunk_size=TOKEN_COUNT,
        chunk_overlap=OVERLAP,
        disallowed_special=(),
    )
    return [_make_chunk(text) for text in splitter.split_text(content)]


def _chunk_by_sentences(content: str) -> list[Chunk]:
    # Saetze bleiben ganz; Gruppen werden anhand des Token-Budgets gebildet.
    splitter = RecursiveCharacterTextSplitter(
        separators=["\n\n", "\n", ". ", " ", ""],
        chunk_size=TOKEN_COUNT,
        chunk_overlap=0,
        length_function=_token_length,
        keep_separator="end",
    )
    return [_make_chunk(text) for text in splitter.split_text(content)]


def _chunk_recursive(content: str) -> list[Chunk]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=TOKEN_COUNT,
        chunk_overlap=OVERLAP,
        length_function=_token_length,
    )
    return [_make_chunk(text) for text in splitter.split_text(content)]


def _split_sentences(text: str) -> list[str]:
    return [sentence.strip() for sentence in _SENTENCE_SPLIT_REGEX.split(text) if sentence.strip()]


def _chunk_semantic(content: str) -> list[Chunk]:
    """Semantische Chunks via Embedding-Distanzen benachbarter Saetze.

    Entspricht dem klassischen langchain ``SemanticChunker`` (percentile):
    An Stellen, an denen die Kosinus-Distanz zwischen zwei benachbarten
    Saetzen ueber einem Schwellwert (95. Perzentil) liegt, wird ein neuer
    Chunk begonnen.
    """
    sentences = _split_sentences(content)
    if len(sentences) <= 1:
        return [_make_chunk(content)]

    vectors = get_embeddings().embed_documents(sentences)

    distances: list[float] = []
    for left, right in zip(vectors, vectors[1:], strict=False):
        norm_left = float(np.linalg.norm(left))
        norm_right = float(np.linalg.norm(right))
        if norm_left == 0.0 or norm_right == 0.0:
            distances.append(0.0)
        else:
            cosine = float(np.dot(left, right) / (norm_left * norm_right))
            distances.append(max(0.0, 1.0 - cosine))

    threshold = float(np.percentile(distances, SEMANTIC_BREAKPOINT_PERCENTILE))
    breaks = [index + 1 for index, distance in enumerate(distances) if distance >= threshold]

    texts: list[str] = []
    start = 0
    for end in [*breaks, len(sentences)]:
        joined = " ".join(sentences[start:end])
        if joined.strip():
            texts.append(joined)
        start = end
    return [_make_chunk(text) for text in texts]


def chunk_text(content: str, strategy: ChunkingStrategy) -> list[Chunk]:
    """Text je nach Strategie in Chunks zerlegen und Embeddings erzeugen."""
    if not content.strip():
        raise ValueError("Inhalt darf nicht leer sein.")

    if not isinstance(strategy, ChunkingStrategy):
        raise ValueError("Strategie muss vorhanden sein.")

    match strategy:
        case ChunkingStrategy.FIXED_SIZE:
            chunks = _chunk_fixed_size(content)
        case ChunkingStrategy.SENTENCE:
            chunks = _chunk_by_sentences(content)
        case ChunkingStrategy.RECURSIVE:
            chunks = _chunk_recursive(content)
        case ChunkingStrategy.SEMANTIC:
            chunks = _chunk_semantic(content)
        case ChunkingStrategy.LATE:
            raise NotImplementedError(
                "Late chunking benoetigt Token-Level-Embeddings aus einem lokalen "
                "Modell und ist mit einer OpenAI-kompatiblen Embeddings-API nicht moeglich."
            )
        case _:
            raise ValueError(f"Unbekannte Strategie: {strategy}")

    # Fehlende Embeddings ueber die OpenAI-kompatible Embeddings-API erzeugen.
    missing_chunks = [chunk for chunk in chunks if chunk.embedding is None]
    if missing_chunks:
        embeddings = get_embeddings().embed_documents([chunk.text for chunk in missing_chunks])
        for chunk, embedding in zip(missing_chunks, embeddings, strict=True):
            chunk.embedding = embedding

    return chunks
