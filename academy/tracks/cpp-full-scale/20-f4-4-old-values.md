---
title: "F4.4: Old values"
group: "Level 4: Expert (emberbraid)"
summary: C++ lets a thread see values that are long out of date - build the memory that the standard describes, find a bug that your own computer can't show you, and compare a thousand programs with a formal model.
decks: [cpp]
tags: [cpp, threads, atomics, memory-order, testing, secure-coding]
---
## What you'll build

One thread writes a message and then says that it's ready. The other one waits for that, and reads the message:

```text
$ build/message
relaxed: run 2: ready, but the message isn't there (message.cpp:23)
  thread 0   message.cpp:22       load #2 = false
  thread 1   message.cpp:19       store #1 = 42
  thread 1   message.cpp:20       store #2 = true
  thread 0   message.cpp:22       pause
  thread 0   message.cpp:22       load #2 = true
  thread 0   message.cpp:23       load #1 = 0, an old value
  path 0.1.1.0.0.0.1

release and acquire: 6 runs, nothing found. These were all orders.
```

Look at the last step of the first story: `= 0, an old value`. The store of 42 is long done, and the other thread has seen everything that came after it. But it doesn't see the 42. That isn't a bug in emberbraid. C++ allows it.

## What you'll learn

- Why there's no "now" in memory
- What relaxed, acquire, release and `seq_cst` really promise
- What a data race is, and how to find one for sure
- To check your understanding of a standard against a formal model

## Break it: works on my machine

Here's the same thing with real threads. Both sides use `relaxed`:

```text
$ build/message stress 20000000
20000000 messages between real threads, all relaxed: 0 times ready without the message
```

Twenty million times, and not one failure. You could write "tested" next to it.

This computer has an x86 processor, and those show all stores of a thread to the others in the right order. The processors in phones, in newer Macs, and in many servers have ARM, and they don't promise that. The compiler doesn't either: it may swap the two stores on any processor. So the program is wrong, and **you can't find it here with any number of tests**. It fails at your customer's.

What does a program have to get right, then? Not what your processor does, but what the C++ standard says. So emberbraid needs a memory that does everything the standard allows.

## Step 1: a memory that remembers

So far, a `Cell` was one number. Now it keeps **every** value that it ever had, in order:

```cpp
struct Store {
    std::uint64_t value = 0;
    std::uint32_t thread = 0;
    std::uint32_t step = 0;                              // of this thread
    std::uint32_t when = 0;
    bool strict = false;                                 // seq_cst
    View view;                                           // whoever acquires this value knows this, too
};
```

A load may return any of them, except those that this thread can't miss any more. That's one more decision for the tree: `run.number(choices)`, where 0 is the newest.

So the question is: which one is the oldest that this thread may still see?

```cpp
std::size_t Cell::oldest(Run& run, bool strict) const {
    const Mind& mind = run.mind();
    std::size_t which = 0;
    for (std::size_t i = 0; i < stores_.size(); i++) {
        const Store& store = stores_[i];
        // It has happened before now, so nobody can miss it
        if (mind.view.steps.knows(store.thread, store.step)) which = i;
        // Everything that's seq_cst has one order that all threads agree on
        if (mind.view.fenced.knows(store.thread, store.step)) which = i;
        if (store.strict && (strict || store.when < mind.view.fence)) which = i;
        if (strict && run.fences.knows(store.thread, store.step)) which = i;
        // Whoever pauses, and then looks at the same thing again, sees what's new at last
        if (mind.pauses > 0 && loaded_[run.me()] >= mind.pauses && store.when <= mind.paused) which = i;
    }
    // Somebody has already seen a newer one, and we know about that
    for (const Load& load : loads_) {
        if (mind.view.steps.knows(load.thread, load.step)) which = std::max(which, load.store);
    }
    return which;
}
```

Go through the first rule slowly, because it's the most important one in all of C++ with threads. *If the store has happened before now, nobody can miss it.* "Before" doesn't mean by the clock on the wall. It means that there's a chain from the store to us, and **you** have to build this chain. You've met the tool for that in the last lesson: a vector clock. `mind.view.steps` is what a thread knows.

The last rule says that values of one atomic never go backwards. Whoever has seen a 2 won't see the 1 before it again.

## Step 2: how knowledge travels

```cpp
void Cell::write(Run& run, std::uint64_t value, std::memory_order order, const View* before) {
    Mind& mind = run.mind();
    const std::uint32_t step = run.tick();
    View view = releases(order) ? mind.view : mind.released;
    if (before != nullptr) view.join(*before);               // a chain of changes passes on what the first one knew
    if (stores_.back().value != value) run.changed();
    stores_.push_back({value, run.me(), step, run.now(), order == seq_cst, view});
}
```

A `release` store puts everything that the thread knows next to the value. An `acquire` load that gets this value takes it along. That's the whole trick. **It isn't about this one atomic, but about everything that happened before it.**

| You write | It means |
|---|---|
| `relaxed` | this value, and nothing else |
| `release`, when storing | whoever acquires this knows all that I know |
| `acquire`, when loading | now I know what the one who stored it knew |
| `acq_rel`, when changing | both |
| `seq_cst` | both, and all of these steps have one order that everybody agrees on |

In the example, `ready` with release and acquire carries the message. With `relaxed`, the reader sees `true`, and learns nothing more from it.

Both sides have to take part. Release alone is a letter that nobody opens. Acquire alone opens an empty one.

A mutex does the same: `unlock` puts down what the thread knows, and `lock` picks it up. That's why you never had to think about any of this as long as you used a mutex.

## Step 3: data that isn't atomic

Most data isn't atomic, and doesn't have to be, if the threads take turns. If two of them use the same variable at the same time, and one of them writes, that's a **data race**. Then the whole program has undefined behavior, not only this variable.

"At the same time" also means: there's no chain between the two. So `braid::var` writes down who has used it and when, and compares:

```cpp
void Uses::compare(Run& run, const std::array<Use, max_threads>& others, const char* what, const Where& where) {
    for (std::uint32_t i = 0; i < max_threads; i++) {
        // Nothing says that the other use was before ours. It could just as well be now.
        if (others[i].step == 0 || run.mind().view.steps.knows(i, others[i].step)) continue;
        run.fail(std::format("data race: thread {} uses what thread {} has {} in line {}", run.me(), i, what, others[i].where.line()), where);
    }
}
```

A `var` isn't a step. The scheduler doesn't have to try different orders for it, because a race shows up in the clocks, **even if it went well this time**. That makes it cheap: use `var` for everything that isn't atomic.

ThreadSanitizer works the same way, with real threads. It only sees the orders that happen to come up, though, and here you see all of them.

## Step 4: one order for all

```cpp
// Two threads write, then each looks at what the other has written
void test_store_buffering() {
    const auto parts = [](std::memory_order write, std::memory_order read, bool fences) -> std::vector<Part> {
        return {[=](Memory& m) { m.x.store(1, write); if (fences) fence(seq_cst); m.note(0, m.y.load(read)); },
                [=](Memory& m) { m.y.store(1, write); if (fences) fence(seq_cst); m.note(1, m.x.load(read)); }};
    };
    results("store buffering, relaxed", parts(relaxed, relaxed, false), {"00--", "01--", "10--", "11--"});
    results("store buffering, release and acquire", parts(release, acquire, false), {"00--", "01--", "10--", "11--"});
    results("store buffering, seq_cst", parts(seq_cst, seq_cst, false), {"01--", "10--", "11--"});
    results("store buffering, fences", parts(relaxed, relaxed, true), {"01--", "10--", "11--"});
}
```

Each thread stores a 1, and then looks at the other one's atomic. Can both see a 0? In every mix of the four steps, one of the stores comes before both loads. So it seems impossible. With release and acquire, it happens, and here even an x86 shows it: each processor keeps its own store in a buffer for a moment, and reads the other one meanwhile.

If you need that at least one of them sees the other, it takes `seq_cst`, on all four. That's also what you get if you write nothing. **Use the default, until you've measured that it's too slow and tested that less is enough.**

A `fence` does something similar for all steps before it and after it. The rules for that make up half of `cell.cpp`, and you'll rarely need them.

## Step 5: do we understand the standard?

`test_memory` has the classic small programs, and their results are in many books. But the rules about `seq_cst` are among the hardest pages of the standard. They were even wrong for years, and got repaired in C++20. Why should we be right?

Researchers have written the memory of C++ down as formulas, and a program called **herd7** evaluates them. You give it a small program, and it lists every result that the model allows. So we do what we did with YARA and with Chrome's engine. `litmus` makes up random programs, and `compare.py` asks both:

```text
$ build/litmus programs 1 1000
$ python3 tools/compare.py programs
1000 programs with 3455 results that the model allows
we see 3437 of them; 12 programs have one that we miss
0 programs where we see something that isn't allowed: []
0 programs where we differ from the model with one order: []
```

We never show a result that the model forbids. So **a failure from emberbraid is a real one**, and no false alarm.

But 12 programs have a result that we miss. Is that a bug? The last line says that it isn't one. It compares with a second model, `in_order.cat`: the same formulas, plus one line. It says that there's one order of all steps in which everybody only reads what's already there. That's how our tool works, because it executes one step after the other. All 1000 programs match it exactly.

So we know precisely what we don't see. In those 12 programs, C++ allows the stores of two atomics to be sorted against the order of the threads, and no order of single steps gives that.

There's a second gap that the comparison doesn't show, because the model of herd7 has it, too. Two threads each load one atomic and then store a 1 to the other one, all relaxed. By the text of the standard, both may read the 1 that the other one only writes later. And `compare_exchange` isn't in the random programs, so for that we only have our own tests.

**A tool that can't see something has to say so.** Otherwise people believe that "nothing found" means more than it does.

> [!TIP]
> herd7 comes with the package `herdtools7` for opam, the package manager of OCaml: `opam install herdtools7`. You don't need it to go on.

## Practice

**1.** Two threads each raise a flag, and only go in if the other one's flag is down. It's the core of an old algorithm for a lock without special instructions. Which orders does it need? Try release and acquire first.

:::solution
```cpp
#include <print>

#include "braid/braid.hpp"

using enum std::memory_order;

// Each thread raises its own flag, and only goes in if the other flag is down
braid::Result two_flags(std::memory_order write, std::memory_order read) {
    return braid::explore([=] {
        braid::atomic<bool> flags[2];
        braid::var<int> inside{0};
        const auto enter = [&](int me) {
            flags[me].store(true, write);
            if (!flags[1 - me].load(read)) inside.set(inside.get() + 1);
        };
        braid::thread a([&] { enter(0); }), b([&] { enter(1); });
        a.join();
        b.join();
    });
}

int main() {
    std::println("release and acquire: {}\n", two_flags(release, acquire).text());
    std::println("seq_cst: {}", two_flags(seq_cst, seq_cst).text());
}
```

```text
$ ./p4
release and acquire: run 2: data race: thread 2 uses what thread 1 has written in line 14 (p4.cpp:14)
  thread 1   p4.cpp:13            store #1 = true
  thread 1   p4.cpp:14            load #2 = false
  thread 0   p4.cpp:17            join #3
  thread 2   p4.cpp:13            store #2 = true
  thread 2   p4.cpp:14            load #1 = false, an old value
  path 1.1.0.2.2.1

seq_cst: 3 runs, nothing found. These were all orders.
```

It's the store buffering from step 4, with a door behind it. Both may find the other's flag down, and go in together.
:::

**2.** In the handover, somebody changes only the store to `release` and leaves the load `relaxed`. What does the test say, and why?

:::answer
Still "ready, but the message isn't there". The knowledge lies next to the value, but the reader doesn't take it. Try it with `handover(release, relaxed)`. Such half repairs are common, because the program works on x86 before and after.
:::

**3.** Why may a `fetch_add` never see an old value, even with `relaxed`?

:::answer
It reads and writes in one step. If two threads could both read the old 5, both would write a 6, and one count would be lost. The standard promises that a change always works with the newest value in the order of this atomic. So for a counter that's only read at the end, after `join`, `relaxed` is enough.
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

add_library(braid STATIC braid/braid.cpp braid/cell.cpp braid/fiber.cpp braid/op.cpp braid/run.cpp braid/tree.cpp braid/uses.cpp braid/wait.cpp)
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
add_braid_test(test_search)
add_braid_test(test_memory)

function(add_example name)
  add_executable(${name} examples/${name}.cpp)
  target_link_libraries(${name} PRIVATE braid flags Threads::Threads)
endfunction()
add_example(tickets)
add_example(bank)
add_example(count)
add_example(message)

add_executable(litmus tools/litmus.cpp)
target_link_libraries(litmus PRIVATE braid flags)
```
:::

:::solution braid/atomic.hpp
```cpp
// atomic.hpp - braid::atomic and braid::var, the things that threads share
#ifndef BRAID_ATOMIC_HPP
#define BRAID_ATOMIC_HPP

#include <atomic>
#include <concepts>
#include <cstdint>
#include <cstring>
#include <format>
#include <string>
#include <type_traits>
#include <utility>

#include "braid/cell.hpp"
#include "braid/uses.hpp"

namespace braid {

template <typename T>
class atomic {
    static_assert(std::is_trivially_copyable_v<T> && sizeof(T) <= 8);

public:
    explicit atomic(T value = {}) : cell_(bits(value), text) {}
    atomic(const atomic&) = delete;
    atomic& operator=(const atomic&) = delete;

    T load(std::memory_order order = std::memory_order::seq_cst, Where where = Where::current()) const { return value(cell_.load(order, where)); }
    void store(T to, std::memory_order order = std::memory_order::seq_cst, Where where = Where::current()) { cell_.store(bits(to), order, where); }
    T exchange(T to, std::memory_order order = std::memory_order::seq_cst, Where where = Where::current()) {
        return value(cell_.change([&](std::uint64_t) { return bits(to); }, order, where));
    }
    T fetch_add(T more, std::memory_order order = std::memory_order::seq_cst, Where where = Where::current()) requires std::integral<T> {
        return value(cell_.change([&](std::uint64_t old) { return bits(static_cast<T>(value(old) + more)); }, order, where));
    }
    T fetch_sub(T less, std::memory_order order = std::memory_order::seq_cst, Where where = Where::current()) requires std::integral<T> {
        return value(cell_.change([&](std::uint64_t old) { return bits(static_cast<T>(value(old) - less)); }, order, where));
    }
    bool compare_exchange_strong(T& expected, T desired, std::memory_order order = std::memory_order::seq_cst, Where where = Where::current()) {
        using enum std::memory_order;
        return compare_exchange_strong(expected, desired, order, order == acq_rel ? acquire : order == release ? relaxed : order, where);
    }
    bool compare_exchange_strong(T& expected, T desired, std::memory_order order, std::memory_order otherwise, Where where = Where::current()) {
        std::uint64_t old = bits(expected);
        const bool done = cell_.compare_exchange(old, bits(desired), order, otherwise, where);
        expected = value(old);
        return done;
    }
    // The real one may also fail for no reason. This one never does.
    bool compare_exchange_weak(T& expected, T desired, std::memory_order order, std::memory_order otherwise, Where where = Where::current()) {
        return compare_exchange_strong(expected, desired, order, otherwise, where);
    }

private:
    static std::uint64_t bits(T value) {
        std::uint64_t all = 0;
        std::memcpy(&all, &value, sizeof value);
        return all;
    }
    static T value(std::uint64_t bits) {
        T value;
        std::memcpy(static_cast<void*>(&value), &bits, sizeof value);
        return value;
    }
    static std::string text(std::uint64_t bits) {
        if constexpr (std::integral<T>) return std::format("{}", value(bits));
        else return std::format("{:#x}", bits);
    }
    mutable Cell cell_;
};

// Something that's shared, but not atomic. Two threads may not use it at the same time if one of them changes it.
template <typename T>
class var {
public:
    explicit var(T value = {}) : value_(std::move(value)) {}
    var(const var&) = delete;
    var& operator=(const var&) = delete;

    const T& get(Where where = Where::current()) const {
        uses_.read(where);
        return value_;
    }
    void set(T value, Where where = Where::current()) {
        uses_.write(where);
        value_ = std::move(value);
    }
    T take(Where where = Where::current()) {                 // moves it out. That's a change, too.
        uses_.write(where);
        return std::move(value_);
    }

private:
    mutable Uses uses_;
    T value_;
};

}  // namespace braid

#endif
```
:::

:::solution braid/cell.hpp and braid/cell.cpp
```cpp
// cell.hpp - an atomic remembers all its values, because C++ allows threads to see old ones
#ifndef BRAID_CELL_HPP
#define BRAID_CELL_HPP

#include <atomic>
#include <cstdint>
#include <functional>
#include <string>
#include <optional>
#include <vector>

#include "braid/run.hpp"

namespace braid {

class Cell {
public:
    using Text = std::string (*)(std::uint64_t);             // the cell only knows bits. This one knows what they mean.
    Cell(std::uint64_t value, Text text);

    std::uint64_t load(std::memory_order order, const Where& where);
    void store(std::uint64_t value, std::memory_order order, const Where& where);
    std::uint64_t change(const std::function<std::uint64_t(std::uint64_t)>& to, std::memory_order order, const Where& where);
    bool compare_exchange(std::uint64_t& expected, std::uint64_t desired, std::memory_order order, std::memory_order otherwise, const Where& where);

private:
    struct Store {
        std::uint64_t value = 0;
        std::uint32_t thread = 0;
        std::uint32_t step = 0;                              // of this thread
        std::uint32_t when = 0;
        bool strict = false;                                 // seq_cst
        View view;                                           // whoever acquires this value knows this, too
    };
    struct Load {
        std::uint32_t thread = 0;
        std::uint32_t step = 0;
        std::size_t store = 0;                               // which one it got
    };

    std::size_t oldest(Run& run, bool strict) const;         // the oldest value that this thread may still see
    std::uint64_t read(Run& run, std::size_t which, std::memory_order order);
    void write(Run& run, std::uint64_t value, std::memory_order order, const View* before);

    std::uint32_t object_;
    Text text_;
    std::vector<Store> stores_;
    std::vector<Load> loads_;
    std::array<std::uint32_t, max_threads> loaded_{};        // during which pause, plus 1
};

void fence(std::memory_order order, Where where = Where::current());

}  // namespace braid

#endif
```

```cpp
// cell.cpp - the rules from the chapters [intro.races] and [atomics.order] of the C++ standard
#include "braid/cell.hpp"

#include <algorithm>
#include <format>

namespace braid {

namespace {

using enum std::memory_order;

bool acquires(std::memory_order order) { return order == acquire || order == consume || order == acq_rel || order == seq_cst; }
bool releases(std::memory_order order) { return order == release || order == acq_rel || order == seq_cst; }

}  // namespace

Cell::Cell(std::uint64_t value, Text text) : object_(Run::current().object()), text_(text) {
    Run& run = Run::current();
    const std::uint32_t step = run.tick();
    stores_.push_back({value, run.me(), step, run.now(), false, run.mind().view});
}

std::size_t Cell::oldest(Run& run, bool strict) const {
    const Mind& mind = run.mind();
    std::size_t which = 0;
    for (std::size_t i = 0; i < stores_.size(); i++) {
        const Store& store = stores_[i];
        // It has happened before now, so nobody can miss it
        if (mind.view.steps.knows(store.thread, store.step)) which = i;
        // Everything that's seq_cst has one order that all threads agree on
        if (mind.view.fenced.knows(store.thread, store.step)) which = i;
        if (store.strict && (strict || store.when < mind.view.fence)) which = i;
        if (strict && run.fences.knows(store.thread, store.step)) which = i;
        // Whoever pauses, and then looks at the same thing again, sees what's new at last
        if (mind.pauses > 0 && loaded_[run.me()] >= mind.pauses && store.when <= mind.paused) which = i;
    }
    // Somebody has already seen a newer one, and we know about that
    for (const Load& load : loads_) {
        if (mind.view.steps.knows(load.thread, load.step)) which = std::max(which, load.store);
    }
    return which;
}

std::uint64_t Cell::read(Run& run, std::size_t which, std::memory_order order) {
    Mind& mind = run.mind();
    const Store& store = stores_[which];
    loads_.push_back({run.me(), run.tick(), which});
    loaded_[run.me()] = mind.pauses + 1;
    if (acquires(order)) mind.view.join(store.view);
    else mind.later.join(store.view);
    return store.value;
}

void Cell::write(Run& run, std::uint64_t value, std::memory_order order, const View* before) {
    Mind& mind = run.mind();
    const std::uint32_t step = run.tick();
    View view = releases(order) ? mind.view : mind.released;
    if (before != nullptr) view.join(*before);               // a chain of changes passes on what the first one knew
    if (stores_.back().value != value) run.changed();
    stores_.push_back({value, run.me(), step, run.now(), order == seq_cst, view});
}

std::uint64_t Cell::load(std::memory_order order, const Where& where) {
    Run& run = Run::current();
    run.step({.kind = Kind::load, .object = object_, .strict = order == seq_cst, .where = where});
    const auto choices = static_cast<std::uint32_t>(stores_.size() - oldest(run, order == seq_cst));
    const std::uint32_t age = run.number(choices);           // 0 is the newest
    const std::uint64_t value = read(run, stores_.size() - 1 - age, order);
    if (run.telling()) run.tell(std::format(" = {}{}", text_(value), age > 0 ? ", an old value" : ""));
    return value;
}

void Cell::store(std::uint64_t value, std::memory_order order, const Where& where) {
    Run& run = Run::current();
    run.step({.kind = Kind::store, .object = object_, .strict = order == seq_cst, .where = where});
    write(run, value, order, nullptr);
    if (run.telling()) run.tell(std::format(" = {}", text_(value)));
}

std::uint64_t Cell::change(const std::function<std::uint64_t(std::uint64_t)>& to, std::memory_order order, const Where& where) {
    Run& run = Run::current();
    run.step({.kind = Kind::change, .object = object_, .strict = order == seq_cst, .where = where});
    const View before = stores_.back().view;
    const std::uint64_t old = read(run, stores_.size() - 1, order);                            // a change always sees the newest value
    const std::uint64_t value = to(old);
    write(run, value, order, &before);
    if (run.telling()) run.tell(std::format(" from {} to {}", text_(old), text_(value)));
    return old;
}

bool Cell::compare_exchange(std::uint64_t& expected, std::uint64_t desired, std::memory_order order, std::memory_order otherwise, const Where& where) {
    Run& run = Run::current();
    run.step({.kind = Kind::change, .object = object_, .strict = order == seq_cst || otherwise == seq_cst, .where = where});
    std::vector<std::size_t> choices = {stores_.size() - 1};
    const std::size_t first = oldest(run, otherwise == seq_cst);
    for (std::size_t i = stores_.size() - 1; i-- > first;) {
        if (stores_[i].value != expected) choices.push_back(i);                                // it fails because of an old value
    }
    const std::size_t which = choices[run.number(static_cast<std::uint32_t>(choices.size()))];
    if (stores_[which].value == expected) {
        const View before = stores_[which].view;
        read(run, which, order);
        write(run, desired, order, &before);
        if (run.telling()) run.tell(std::format(" from {} to {}", text_(expected), text_(desired)));
        return true;
    }
    const std::uint64_t value = read(run, which, otherwise);
    if (run.telling()) run.tell(std::format(" fails, because it's {} and not {}{}", text_(value), text_(expected), which + 1 < stores_.size() ? ", an old value" : ""));
    expected = value;
    return false;
}

void fence(std::memory_order order, Where where) {
    Run& run = Run::current();
    if (order == seq_cst) run.step({.kind = Kind::fence, .strict = true, .where = where});
    Mind& mind = run.mind();
    if (acquires(order)) mind.view.join(mind.later);
    if (order == seq_cst) {
        run.tick();
        run.fences.join(mind.view.steps);
        mind.view.fenced.join(run.fences);
        mind.view.fence = run.now();
    }
    if (releases(order)) mind.released = mind.view;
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
    fence,                                                   // only seq_cst. The others concern nobody else.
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
    bool strict = false;                                     // seq_cst
    const bool* ready = nullptr;                             // if there is one: the step can only happen while this is true
    Where where;
};

// Does it matter which of the two comes first?
bool dependent(const Op& a, const Op& b);

// Could both be possible at the same time? If not, there's nothing to swap.
bool can_meet(const Op& a, const Op& b);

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
        case Kind::fence: return "fence";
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

namespace {

bool writes(Kind kind) { return kind == Kind::store || kind == Kind::change; }

bool touches_mutex(const Op& op, std::uint32_t mutex) {
    return ((op.kind == Kind::lock || op.kind == Kind::unlock) && op.object == mutex) || (op.kind == Kind::wait && op.other == mutex);
}

}  // namespace

bool dependent(const Op& a, const Op& b) {
    if (a.kind == Kind::pause || b.kind == Kind::pause) return writes(a.kind) || writes(b.kind);
    if (a.kind == Kind::fence || b.kind == Kind::fence) return a.strict && b.strict;
    if (a.kind == Kind::wait && touches_mutex(b, a.other)) return true;
    if (b.kind == Kind::wait && touches_mutex(a, b.other)) return true;
    if (a.object != b.object) return false;
    return !(a.kind == Kind::load && b.kind == Kind::load);
}

bool can_meet(const Op& a, const Op& b) {
    const auto pair = [&](Kind one, Kind two) { return (a.kind == one && b.kind == two) || (a.kind == two && b.kind == one); };
    // Only the owner of a mutex can unlock it or wait, and the others can't lock it at that time
    if (pair(Kind::lock, Kind::unlock) || pair(Kind::unlock, Kind::unlock)) return false;
    if (pair(Kind::lock, Kind::wait) || pair(Kind::unlock, Kind::wait)) return false;
    if (pair(Kind::wait, Kind::wait) && a.other == b.other) return false;
    // These two never come before the step that they wait for
    return !pair(Kind::wake, Kind::notify) && !pair(Kind::join, Kind::end);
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
#include "braid/view.hpp"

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
    bool repeated = false;                                   // stopped, because this order was already there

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
    Mind& mind() { return threads_[running_]->mind; }        // what this thread knows about the memory
    std::uint32_t tick() { return ++mind().view.steps.steps[running_]; }
    std::uint32_t now() const { return steps_; }
    void changed();                                          // an atomic has a new value, so whoever pauses may look again
    Clock fences;                                            // what all seq_cst fences together have seen

private:
    struct Thread {
        std::unique_ptr<Fiber> fiber;                        // is used again in the next run
        std::function<void()> work;
        Op next;
        std::uint32_t object = 0;                            // stands for this thread in `join` and `end`
        std::uint32_t parent = nothing;                      // has to go on when we've reached our first step
        bool done = true;
        std::uint32_t changes = 0;                           // that others had made when we paused the last time
        Mind mind;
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
#include <optional>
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
    repeated = false;
    fences = {};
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
    thread.mind = {};
    if (number == 0) {
        thread.parent = nothing;
        running_ = 0;
        outside_.switch_to(*thread.fiber);
        return 0;
    }
    // The new thread runs until just before its first step. Nobody can see what it does until then.
    const std::uint32_t parent = running_;
    thread.parent = parent;
    thread.mind.view = threads_[parent]->mind.view;          // it knows what its parent knows
    thread.changes = changes_;
    tree_.started(parent, number);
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
    if (!stopping_) tree_.done(number, {.kind = Kind::end, .object = thread.object, .where = {}});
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
    std::vector<Op> next(count_);
    for (std::uint32_t i = 0; i < count_; i++) {
        next[i] = threads_[i]->next;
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
        const std::optional<std::uint32_t> thread = tree_.thread(next, possible, running_);
        if (thread) return *thread;
        repeated = stopping_ = true;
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
    if (op.kind == Kind::pause) {
        thread.changes = changes_ - own_changes_[self];
        thread.mind.pauses++;
        thread.mind.paused = steps_;
    }
    if (telling_) {
        story += std::format("\n  thread {}   {:<20} {}", self, text_of(op.where), name_of(op.kind));
        if (op.object != nothing) story += std::format(" #{}", op.object);
    }
    tree_.done(self, op);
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
    mind().view.join(threads_[thread]->mind.view);           // and now we know what it knew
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

:::solution braid/uses.hpp and braid/uses.cpp
```cpp
// uses.hpp - who has used a variable, and did they know about each other?
#ifndef BRAID_USES_HPP
#define BRAID_USES_HPP

#include <array>

#include "braid/run.hpp"

namespace braid {

class Uses {
public:
    void read(const Where& where);
    void write(const Where& where);

private:
    struct Use {
        std::uint32_t step = 0;                              // 0: never
        Where where;
    };
    void compare(Run& run, const std::array<Use, max_threads>& others, const char* what, const Where& where);
    std::array<Use, max_threads> reads_{};
    std::array<Use, max_threads> writes_{};                  // the last one of each thread
};

}  // namespace braid

#endif
```

```cpp
// uses.cpp
#include "braid/uses.hpp"

#include <format>

namespace braid {

void Uses::read(const Where& where) {
    Run& run = Run::current();
    compare(run, writes_, "written", where);
    reads_[run.me()] = {run.tick(), where};
}

void Uses::write(const Where& where) {
    Run& run = Run::current();
    compare(run, writes_, "written", where);
    compare(run, reads_, "read", where);
    writes_[run.me()] = {run.tick(), where};
}

void Uses::compare(Run& run, const std::array<Use, max_threads>& others, const char* what, const Where& where) {
    for (std::uint32_t i = 0; i < max_threads; i++) {
        // Nothing says that the other use was before ours. It could just as well be now.
        if (others[i].step == 0 || run.mind().view.steps.knows(i, others[i].step)) continue;
        run.fail(std::format("data race: thread {} uses what thread {} has {} in line {}", run.me(), i, what, others[i].where.line()), where);
    }
}

}  // namespace braid
```
:::

:::solution braid/view.hpp
```cpp
// view.hpp - what a thread knows about the memory
#ifndef BRAID_VIEW_HPP
#define BRAID_VIEW_HPP

#include <algorithm>
#include <cstdint>

#include "braid/clock.hpp"

namespace braid {

struct View {
    Clock steps;                                             // these steps have happened before everything we do now
    Clock fenced;                                            // stores up to here can't be overlooked, because of a seq_cst fence
    std::uint32_t fence = 0;                                 // when the last seq_cst fence was that we know of

    void join(const View& other) {
        steps.join(other.steps);
        fenced.join(other.fenced);
        fence = std::max(fence, other.fence);
    }
};

struct Mind {                                                // of one thread
    View view;
    View later;                                              // would be known after an acquire fence
    View released;                                           // was known at the last release fence
    std::uint32_t pauses = 0;
    std::uint32_t paused = 0;                                // when it paused the last time
};

}  // namespace braid

#endif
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
    View view_;                                              // what the last owner knew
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
    run.mind().view.join(view_);
}

void mutex::unlock(Where where) {
    Run& run = Run::current();
    if (owner_ != run.me()) run.fail("unlock() by a thread that doesn't have the mutex", where, false);
    run.step({.kind = Kind::unlock, .object = object_, .where = where});
    release();
}

void mutex::release() {
    Run& run = Run::current();
    run.tick();
    view_ = run.mind().view;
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

:::solution examples/message.cpp
```cpp
// message.cpp - one thread writes a message, then says that it's ready
#include <atomic>
#include <print>
#include <string>
#include <string_view>
#include <thread>

#include "braid/braid.hpp"

namespace {

using enum std::memory_order;

braid::Result handover(std::memory_order write, std::memory_order read) {
    return braid::explore([=] {
        braid::atomic<int> message{0};
        braid::atomic<bool> ready{false};
        braid::thread writer([&] {
            message.store(42, relaxed);
            ready.store(true, write);
        });
        while (!ready.load(read)) braid::pause();
        braid::check(message.load(relaxed) == 42, "ready, but the message isn't there");
        writer.join();
    });
}

// The same thing on this computer
void stress(int rounds) {
    std::atomic<int> message{0}, ready{0};
    int bad = 0;
    std::thread writer([&] {
        for (int i = 1; i <= rounds; i++) {
            message.store(i, relaxed);
            ready.store(i, relaxed);
        }
    });
    for (int seen = 0; seen < rounds;) {
        seen = ready.load(relaxed);
        if (message.load(relaxed) < seen) bad++;
    }
    writer.join();
    std::println("{} messages between real threads, all relaxed: {} times ready without the message", rounds, bad);
}

}  // namespace

int main(int argc, char** argv) {
    if (argc == 3 && std::string_view(argv[1]) == "stress") {
        stress(std::stoi(argv[2]));
        return 0;
    }
    std::println("relaxed: {}\n", handover(relaxed, relaxed).text());
    std::println("release and acquire: {}", handover(release, acquire).text());
}
```
:::

:::solution tests/test_memory.cpp
```cpp
// test_memory.cpp - small programs whose possible results are known, because the C++ standard says so
#include <functional>
#include <set>
#include <string>
#include <vector>

#include "braid/braid.hpp"
#include "tests/expect.hpp"

using namespace braid;
using enum std::memory_order;

namespace {

using Notes = std::string;                                   // each thread writes what it has read into its own places
struct Memory {
    atomic<int> x, y;
    Notes notes = std::string(4, '-');
    void note(std::size_t place, int value) { notes[place] = static_cast<char>('0' + value); }
};
using Part = std::function<void(Memory&)>;

void results(const char* name, const std::vector<Part>& parts, const std::set<std::string>& expected) {
    std::set<std::string> seen;
    const Result result = explore([&] {
        Memory memory;
        {
            std::vector<thread> threads;
            for (const Part& part : parts) threads.emplace_back([&] { part(memory); });
            for (thread& t : threads) t.join();
        }
        seen.insert(memory.notes);
    });
    if (expect(result.complete && seen == expected)) return;
    std::print(stderr, "  {}: {}\n  seen:", name, result.failure);
    for (const std::string& notes : seen) std::print(stderr, " {}", notes);
    std::println(stderr, "");
}

// Two threads write, then each looks at what the other has written
void test_store_buffering() {
    const auto parts = [](std::memory_order write, std::memory_order read, bool fences) -> std::vector<Part> {
        return {[=](Memory& m) { m.x.store(1, write); if (fences) fence(seq_cst); m.note(0, m.y.load(read)); },
                [=](Memory& m) { m.y.store(1, write); if (fences) fence(seq_cst); m.note(1, m.x.load(read)); }};
    };
    results("store buffering, relaxed", parts(relaxed, relaxed, false), {"00--", "01--", "10--", "11--"});
    results("store buffering, release and acquire", parts(release, acquire, false), {"00--", "01--", "10--", "11--"});
    results("store buffering, seq_cst", parts(seq_cst, seq_cst, false), {"01--", "10--", "11--"});
    results("store buffering, fences", parts(relaxed, relaxed, true), {"01--", "10--", "11--"});
}

// One writes data, then a flag. The other sees the flag. Does it see the data?
void test_message_passing() {
    const auto parts = [](std::memory_order write, std::memory_order read, bool fences) -> std::vector<Part> {
        return {[=](Memory& m) { m.x.store(1, relaxed); if (fences) fence(release); m.y.store(1, write); },
                [=](Memory& m) { m.note(0, m.y.load(read)); if (fences) fence(acquire); m.note(1, m.x.load(relaxed)); }};
    };
    results("message passing, relaxed", parts(relaxed, relaxed, false), {"00--", "01--", "10--", "11--"});
    results("message passing, only release", parts(release, relaxed, false), {"00--", "01--", "10--", "11--"});
    results("message passing, only acquire", parts(relaxed, acquire, false), {"00--", "01--", "10--", "11--"});
    results("message passing, release and acquire", parts(release, acquire, false), {"00--", "01--", "11--"});
    results("message passing, fences", parts(relaxed, relaxed, true), {"00--", "01--", "11--"});
}

// Nobody sees the values of ONE atomic go backwards
void test_coherence() {
    results("two loads", {[](Memory& m) { m.x.store(1, relaxed); m.x.store(2, relaxed); },
                          [](Memory& m) { m.note(0, m.x.load(relaxed)); m.note(1, m.x.load(relaxed)); }},
            {"00--", "01--", "02--", "11--", "12--", "22--"});
    results("your own store", {[](Memory& m) { m.x.store(1, relaxed); }, [](Memory& m) { m.x.store(2, relaxed); m.note(0, m.x.load(relaxed)); }},
            {"1---", "2---"});
}

// A chain of changes passes on what the first one has released
void test_chain() {
    results("release, change, acquire", {[](Memory& m) { m.x.store(1, relaxed); m.y.store(1, release); },
                                         [](Memory& m) { int old = 1; m.y.compare_exchange_strong(old, 2, relaxed); },
                                         [](Memory& m) { if (m.y.load(acquire) == 2) m.note(0, m.x.load(relaxed)); }},
            {"----", "1---"});
}

// Two threads look at two independent stores. Can they disagree about which came first?
void test_two_readers() {
    const auto parts = [](std::memory_order write, std::memory_order read) -> std::vector<Part> {
        return {[=](Memory& m) { m.x.store(1, write); }, [=](Memory& m) { m.y.store(1, write); },
                [=](Memory& m) { m.note(0, m.x.load(read)); m.note(1, m.y.load(read)); },
                [=](Memory& m) { m.note(2, m.y.load(read)); m.note(3, m.x.load(read)); }};
    };
    std::set<std::string> all;
    for (const char a : {'0', '1'}) for (const char b : {'0', '1'}) for (const char c : {'0', '1'}) for (const char d : {'0', '1'}) all.insert({a, b, c, d});
    results("two readers, acquire", parts(release, acquire), all);
    all.erase("1010");
    results("two readers, seq_cst", parts(seq_cst, seq_cst), all);
}

void test_failed_exchange() {
    results("a compare_exchange that fails may see an old value",
            {[](Memory& m) { m.x.store(1, relaxed); m.x.store(2, relaxed); },
             [](Memory& m) { int old = 5; m.x.compare_exchange_strong(old, 6, relaxed); m.note(0, old); }}, {"0---", "1---", "2---"});
}

void test_data_race() {
    const auto handover = [](std::memory_order write, std::memory_order read) {
        return explore([=] {
            var<int> data{0};
            atomic<bool> ready;
            thread a([&] { data.set(42); ready.store(true, write); });
            thread b([&] { while (!ready.load(read)) braid::pause(); check(data.get() == 42); });
            a.join();
            b.join();
        });
    };
    expect(handover(release, acquire).complete);
    expect(handover(relaxed, acquire).failure.contains("data race"));
    expect(handover(release, relaxed).failure.contains("data race"));
    const Result locked = explore([] {
        var<int> data{0};
        mutex m;
        thread a([&] { lock_guard guard(m); data.set(data.get() + 1); });
        { lock_guard guard(m); data.set(data.get() + 1); }
        a.join();
        check(data.get() == 2);
    });
    expect(locked.complete);
    const Result readers = explore([] { var<int> data{1}; thread a([&] { data.get(); }), b([&] { data.get(); }); a.join(); b.join(); data.set(2); });
    expect(readers.complete);
}

}  // namespace

int main() {
    test_store_buffering();
    test_message_passing();
    test_coherence();
    test_chain();
    test_two_readers();
    test_failed_exchange();
    test_data_race();
    return result();
}
```
:::

:::solution tests/test_search.cpp
```cpp
// test_search.cpp - the short way has to see everything that the long way sees: a comparison with random programs
#include <cstdint>
#include <format>
#include <random>
#include <set>
#include <string>
#include <vector>

#include "braid/braid.hpp"
#include "tests/expect.hpp"

using namespace braid;

namespace {

struct Step {
    std::uint32_t what = 0;
    std::uint32_t object = 0;
    std::uint32_t value = 0;
    std::memory_order order = std::memory_order::seq_cst;
};
using Program = std::vector<std::vector<Step>>;              // the steps of each thread

Program random_program(std::uint64_t seed) {
    std::mt19937_64 random(seed);
    const auto below = [&](std::uint64_t n) { return static_cast<std::uint32_t>(random() % n); };
    const bool locks = below(2) == 0, conditions = below(3) == 0, pauses = below(4) == 0;
    Program program(2 + below(2));
    for (std::vector<Step>& thread : program) {
        const std::uint32_t steps = 1 + below(3);
        for (std::uint32_t i = 0; i < steps; i++) {
            Step step{.what = below(4), .object = below(2), .value = 1 + below(3)};
            if (locks && below(3) == 0) step.what = 4;
            if (conditions && below(3) == 0) step.what = 5 + below(2);
            if (pauses && below(4) == 0) step.what = 7;
            using enum std::memory_order;
            constexpr std::memory_order loads[] = {relaxed, acquire, seq_cst}, stores[] = {relaxed, release, seq_cst};
            constexpr std::memory_order changes[] = {relaxed, acquire, release, acq_rel, seq_cst};
            if (below(8) == 0) step.what = 8;
            step.order = step.what == 0 ? loads[below(3)] : step.what == 1 ? stores[below(3)] : step.what == 8 ? changes[1 + below(4)] : changes[below(5)];
            thread.push_back(step);
        }
    }
    return program;
}

struct Seen {
    std::set<std::string> ends;                              // what each thread has read, and what's in the memory at the end
    Result result;
};

Seen run(const Program& program, Search search) {
    Seen seen;
    seen.result = explore([&] {
        atomic<std::uint32_t> numbers[2];
        mutex mutexes[2];
        condition_variable changed;
        std::vector<std::string> notes(program.size());
        const auto work = [&](std::size_t me) {
            for (const Step& step : program[me]) {
                atomic<std::uint32_t>& number = numbers[step.object];
                std::string& note = notes[me];
                const std::memory_order order = step.order;
                switch (step.what) {
                    case 0: note += std::format(" {}", number.load(order)); break;
                    case 1: number.store(step.value, order); break;
                    case 2: note += std::format(" {}", number.fetch_add(step.value, order)); break;
                    case 3: {
                        std::uint32_t old = step.value - 1;
                        const bool done = number.compare_exchange_strong(old, 7, order);
                        note += std::format(" {}{}", done ? "yes" : "no", old);
                        break;
                    }
                    case 4: {
                        const lock_guard guard(mutexes[step.object]);
                        number.store(number.load() + step.value);
                        break;
                    }
                    case 5: {
                        unique_lock lock(mutexes[0]);
                        changed.wait(lock);
                        break;
                    }
                    case 6:
                        if (step.value == 1) changed.notify_all();
                        else changed.notify_one();
                        break;
                    case 7:
                        note += std::format(" {}", number.load());
                        braid::pause();
                        note += std::format(" {}", number.load());
                        break;
                    case 8: fence(order); break;
                }
            }
        };
        std::vector<thread> threads;
        for (std::size_t i = 0; i < program.size(); i++) threads.emplace_back([&, i] { work(i); });
        for (thread& t : threads) t.join();
        std::string end = std::format("{} {}", numbers[0].load(), numbers[1].load());
        for (const std::string& note : notes) end += " |" + note;
        seen.ends.insert(end);
    }, {.search = search, .runs = 50'000});
    return seen;
}

}  // namespace

// test_search [FIRST COUNT]
int main(int argc, char** argv) {
    const std::uint64_t first = argc > 2 ? std::stoull(argv[1]) : 1, count = argc > 2 ? std::stoull(argv[2]) : 150;
    std::uint64_t compared = 0, stuck = 0, too_long = 0, all_runs = 0, few_runs = 0;
    for (std::uint64_t seed = first; seed < first + count; seed++) {
        const Program program = random_program(seed);
        const Seen all = run(program, Search::every_order), few = run(program, Search::reduced);
        if (!all.result.failure.empty() || !few.result.failure.empty()) {                      // threads that wait forever
            stuck++;
            const bool cut = all.result.runs == 50'000 || few.result.runs == 50'000;
            if (!cut && !expect(!all.result.failure.empty() && !few.result.failure.empty())) std::println(stderr, "  program {}", seed);
        } else if (!all.result.complete) {
            too_long++;
        } else {
            compared++;
            all_runs += all.result.runs;
            few_runs += few.result.runs;
            if (!expect(few.result.complete && few.ends == all.ends)) std::println(stderr, "  program {}: {} ends and not {}", seed, few.ends.size(), all.ends.size());
        }
    }
    std::println("{} programs: {} the same, {} get stuck in both, {} too long to compare", count, compared, stuck, too_long);
    std::println("runs: {} in every order, {} with the short way", all_runs, few_runs);
    return result();
}
```
:::

:::solution tools/compare.py
```python
"""compare.py FOLDER: do herd7 and emberbraid agree about the programs that build/litmus has written?"""
import pathlib
import re
import subprocess
import sys

def lines(text: str) -> set[str]:
    """The parts of each result in alphabetical order, so that both sides look the same."""
    return {" ".join(sorted(part.strip() for part in line.split(";") if part.strip())) for line in text.splitlines()}

def herd(model: str, files: list[str]) -> dict[str, set[str]]:
    output = subprocess.run(["herd7", "-I", str(pathlib.Path(__file__).parent), "-model", model, *files], capture_output=True, text=True, check=True).stdout
    results = {}
    for test in re.split(r"^Test ", output, flags=re.MULTILINE)[1:]:
        found = re.search(r"^States (\d+)\n", test, re.MULTILINE)
        results[test.split()[0]] = lines("\n".join(test[found.end():].split("\n")[:int(found[1])]))
    return results

def main() -> int:
    folder = pathlib.Path(sys.argv[1])
    files = sorted(str(file) for file in folder.glob("*.litmus"))
    allowed, in_order = herd("rc11.cat", files), herd("in_order.cat", files)
    ours = {name: lines((folder / f"{name}.ours").read_text()) for name in allowed}
    wrong = [name for name in ours if not ours[name] <= allowed[name]]
    different = [name for name in ours if ours[name] != in_order[name]]
    fewer = [name for name in ours if ours[name] < allowed[name]]
    print(f"{len(ours)} programs with {sum(map(len, allowed.values()))} results that the model allows")
    print(f"we see {sum(map(len, ours.values()))} of them; {len(fewer)} programs have one that we miss")
    print(f"{len(wrong)} programs where we see something that isn't allowed: {wrong[:5]}")
    print(f"{len(different)} programs where we differ from the model with one order: {different[:5]}")
    return 1 if wrong or different else 0

if __name__ == "__main__":
    sys.exit(main())
```
:::

:::solution tools/in_order.cat
```text
C Inorder

(* The model RC11, plus one more rule: there is ONE order of all steps, and it fits to each thread, to who reads
   from whom, to the order of the stores of each atomic, and to seq_cst. That's what emberbraid can see. *)

include "rc11.cat"

acyclic (sb | rf | mo | psc) as one_order
```
:::

:::solution tools/litmus.cpp
```cpp
// litmus.cpp - writes random programs for herd7, and next to each the results that we think are possible
#include <filesystem>
#include <format>
#include <fstream>
#include <print>
#include <random>
#include <set>
#include <stdexcept>
#include <string>
#include <vector>

#include "braid/braid.hpp"

using namespace braid;
using enum std::memory_order;

namespace {

enum class What { load, store, add, exchange, fence };
struct Step {
    What what = What::load;
    std::size_t object = 0;
    int value = 0;
    std::memory_order order = seq_cst;
};
using Program = std::vector<std::vector<Step>>;

Program random_program(std::uint64_t seed) {
    std::mt19937_64 random(seed);
    const auto below = [&](std::size_t n) { return static_cast<std::size_t>(random() % n); };
    constexpr std::memory_order loads[] = {relaxed, acquire, seq_cst}, stores[] = {relaxed, release, seq_cst};
    constexpr std::memory_order changes[] = {relaxed, acquire, release, acq_rel, seq_cst};
    const bool with_changes = below(2) == 0, with_fences = below(2) == 0, strict = below(4) == 0;
    Program program(2 + below(2));
    int value = 1;
    for (std::vector<Step>& thread : program) {
        const std::size_t steps = 1 + below(program.size() == 2 ? 3 : 2);
        for (std::size_t i = 0; i < steps; i++) {
            Step step{.what = below(2) == 0 ? What::load : What::store, .object = below(2), .value = value++};
            if (with_changes && below(4) == 0) step.what = below(2) == 0 ? What::add : What::exchange;
            if (with_fences && below(4) == 0) step.what = What::fence;
            switch (step.what) {
                case What::load: step.order = loads[below(3)]; break;
                case What::store: step.order = stores[below(3)]; break;
                case What::fence: step.order = changes[1 + below(4)]; break;
                default: step.order = changes[below(5)]; break;
            }
            if (strict && step.what != What::fence) step.order = seq_cst;
            thread.push_back(step);
        }
    }
    return program;
}

std::string name_of(std::memory_order order) {
    switch (order) {
        case relaxed: return "memory_order_relaxed";
        case acquire: return "memory_order_acquire";
        case release: return "memory_order_release";
        case acq_rel: return "memory_order_acq_rel";
        default: return "memory_order_seq_cst";
    }
}

// The language of herd7 looks like C
std::string for_herd(const Program& program, std::uint64_t seed) {
    std::string text = std::format("C t{}\n\n{{ [x]=0; [y]=0; }}\n\n", seed), results;
    for (std::size_t t = 0; t < program.size(); t++) {
        text += std::format("P{} (atomic_int* x, atomic_int* y) {{\n", t);
        for (std::size_t i = 0; i < program[t].size(); i++) {
            const Step& step = program[t][i];
            const char object = step.object == 0 ? 'x' : 'y';
            const std::string order = name_of(step.order);
            if (step.what == What::load || step.what == What::add || step.what == What::exchange) results += std::format("{}:r{}; ", t, i);
            switch (step.what) {
                case What::load: text += std::format("  int r{} = atomic_load_explicit({}, {});\n", i, object, order); break;
                case What::store: text += std::format("  atomic_store_explicit({}, {}, {});\n", object, step.value, order); break;
                case What::add: text += std::format("  int r{} = atomic_fetch_add_explicit({}, {}, {});\n", i, object, step.value, order); break;
                case What::exchange: text += std::format("  int r{} = atomic_exchange_explicit({}, {}, {});\n", i, object, step.value, order); break;
                case What::fence: text += std::format("  atomic_thread_fence({});\n", order); break;
            }
        }
        text += "}\n\n";
    }
    return text + std::format("locations [{}x; y;]\nexists (x=-1)\n", results);
}

std::set<std::string> our_results(const Program& program) {
    std::set<std::string> all;
    const Result result = explore([&] {
        atomic<int> objects[2];
        std::vector<std::string> notes(program.size());
        std::vector<thread> threads;
        for (std::size_t t = 0; t < program.size(); t++) {
            threads.emplace_back([&, t] {
                for (std::size_t i = 0; i < program[t].size(); i++) {
                    const Step& step = program[t][i];
                    atomic<int>& object = objects[step.object];
                    int got = 0;
                    switch (step.what) {
                        case What::load: got = object.load(step.order); break;
                        case What::store: object.store(step.value, step.order); continue;
                        case What::add: got = object.fetch_add(step.value, step.order); break;
                        case What::exchange: got = object.exchange(step.value, step.order); break;
                        case What::fence: fence(step.order); continue;
                    }
                    notes[t] += std::format("{}:r{}={}; ", t, i, got);
                }
            });
        }
        for (thread& t : threads) t.join();
        std::string line;
        for (const std::string& note : notes) line += note;
        all.insert(line + std::format("[x]={}; [y]={};", objects[0].load(), objects[1].load()));
    });
    if (!result.complete) throw std::runtime_error(result.text());
    return all;
}

}  // namespace

int main(int argc, char** argv) {
    if (argc != 4) {
        std::println(stderr, "usage: litmus FOLDER FIRST COUNT");
        return 2;
    }
    const std::filesystem::path folder = argv[1];
    std::filesystem::create_directories(folder);
    const std::uint64_t first = std::stoull(argv[2]), count = std::stoull(argv[3]);
    for (std::uint64_t seed = first; seed < first + count; seed++) {
        const Program program = random_program(seed);
        std::ofstream(folder / std::format("t{}.litmus", seed)) << for_herd(program, seed);
        std::ofstream ours(folder / std::format("t{}.ours", seed));
        for (const std::string& line : our_results(program)) ours << line << '\n';
    }
}
```
:::

## Self-check

> [!CHECK]
> - Why did twenty million rounds find nothing?
> - What does a release store give to the thread that acquires it?
> - Why can `var` find a race in a run in which nothing went wrong?
> - Which results that C++ allows does emberbraid never show?

## Checkpoint

You've built the memory of C++, and compared it with the formulas of the people who study it. Now you can read a program without locks and know what it relies on. Time to write one.
