---
title: Threads
group: Standard library
summary: Starting and joining threads, atomics, locks and condition variables, a queue with a limit, stopping, and the rules that keep races and deadlocks away.
---
## The rules

1. If two threads use a variable and one of them writes, it needs an **atomic** or a **lock**. Otherwise it's a data race, and undefined behavior.
2. The best thing to share is **nothing**. Give every thread its own data and join the results at the end.
3. Hold one lock at a time, and briefly. For two, use `std::scoped_lock both(a, b);`.
4. Every thread is joined.
5. No exception may leave a thread.
6. Test with `-fsanitize=thread`.

## Start and share

```cpp
#include <atomic>
#include <mutex>
#include <print>
#include <thread>
#include <vector>

int main() {
    std::atomic<int> hits = 0;
    std::mutex mutex;
    std::vector<int> finished;               // protected by mutex

    std::vector<std::thread> threads;
    for (int id = 0; id < 4; id++) {
        threads.emplace_back([&, id] {       // id as a copy: the loop goes on
            for (int i = 0; i < 1000; i++) hits++;
            const std::scoped_lock lock(mutex);
            finished.push_back(id);
        });
    }
    for (std::thread& t : threads) t.join();
    std::println("{} hits, {} threads", hits.load(), finished.size());
}
```

```text
4000 hits, 4 threads
```

`std::jthread` joins by itself and can be asked to stop with a `std::stop_token`. GCC has it. In Clang's library it was switched off by default until recently, so check yours.

An atomic makes **one** step safe. `if (n < 10) n++;` is two. Use `compare_exchange_strong`, or a lock.

## Wait for something

A **condition variable** lets a thread sleep until there's something to do. Here's a queue with a limit, so that a fast producer can't fill the memory:

```cpp
#include <condition_variable>
#include <mutex>
#include <optional>
#include <print>
#include <queue>
#include <thread>

template <typename T>
class Queue {
public:
    explicit Queue(std::size_t limit) : limit_(limit) {}

    bool push(T item) {
        std::unique_lock lock(mutex_);
        changed_.wait(lock, [&] { return closed_ || items_.size() < limit_; });
        if (closed_) return false;
        items_.push(std::move(item));
        changed_.notify_all();
        return true;
    }

    std::optional<T> pop() {                 // nothing: closed and empty
        std::unique_lock lock(mutex_);
        changed_.wait(lock, [&] { return closed_ || !items_.empty(); });
        if (items_.empty()) return std::nullopt;
        T item = std::move(items_.front());
        items_.pop();
        changed_.notify_all();
        return item;
    }

    void close() {
        const std::scoped_lock lock(mutex_);
        closed_ = true;
        changed_.notify_all();
    }

private:
    std::mutex mutex_;
    std::condition_variable changed_;
    std::queue<T> items_;
    std::size_t limit_;
    bool closed_ = false;
};

int main() {
    Queue<int> queue(2);
    int sum = 0;
    std::thread worker([&] { while (const auto n = queue.pop()) sum += *n; });
    for (int i = 1; i <= 100; i++) queue.push(i);
    queue.close();
    worker.join();
    std::println("{}", sum);
}
```

```text
5050
```

Always `wait` with a condition. A thread can wake up without a reason, or find that another one was faster.

## A result from another thread

```cpp
#include <future>
#include <print>
#include <stdexcept>

int main() {
    auto answer = std::async(std::launch::async, [] { return 6 * 7; });
    std::println("{}", answer.get());

    auto broken = std::async(std::launch::async, []() -> int { throw std::runtime_error("no luck"); });
    try {
        broken.get();
    } catch (const std::runtime_error& e) {
        std::println("{}", e.what());
    }
}
```

```text
42
no luck
```

`get` waits, and throws again what the other thread threw. Keep the future in a variable: without one, the program waits right there, and nothing runs side by side.

## Once, and per thread

- `static Config c = load();` in a function is made once, even with many threads.
- `thread_local int depth = 0;` exists once for each thread.
- Reading a container from many threads is fine as long as nobody changes it.
- `println` from two threads is no data race, but the lines can come in any order.
