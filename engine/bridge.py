from threading import Lock
from typing import Generic, TypeVar

from engine.core.snapshot import BaseSnapshot

S = TypeVar("S", bound=BaseSnapshot)

class Bridge(Generic[S]):
    def __init__(self):
        self._snapshot: S | None = None
        self._lock = Lock()
        self._failure: BaseException | None = None

    def _report_failure(self, error: BaseException):
        with self._lock:
            self._failure = error

    def _raise_if_failed(self):
        if self._failure is not None:
            raise self._failure

    def push_snapshot(self, snapshot: S):
        with self._lock:
            self._snapshot = snapshot

    def latest_snapshot(self) -> S | None:
        with self._lock:
            self._raise_if_failed()
            return self._snapshot