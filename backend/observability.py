import time
from typing import Dict, Any, List, Optional
from collections import deque

_start_time = time.time()
_total_queries = 0
_cache_hits = 0
_blocked_queries = 0
_query_latencies = deque(maxlen=200)
_queries_by_scope: Dict[str, int] = {}
_recent_events = deque(maxlen=20)

def record_query(
    endpoint: str,
    latency_ms: float,
    cache_hit: bool = False,
    blocked: bool = False,
    doc_id: Optional[str] = None,
    status_code: int = 200
):
    """Record query metrics and telemetry in memory."""
    global _total_queries, _cache_hits, _blocked_queries
    _total_queries += 1
    if cache_hit:
        _cache_hits += 1
    if blocked:
        _blocked_queries += 1

    _query_latencies.append(latency_ms)

    scope_key = doc_id or "all"
    _queries_by_scope[scope_key] = _queries_by_scope.get(scope_key, 0) + 1

    _recent_events.append({
        "timestamp": round(time.time(), 2),
        "endpoint": endpoint,
        "latency_ms": round(latency_ms, 2),
        "cache_hit": cache_hit,
        "blocked": blocked,
        "scope": scope_key,
        "status": status_code
    })

def get_metrics() -> Dict[str, Any]:
    """Return aggregated telemetry and health metrics."""
    uptime_sec = round(time.time() - _start_time, 1)
    
    latencies = list(_query_latencies)
    avg_latency = round(sum(latencies) / len(latencies), 2) if latencies else 0.0
    sorted_lats = sorted(latencies)
    p95_index = int(len(sorted_lats) * 0.95)
    p95_latency = sorted_lats[p95_index] if sorted_lats else 0.0

    hit_rate = round((_cache_hits / _total_queries * 100), 1) if _total_queries > 0 else 0.0

    return {
        "uptime_seconds": uptime_sec,
        "total_queries": _total_queries,
        "cache_hits": _cache_hits,
        "cache_hit_rate_pct": hit_rate,
        "blocked_queries": _blocked_queries,
        "avg_latency_ms": avg_latency,
        "p95_latency_ms": round(p95_latency, 2),
        "queries_by_scope": dict(_queries_by_scope),
        "recent_events": list(_recent_events)[-10:]
    }

def reset_metrics():
    """Reset telemetry counters."""
    global _total_queries, _cache_hits, _blocked_queries
    _total_queries = 0
    _cache_hits = 0
    _blocked_queries = 0
    _query_latencies.clear()
    _queries_by_scope.clear()
    _recent_events.clear()
