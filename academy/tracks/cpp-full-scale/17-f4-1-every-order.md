---
title: "F4.1: Every order"
group: "Level 4: Expert (emberbraid)"
summary: A million rounds with real threads find a bug twelve times. A small tool finds it in the second try - build a scheduler that runs a program with threads in every possible order.
decks: [cpp]
tags: [cpp, threads, testing, secure-coding]
---
## What you'll build

Two people want the last ticket. This program sells it, and it has a bug that you may have written yourself once:

```cpp
template <typename Counter>
bool buy(Counter& left) {
    if (left.load() == 0) return false;
    left.fetch_sub(1);
    return true;
}
```

emberbraid runs it in one order after the other, and finds the one that hurts:

```text
$ build/tickets
run 3: one ticket was sold twice (tickets.cpp:44)
  thread 1   tickets.cpp:16       load #1 = 1
  thread 2   tickets.cpp:16       load #1 = 1
  thread 2   tickets.cpp:17       change #1 from 1 to 0
  thread 1   tickets.cpp:17       change #1 from 0 to -1
  thread 0   tickets.cpp:42       join #2
  thread 0   tickets.cpp:43       join #3
  thread 0   tickets.cpp:44       load #1 = -1
  path 1.2.2.1.0.0.0
```

It doesn't only say **that** something is wrong. It shows what each thread did, in which line, and it gives you a path with which the same thing happens again, today, tomorrow, and on any computer.

## What you'll learn

- Why testing with threads and hope doesn't work
- What an order is, and how many of them there are
- To leave a function in the middle and come back to it
- To go through a tree of decisions without keeping all of it

Level 4 is about programs that have to be right even if everything happens at the worst moment. That's a question of security, too. "First check, then act" with a gap in between has let people spend the same money twice, and open files that they weren't allowed to see. It has a name: **race condition**.

## Break it: a million rounds

The usual test runs the program with real threads, very often, and hopes. `tickets stress` does that:

```text
$ build/tickets stress 1000000
1000000 rounds with real threads in 48.0 s: the ticket was sold twice 12 times
```

Twelve in a million, on one computer with four cores. On yours it may be zero or a thousand, and it changes with everything else that runs. So a test with a thousand rounds passes 99 times out of 100. You look into the one failure, run it again, and it passes.

A real scheduler isn't mean. It switches threads when a time slice is over or a core gets free, and hardly ever exactly between these two lines. But that gap is all we care about. So we need a scheduler of our own, one that **is** mean, and thorough.

## Step 1: what's an order?

Threads only notice each other through what they share. What a thread does with its own variables can't be seen by anyone, so it doesn't matter when it happens. All that counts is the order of the **steps** that others can see: here, the loads and changes of the counter.

```cpp
struct Op {
    Kind kind = Kind::load;
    std::uint32_t object = nothing;                          // every atomic and every thread has a number
    const bool* ready = nullptr;                             // if there is one: the step can only happen while this is true
    Where where;
};
```

Two threads with two steps each can be mixed in six ways:

```text
a a b b     fine
a b a b     sold twice
a b b a     sold twice
b a a b     sold twice
b a b a     sold twice
b b a a     fine
```

Four of the six are wrong. That looks like a bug you can't miss. But a real computer prefers the first and the last line so much that you see the other four once in 83,000 rounds.

## Step 2: threads that aren't threads

To try all orders, somebody has to decide after every step who takes the next one. With real threads, that's possible, but slow: each change of turns goes through the operating system. The first version of emberbraid did that, and it spent three quarters of its time there.

If only one thread runs at any time anyway, we don't need real ones. We need functions that can be left in the middle. In level 2, coroutines did that. They're no use here, because the code that we test isn't written as a coroutine. A **fiber** can stop any function: it has a stack of its own, and changing to another fiber means saving the registers of the processor and loading others.

```cpp
// fiber.hpp - a function with a stack of its own, which can be left in the middle and entered again
#ifndef BRAID_FIBER_HPP
#define BRAID_FIBER_HPP

#include <cstddef>
#include <functional>
#include <memory>

namespace braid {

// The threads of a test are fibers: they all live in one real thread, and only one of them runs at any time.
class Fiber {
public:
    Fiber();                                                 // the code that's running right now
    explicit Fiber(std::function<void()> body);              // begins at the first switch to it, and may never end
    ~Fiber();
    Fiber(const Fiber&) = delete;
    Fiber& operator=(const Fiber&) = delete;

    void switch_to(Fiber& other);                            // comes back when somebody switches to this one

private:
    struct Parts;
    static void begin();
    std::unique_ptr<Parts> parts_;
};

}  // namespace braid

#endif
```

POSIX has functions for that: `makecontext` prepares a stack, and `swapcontext` changes over. `fiber.cpp` adds three things that you only miss when they're missing:

- **A page that nobody may touch**, below each stack. If a test needs more than 256 KB, it crashes there, and doesn't write into its neighbor's memory.
- **The exceptions.** C++ remembers for each real thread which exceptions are on their way. All our fibers live in one real thread, so each of them has to take its own ones along.
- **A word to AddressSanitizer**, which otherwise thinks that the stack has gone mad.

With fibers, emberbraid manages about 150,000 runs per second.

## Step 3: my turn, your turn

`braid::atomic` has the same functions as `std::atomic`. Each of them calls `step` before it does anything:

```cpp
std::uint64_t Cell::load(const Where& where) {
    Run& run = Run::current();
    run.step({.kind = Kind::load, .object = object_, .where = where});
    if (run.telling()) run.tell(std::format(" = {}", text_(value_)));
    return value_;
}
```

`step` says what this thread is about to do, and gives the decision away. It comes back when it's this thread's turn:

```cpp
void Run::step(const Op& op) {
    if (stopping_) return stop();
    const std::uint32_t self = running_;
    Thread& thread = *threads_[self];
    thread.next = op;
    if (thread.parent != nothing) {
        switch_to(std::exchange(thread.parent, nothing));
    } else if (const std::uint32_t next = choose(); !stopping_ && next != self) {
        switch_to(next);
    }
    if (stopping_) return stop();
    if (telling_) {
        story += std::format("\n  thread {}   {:<20} {}", self, text_of(op.where), name_of(op.kind));
        if (op.object != nothing) story += std::format(" #{}", op.object);
    }
}
```

`choose` collects who could go on, and asks the tree. A thread that waits in `join` can only go on when the other one is done. That's what the pointer `ready` in an `Op` is for.

A new thread runs until just before its first step, and then its parent goes on. This way, at every decision we know the next step of **every** thread. In this lesson that only makes the story nicer. In F4.3 it's worth a lot.

## Step 4: the tree

Each decision is a fork in the road. All of them together are a tree, and each run goes from the root to one leaf. `Tree` only keeps the path of the current run, and for each decision, who has been tried there:

```cpp
bool Tree::next_run() {
    depth_ = 0;
    if (fixed_) return false;
    // Back to the last decision where something is left to try. Everything behind it begins anew.
    for (; !nodes_.empty(); nodes_.pop_back()) {
        Node& node = nodes_.back();
        const Set left = node.possible & ~node.tried;
        if (left == 0) continue;
        node.taken = static_cast<std::uint32_t>(std::countr_zero(left));
        node.tried |= only(node.taken);
        return true;
    }
    return false;
}
```

After a run, it goes back to the last fork where something is left, takes the next way, and forgets everything behind it. That's depth-first search. The memory it needs grows with the length of one run, and not with the number of runs.

It only works if the program does **the same thing** each time it gets the same answers. A program that looks at a clock, or uses real random numbers, breaks that. `thread()` notices if the possible threads are different from the last time, and says so.

## Step 5: out of here

When a check fails, the run is over, but three functions are still standing in the middle of something, with variables on their stacks. They need to be cleaned up. So each `step` throws a `Stop` when the run is over, and the fibers leave the normal way, through all their destructors.

`Stop` isn't a `std::exception`, so a `catch (const std::exception&)` in the tested code doesn't swallow it.

And the order matters. In the first version, the thread that had failed left first. It was the main one, and its stack held the counter that the other two still used. AddressSanitizer found it: `stack-use-after-return`. So now **the youngest leave first**, as with every scope in C++:

```cpp
// A thread uses variables of the one that has started it. So the younger ones have to be gone before we clean up.
void Run::others_leave() {
    for (std::uint32_t i = count_; i-- > running_ + 1;) {
        if (!threads_[i]->done) return switch_to(i);         // pass_on comes back to us when all of them are done
    }
}
```

## Step 6: how do you test a tester?

A tool that says "nothing found" is only worth something if it would have found it. So the most important test isn't a bug. It counts:

```cpp
// Threads with 3 and 2 steps can be mixed in 5! / (3! * 2!) = 10 ways
void test_number_of_orders() {
    std::set<std::string> seen;
    const Result result = every([&] {
        atomic<int> dummy{0};
        std::string order;
        thread a([&] { for (int i = 0; i < 3; i++) dummy.load(), order += 'a'; });
        thread b([&] { for (int i = 0; i < 2; i++) dummy.load(), order += 'b'; });
        a.join();
        b.join();
        seen.insert(order);
    });
    expect(result.complete && result.failure.empty());
    expect(seen.size() == 10);
}
```

Three steps and two steps can be mixed in 5! / (3! · 2!) = 10 ways. The test collects the orders that really happened. If it were nine, we'd have a tool that lies.

## Practice

**1.** How many orders are there for three threads with two steps each? And for four threads with three steps?

:::answer
6! / (2! · 2! · 2!) = 90, and 12! / (3!)⁴ = 369,600. At 150,000 per second, that's two or three seconds. Five threads with four steps have 305 billion, which would take over three weeks. The number explodes, and F4.3 is about that.
:::

**2.** Repair `buy`, so that the ticket is only sold once. Only one step may both look and change.

:::hint
`compare_exchange_strong(seen, seen - 1)` only changes the counter if it's still what you've seen.
:::

:::solution
```cpp
#include <print>

#include "braid/braid.hpp"

int main() {
    const braid::Result result = braid::explore([] {
        braid::atomic<int> left{1};
        const auto buy = [&] {
            int seen = left.load();
            while (seen > 0) {
                if (left.compare_exchange_strong(seen, seen - 1)) return;      // or `seen` is now what somebody else has left
            }
        };
        braid::thread a(buy), b(buy);
        a.join();
        b.join();
        braid::check(left.load() == 0, "one ticket was sold twice");
    });
    std::println("{}", result.text());
}
```

```text
$ ./p1
9 runs, nothing found. These were all orders.
```

A tempting short version is `if (left.fetch_sub(1) > 0)`. It never sells twice, but the counter goes below zero. For the next one who only looks at `left == 0`, there are tickets again.
:::

**3.** Take the path from the first output and give it to `explore` as `{.path = "..."}`. What do you get after you've repaired `buy`?

:::answer
With the old `buy`, the same story, in one run. With the new one, the program makes different steps, so the path doesn't fit any more. `explore` then says that the path ends too early or that the program did something else, or the run just passes. A path belongs to one version of a program. For a bug report, write down both.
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

add_library(braid STATIC braid/braid.cpp braid/cell.cpp braid/fiber.cpp braid/op.cpp braid/run.cpp braid/tree.cpp)
target_include_directories(braid PUBLIC ${CMAKE_SOURCE_DIR})
target_link_libraries(braid PUBLIC flags)

enable_testing()
function(add_braid_test name)
  add_executable(${name} tests/${name}.cpp)
  target_link_libraries(${name} PRIVATE braid flags Threads::Threads)
  add_test(NAME ${name} COMMAND ${name})
endfunction()
add_braid_test(test_orders)

function(add_example name)
  add_executable(${name} examples/${name}.cpp)
  target_link_libraries(${name} PRIVATE braid flags Threads::Threads)
endfunction()
add_example(tickets)
```
:::

:::solution .gitignore
```text
build*/
```
:::

:::solution braid/atomic.hpp
```cpp
// atomic.hpp - braid::atomic, with the names of std::atomic
#ifndef BRAID_ATOMIC_HPP
#define BRAID_ATOMIC_HPP

#include <concepts>
#include <cstdint>
#include <cstring>
#include <format>
#include <string>
#include <type_traits>

#include "braid/cell.hpp"

namespace braid {

template <typename T>
class atomic {
    static_assert(std::is_trivially_copyable_v<T> && sizeof(T) <= 8);

public:
    explicit atomic(T value = {}) : cell_(bits(value), text) {}
    atomic(const atomic&) = delete;
    atomic& operator=(const atomic&) = delete;

    T load(Where where = Where::current()) const { return value(cell_.load(where)); }
    void store(T to, Where where = Where::current()) { cell_.store(bits(to), where); }
    T exchange(T to, Where where = Where::current()) {
        return value(cell_.change([&](std::uint64_t) { return bits(to); }, where));
    }
    T fetch_add(T more, Where where = Where::current()) requires std::integral<T> {
        return value(cell_.change([&](std::uint64_t old) { return bits(static_cast<T>(value(old) + more)); }, where));
    }
    T fetch_sub(T less, Where where = Where::current()) requires std::integral<T> {
        return value(cell_.change([&](std::uint64_t old) { return bits(static_cast<T>(value(old) - less)); }, where));
    }
    bool compare_exchange_strong(T& expected, T desired, Where where = Where::current()) {
        std::uint64_t old = bits(expected);
        const bool done = cell_.compare_exchange(old, bits(desired), where);
        expected = value(old);
        return done;
    }

private:
    // A cell holds 64 bits, whatever T is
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

}  // namespace braid

#endif
```
:::

:::solution braid/braid.hpp and braid/braid.cpp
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

```cpp
// braid.cpp
#include "braid/braid.hpp"

#include <format>

namespace braid {

namespace {

// A loop without an end makes thousands of lines, and only the first and the last ones are of use
std::string shortened(const std::string& story) {
    constexpr std::size_t keep = 3'000;
    if (story.size() <= 2 * keep) return story;
    const std::size_t end = story.find('\n', keep), begin = story.rfind('\n', story.size() - keep);
    return story.substr(0, end) + "\n  ..." + story.substr(begin);
}

}  // namespace

Result explore(const std::function<void()>& program, const Options& options) {
    Tree tree;
    if (!options.path.empty()) tree.follow(options.path);
    Result result;
    Run run(tree);
    do {
        run.execute(program, !options.path.empty());
        result.runs++;
        if (!run.failure.empty() || !options.path.empty()) {
            result.failure = run.failure;
            result.path = tree.path();
            result.story = shortened(run.story);
            if (options.path.empty() && !result.path.empty()) {   // once more, and this time with notes
                Options again;
                again.path = result.path;
                const Result second = explore(program, again);
                result.story = second.story;
                if (second.failure != result.failure) result.failure += std::format(", but in the same order once more: {}", second.failure);
            }
            return result;
        }
        if (result.runs >= options.runs) return result;
    } while (tree.next_run());
    result.complete = true;
    return result;
}

std::string Result::text() const {
    if (!failure.empty()) return std::format("run {}: {}{}\n  path {}", runs, failure, story, path);
    std::string text = std::format("{} runs, nothing found", runs);
    return text + (complete ? ". These were all orders." : ". There are more orders.");
}

}  // namespace braid
```
:::

:::solution braid/cell.hpp and braid/cell.cpp
```cpp
// cell.hpp - the value of an atomic. Everything that a thread does with it is one step.
#ifndef BRAID_CELL_HPP
#define BRAID_CELL_HPP

#include <cstdint>
#include <functional>
#include <string>

#include "braid/op.hpp"

namespace braid {

class Cell {
public:
    using Text = std::string (*)(std::uint64_t);             // the cell only knows bits. This one knows what they mean.
    Cell(std::uint64_t value, Text text);

    std::uint64_t load(const Where& where);
    void store(std::uint64_t value, const Where& where);
    std::uint64_t change(const std::function<std::uint64_t(std::uint64_t)>& to, const Where& where);
    bool compare_exchange(std::uint64_t& expected, std::uint64_t desired, const Where& where);

private:
    std::uint32_t object_;
    Text text_;
    std::uint64_t value_;
};

}  // namespace braid

#endif
```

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
    value_ = value;
    if (run.telling()) run.tell(std::format(" = {}", text_(value)));
}

std::uint64_t Cell::change(const std::function<std::uint64_t(std::uint64_t)>& to, const Where& where) {
    Run& run = Run::current();
    run.step({.kind = Kind::change, .object = object_, .where = where});
    const std::uint64_t old = value_;
    value_ = to(old);
    if (run.telling()) run.tell(std::format(" from {} to {}", text_(old), text_(value_)));
    return old;
}

bool Cell::compare_exchange(std::uint64_t& expected, std::uint64_t desired, const Where& where) {
    Run& run = Run::current();
    run.step({.kind = Kind::change, .object = object_, .where = where});
    const std::uint64_t old = value_;
    if (old == expected) value_ = desired;
    if (run.telling()) run.tell(old == expected ? std::format(" from {} to {}", text_(old), text_(value_)) : std::format(" fails, because it's {} and not {}", text_(old), text_(expected)));
    return old == std::exchange(expected, old);
}

}  // namespace braid
```
:::

:::solution braid/fiber.hpp and braid/fiber.cpp
```cpp
// fiber.hpp - a function with a stack of its own, which can be left in the middle and entered again
#ifndef BRAID_FIBER_HPP
#define BRAID_FIBER_HPP

#include <cstddef>
#include <functional>
#include <memory>

namespace braid {

// The threads of a test are fibers: they all live in one real thread, and only one of them runs at any time.
class Fiber {
public:
    Fiber();                                                 // the code that's running right now
    explicit Fiber(std::function<void()> body);              // begins at the first switch to it, and may never end
    ~Fiber();
    Fiber(const Fiber&) = delete;
    Fiber& operator=(const Fiber&) = delete;

    void switch_to(Fiber& other);                            // comes back when somebody switches to this one

private:
    struct Parts;
    static void begin();
    std::unique_ptr<Parts> parts_;
};

}  // namespace braid

#endif
```

```cpp
// fiber.cpp - with the functions of POSIX that save and load the registers of the processor
#ifdef __APPLE__
#define _XOPEN_SOURCE 700                                    // or macOS hides them
#define _DARWIN_C_SOURCE
#endif

#include "braid/fiber.hpp"

#include <sys/mman.h>
#include <ucontext.h>
#include <unistd.h>

#include <cstdlib>
#include <new>
#include <utility>

#if defined(__SANITIZE_ADDRESS__)
#define BRAID_ASAN 1
#elif defined(__has_feature)
#if __has_feature(address_sanitizer)
#define BRAID_ASAN 1
#endif
#endif
#ifdef BRAID_ASAN
#include <sanitizer/common_interface_defs.h>
#endif

// The C++ runtime has this function everywhere, but not every library shows it in a header
namespace __cxxabiv1 {
struct __cxa_eh_globals;
extern "C" __cxa_eh_globals* __cxa_get_globals() noexcept;
}

namespace braid {

namespace {

// Memory with a page below it that nobody may touch. A stack that grows too large then crashes, and doesn't destroy its neighbor.
class Stack {
public:
    Stack() : page_(static_cast<std::size_t>(sysconf(_SC_PAGESIZE))), size_(256 * 1024 + page_) {
        memory_ = mmap(nullptr, size_, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
        if (memory_ == MAP_FAILED) throw std::bad_alloc();
        mprotect(memory_, page_, PROT_NONE);
    }
    ~Stack() { munmap(memory_, size_); }
    Stack(const Stack&) = delete;
    Stack& operator=(const Stack&) = delete;
    char* begin() const { return static_cast<char*>(memory_) + page_; }
    std::size_t size() const { return size_ - page_; }

private:
    std::size_t page_;
    std::size_t size_;
    void* memory_ = nullptr;
};

// What the C++ runtime knows about exceptions in flight. It's kept per real thread, so each fiber has to bring its own.
struct Exceptions {
    void* caught = nullptr;
    unsigned int uncaught = 0;
};

}  // namespace

struct Fiber::Parts {
    ucontext_t context{};
    std::unique_ptr<Stack> stack;                            // the first fiber uses the normal one
    std::function<void()> body;
    Exceptions exceptions;
    const void* bottom = nullptr;                            // for AddressSanitizer, which wants to know where our stacks are
    std::size_t size = 0;
};

namespace {
thread_local Fiber* starting = nullptr;
thread_local void* came_from = nullptr;                      // the Parts that we've just left
}

Fiber::Fiber() : parts_(std::make_unique<Parts>()) {}

Fiber::Fiber(std::function<void()> body) : Fiber() {
    parts_->stack = std::make_unique<Stack>();
    parts_->bottom = parts_->stack->begin();
    parts_->size = parts_->stack->size();
    parts_->body = std::move(body);
    getcontext(&parts_->context);
    parts_->context.uc_stack.ss_sp = parts_->stack->begin();
    parts_->context.uc_stack.ss_size = parts_->stack->size();
    parts_->context.uc_link = nullptr;
    makecontext(&parts_->context, &Fiber::begin, 0);
}

Fiber::~Fiber() = default;

void Fiber::begin() {
    Fiber* const self = starting;
#ifdef BRAID_ASAN
    Parts& before = *static_cast<Parts*>(came_from);
    __sanitizer_finish_switch_fiber(nullptr, &before.bottom, &before.size);
#endif
    self->parts_->body();
    std::abort();                                            // there's nothing to go back to
}

void Fiber::switch_to(Fiber& other) {
    auto& exceptions = *reinterpret_cast<Exceptions*>(__cxxabiv1::__cxa_get_globals());
    parts_->exceptions = std::exchange(exceptions, other.parts_->exceptions);
    starting = &other;
    came_from = parts_.get();
#ifdef BRAID_ASAN
    void* fake = nullptr;
    __sanitizer_start_switch_fiber(&fake, other.parts_->bottom, other.parts_->size);
#endif
    swapcontext(&parts_->context, &other.parts_->context);
#ifdef BRAID_ASAN
    Parts& before = *static_cast<Parts*>(came_from);
    __sanitizer_finish_switch_fiber(fake, &before.bottom, &before.size);
#endif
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
};
std::string_view name_of(Kind kind);

inline constexpr std::uint32_t nothing = UINT32_MAX;

struct Op {
    Kind kind = Kind::load;
    std::uint32_t object = nothing;                          // every atomic and every thread has a number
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
    void tell(const std::string& what);                      // adds to the last line of the story
    bool telling() const { return telling_; }
    void fail(const std::string& what, const Where& where, bool can_throw = true);
    bool stopping() const { return stopping_; }

    std::uint32_t start(std::function<void()> work);         // a new thread, and its number
    void wait_for(std::uint32_t thread, const Where& where);
    void abandoned(const Where& where);                      // nobody has waited for a thread
    std::uint32_t me() const { return running_; }

private:
    struct Thread {
        std::unique_ptr<Fiber> fiber;                        // is used again in the next run
        std::function<void()> work;
        Op next;
        std::uint32_t object = 0;                            // stands for this thread in `join` and `end`
        std::uint32_t parent = nothing;                      // has to go on when we've reached our first step
        bool done = true;
    };

    void work(std::uint32_t number);
    void switch_to(std::uint32_t thread);                    // comes back when it's our turn again
    std::uint32_t choose();                                  // who's next? `nothing`: the run is over.
    void pass_on();                                          // gives the turn away for good
    bool ready(const Thread& thread) const;
    void stop();                                             // throws Stop, if that's possible here
    void others_leave();                                     // before we do. They may still use what's ours.

    Tree& tree_;
    std::vector<std::unique_ptr<Thread>> threads_;
    std::uint32_t count_ = 0;                                // threads of this run
    std::uint32_t running_ = 0;
    std::uint32_t objects_ = 0;
    std::uint32_t steps_ = 0;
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
    if (number == 0) {
        thread.parent = nothing;
        running_ = 0;
        outside_.switch_to(*thread.fiber);
        return 0;
    }
    // The new thread runs until just before its first step. Nobody can see what it does until then.
    const std::uint32_t parent = running_;
    thread.parent = parent;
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

bool Run::ready(const Thread& thread) const {
    if (thread.done) return false;
    return thread.next.ready == nullptr || *thread.next.ready;
}

std::uint32_t Run::choose() {
    Set possible = 0;
    bool all_done = true;
    for (std::uint32_t i = 0; i < count_; i++) {
        if (ready(*threads_[i])) possible |= only(i);
        all_done = all_done && threads_[i]->done;
    }
    if (all_done) return nothing;
    if (++steps_ > max_steps) {
        fail("this run doesn't end", threads_[running_]->next.where, false);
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
    if (stopping_) return stop();
    const std::uint32_t self = running_;
    Thread& thread = *threads_[self];
    thread.next = op;
    if (thread.parent != nothing) {
        switch_to(std::exchange(thread.parent, nothing));
    } else if (const std::uint32_t next = choose(); !stopping_ && next != self) {
        switch_to(next);
    }
    if (stopping_) return stop();
    if (telling_) {
        story += std::format("\n  thread {}   {:<20} {}", self, text_of(op.where), name_of(op.kind));
        if (op.object != nothing) story += std::format(" #{}", op.object);
    }
}

void Run::stop() {
    others_leave();
    if (std::uncaught_exceptions() > 0) return;              // it's already on its way out
    throw Stop{};
}

void Run::tell(const std::string& what) {
    if (telling_ && !stopping_) story += what;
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
    if (thread == nothing) return stop();
    step({.kind = Kind::join, .object = threads_[thread]->object, .ready = &threads_[thread]->done, .where = where});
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
    bool next_run();                                         // false: everything has been tried

    std::string path() const;                                // the decisions of this run
    void follow(std::string_view path);                      // from now on, repeat only this one. Throws std::invalid_argument.

private:
    struct Node {                                            // a decision
        std::uint32_t taken = 0;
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

bool Tree::next_run() {
    depth_ = 0;
    if (fixed_) return false;
    // Back to the last decision where something is left to try. Everything behind it begins anew.
    for (; !nodes_.empty(); nodes_.pop_back()) {
        Node& node = nodes_.back();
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

:::solution examples/tickets.cpp
```cpp
// tickets.cpp - two people want the last ticket
#include <atomic>
#include <chrono>
#include <print>
#include <string>
#include <string_view>
#include <thread>

#include "braid/braid.hpp"

namespace {

// Written for std::atomic<int> and for braid::atomic<int>
template <typename Counter>
bool buy(Counter& left) {
    if (left.load() == 0) return false;
    left.fetch_sub(1);
    return true;
}

// The usual way: do it very often, and hope
void stress(int rounds) {
    const auto start = std::chrono::steady_clock::now();
    int bad = 0;
    for (int i = 0; i < rounds; i++) {
        std::atomic<int> left{1};
        std::thread a([&] { buy(left); });
        std::thread b([&] { buy(left); });
        a.join();
        b.join();
        if (left.load() < 0) bad++;
    }
    const std::chrono::duration<double> time = std::chrono::steady_clock::now() - start;
    std::println("{} rounds with real threads in {:.1f} s: the ticket was sold twice {} times", rounds, time.count(), bad);
}

void every_order() {
    const braid::Result result = braid::explore([] {
        braid::atomic<int> left{1};
        braid::thread a([&] { buy(left); });
        braid::thread b([&] { buy(left); });
        a.join();
        b.join();
        braid::check(left.load() == 0, "one ticket was sold twice");
    });
    std::println("{}", result.text());
}

}  // namespace

int main(int argc, char** argv) {
    if (argc == 3 && std::string_view(argv[1]) == "stress") stress(std::stoi(argv[2]));
    else every_order();
}
```
:::

:::solution tests/expect.hpp
```cpp
// expect.hpp - a test that fails says where, and the others go on
#ifndef TESTS_EXPECT_HPP
#define TESTS_EXPECT_HPP

#include <print>
#include <source_location>

inline int failures = 0;

inline bool expect(bool ok, std::source_location where = std::source_location::current()) {
    if (ok) return true;
    failures++;
    std::println(stderr, "{}:{}: failed", where.file_name(), where.line());
    return false;
}

inline int result() {
    if (failures == 0) std::println("all tests passed");
    return failures == 0 ? 0 : 1;
}

#endif
```
:::

:::solution tests/test_orders.cpp
```cpp
// test_orders.cpp - does explore() really try all orders, and does it notice what goes wrong?
#include <deque>
#include <functional>
#include <set>
#include <stdexcept>
#include <string>

#include "braid/braid.hpp"
#include "tests/expect.hpp"

using namespace braid;

namespace {

Result every(const std::function<void()>& program) { return explore(program); }

void test_counter() {
    const auto program = [] {
        atomic<int> counter{0};
        const auto count = [&] { counter.store(counter.load() + 1); };
        thread a(count), b(count);
        a.join();
        b.join();
        check(counter.load() == 2, "a count got lost");
    };
    const Result result = every(program);
    expect(result.failure.starts_with("a count got lost"));
    expect(!result.complete);
    expect(result.story.contains("load #1 = 0"));
    // The same path gives the same failure
    const Result again = explore(program, {.path = result.path});
    expect(again.runs == 1 && again.failure == result.failure && again.story == result.story);
}

// Threads with 3 and 2 steps can be mixed in 5! / (3! * 2!) = 10 ways
void test_number_of_orders() {
    std::set<std::string> seen;
    const Result result = every([&] {
        atomic<int> dummy{0};
        std::string order;
        thread a([&] { for (int i = 0; i < 3; i++) dummy.load(), order += 'a'; });
        thread b([&] { for (int i = 0; i < 2; i++) dummy.load(), order += 'b'; });
        a.join();
        b.join();
        seen.insert(order);
    });
    expect(result.complete && result.failure.empty());
    expect(seen.size() == 10);
}

void test_operations() {
    const Result result = every([] {
        atomic<int> x{5};
        check(x.exchange(7) == 5 && x.fetch_add(3) == 7 && x.fetch_sub(20) == 10 && x.load() == -10);
        int old = 1;
        check(!x.compare_exchange_strong(old, 2) && old == -10);
        check(x.compare_exchange_strong(old, 2) && x.load() == 2);
        atomic<bool> flag;
        check(!flag.load());
        flag.store(true);
        check(flag.load());
    });
    expect(result.complete && result.failure.empty() && result.runs == 1);
}

void test_what_goes_wrong() {
    expect(every([] { throw std::runtime_error("oh no"); }).failure.contains("oh no"));
    expect(every([] { thread a([] { throw 42; }); a.join(); }).failure.contains("an exception has left thread 1"));
    expect(every([] { thread a([] {}); }).failure.contains("destroyed before join()"));
    expect(every([] { atomic<int> x; while (x.load() == 0) {} }).failure.contains("doesn't end"));
    expect(every([] { std::deque<thread> all; for (int i = 0; i < 8; i++) all.emplace_back([] {}); }).failure.contains("more than 8 threads"));

    int runs = 0;                                            // a program that remembers something isn't the same each time
    const Result result = every([&] {
        atomic<int> x;
        thread a([&] { x.store(1); });
        if (runs++ == 0) x.load();
        a.join();
    });
    expect(result.failure.contains("something else than in the run before"));
}

void test_paths() {
    const auto program = [] {
        atomic<int> x;
        thread a([&] { x.store(1); });
        a.join();
    };
    for (const char* bad : {"1", "x", "1.", ".1", "7.0", "1.0.0.0.0.0x", "99999999999999"}) {
        bool refused = false;
        try {
            refused = !explore(program, {.path = bad}).failure.empty();
        } catch (const std::invalid_argument&) {
            refused = true;
        }
        if (!expect(refused)) std::println(stderr, "  path {}", bad);
    }
    bool refused = false;
    try {
        atomic<int> outside;
    } catch (const std::logic_error&) {
        refused = true;
    }
    expect(refused);
}

}  // namespace

int main() {
    test_counter();
    test_number_of_orders();
    test_operations();
    test_what_goes_wrong();
    test_paths();
    return result();
}
```
:::

```bash
CXX=g++-14 cmake -B build && cmake --build build
ctest --test-dir build
```

On a Mac, it takes Apple's Clang from Xcode 16 or newer. macOS calls `makecontext` outdated, and warns about it, but still has it. We haven't tried it on one.

## Self-check

> [!CHECK]
> - Why does the bug show up so rarely with real threads?
> - Which parts of a program don't count as a step?
> - Why does the tested program have to do the same thing each time?
> - Why do the youngest threads leave first?

## Checkpoint

You have a scheduler that forgets nothing. It knows atomics and `join`, and nothing else. Real programs wait for each other, with mutexes and condition variables. Next, they get stuck, and we say where.
