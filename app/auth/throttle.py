"""Slow down password guessing and bulk signup.

Counts are kept in this process: they are lost on restart, and each worker process has
its own. Behind a reverse proxy every client may show the proxy's address.
"""

import time
from collections import OrderedDict

MAX_KEYS = 10_000  # the oldest is forgotten first


class Window:
    """At most ``limit`` events per key within ``seconds``."""

    def __init__(self, limit: int, seconds: int):
        self.limit, self.seconds = limit, seconds
        self._events: "OrderedDict[str, list]" = OrderedDict()

    def _recent(self, key: str) -> list:
        since = time.monotonic() - self.seconds
        return [at for at in self._events.get(key, ()) if at > since]

    def full(self, key: str) -> bool:
        return len(self._recent(key)) >= self.limit

    def add(self, key: str) -> None:
        self._events[key] = self._recent(key) + [time.monotonic()]
        self._events.move_to_end(key)
        while len(self._events) > MAX_KEYS:
            self._events.popitem(last=False)

    def forget(self, key: str) -> None:
        self._events.pop(key, None)

    def clear(self) -> None:
        self._events.clear()
