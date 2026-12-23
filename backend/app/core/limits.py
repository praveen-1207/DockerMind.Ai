"""Rolling limits for the single-worker hosted API. No forwarded headers parsed here."""
from collections import deque
from time import monotonic

_requests = deque()
_advice = deque()


def rate_limited(peer: str, path: str) -> bool:
    # Synchronous on the ASGI event loop. Only accepted requests occupy memory.
    now = monotonic()
    while _requests and _requests[0][0] <= now - 60:
        _requests.popleft()
    while _advice and _advice[0] <= now - 3600:
        _advice.popleft()
    if len(_requests) >= 300:
        return True
    if path in {"/api/project/upload", "/api/repository/verify"}:
        group, per_peer, total = "import", 6, 20
    elif path == "/api/project/advice":
        group, per_peer, total = "advice", 3, 10
        if len(_advice) >= 60:
            return True
    else:
        group, per_peer, total = "general", 90, 300
    peers = [host for _, host, category in _requests if category == group]
    if len(peers) >= total or peers.count(peer) >= per_peer:
        return True
    _requests.append((now, peer, group))
    if group == "advice":
        _advice.append(now)
    return False
