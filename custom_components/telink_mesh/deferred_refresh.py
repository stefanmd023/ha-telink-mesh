"""Coalesce detailed state reads after device-side transitions."""
from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Coroutine
import logging
from typing import Any

_LOGGER = logging.getLogger(__name__)
SETTLE_DELAY = 2.0


class DeferredRefresh:
    """One read after the last command, serialized with command writes.

    A generation invalidates obsolete timers and queued reads. Never cancel an
    in-flight GATT operation; the shared lock lets it finish before new writes.
    """

    def __init__(
        self,
        lock: asyncio.Lock,
        start_task: Callable[[Coroutine[Any, Any, None]], Any],
        on_change: Callable[[], None],
        delay: float = SETTLE_DELAY,
    ) -> None:
        self._lock = lock
        self._start_task = start_task
        self._on_change = on_change
        self._delay = delay
        self._timer: asyncio.TimerHandle | None = None
        self._generation = 0
        self.pending = False

    def cancel(self) -> None:
        self._generation += 1
        if self._timer is not None:
            self._timer.cancel()
            self._timer = None
        if self.pending:
            self.pending = False
            self._on_change()

    def schedule(
        self, refresh: Callable[[], Awaitable[None]], valid: Callable[[], bool]
    ) -> None:
        self._generation += 1
        if self._timer is not None:
            self._timer.cancel()
        generation = self._generation
        self._timer = asyncio.get_running_loop().call_later(
            self._delay, self._start, generation, refresh, valid
        )
        self.pending = True
        self._on_change()

    def _start(
        self, generation: int, refresh: Callable[[], Awaitable[None]],
        valid: Callable[[], bool],
    ) -> None:
        if generation != self._generation:
            return
        self._timer = None
        self._start_task(self._run(generation, refresh, valid))

    async def _run(
        self, generation: int, refresh: Callable[[], Awaitable[None]],
        valid: Callable[[], bool],
    ) -> None:
        try:
            async with self._lock:
                if generation == self._generation and valid():
                    await refresh()
        except Exception as err:
            _LOGGER.debug("Briloner deferred status request failed: %s", type(err).__name__)
        finally:
            if generation == self._generation:
                self.pending = False
                self._on_change()
