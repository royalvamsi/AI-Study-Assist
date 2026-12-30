"""Cache passage IDs only. Every lookup uses the freshly authorized corpus."""

import json
import time
from collections import OrderedDict
from threading import Lock

from storage import digest, shared
from study import search

entries = OrderedDict()
lock = Lock()


def lookup(owner, query, chunks, hybrid):
    index = {c["ref"]: c for c in chunks}
    key = digest(repr((owner, query, tuple(index), hybrid, "v2", 6)))
    if shared is not None:
        cached = shared.get("study:refs:" + key)
        if cached:
            refs = json.loads(cached)
            if all(k in index for k in refs):
                return [index[k] for k in refs], True
    with lock:
        expiry, refs = entries.get(key, (0, []))
        if expiry > time.monotonic():
            entries.move_to_end(key)
            return [index[k] for k in refs], True
    selected = search(query, chunks, 6, hybrid)
    if shared is not None:
        shared.setex("study:refs:" + key, 300, json.dumps([c["ref"] for c in selected]))
    with lock:
        entries[key] = (time.monotonic() + 300, [x["ref"] for x in selected])
        if len(entries) > 256:
            entries.popitem(last=False)
    return selected, False
