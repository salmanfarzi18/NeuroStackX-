from collections import OrderedDict
from threading import Lock
from time import monotonic

from fastapi import HTTPException, Request

_attempts: OrderedDict[tuple[str, str], tuple[float, int]] = OrderedDict()
_lock = Lock()


def limit_requests(request: Request, scope: str, *, count: int, seconds: int) -> None:
    """Limit basic abuse for a single worker using the server's peer address."""
    peer = request.client.host if request.client else "unknown"
    key = (scope, peer)
    now = monotonic()
    with _lock:
        expiry, attempts = _attempts.get(key, (0, 0))
        if expiry <= now:
            expiry, attempts = now + seconds, 0
        if attempts >= count:
            raise HTTPException(
                status_code=429,
                detail="Too many requests. Please try again shortly.",
                headers={"Retry-After": str(int(expiry - now) + 1)},
            )
        _attempts[key] = expiry, attempts + 1
        _attempts.move_to_end(key)
        if len(_attempts) > 10000:
            _attempts.popitem(last=False)
