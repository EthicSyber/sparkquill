---
title: "F4.5: Without a lock"
group: "Level 4: Expert (emberbraid)"
summary: A stack that many threads use without a lock loses a value although every step is correct - learn what "correct" means for something that everybody uses at once, and let a machine check it.
decks: [cpp]
tags: [cpp, threads, lock-free, testing, secure-coding]
---
## What you'll build

A stack without a mutex, and a judge that looks at the results of a few calls and says if they can be right:

```text
$ build/test_history
stack: 220575 runs, nothing found (6551 of them stopped early). These were all orders.
all tests passed
```

All orders of four threads, in about two seconds. When you take out one small number, run 22,153 of them loses a value.

## What you'll learn

- Why somebody would write a stack without a lock
- A compare-and-exchange loop, and the trap in it
- What it means that a stack is correct when four threads use it at once
- To test the real code, and not a copy of it

## Step 1: why no lock?

A mutex is simple and right, and in most programs it's the best choice. It has one property that sometimes hurts: if the thread that holds it gets interrupted, **everybody waits**. In a signal handler, in audio code, or in the heart of a scheduler, nobody can afford that.

In a structure without a lock, a thread prepares its change on the side, and then makes it visible with a single `compare_exchange`. If somebody else was faster, it fails, and the thread tries again:

```cpp
void add(List& list, std::uint32_t place) {
    Head head = list.load(relaxed);
    do {
        places_[place].next.store(head.place, relaxed);
    } while (!list.compare_exchange_weak(head, {place, head.changes + 1}, release, relaxed));
}
```

`release` takes along what we've written to the place before. Whoever takes the head with `acquire` sees it.

## Step 2: places, not pointers

The usual stack without a lock has nodes from `new`, and then comes the hard question: when may you `delete` one? Another thread may be about to read it. There are answers to that, such as hazard pointers, and all of them are long.

We take a shortcut that real systems use, too. The stack has a **fixed number of places**. Nobody ever deletes one. Those that are free are in a second list of the same kind. The memory is limited from the first moment on, so nobody can fill it from outside either.

```cpp
bool push(T value) {                                     // false: full
    const std::uint32_t place = remove(free_);
    if (place == none) return false;
    places_[place].value.set(value);
    add(top_, place);
    return true;
}

std::optional<T> pop() {                                 // nothing: empty
    const std::uint32_t place = remove(top_);
    if (place == none) return std::nullopt;
    const T value = places_[place].value.get();          // it's ours now, so nobody else looks at it
    add(free_, place);
    return value;
}
```

`remove(free_)` gives a place to one thread alone. So the value itself doesn't have to be atomic. It's a `var`, and if we're wrong about "alone", the tool reports a data race.

## Step 3: two worlds

What do we test? If we write the stack with `braid::atomic`, we've tested code that nobody runs. If we write it twice, the two will be different at some point.

So the stack gets its types from outside:

```cpp
struct Braided {
    template <typename T> using atomic = braid::atomic<T>;
    template <typename T> using var = braid::var<T>;
    static void pause() { braid::pause(); }
    static void fence(std::memory_order order) { braid::fence(order); }
};
```

`Stack<Braided, int, 2>` is for the tests. `Stack<Real, int, 1000>` is for your program, with `std::atomic` and without anything extra. **The same lines, in both worlds.**

## Step 4: what does "correct" mean?

For one thread, it's clear: `pop` returns the value that was pushed last. But what if two calls run at the same time? There's no "last" then.

There is a good answer, from a paper of 1990. Every call takes a while. But it should look **as if it happened at one moment**, somewhere between its beginning and its end. So for all calls together, there has to be some order, one after the other, in which a simple stack gives the same results. If a call was over before another one began, it has to come first. This is called **linearizability**.

A machine can check that. For each call we write down the result, and what the thread knew when it began. At the end, we try the orders:

```cpp
bool fits(const State& state, std::set<State>& hopeless) const {
    const auto& [done, model] = state;
    if (done == (1u << calls_.size()) - 1) return true;
    if (hopeless.contains(state)) return false;          // we've come here on another way before
    for (std::size_t i = 0; i < calls_.size(); i++) {
        if ((done >> i & 1) != 0 || !can_be_next(calls_[i], done)) continue;
        Model copy = model;
        if (calls_[i].same(copy) && fits({done | 1u << i, std::move(copy)}, hopeless)) return true;
    }
    hopeless.insert(state);
    return false;
}
```

It takes a call that can be next, does it with the model, and compares the result. If it's the same, it goes on with the rest, and if not, it goes back. The model is so simple that you believe it when you see it: a `std::vector`.

What does "was over before" mean here? Not the time, again, but the clocks. If no chain leads from the end of one call to the beginning of another, then no thread could prove which came first.

`hopeless` keeps the dead ends. Many ways lead to the same place. In the next lesson, there's a test with 16 calls. It takes 0.1 seconds with this set, and 10 seconds without it.

## Step 5: the first failure

The first version of the test was stricter. It said that `push` may only return `false` when the stack is full. And the tool found this, in the version that's **correct**:

```text
thread 0: push(1) = true
thread 0: push(2) = true
thread 2: pop() = 1
thread 2: pop() = nothing
thread 3: push(3) = true
thread 1: pop() = 2
thread 2: push(4) = false
```

Two places, one value inside, and `push(4)` says "full". How? Thread 1 has taken the 2 out of the stack, but hasn't put its place back into the free list yet. For a moment, this place is in neither of the two.

Is that a bug? It depends on what we've promised. For most programs, "no place at the moment" is fine. But then the documentation has to say so, and so does the model:

```cpp
// The tested one may also refuse if a place isn't free yet, because another thread still holds it
bool push(int value, bool done) {
    if (!done) return true;
    if (values.size() == 2) return false;
    values.push_back(value);
    return true;
}
```

**The tool doesn't only find mistakes in the code. It finds promises that you didn't know you'd made.**

## Break it: the same, and yet not the same

Each head is a pair: the number of the first place, and **how often the head has been changed**. That second number looks superfluous. `compare_exchange` already makes sure that the head is still the same, doesn't it? So let's always write a 0 there:

```text
$ build/test_history
stack: run 22153: no order of these calls makes sense:
    thread 0: push(1) = true
    thread 2: pop() = 1
    thread 3: push(3) = true
    thread 2: push(2) = true
    thread 1: pop() = 2
    thread 0: pop() = nothing
  (test_history.cpp:75)
```

The threads pushed 1, 3 and 2, in this order, and 1 and 2 came out. So the 3 has to be in there. But the stack is empty.

This is what happened, with places `a` and `b`:

| Thread | Does | Stack | Free |
|---|---|---|---|
| | the beginning: 1 is in `b` | b | a |
| 1 | begins `pop`: the head is `b`, and nothing comes after it | b | a |
| 2 | `pop` gives 1 | empty | b, a |
| 2 | begins `push(2)`, and takes `b` | empty | a |
| 3 | `push(3)` takes `a` | a | |
| 2 | ends `push(2)` | b, a | |
| 1 | goes on: the head is `b`, as before! So the new head is "nothing" | empty | b |

Thread 1 compared the head, and it was the same number. But everything behind it had changed. The place was called `b`, then it was gone, then it was called `b` again. This is the **ABA problem**, and it's so easy to miss because every single step is right.

With the counter, the head was `(b, 1)` and is now `(b, 4)`. The `compare_exchange` fails, and thread 1 tries again.

If the values were pointers and not numbers, a stack like this would sooner or later hand out the same memory twice. For an attacker, that's as good as a use after free.

## Practice

**1.** A function gives out numbers: it loads a counter, stores the value plus one, and returns the old value. Write a `History` for it with a model, and let the tool find the mistake.

:::solution
```cpp
#include <compare>
#include <print>

#include "braid/braid.hpp"
#include "braid/history.hpp"

struct Ideal {
    int value = 0;
    auto operator<=>(const Ideal&) const = default;
};

int main() {
    const braid::Result result = braid::explore([] {
        braid::atomic<int> counter{0};
        braid::History<Ideal> history;
        const auto next = [&] {
            history.call("next()", [&] {
                const int mine = counter.load();
                counter.store(mine + 1);
                return mine;
            }, [](Ideal& ideal) { return ideal.value++; });
        };
        braid::thread a(next), b(next);
        a.join();
        b.join();
        history.check();
    });
    std::println("{}", result.text());
}
```

```text
$ ./p5
run 2: no order of these calls makes sense:
    thread 2: next() = 0
    thread 1: next() = 0
  (p5.cpp:26)
  thread 1   p5.cpp:18            load #1 = 0
  thread 2   p5.cpp:18            load #1 = 0
  thread 2   p5.cpp:19            store #1 = 1
  thread 1   p5.cpp:19            store #1 = 1
  thread 0   p5.cpp:24            join #2
  thread 0   p5.cpp:25            join #3
  path 1.2.2.1.0.0
```

The model is one `int`. You don't have to think about what could go wrong. You only write down what's right.
:::

**2.** The counter in the head has 32 bits, so it starts again at 0 after about four billion changes. Is the stack broken then?

:::answer
In theory, yes. A thread would have to be interrupted between its `load` and its `compare_exchange`, while others change the head exactly 4,294,967,296 times, and the same place has to be on top. At 50 million changes per second, that's a pause of almost a minute and a half, hitting exactly one value. For most programs that's good enough, and it's worth a sentence in the documentation. With 16 bits, it would be a pause of a millisecond, and that happens all the time.
:::

**3.** `History` allows at most 20 calls. Why is that enough?

:::answer
The time for the check can double with each call, and so can the number of runs. But most mistakes with threads need only two or three threads and a handful of calls, because they come from one bad moment. A small program in all orders finds more than a large one in a few. If you want a longer one, use the random search from the next lesson.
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
add_braid_test(test_history)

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

:::solution braid/history.hpp
```cpp
// history.hpp - do the results of some calls make sense, if you do them one after the other?
#ifndef BRAID_HISTORY_HPP
#define BRAID_HISTORY_HPP

#include <concepts>
#include <cstdint>
#include <format>
#include <functional>
#include <optional>
#include <set>
#include <string>
#include <utility>
#include <vector>

#include "braid/run.hpp"

namespace braid {

// Model: something simple that does it right, such as a std::deque for a queue. It needs an operator<=>.
template <typename Model>
class History {
public:
    explicit History(Model start = {}) : start_(std::move(start)) {}

    // real() calls the thing that's tested. ideal(model) does the same with the model, and has to give the same result.
    // Or, if there's more than one good result: ideal(model, result) says if this one is good.
    template <typename Real, typename Ideal>
    auto call(std::string name, Real real, Ideal ideal) {
        Run& run = Run::current();
        const Clock before = run.mind().view.steps;
        auto result = real();
        const std::uint32_t step = run.tick();
        calls_.push_back({std::format("{} = {}", name, text_of(result)), run.me(), step, before,
                          [result, ideal](Model& model) {
                              if constexpr (std::invocable<Ideal, Model&, decltype(result)>) return ideal(model, result);
                              else return ideal(model) == result;
                          }});
        return result;
    }

    // At the end, when all threads have been joined: is there an order in which the model gives the same results?
    void check(Where where = Where::current()) const {
        if (calls_.size() > 20) Run::current().fail("a history of more than 20 calls", where);
        std::set<State> hopeless;
        if (fits({0, start_}, hopeless)) return;
        std::string text = "no order of these calls makes sense:";
        for (const Call& call : calls_) text += std::format("\n    thread {}: {}", call.thread, call.text);
        Run::current().fail(text + "\n ", where);
    }

private:
    struct Call {
        std::string text;
        std::uint32_t thread = 0;
        std::uint32_t step = 0;                              // of this thread, when the call was over
        Clock before;                                        // what the thread knew when it began
        std::function<bool(Model&)> same;                    // does it with a model, and compares the result
    };

    using State = std::pair<std::uint32_t, Model>;           // which calls are done, one bit each, and what the model looks like then

    bool fits(const State& state, std::set<State>& hopeless) const {
        const auto& [done, model] = state;
        if (done == (1u << calls_.size()) - 1) return true;
        if (hopeless.contains(state)) return false;          // we've come here on another way before
        for (std::size_t i = 0; i < calls_.size(); i++) {
            if ((done >> i & 1) != 0 || !can_be_next(calls_[i], done)) continue;
            Model copy = model;
            if (calls_[i].same(copy) && fits({done | 1u << i, std::move(copy)}, hopeless)) return true;
        }
        hopeless.insert(state);
        return false;
    }
    // A call that was over before this one began has to come first
    bool can_be_next(const Call& call, std::uint32_t done) const {
        for (std::size_t i = 0; i < calls_.size(); i++) {
            if ((done >> i & 1) == 0 && call.before.knows(calls_[i].thread, calls_[i].step)) return false;
        }
        return true;
    }

    template <typename T>
    static std::string text_of(const T& value) { return std::format("{}", value); }
    template <typename T>
    static std::string text_of(const std::optional<T>& value) { return value ? std::format("{}", *value) : "nothing"; }

    Model start_;
    std::vector<Call> calls_;
};

}  // namespace braid

#endif
```
:::

:::solution braid/world.hpp
```cpp
// world.hpp - the same code for the tests and for the real world
#ifndef BRAID_WORLD_HPP
#define BRAID_WORLD_HPP

#include <atomic>
#include <thread>
#include <utility>

#include "braid/braid.hpp"

namespace braid {

// template <typename World> class Queue { typename World::template atomic<int> head_; ... };
struct Braided {
    template <typename T> using atomic = braid::atomic<T>;
    template <typename T> using var = braid::var<T>;
    static void pause() { braid::pause(); }
    static void fence(std::memory_order order) { braid::fence(order); }
};

struct Real {
    template <typename T> using atomic = std::atomic<T>;
    template <typename T>
    class var {
    public:
        const T& get() const { return value_; }
        void set(T value) { value_ = std::move(value); }
        T take() { return std::move(value_); }

    private:
        T value_{};
    };
    static void pause() { std::this_thread::yield(); }
    static void fence(std::memory_order order) { std::atomic_thread_fence(order); }
};

}  // namespace braid

#endif
```
:::

:::solution examples/stack.hpp
```cpp
// stack.hpp - a stack without a lock, with a fixed number of places
#ifndef EXAMPLES_STACK_HPP
#define EXAMPLES_STACK_HPP

#include <array>
#include <atomic>
#include <cstdint>
#include <optional>

// Two lists: the stack itself, and the places that are free. A link holds the number of a place, and how often the
// head has been changed. Without that second part, a head could look the same although everything below it is new.
template <typename World, typename T, std::uint32_t Size>
class Stack {
public:
    Stack() {
        for (std::uint32_t i = 0; i < Size; i++) add(free_, i);
    }

    bool push(T value) {                                     // false: full
        const std::uint32_t place = remove(free_);
        if (place == none) return false;
        places_[place].value.set(value);
        add(top_, place);
        return true;
    }

    std::optional<T> pop() {                                 // nothing: empty
        const std::uint32_t place = remove(top_);
        if (place == none) return std::nullopt;
        const T value = places_[place].value.get();          // it's ours now, so nobody else looks at it
        add(free_, place);
        return value;
    }

private:
    using enum std::memory_order;
    static constexpr std::uint32_t none = UINT32_MAX;
    struct Head {
        std::uint32_t place = none;
        std::uint32_t changes = 0;
    };
    struct Place {
        typename World::template atomic<std::uint32_t> next{none};
        typename World::template var<T> value;
    };
    using List = typename World::template atomic<Head>;

    void add(List& list, std::uint32_t place) {
        Head head = list.load(relaxed);
        do {
            places_[place].next.store(head.place, relaxed);
        } while (!list.compare_exchange_weak(head, {place, head.changes + 1}, release, relaxed));
    }

    std::uint32_t remove(List& list) {
        Head head = list.load(acquire);
        while (head.place != none) {
            const std::uint32_t next = places_[head.place].next.load(relaxed);
            if (list.compare_exchange_weak(head, {next, head.changes + 1}, acquire, acquire)) break;
        }
        return head.place;
    }

    std::array<Place, Size> places_;
    List top_{};
    List free_{};
};

#endif
```
:::

:::solution tests/test_history.cpp
```cpp
// test_history.cpp - the history itself, and the stack
#include <compare>
#include <optional>
#include <vector>

#include "braid/history.hpp"
#include "braid/world.hpp"
#include "examples/stack.hpp"
#include "tests/expect.hpp"

using namespace braid;

namespace {

struct Ideal {                                               // a stack that's simple enough to be right
    std::vector<int> values;
    auto operator<=>(const Ideal&) const = default;

    // The tested one may also refuse if a place isn't free yet, because another thread still holds it
    bool push(int value, bool done) {
        if (!done) return true;
        if (values.size() == 2) return false;
        values.push_back(value);
        return true;
    }
    std::optional<int> pop() {
        if (values.empty()) return std::nullopt;
        const int value = values.back();
        values.pop_back();
        return value;
    }
};

// Calls with results that we make up
void test_history() {
    const auto check_two = [](bool one_after_the_other, std::optional<int> popped) {
        return explore([=] {
            History<Ideal> history;
            const auto push = [&](int value) {
                history.call("push", [] { return true; }, [=](Ideal& ideal, bool done) { return ideal.push(value, done); });
            };
            thread a([&] { push(1); });
            if (one_after_the_other) a.join();
            push(2);
            history.call("pop", [=] { return popped; }, [](Ideal& ideal) { return ideal.pop(); });
            if (!one_after_the_other) a.join();
            history.check();
        });
    };
    expect(check_two(true, 2).complete);
    expect(check_two(true, 1).failure.contains("no order of these calls"));
    expect(check_two(false, 2).complete);
    expect(check_two(false, 1).complete);                    // push(1) may have been in between
    expect(check_two(false, std::nullopt).failure.contains("pop = nothing"));
}

void test_stack() {
    const Result result = explore([] {
        Stack<Braided, int, 2> stack;
        History<Ideal> history;
        const auto push = [&](int value) {
            history.call(std::format("push({})", value), [&] { return stack.push(value); }, [=](Ideal& ideal, bool done) { return ideal.push(value, done); });
        };
        const auto pop = [&] {
            history.call("pop()", [&] { return stack.pop(); }, [](Ideal& ideal) { return ideal.pop(); });
        };
        push(1);
        thread a([&] { pop(); });
        thread b([&] { pop(); push(2); });
        thread c([&] { push(3); });
        a.join();
        b.join();
        c.join();
        pop();
        history.check();
    });
    if (!expect(result.complete && result.failure.empty())) std::println(stderr, "{}", result.text());
    std::println("stack: {}", result.text());
}

}  // namespace

int main() {
    test_history();
    test_stack();
    return result();
}
```
:::

## Self-check

> [!CHECK]
> - What does a thread do if its `compare_exchange` fails?
> - What does linearizable mean?
> - Why did a correct stack fail the first test?
> - What does the counter in the head protect against?

## Checkpoint

You can now say exactly what a structure for many threads promises, and let a machine search for the case that breaks it. One lesson is left. You write a queue that's fast enough for real use, and then you ship the tool.
