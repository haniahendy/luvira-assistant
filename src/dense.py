"""Dense retrieval with a small multilingual sentence-embedding model that runs locally.

The model is downloaded once by sentence-transformers (about 470 MB for the MiniLM checkpoint) and needs no
API key or account. Chunk embeddings are cached under data/ so repeat runs are instant. If the dependency or the
model is missing, `available()` returns False and the retriever falls back to BM25 alone.
"""
import hashlib
import json
import pathlib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
CACHE = ROOT / "data" / "chunk_embeddings.npz"
MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

_MODEL = None
_FAILED = None


def available():
    global _FAILED
    if _MODEL is not None:
        return True
    if _FAILED:
        return False
    try:
        from sentence_transformers import SentenceTransformer  # noqa: F401
        return True
    except Exception as exc:  # pragma: no cover - exercised only without the dependency
        _FAILED = str(exc)
        return False


def _model():
    global _MODEL, _FAILED
    if _MODEL is not None:
        return _MODEL
    try:
        from sentence_transformers import SentenceTransformer
        _MODEL = SentenceTransformer(MODEL_NAME)
        return _MODEL
    except Exception as exc:  # pragma: no cover
        _FAILED = str(exc)
        return None


def _key(chunks):
    joined = "\n".join(c["section"] + c["text"] for c in chunks)
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()[:16]


def chunk_matrix(chunks):
    """Embeddings for the passages, cached by a hash of their text."""
    key = _key(chunks)
    if CACHE.exists():
        saved = np.load(CACHE, allow_pickle=False)
        if str(saved["key"]) == key:
            return saved["matrix"]
    model = _model()
    if model is None:
        return None
    texts = [c["section"] + ". " + c["text"] for c in chunks]
    matrix = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
    CACHE.parent.mkdir(exist_ok=True)
    np.savez(CACHE, key=key, matrix=matrix)
    return matrix


def scores(query, chunks, matrix):
    model = _model()
    if model is None or matrix is None:
        return None
    q = model.encode([query], normalize_embeddings=True, show_progress_bar=False)[0]
    return matrix @ q


def ranking(query, chunks, matrix, lang=None):
    """Passage indices ordered by dense similarity, restricted to one language."""
    sims = scores(query, chunks, matrix)
    if sims is None:
        return []
    idx = [i for i, c in enumerate(chunks) if lang is None or c["lang"] == lang]
    return sorted(idx, key=lambda i: -sims[i])


def embed(texts):
    model = _model()
    if model is None:
        return None
    return model.encode(texts, normalize_embeddings=True, show_progress_bar=False)


def embed_query(text):
    model = _model()
    if model is None:
        return None
    return model.encode([text], normalize_embeddings=True, show_progress_bar=False)[0]
