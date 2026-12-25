---
title: "F4.2: Waiting for each other"
group: "Level 4: Expert (emberbraid)"
summary: Threads that wait forever leave no error behind - add mutexes, condition variables and polite loops to the tool, and let it say who waits for whom.
decks: [cpp]
tags: [cpp, threads, mutex, testing, secure-coding]
---
## What you'll build

Two transfers at the same time, one from Ann to Bob, the other from Bob to Ann. Each one locks both accounts:

```text
$ build/bank
careless: run 10: nobody can go on: thread 0 waits in join #3 at bank.cpp:39, thread 1 waits in lock #2 at bank.cpp:18, thread 2 waits in lock #1 at bank.cpp:18 (bank.cpp:18)
  thread 1   bank.cpp:17          lock #1
  thread 2   bank.cpp:17          lock #2
  path 1.2
in order: 6 runs, nothing found. These were all orders.
```

The first version gets stuck, and emberbraid says who waits for what, and in which line. The second one was run in all orders, and never does.

## What you'll learn

- Deadlocks, and a rule that makes them impossible
- What a condition variable remembers: nothing
- The difference between a loop that waits and one that never ends
- To check mutexes without having any

## Break it: nobody can go on

```cpp
void transfer_careless(Account& from, Account& to, int cents) {
    const braid::lock_guard first(from.mutex);
    const braid::lock_guard second(to.mutex);
    from.cents -= cents;
    to.cents += cents;
}
```

Each account is locked while its money changes. Nothing is read without a lock. No sanitizer has anything to say about it, and the money is always right.

But if both transfers have their first lock, each of them waits for the other's. Forever. This is a **deadlock**. In a real program, you see no crash and no error, only a server that stops answering on some afternoon. If strangers can choose who sends money to whom, they can also choose the afternoon.

The cure is an order that everybody keeps:

```cpp
// Everybody locks the account with the smaller number first. So nobody who has the second one can wait for the first.
void transfer(Account& from, Account& to, int cents) {
    if (&from == &to) return;
    const bool in_order = from.number < to.number;
    const braid::lock_guard first(in_order ? from.mutex : to.mutex);
    const braid::lock_guard second(in_order ? to.mutex : from.mutex);
    from.cents -= cents;
    to.cents += cents;
}
```

Imagine all threads that wait. The one that holds the largest number of all doesn't wait for a smaller one, because it would have had to take that first. So it goes on, and then so do the others. The standard library has the same idea built in: `std::scoped_lock lock(from.mutex, to.mutex)` takes any number of locks without a deadlock. It fails for `from == to`, though, and that's why the first line is there.

## Step 1: a mutex without a mutex

Only one fiber runs at any time, so our mutex doesn't protect anything. It only has to **behave** like one: a `bool` that says if it's free, and a step that can't happen before that.

```cpp
void mutex::lock(Where where) {
    Run& run = Run::current();
    run.step({.kind = Kind::lock, .object = object_, .ready = &free_, .where = where});
    free_ = false;
    owner_ = run.me();
}
```

`ready` points to that `bool`. While it's false, `choose` doesn't offer this thread to the tree. When there's nobody left to offer, and not everybody is done, we have a deadlock:

```cpp
if (possible == 0) {
    stuck();
    return nothing;
}
```

That's the whole search for deadlocks: two lines, because the scheduler knows it anyway. `stuck` writes down who waits for what.

A real mutex allows a few things that it shouldn't. If a thread unlocks a mutex that belongs to another one, C++ calls that undefined behavior, and most systems say nothing. Ours reports it.

## Step 2: a condition variable forgets

A condition variable is for "wake me when something has changed". The mistake that almost everybody makes with it: they think it remembers a message. **It doesn't.** `notify_one` wakes somebody who's waiting **now**. If nobody is, nothing happens at all.

Here, somebody looks first and waits then, but lets go of the lock in between:

```cpp
#include <print>

#include "braid/braid.hpp"

int main() {
    const braid::Result result = braid::explore([] {
        braid::mutex m;
        braid::condition_variable changed;
        bool ready = false;
        braid::thread waiter([&] {
            braid::unique_lock lock(m);
            if (!ready) {
                lock.unlock();                                // "we don't need the lock for a moment"
                lock.lock();
                changed.wait(lock);
            }
        });
        {
            const braid::lock_guard guard(m);
            ready = true;
        }
        changed.notify_one();
        waiter.join();
    });
    std::println("{}", result.text());
}
```

```text
$ ./wake
run 5: nobody can go on: thread 0 waits in join #3 at wake.cpp:23, thread 1 waits in wake up #2 at wake.cpp:15 (wake.cpp:15)
  thread 1   wake.cpp:11          lock #1
  thread 1   wake.cpp:13          unlock #1
  thread 0   wake.cpp:19          lock #1
  thread 0   wake.cpp:19          unlock #1
  thread 0   wake.cpp:22          notify #2, and nobody waits
  thread 1   wake.cpp:14          lock #1
  thread 1   wake.cpp:15          wait #2
  path 1.1.0.0.0.1.1
```

Look at the line with "nobody waits". The message came exactly in the gap, was gone, and then the thread went to sleep. This is a **lost wake-up**.

The correct way has two halves. The waiting thread checks its condition in a loop, while it has the lock. And `wait` gives the lock back and begins to wait **in one step**, so there's no gap:

```cpp
void condition_variable::wait(unique_lock& lock, Where where) {
    Run& run = Run::current();
    if (!lock.owns_ || lock.mutex_.owner_ != run.me()) run.fail("wait() without the lock", where);
    run.step({.kind = Kind::wait, .object = object_, .other = lock.mutex_.object_, .where = where});
    lock.mutex_.release();
    lock.owns_ = false;
    bool awake = false;
    waiting_.push_back(&awake);
    run.step({.kind = Kind::wake, .object = object_, .ready = &awake, .where = where});
    lock.lock(where);
}
```

Between the step `wait` and the end of the function, no other thread gets a turn before we're on the list. Then comes the step `wake`, which needs a notification, and then the mutex again.

`notify_one` wakes one of those who wait. Which one? The standard doesn't say. So that's another decision for the tree, with `run.number(...)`: each of them gets tried.

## Step 3: a loop that waits politely

```cpp
while (!ready.load()) {}
```

With real threads, that's a waste of time, but it works. In our search it never ends: one of the orders lets this thread run forever, and the other one never gets a turn. After 5,000 steps we give up.

But this order is unfair to the program. A real scheduler gives every thread a turn at some point. So the program says what it means:

```cpp
while (!ready.load()) braid::pause();
```

`pause` means: I have nothing to do until somebody else changes something. The scheduler believes it, and doesn't offer this thread before another one has changed an atomic:

```cpp
bool Run::ready(const Thread& thread, std::uint32_t number) const {
    if (thread.done) return false;
    if (thread.next.kind == Kind::pause) return changes_ - own_changes_[number] > thread.changes;
    return thread.next.ready == nullptr || *thread.next.ready;
}
```

If nobody ever does, all are waiting, and it's reported like a deadlock. That's right, too: the loop would have run forever.

## Step 4: what the tests want to know

`test_waiting` has each mistake once, next to its correct version. The interesting one is about `notify_one`. It isn't enough that somebody wakes up. Over all runs, **each** of the two must have been the first one, or we've left out orders:

```cpp
expect(any.complete && first == std::set{1, 2});
```

One thing is missing on purpose. A real `wait` may also wake up without any notification, just like that. Ours never does. So a program that only works because nobody wakes up for no reason passes here. Write `wait` with a condition, always, and you don't have to care.

## Practice

**1.** Three people sit around a table, and between two of them there's always one fork. To eat, you need the one on your left and the one on your right. Write it with three mutexes, find the deadlock, and repair it.

:::hint
The order from `bank` also works with three locks. Give the forks numbers.
:::

:::solution
```cpp
#include <print>
#include <utility>
#include <vector>

#include "braid/braid.hpp"

// Three people around a table, and between two of them there's always one fork. Eating takes two.
braid::Result dinner(bool in_order) {
    return braid::explore([=] {
        braid::mutex forks[3];
        std::vector<braid::thread> people;
        for (int i = 0; i < 3; i++) {
            people.emplace_back([&, i] {
                int first = i, second = (i + 1) % 3;
                if (in_order && first > second) std::swap(first, second);
                const braid::lock_guard one(forks[first]);
                const braid::lock_guard two(forks[second]);
            });
        }
        for (braid::thread& person : people) person.join();
    });
}

int main() {
    std::println("left fork first: {}\n", dinner(false).text());
    std::println("smaller number first: {}", dinner(true).text());
}
```

```text
$ ./p2
left fork first: run 639: nobody can go on: thread 0 waits in join #4 at p2.cpp:20, thread 1 waits in lock #2 at p2.cpp:17, thread 2 waits in lock #3 at p2.cpp:17, thread 3 waits in lock #1 at p2.cpp:17 (p2.cpp:17)
  thread 1   p2.cpp:16            lock #1
  thread 2   p2.cpp:16            lock #2
  thread 3   p2.cpp:16            lock #3
  path 1.2.3

smaller number first: 1205 runs, nothing found. These were all orders.
```

Only one of them behaves differently than before: the last one, who now takes the right fork first. That's enough to break the circle.
:::

**2.** In the good version of the handover, `notify_one` is called after the lock has been given back. Could the message get lost there?

:::answer
No. The other thread checks `ready` while it has the lock, and starts to wait in the same step in which it gives the lock back. So `ready = true` came either before its check, and then it doesn't wait, or after it's on the list, and then the message reaches it. `test_waiting` has run it in all orders.
:::

**3.** A function that's called while a lock is held calls a function from outside, for example a callback of the user. Why is that dangerous?

:::answer
You don't know what it locks. If it takes a lock that another thread holds, and that one waits for yours, you have a deadlock that isn't visible in either of the two files. If it calls you back, you lock the same mutex twice. Copy what you need, give the lock back, and call the function then.
:::

## The files

:::solution CMakeLists.txt
```cmake
cmake_minimum_required(VERSION 3.25)
project(emberbraid VERSION 1.0.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 23)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release CACHE STRING "Kind of build" FORCE)
endif()

set(SANITIZE "" CACHE STRING "Sanitizers for test builds, such as address,undefined")
option(STRICT "Treat warnings as errors" OFF)

add_library(flags INTERFACE)
target_compile_options(flags INTERFACE -Wall -Wextra -Wpedantic -Wshadow -Wconversion $<$<BOOL:${STRICT}>:-Werror>)
target_compile_definitions(flags INTERFACE _GLIBCXX_ASSERTIONS _LIBCPP_HARDENING_MODE=_LIBCPP_HARDENING_MODE_FAST)
if(SANITIZE)
  target_compile_options(flags INTERFACE -fsanitize=${SANITIZE} -fno-sanitize-recover=all)
  target_link_options(flags INTERFACE -fsanitize=${SANITIZE})
else()
  target_compile_options(flags INTERFACE -U_FORTIFY_SOURCE -D_FORTIFY_SOURCE=3 -fstack-protector-strong)
endif()
find_package(Threads REQUIRED)

add_library(braid STATIC braid/braid.cpp braid/cell.cpp braid/fiber.cpp braid/op.cpp braid/run.cpp braid/tree.cpp braid/wait.cpp)
target_include_directories(braid PUBLIC ${CMAKE_SOURCE_DIR})
target_link_libraries(braid PUBLIC flags)

enable_testing()
function(add_braid_test name)
  add_executable(${name} tests/${name}.cpp)
  target_link_libraries(${name} PRIVATE braid flags Threads::Threads)
  add_test(NAME ${name} COMMAND ${name})
endfunction()
add_braid_test(test_orders)
add_braid_test(test_waiting)

function(add_example name)
  add_executable(${name} examples/${name}.cpp)
  target_link_libraries(${name} PRIVATE braid flags Threads::Threads)
endfunction()
add_example(tickets)
add_example(bank)
```
:::

:::solution braid/braid.hpp
```cpp
// braid.hpp - explore() runs a program with threads in all orders. This header is all that a test needs.
#ifndef BRAID_BRAID_HPP
#define BRAID_BRAID_HPP

#include <cstdint>
#include <functional>
#include <string>
#include <utility>

#include "braid/atomic.hpp"
#include "braid/run.hpp"
#include "braid/wait.hpp"

namespace braid {

struct Options {
    std::uint64_t runs = 1'000'000;                          // at most
    std::string path = {};                                   // only repeat this one run
};

struct Result {
    std::uint64_t runs = 0;
    bool complete = false;                                   // all orders have been tried
    std::string failure;                                     // empty if there was none
    std::string story;                                       // what happened before it
    std::string path;                                        // for Options::path

    std::string text() const;
};

// Runs the program again and again. It has to do the same each time, apart from the order of its threads.
Result explore(const std::function<void()>& program, const Options& options = {});

// Something that has to be true in every order
inline void check(bool ok, const char* what = "check failed", Where where = Where::current()) {
    if (!ok) Run::current().fail(what, where);
}

class thread {
public:
    thread() = default;
    explicit thread(std::function<void()> work, Where where = Where::current()) : number_(Run::current().start(std::move(work))), running_(true), where_(where) {}
    thread(thread&& other) noexcept : number_(other.number_), running_(std::exchange(other.running_, false)), where_(other.where_) {}
    thread& operator=(thread&&) = delete;
    ~thread() {
        if (running_) Run::current().abandoned(where_);
    }
    void join(Where where = Where::current()) {
        running_ = false;
        Run::current().wait_for(number_, where);
    }

private:
    std::uint32_t number_ = nothing;
    bool running_ = false;
    Where where_;
};

}  // namespace braid

#endif
```
:::

:::solution braid/cell.cpp
```cpp
// cell.cpp
#include "braid/cell.hpp"

#include <format>
#include <utility>

#include "braid/run.hpp"

namespace braid {

Cell::Cell(std::uint64_t value, Text text) : object_(Run::current().object()), text_(text), value_(value) {}

std::uint64_t Cell::load(const Where& where) {
    Run& run = Run::current();
    run.step({.kind = Kind::load, .object = object_, .where = where});
    if (run.telling()) run.tell(std::format(" = {}", text_(value_)));
    return value_;
}

void Cell::store(std::uint64_t value, const Where& where) {
    Run& run = Run::current();
    run.step({.kind = Kind::store, .object = object_, .where = where});
    if (value_ != value) run.changed();
    value_ = value;
    if (run.telling()) run.tell(std::format(" = {}", text_(value)));
}

std::uint64_t Cell::change(const std::function<std::uint64_t(std::uint64_t)>& to, const Where& where) {
    Run& run = Run::current();
    run.step({.kind = Kind::change, .object = object_, .where = where});
    const std::uint64_t old = value_;
    value_ = to(old);
    if (value_ != old) run.changed();
    if (run.telling()) run.tell(std::format(" from {} to {}", text_(old), text_(value_)));
    return old;
}

bool Cell::compare_exchange(std::uint64_t& expected, std::uint64_t desired, const Where& where) {
    Run& run = Run::current();
    run.step({.kind = Kind::change, .object = object_, .where = where});
    const std::uint64_t old = value_;
    if (old == expected) value_ = desired;
    if (value_ != old) run.changed();
    if (run.telling()) run.tell(old == expected ? std::format(" from {} to {}", text_(old), text_(value_)) : std::format(" fails, because it's {} and not {}", text_(old), text_(expected)));
    return old == std::exchange(expected, old);
}

}  // namespace braid
```
:::

:::solution braid/op.hpp and braid/op.cpp
```cpp
// op.hpp - the steps that threads can see from each other
#ifndef BRAID_OP_HPP
#define BRAID_OP_HPP

#include <cstdint>
#include <source_location>
#include <string_view>

namespace braid {

inline constexpr std::uint32_t max_threads = 8;              // of a test

using Where = std::source_location;                          // a line in the code of the test

enum class Kind : std::uint8_t {
    load, store, change,                                     // of an atomic. change: load and store in one step.
    join, end,                                               // of a thread
    lock, unlock,                                            // of a mutex
    wait, wake, notify,                                      // of a condition variable. wait also unlocks the mutex `other`.
    pause,
};
std::string_view name_of(Kind kind);

inline constexpr std::uint32_t nothing = UINT32_MAX;

struct Op {
    Kind kind = Kind::load;
    std::uint32_t object = nothing;                          // every atomic and every thread has a number
    std::uint32_t other = nothing;
    const bool* ready = nullptr;                             // if there is one: the step can only happen while this is true
    Where where;
};

}  // namespace braid

#endif
```

```cpp
// op.cpp
#include "braid/op.hpp"

namespace braid {

std::string_view name_of(Kind kind) {
    switch (kind) {
        case Kind::load: return "load";
        case Kind::store: return "store";
        case Kind::change: return "change";
        case Kind::join: return "join";
        case Kind::end: return "end";
        case Kind::lock: return "lock";
        case Kind::unlock: return "unlock";
        case Kind::wait: return "wait";
        case Kind::wake: return "wake up";
        case Kind::notify: return "notify";
        case Kind::pause: return "pause";
    }
    return "?";
}

}  // namespace braid
```
:::

:::solution braid/run.hpp and braid/run.cpp
```cpp
// run.hpp - one run of a program: which thread may take a step, and who has to wait
#ifndef BRAID_RUN_HPP
#define BRAID_RUN_HPP

#include <array>
#include <cstdint>
#include <functional>
#include <memory>
#include <string>
#include <vector>

#include "braid/fiber.hpp"
#include "braid/op.hpp"
#include "braid/tree.hpp"

namespace braid {

// Leaves a thread of a run that's over. Not a std::exception, so that nobody catches it by accident.
struct Stop {};

class Run {
public:
    explicit Run(Tree& tree) : tree_(tree) {}
    Run(const Run&) = delete;
    Run& operator=(const Run&) = delete;

    static Run& current();                                   // throws std::logic_error outside of explore

    // Runs the program once. Afterwards, `failure` says what went wrong.
    void execute(const std::function<void()>& program, bool with_story);
    std::string failure;
    std::string story;                                       // what happened, line by line

    // For the things that threads share. All of them call `step` before they do something that others can see.
    std::uint32_t object() { return objects_++; }
    void step(const Op& op);                                 // comes back when it's this thread's turn
    std::uint32_t number(std::uint32_t count) { return stopping_ ? 0 : tree_.number(count); }
    void tell(const std::string& what);                      // adds to the last line of the story
    bool telling() const { return telling_; }
    void fail(const std::string& what, const Where& where, bool can_throw = true);
    bool stopping() const { return stopping_; }

    std::uint32_t start(std::function<void()> work);         // a new thread, and its number
    void wait_for(std::uint32_t thread, const Where& where);
    void abandoned(const Where& where);                      // nobody has waited for a thread
    std::uint32_t me() const { return running_; }
    void changed();                                          // an atomic has a new value, so whoever pauses may look again

private:
    struct Thread {
        std::unique_ptr<Fiber> fiber;                        // is used again in the next run
        std::function<void()> work;
        Op next;
        std::uint32_t object = 0;                            // stands for this thread in `join` and `end`
        std::uint32_t parent = nothing;                      // has to go on when we've reached our first step
        bool done = true;
        std::uint32_t changes = 0;                           // that others had made when we paused the last time
    };

    void work(std::uint32_t number);
    void switch_to(std::uint32_t thread);                    // comes back when it's our turn again
    std::uint32_t choose();                                  // who's next? `nothing`: the run is over.
    void pass_on();                                          // gives the turn away for good
    bool ready(const Thread& thread, std::uint32_t number) const;
    void stop(const Op& op);                                 // throws Stop, if that's possible here
    void others_leave();                                     // before we do. They may still use what's ours.
    void stuck();                                            // says who waits for what

    Tree& tree_;
    std::vector<std::unique_ptr<Thread>> threads_;
    std::uint32_t count_ = 0;                                // threads of this run
    std::uint32_t running_ = 0;
    std::uint32_t objects_ = 0;
    std::uint32_t steps_ = 0;
    std::uint32_t changes_ = 0;                              // of all atomics together
    std::array<std::uint32_t, max_threads> own_changes_{};
    bool stopping_ = false;
    bool telling_ = false;
    Fiber outside_;                                          // whoever has called execute()
};

}  // namespace braid

#endif
```

```cpp
// run.cpp
#include "braid/run.hpp"

#include <exception>
#include <filesystem>
#include <format>
#include <stdexcept>
#include <utility>

namespace braid {

namespace {

constexpr std::uint32_t max_steps = 5'000;                   // of one run

thread_local Run* current_run = nullptr;

std::string text_of(const Where& where) {
    return std::format("{}:{}", std::filesystem::path(where.file_name()).filename().string(), where.line());
}

}  // namespace

Run& Run::current() {
    if (current_run == nullptr) throw std::logic_error("this only works in a program that explore() runs");
    return *current_run;
}

void Run::execute(const std::function<void()>& program, bool with_story) {
    failure.clear();
    story.clear();
    count_ = running_ = objects_ = steps_ = 0;
    changes_ = 0;
    own_changes_.fill(0);
    stopping_ = false;
    telling_ = with_story;
    current_run = this;
    start(program);
    current_run = nullptr;
}

std::uint32_t Run::start(std::function<void()> work) {
    if (stopping_) return nothing;
    if (count_ == max_threads) {
        fail(std::format("more than {} threads", max_threads), Where::current());
        return nothing;
    }
    const std::uint32_t number = count_++;
    if (number == threads_.size()) {
        threads_.push_back(std::make_unique<Thread>());
        threads_.back()->fiber = std::make_unique<Fiber>([this, number] {
            while (true) this->work(number);                 // one round per run
        });
    }
    Thread& thread = *threads_[number];
    thread.work = std::move(work);
    thread.object = object();
    thread.done = false;
    thread.changes = 0;
    if (number == 0) {
        thread.parent = nothing;
        running_ = 0;
        outside_.switch_to(*thread.fiber);
        return 0;
    }
    // The new thread runs until just before its first step. Nobody can see what it does until then.
    const std::uint32_t parent = running_;
    thread.parent = parent;
    thread.changes = changes_;
    switch_to(number);
    return number;
}

void Run::switch_to(std::uint32_t thread) {
    Fiber& self = *threads_[running_]->fiber;
    running_ = thread;
    self.switch_to(*threads_[thread]->fiber);
}

void Run::work(std::uint32_t number) {
    Thread& thread = *threads_[number];
    try {
        thread.work();
        thread.work = nullptr;
    } catch (const Stop&) {                                  // the normal way out of a run that's over
    } catch (const std::exception& problem) {
        fail(std::format("an exception has left thread {}: {}", number, problem.what()), thread.next.where, false);
    } catch (...) {
        fail(std::format("an exception has left thread {}", number), thread.next.where, false);
    }
    thread.done = true;
    if (thread.parent != nothing) switch_to(std::exchange(thread.parent, nothing));
    else pass_on();
}

void Run::pass_on() {
    std::uint32_t next = stopping_ ? nothing : choose();
    if (stopping_) {                                         // everybody else has to leave, one after the other
        next = nothing;
        for (std::uint32_t i = 0; i < count_; i++) {
            if (!threads_[i]->done) next = i;                // the youngest first
        }
    }
    if (next == nothing) threads_[running_]->fiber->switch_to(outside_);
    else switch_to(next);
}

// A thread uses variables of the one that has started it. So the younger ones have to be gone before we clean up.
void Run::others_leave() {
    for (std::uint32_t i = count_; i-- > running_ + 1;) {
        if (!threads_[i]->done) return switch_to(i);         // pass_on comes back to us when all of them are done
    }
}

bool Run::ready(const Thread& thread, std::uint32_t number) const {
    if (thread.done) return false;
    if (thread.next.kind == Kind::pause) return changes_ - own_changes_[number] > thread.changes;
    return thread.next.ready == nullptr || *thread.next.ready;
}

std::uint32_t Run::choose() {
    Set possible = 0;
    bool all_done = true;
    for (std::uint32_t i = 0; i < count_; i++) {
        if (ready(*threads_[i], i)) possible |= only(i);
        all_done = all_done && threads_[i]->done;
    }
    if (all_done) return nothing;
    if (possible == 0) {
        stuck();
        return nothing;
    }
    if (++steps_ > max_steps) {
        fail("this run doesn't end. If a loop waits for another thread, it needs a pause().", threads_[running_]->next.where, false);
        return nothing;
    }
    try {
        return tree_.thread(possible, running_);
    } catch (const std::exception& problem) {
        fail(problem.what(), threads_[running_]->next.where, false);
    }
    return nothing;
}

void Run::step(const Op& op) {
    if (stopping_) return stop(op);
    const std::uint32_t self = running_;
    Thread& thread = *threads_[self];
    thread.next = op;
    if (thread.parent != nothing) {
        switch_to(std::exchange(thread.parent, nothing));
    } else if (const std::uint32_t next = choose(); !stopping_ && next != self) {
        switch_to(next);
    }
    if (stopping_) return stop(op);
    if (op.kind == Kind::pause) thread.changes = changes_ - own_changes_[self];
    if (telling_) {
        story += std::format("\n  thread {}   {:<20} {}", self, text_of(op.where), name_of(op.kind));
        if (op.object != nothing) story += std::format(" #{}", op.object);
    }
}

void Run::stop(const Op& op) {
    others_leave();
    // The end of a lock_guard, or a thread that's already on its way out: these can't throw.
    if (op.kind == Kind::unlock || std::uncaught_exceptions() > 0) return;
    throw Stop{};
}

void Run::tell(const std::string& what) {
    if (telling_ && !stopping_) story += what;
}

void Run::changed() {
    changes_++;
    own_changes_[running_]++;
}

void Run::fail(const std::string& what, const Where& where, bool can_throw) {
    if (!stopping_) {
        stopping_ = true;
        failure = std::format("{} ({})", what, text_of(where));
    }
    if (can_throw && std::uncaught_exceptions() == 0) {
        others_leave();
        throw Stop{};
    }
}

void Run::abandoned(const Where& where) {
    fail("a thread was destroyed before join()", where, false);
    others_leave();
}

void Run::wait_for(std::uint32_t thread, const Where& where) {
    if (thread == nothing) return stop({.kind = Kind::join, .where = where});
    step({.kind = Kind::join, .object = threads_[thread]->object, .ready = &threads_[thread]->done, .where = where});
}

void Run::stuck() {
    std::string text = "nobody can go on:";
    Where where;
    for (std::uint32_t i = 0; i < count_; i++) {
        const Thread& thread = *threads_[i];
        if (thread.done) continue;
        text += std::format(" thread {} waits in {}", i, name_of(thread.next.kind));
        if (thread.next.object != nothing) text += std::format(" #{}", thread.next.object);
        text += std::format(" at {},", text_of(thread.next.where));
        where = thread.next.where;
    }
    text.pop_back();
    fail(text, where, false);
}

}  // namespace braid
```
:::

:::solution braid/tree.hpp and braid/tree.cpp
```cpp
// tree.hpp - all decisions of a run, and which ones are still to be tried
#ifndef BRAID_TREE_HPP
#define BRAID_TREE_HPP

#include <cstddef>
#include <cstdint>
#include <string>
#include <string_view>
#include <vector>

#include "braid/op.hpp"

namespace braid {

using Set = std::uint32_t;                                   // of threads, one bit each
constexpr bool has(Set set, std::uint32_t thread) { return (set >> thread & 1) != 0; }
constexpr Set only(std::uint32_t thread) { return 1u << thread; }

class Tree {
public:

    std::uint32_t thread(Set possible, std::uint32_t running);   // who goes next?
    std::uint32_t number(std::uint32_t count);               // any other decision, from 0 to count - 1
    bool next_run();                                         // false: everything has been tried

    std::string path() const;                                // the decisions of this run
    void follow(std::string_view path);                      // from now on, repeat only this one. Throws std::invalid_argument.

private:
    struct Node {                                            // a decision
        std::uint32_t taken = 0;
        std::uint32_t count = 0;                             // of a number. 0: it's about threads.
        Set possible = 0;
        Set tried = 0;
    };

    std::uint32_t first_choice(Set possible, std::uint32_t running) const;

    std::vector<Node> nodes_;
    std::size_t depth_ = 0;                                  // so many of them have been used in this run
    bool fixed_ = false;                                     // we follow a path
};

}  // namespace braid

#endif
```

```cpp
// tree.cpp
#include "braid/tree.hpp"

#include <bit>
#include <charconv>
#include <stdexcept>
#include <utility>

namespace braid {

std::uint32_t Tree::first_choice(Set possible, std::uint32_t running) const {
    // Go on with the same thread if we can. That's easier to read.
    return has(possible, running) ? running : static_cast<std::uint32_t>(std::countr_zero(possible));
}

std::uint32_t Tree::thread(Set possible, std::uint32_t running) {
    if (depth_ == nodes_.size()) {                           // nobody has been here before
        if (fixed_) throw std::invalid_argument("the path ends before the program does");
        Node node;
        node.possible = possible;
        node.taken = first_choice(possible, running);
        node.tried = only(node.taken);
        nodes_.push_back(node);
    }
    const Node& node = nodes_[depth_];
    if (!has(possible, node.taken) || (!fixed_ && node.possible != possible)) {
        throw std::logic_error("the program did something else than in the run before. It may not depend on a clock, on addresses or on real random numbers.");
    }
    depth_++;
    return node.taken;
}

std::uint32_t Tree::number(std::uint32_t count) {
    if (count == 1) return 0;
    if (depth_ == nodes_.size()) {
        if (fixed_) throw std::invalid_argument("the path ends before the program does");
        Node node;
        node.count = count;
        nodes_.push_back(std::move(node));
    }
    const Node& node = nodes_[depth_];
    if ((node.count != count && !fixed_) || node.taken >= count) throw std::logic_error("the program did something else than in the run before");
    depth_++;
    return node.taken;
}

bool Tree::next_run() {
    depth_ = 0;
    if (fixed_) return false;
    // Back to the last decision where something is left to try. Everything behind it begins anew.
    for (; !nodes_.empty(); nodes_.pop_back()) {
        Node& node = nodes_.back();
        if (node.count != 0) {
            if (node.taken + 1 == node.count) continue;
            node.taken++;
            return true;
        }
        const Set left = node.possible & ~node.tried;
        if (left == 0) continue;
        node.taken = static_cast<std::uint32_t>(std::countr_zero(left));
        node.tried |= only(node.taken);
        return true;
    }
    return false;
}

std::string Tree::path() const {
    std::string text;
    for (std::size_t i = 0; i < depth_; i++) {
        if (i > 0) text += '.';
        text += std::to_string(nodes_[i].taken);
    }
    return text;
}

void Tree::follow(std::string_view path) {
    nodes_.clear();
    const char* at = path.data();
    const char* const end = at + path.size();
    while (at != end) {
        Node node;
        const auto [next, problem] = std::from_chars(at, end, node.taken);
        if (problem != std::errc() || (next != end && *next != '.')) throw std::invalid_argument("this isn't a path");
        nodes_.push_back(std::move(node));
        at = next == end ? end : next + 1;
    }
    fixed_ = true;
    next_run();
}

}  // namespace braid
```
:::

:::solution braid/wait.hpp and braid/wait.cpp
```cpp
// wait.hpp - the ways to wait for another thread, with the names from the standard library
#ifndef BRAID_WAIT_HPP
#define BRAID_WAIT_HPP

#include <concepts>
#include <cstdint>
#include <deque>

#include "braid/run.hpp"

namespace braid {

class mutex {
public:
    mutex() : object_(Run::current().object()) {}
    mutex(const mutex&) = delete;
    mutex& operator=(const mutex&) = delete;

    void lock(Where where = Where::current());
    void unlock(Where where = Where::current());

private:
    friend class condition_variable;
    void release();
    std::uint32_t object_;
    bool free_ = true;
    std::uint32_t owner_ = nothing;
};

// The ones from the standard library work, too, but these two know in which line they are
class lock_guard {
public:
    explicit lock_guard(mutex& m, Where where = Where::current()) : mutex_(m), where_(where) { mutex_.lock(where); }
    lock_guard(const lock_guard&) = delete;
    lock_guard& operator=(const lock_guard&) = delete;
    ~lock_guard() { mutex_.unlock(where_); }

private:
    mutex& mutex_;
    Where where_;
};

class unique_lock {
public:
    explicit unique_lock(mutex& m, Where where = Where::current()) : mutex_(m), where_(where) { lock(where); }
    unique_lock(const unique_lock&) = delete;
    unique_lock& operator=(const unique_lock&) = delete;
    ~unique_lock() {
        if (owns_) unlock(where_);
    }
    void lock(Where where = Where::current()) {
        mutex_.lock(where);
        owns_ = true;
    }
    void unlock(Where where = Where::current()) {
        owns_ = false;
        mutex_.unlock(where);
    }

private:
    friend class condition_variable;
    mutex& mutex_;
    Where where_;
    bool owns_ = false;
};

class condition_variable {
public:
    condition_variable() : object_(Run::current().object()) {}
    condition_variable(const condition_variable&) = delete;
    condition_variable& operator=(const condition_variable&) = delete;

    void wait(unique_lock& lock, Where where = Where::current());
    template <std::predicate Ready>
    void wait(unique_lock& lock, Ready ready, Where where = Where::current()) {
        while (!ready()) wait(lock, where);
    }
    void notify_one(Where where = Where::current());
    void notify_all(Where where = Where::current());

private:
    std::uint32_t object_;
    std::deque<bool*> waiting_;                              // set to true: may go on
};

// For loops that wait for another thread: "I have nothing to do until somebody changes an atomic"
void pause(Where where = Where::current());

}  // namespace braid

#endif
```

```cpp
// wait.cpp
#include "braid/wait.hpp"

namespace braid {

void mutex::lock(Where where) {
    Run& run = Run::current();
    run.step({.kind = Kind::lock, .object = object_, .ready = &free_, .where = where});
    free_ = false;
    owner_ = run.me();
}

void mutex::unlock(Where where) {
    Run& run = Run::current();
    if (owner_ != run.me()) run.fail("unlock() by a thread that doesn't have the mutex", where, false);
    run.step({.kind = Kind::unlock, .object = object_, .where = where});
    release();
}

void mutex::release() {
    owner_ = nothing;
    free_ = true;
}

void condition_variable::wait(unique_lock& lock, Where where) {
    Run& run = Run::current();
    if (!lock.owns_ || lock.mutex_.owner_ != run.me()) run.fail("wait() without the lock", where);
    run.step({.kind = Kind::wait, .object = object_, .other = lock.mutex_.object_, .where = where});
    lock.mutex_.release();
    lock.owns_ = false;
    bool awake = false;
    waiting_.push_back(&awake);
    run.step({.kind = Kind::wake, .object = object_, .ready = &awake, .where = where});
    lock.lock(where);
}

void condition_variable::notify_one(Where where) {
    Run& run = Run::current();
    run.step({.kind = Kind::notify, .object = object_, .where = where});
    if (waiting_.empty() || run.stopping()) {
        run.tell(", and nobody waits");
        return;
    }
    const std::uint32_t which = run.number(static_cast<std::uint32_t>(waiting_.size()));
    *waiting_[which] = true;
    waiting_.erase(waiting_.begin() + which);
}

void condition_variable::notify_all(Where where) {
    Run& run = Run::current();
    run.step({.kind = Kind::notify, .object = object_, .where = where});
    if (waiting_.empty()) run.tell(", and nobody waits");
    if (run.stopping()) return;                              // the waiting threads may be gone already
    for (bool* awake : waiting_) *awake = true;
    waiting_.clear();
}

void pause(Where where) { Run::current().step({.kind = Kind::pause, .where = where}); }

}  // namespace braid
```
:::

:::solution examples/bank.cpp
```cpp
// bank.cpp - two transfers at the same time, in opposite directions
#include <print>
#include <string_view>
#include <utility>

#include "braid/braid.hpp"

namespace {

struct Account {
    int number = 0;
    int cents = 0;
    braid::mutex mutex{};
};

void transfer_careless(Account& from, Account& to, int cents) {
    const braid::lock_guard first(from.mutex);
    const braid::lock_guard second(to.mutex);
    from.cents -= cents;
    to.cents += cents;
}

// Everybody locks the account with the smaller number first. So nobody who has the second one can wait for the first.
void transfer(Account& from, Account& to, int cents) {
    if (&from == &to) return;
    const bool in_order = from.number < to.number;
    const braid::lock_guard first(in_order ? from.mutex : to.mutex);
    const braid::lock_guard second(in_order ? to.mutex : from.mutex);
    from.cents -= cents;
    to.cents += cents;
}

template <typename Transfer>
void try_out(std::string_view name, Transfer how) {
    const braid::Result result = braid::explore([&] {
        Account ann{.number = 1, .cents = 100}, bob{.number = 2, .cents = 100};
        braid::thread a([&] { how(ann, bob, 30); });
        braid::thread b([&] { how(bob, ann, 50); });
        a.join();
        b.join();
        braid::check(ann.cents == 120 && bob.cents == 80, "the money is wrong");
    });
    std::println("{}: {}", name, result.text());
}

}  // namespace

int main() {
    try_out("careless", transfer_careless);
    try_out("in order", transfer);
}
```
:::

:::solution tests/test_waiting.cpp
```cpp
// test_waiting.cpp - mutexes, condition variables, and threads that wait forever
#include <mutex>
#include <set>
#include <vector>

#include "braid/braid.hpp"
#include "tests/expect.hpp"

using namespace braid;

namespace {

void test_mutex() {
    const Result good = explore([] {
        mutex m;
        int counter = 0;                                     // no atomic: the mutex has to be enough
        const auto count = [&] {
            const lock_guard guard(m);
            const int old = counter;
            counter = old + 1;
        };
        thread a(count), b(count), c(count);
        a.join();
        b.join();
        c.join();
        check(counter == 3);
    });
    expect(good.complete && good.failure.empty());

    const Result deadlock = explore([] {
        mutex m, n;
        thread a([&] { lock_guard x(m); lock_guard y(n); });
        thread b([&] { lock_guard x(n); lock_guard y(m); });
        a.join();
        b.join();
    });
    expect(deadlock.failure.contains("nobody can go on"));

    const Result twice = explore([] { mutex m; m.lock(); m.lock(); });
    expect(twice.failure.contains("nobody can go on"));
    const Result stranger = explore([] { mutex m; m.lock(); thread a([&] { m.unlock(); }); a.join(); m.unlock(); });
    expect(stranger.failure.contains("doesn't have the mutex"));
    // The guards from the standard library work as well
    expect(explore([] { mutex m; { std::lock_guard x(m); } std::unique_lock y(m); }).complete);
}

void test_condition_variable() {
    const auto handover = [](bool careful) {
        return [careful] {
            mutex m;
            condition_variable changed;
            bool ready = false;
            thread a([&] {
                unique_lock lock(m);
                if (careful) changed.wait(lock, [&] { return ready; });
                else changed.wait(lock);                     // and if the message has come already?
            });
            thread b([&] {
                { lock_guard guard(m); ready = true; }
                changed.notify_one();
            });
            a.join();
            b.join();
        };
    };
    expect(explore(handover(true)).complete);
    expect(explore(handover(false)).failure.contains("wake up"));

    // notify_one may wake any of them, and each of them has to be tried
    std::set<int> first;
    const Result any = explore([&] {
        mutex m;
        condition_variable changed;
        atomic<int> waiting;
        std::vector<int> woken;
        const auto wait = [&](int name) {
            unique_lock lock(m);
            waiting.fetch_add(1);
            changed.wait(lock);
            woken.push_back(name);
        };
        thread a([&] { wait(1); }), b([&] { wait(2); });
        while (waiting.load() < 2) braid::pause();
        { lock_guard guard(m); }                             // whoever has counted is waiting by now
        changed.notify_one();
        changed.notify_one();
        a.join();
        b.join();
        first.insert(woken.front());
    });
    expect(any.complete && first == std::set{1, 2});

    const Result without = explore([] { mutex m; condition_variable c; unique_lock lock(m); lock.unlock(); c.wait(lock); });
    expect(without.failure.contains("wait() without the lock"));
}

void test_pause() {
    const Result good = explore([] {
        atomic<bool> ready;
        thread a([&] { ready.store(true); });
        while (!ready.load()) braid::pause();
        a.join();
    });
    expect(good.complete && good.failure.empty());
    // Nobody will ever change anything
    const Result alone = explore([] { atomic<bool> ready; while (!ready.load()) braid::pause(); });
    expect(alone.failure.contains("nobody can go on"));
}

}  // namespace

int main() {
    test_mutex();
    test_condition_variable();
    test_pause();
    return result();
}
```
:::

## Self-check

> [!CHECK]
> - Why can't there be a deadlock if everybody locks in the same order?
> - What happens to a notification that nobody waits for?
> - Why does `wait` have to unlock and begin to wait in one step?
> - What does `pause` promise to the scheduler?

## Checkpoint

The tool now understands how threads wait, and it finds the bugs that leave no trace. It has one problem: the number of orders. In the next lesson, you leave most of them out. And then you find out if you've left out too many.
