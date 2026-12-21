---
title: asyncio
group: Standard library
summary: async and await, coroutines, running many tasks at once with TaskGroup and gather, timeouts, queues, and when threads or processes fit better.
---
## The idea

`asyncio` runs many **I/O-bound** jobs (network calls, waiting on sockets) on one thread. While one task waits, others run. It does **not** speed up CPU-heavy work.

```python
import asyncio

async def fetch(name: str, delay: float) -> str:   # a coroutine function
    await asyncio.sleep(delay)                      # pause; let others run
    return f"{name} done"

async def main():
    result = await fetch("one", 0.1)
    print(result)

asyncio.run(main())        # the single entry point
```

> [!PITFALL]
> Calling `fetch("one", 1)` without `await` does nothing but create a coroutine object (and a "never awaited" warning). And `time.sleep()` inside async code blocks *every* task: use `await asyncio.sleep()`.

## Running things concurrently

```python
async def main():
    # TaskGroup (3.11+): structured, cancels the rest if one fails
    async with asyncio.TaskGroup() as tg:
        t1 = tg.create_task(fetch("a", 1))
        t2 = tg.create_task(fetch("b", 1))
    print(t1.result(), t2.result())          # took ~1s, not 2s

    # gather: results in order
    results = await asyncio.gather(*(fetch(n, 0.5) for n in "xyz"))
```

## Timeouts and limits

```python
async def main():
    try:
        async with asyncio.timeout(2):       # 3.11+
            await fetch("slow", 5)
    except TimeoutError:
        print("gave up")

    sem = asyncio.Semaphore(5)               # at most 5 at once (be polite to servers)
    async def limited(url):
        async with sem:
            return await download(url)
```

## Queues: producer and consumers

```python
async def worker(name, queue):
    while True:
        item = await queue.get()
        try:
            await asyncio.sleep(0.1)          # pretend work
            print(name, "handled", item)
        finally:
            queue.task_done()

async def main():
    queue = asyncio.Queue()
    for i in range(10):
        queue.put_nowait(i)
    workers = [asyncio.create_task(worker(f"w{n}", queue)) for n in range(3)]
    await queue.join()                        # wait until every item is done
    for w in workers:
        w.cancel()
```

## Calling blocking code

```python
data = await asyncio.to_thread(slow_blocking_function, arg)   # run in a thread
```

## Async HTTP

The standard library has no async HTTP client. Use `httpx.AsyncClient` (see [requests and httpx](/python-reference/requests-and-httpx)) or `aiohttp`.

## Which concurrency tool?

| Work | Use |
|---|---|
| many network calls | `asyncio` (with httpx) or a thread pool |
| a few blocking calls in a script | `concurrent.futures.ThreadPoolExecutor` |
| CPU-heavy maths | `concurrent.futures.ProcessPoolExecutor` (or free-threaded Python 3.14+) |

```python
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(max_workers=8) as pool:
    pages = list(pool.map(download, urls))
```

## Try it

```python
import asyncio, time

async def job(name, seconds):
    await asyncio.sleep(seconds)
    return f"{name} ({seconds}s)"

async def main():
    start = time.perf_counter()
    async with asyncio.TaskGroup() as tg:
        tasks = [tg.create_task(job(n, s)) for n, s in [("backup", 0.3), ("email", 0.1), ("report", 0.2)]]
    print([t.result() for t in tasks])
    print(f"took {time.perf_counter() - start:.1f}s, not 0.6s")
    try:
        async with asyncio.timeout(0.05):
            await job("slow", 1)
    except TimeoutError:
        print("slow job timed out")

asyncio.run(main())
```
