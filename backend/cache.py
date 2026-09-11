"""
Simple in-memory response cache for repeated questions.
No Redis needed — bounded LRU-style cache with MD5 key hashing.
"""
import hashlib

_cache = {}
MAX_CACHE_SIZE = 100


def _make_key(question: str, doc_id: str = None) -> str:
    raw = f"{doc_id or 'all'}:{question.lower().strip()}"
    return hashlib.md5(raw.encode()).hexdigest()


def get_cached_answer(question: str, doc_id: str = None):
    """Returns cached answer dict if available, else None."""
    return _cache.get(_make_key(question, doc_id))


def set_cached_answer(question: str, answer: dict, doc_id: str = None):
    """Store an answer in cache, evicting oldest entry if at capacity."""
    _cache[_make_key(question, doc_id)] = answer
    if len(_cache) > MAX_CACHE_SIZE:
        _cache.pop(next(iter(_cache)))


def clear_cache():
    """Clear the entire cache (useful after new document ingestion)."""
    _cache.clear()


def cache_stats() -> dict:
    return {"cached_entries": len(_cache), "max_size": MAX_CACHE_SIZE}
