"""Tests for coalesced post-transition reads without HA or Bluetooth."""
import asyncio
import importlib.util
from pathlib import Path
from unittest.mock import AsyncMock, Mock

path = Path(__file__).parents[1] / "custom_components" / "telink_mesh" / "deferred_refresh.py"
spec = importlib.util.spec_from_file_location("deferred_refresh", path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def make(lock=None, delay=0):
    tasks = []
    def start(coro):
        task = asyncio.create_task(coro)
        tasks.append(task)
        return task
    update = Mock()
    helper = module.DeferredRefresh(lock or asyncio.Lock(), start, update, delay=delay)
    return helper, tasks, update


async def flush(tasks):
    await asyncio.sleep(0)
    await asyncio.sleep(0)
    if tasks:
        await asyncio.gather(*tasks)


def test_coalesces_to_latest_only():
    async def scenario():
        helper, tasks, update = make()
        first, last = AsyncMock(), AsyncMock()
        helper.schedule(first, lambda: True)
        helper.schedule(last, lambda: True)
        assert helper.pending
        await flush(tasks)
        first.assert_not_awaited()
        last.assert_awaited_once()
        assert not helper.pending
        assert len(tasks) == 1
    asyncio.run(scenario())


def test_no_query_after_cancel():
    async def scenario():
        helper, tasks, _ = make()
        read = AsyncMock()
        helper.schedule(read, lambda: True)
        helper.cancel()
        await flush(tasks)
        read.assert_not_awaited()
        assert not helper.pending
    asyncio.run(scenario())


def test_stale_session_skipped():
    async def scenario():
        helper, tasks, _ = make()
        read = AsyncMock()
        helper.schedule(read, lambda: False)
        await flush(tasks)
        read.assert_not_awaited()
        assert not helper.pending
    asyncio.run(scenario())


def test_queued_read_invalidated_under_command_lock():
    async def scenario():
        lock = asyncio.Lock()
        helper, tasks, _ = make(lock)
        first, last = AsyncMock(), AsyncMock()
        async with lock:
            helper.schedule(first, lambda: True)
            await asyncio.sleep(0)
            await asyncio.sleep(0)
            await asyncio.sleep(0)
            assert tasks
            helper.cancel()
            helper.schedule(last, lambda: True)
        await flush(tasks)
        first.assert_not_awaited()
        last.assert_awaited_once()
        assert not helper.pending
    asyncio.run(scenario())


def test_in_flight_read_finishes_without_cancellation():
    async def scenario():
        helper, tasks, _ = make()
        entered, release = asyncio.Event(), asyncio.Event()
        async def read():
            entered.set()
            await release.wait()
        helper.schedule(read, lambda: True)
        await asyncio.wait_for(entered.wait(), 1)
        helper.cancel()
        release.set()
        await flush(tasks)
        assert not tasks[0].cancelled()
        assert not helper.pending
    asyncio.run(scenario())


def test_failed_read_clears_pending():
    async def scenario():
        helper, tasks, _ = make()
        read = AsyncMock(side_effect=RuntimeError("test"))
        helper.schedule(read, lambda: True)
        await flush(tasks)
        assert not helper.pending
    asyncio.run(scenario())


def test_delay_not_immediate():
    async def scenario():
        helper, tasks, _ = make(delay=0.03)
        read = AsyncMock()
        helper.schedule(read, lambda: True)
        await asyncio.sleep(0)
        read.assert_not_awaited()
        await asyncio.sleep(0.05)
        await flush(tasks)
        read.assert_awaited_once()
    asyncio.run(scenario())
