---
title: "F4.3: Fewer orders"
group: "Level 4: Expert (emberbraid)"
summary: Most orders only repeat what another one has shown - use vector clocks to leave them out, watch the clever search miss a deadlock, and let the simple one be the judge.
decks: [cpp]
tags: [cpp, threads, algorithms, testing, secure-coding]
---
## What you'll build

A search that sees everything and does much less. Some threads change a counter a few times, either all of them the same one, or each its own:

```text
$ build/count
                                                  every order              reduced
2 threads, 2 changes, one counter                  10 (0.00 s)           6 (0.00 s)
2 threads, 2 changes, own counters                 10 (0.00 s)           1 (0.00 s)
2 threads, 5 changes, one counter                 462 (0.00 s)         252 (0.00 s)
2 threads, 5 changes, own counters                462 (0.00 s)           1 (0.00 s)
3 threads, 3 changes, one counter                5775 (0.02 s)        1680 (0.01 s)
3 threads, 3 changes, own counters               5775 (0.02 s)           1 (0.00 s)
4 threads, 3 changes, one counter   more than 2000000 (10.11 s)      369600 (2.12 s)
4 threads, 3 changes, own counters  more than 2000000 (9.95 s)           1 (0.00 s)
```

Own counters: **one** run, where the full search gives up after two million. In the row above it, the short way needs 369,600 runs. That's exactly 12! / (3!)⁴, the number of ways to mix twelve steps that all matter. It can't be done with fewer.

The full search needs 10 runs for two threads with two changes, and not the 6 from F4.1. It also tries out when the main thread gets to its `join`, and that makes no difference to anybody.

## What you'll learn

- When two orders are the same
- Vector clocks: who could have known what
- To find out, after a run, which other one is worth a try
- To check a clever search with a stupid one

## Step 1: when does the order matter?

Thread 1 changes `a`, thread 2 changes `b`. Whether 1 or 2 comes first, nobody can tell afterwards. If you swap two neighbors like these, you get another order and the same result.

So we call two steps **dependent** if swapping them can make a difference:

```cpp
bool dependent(const Op& a, const Op& b) {
    if (a.kind == Kind::pause || b.kind == Kind::pause) return writes(a.kind) || writes(b.kind);
    if (a.kind == Kind::wait && touches_mutex(b, a.other)) return true;
    if (b.kind == Kind::wait && touches_mutex(a, b.other)) return true;
    if (a.object != b.object) return false;
    return !(a.kind == Kind::load && b.kind == Kind::load);
}
```

Two loads of the same atomic can be swapped, and a load and a store can't. The rest is about mutexes, waiting, and `pause`, which cares about every change.

Now orders fall into groups. Within a group, you get from one to the other by swapping independent neighbors, and all of them have the same result. **One run per group is enough.** The rest of this lesson is about finding one of each, without looking at the others.

This function is the foundation. If it says "independent" where that's wrong, we leave out bugs, and nobody notices. If it says "dependent" too often, we're only slow. In doubt, say `true`.

## Step 2: who knew what

After a run, we have a list of steps. Step 7 came after step 3. **Did it have to?** Only if there's a chain from 3 to 7: the same thread, or dependent steps, one after the other. If there's no chain, the two could have come in the other order as well.

Each thread gets a list of eight numbers: how many steps of each thread are behind it in such a chain. That's a **vector clock**:

```cpp
// For each thread, how many of its steps have already happened from here. This is called a vector clock.
struct Clock {
    std::array<std::uint32_t, max_threads> steps{};

    void join(const Clock& other) {
        for (std::uint32_t i = 0; i < max_threads; i++) steps[i] = std::max(steps[i], other.steps[i]);
    }
    bool knows(std::uint32_t thread, std::uint32_t step) const { return steps[thread] >= step; }
};
```

When a step happens, it looks at the earlier dependent ones, and takes over what they knew. "Does 7 know about 3?" is then one comparison.

You'll meet these clocks again. They're how ThreadSanitizer finds data races, and how databases on several servers notice that two people have changed the same thing.

## Step 3: turning races around

Two dependent steps of different threads, and no chain between them except the direct one: that's a **race**. It came out this way, and it could have come out the other way, so we want to see that, too:

```cpp
void Tree::done(std::uint32_t thread, const Op& op) {
    if (search_ != Search::reduced || fixed_) return;
    Clock clock = clocks_[thread];
    Clock forced;                                            // steps that could never come after ours
    std::vector<std::size_t> races;
    for (std::size_t i = events_.size(); i-- > 0;) {
        const Event& event = events_[i];
        if (clock.knows(event.thread, event.step) || !dependent(event.op, op)) continue;
        if (!can_meet(event.op, op)) {                       // after an unlock, we still want to see the lock before it
            forced.join(event.clock);
            continue;
        }
        // Nothing between the two makes this order necessary. So the other order has to be tried as well.
        if (last_ >= known_) races.push_back(i);
        clock.join(event.clock);
    }
    clock.join(forced);
    clock.steps[thread]++;
    for (const std::size_t race : races) want(race, thread, clock);
    clocks_[thread] = clock;
    events_.push_back({thread, clock.steps[thread], last_, op, clock});
}
```

It goes backwards. The first dependent step that we don't know about yet is a race. After that, we know everything that it knew, and older steps are often covered.

For each race, `want` goes back to the decision before the first of the two, and notes a thread that has to go first there. The simple search tried everybody at each fork. This one starts with one thread per fork, and adds others **only if a race asks for them**. That's why own counters take one run: no races, no wishes.

This method is called dynamic partial order reduction, or DPOR. It was published in 2005, and the version here, with "source sets", in 2014.

There's a second trick, the **sleep set**. At a fork, all runs with thread 1 first are done. Now thread 2 goes first. As long as nothing dependent happens, thread 1's step would only lead to a group that we've already seen. So thread 1 sleeps, until a step comes that has something to do with its own. If everybody who could go on is asleep, we stop the run early.

## Break it: "these were all orders"

At first, the loop in `done` was shorter. It looked harmless:

```cpp
// Nothing between the two makes this order necessary. So the other order has to be tried as well.
if (last_ >= known_ && can_meet(event.op, op)) races.push_back(i);
clock.join(event.clock);
```

`can_meet` is there because some races can't be turned around. An `unlock` can't come after the `lock` that waited for it. So there's nothing to try. The rest seems the same. Here's the bank from the last lesson:

```text
$ build/bank
careless: 1 runs, nothing found. These were all orders.
in order: 1 runs, nothing found. These were all orders.
```

One run, and the deadlock is gone. **"These were all orders."** That's the worst thing that a test tool can say: something wrong, with full confidence.

What happened? In the first run, thread 1 locks and unlocks, and then thread 2 locks. Going backwards, thread 2 first meets the `unlock`. No race, fine. But then it takes over the clock of the `unlock`, and that knows about the `lock` before it. So the race between the two **locks** counts as "already known", and nobody asks for the other order.

The correct version doesn't stop at steps that can't be turned around. It keeps looking behind them, and adds what they knew at the end, in `forced`.

## Step 4: the judge

Would you have seen that by reading it? We didn't. The bank noticed, because we knew the answer. But for how many programs do you know the answer?

There's somebody who knows it for every small program: the search from F4.1. It's too simple to be wrong in the same way. So `test_search` makes up random programs, with atomics, locks, condition variables and pauses, runs both searches, and compares **the sets of all results**:

```text
$ build/test_search
150 programs: 101 the same, 41 get stuck in both, 8 too long to compare
runs: 322841 in every order, 1923 with the short way
all tests passed
```

The same results, with 170 times fewer runs. And this is what the short version of the loop does:

```text
$ build/test_search
test_search.cpp:118: failed
  program 67: 10 ends and not 12
test_search.cpp:118: failed
  program 145: 1 ends and not 7
```

Program 145 has seven different results, and the broken search saw one of them.

We had the same idea in every level: the slow automaton in cindersift, the careful interpreter in cinderbox. **Write the simple version first, and keep it forever.** It's never the one you ship, but it's the one you believe.

We've compared 500 more programs with other seeds, without a difference. That's not a proof. The proof is in the paper, and it's about the algorithm, not about what we typed.

## Practice

**1.** Somebody finds that `dependent` returns `true` for two loads. Is that a bug? What changes?

:::answer
No result gets lost, it's only slower. Two threads that each read the same atomic three times then take 20 runs and not one. Try it: change the last line, and look at `build/count` with loads.
:::

**2.** Two threads do `counter.fetch_add(1)`. The sum is the same, whoever comes first. Why does `dependent` still say `true`?

:::hint
What does `fetch_add` return?
:::

:::answer
The old value, and that depends on who was first. A program that draws numbers this way, like the machine at the baker's, gives number 1 to one thread and number 2 to the other. The tool can't see if the program looks at the result, so it has to expect that. If you knew that nobody does, a separate step `add`, which returns nothing, could be independent of itself. Then four threads with one counter would take one run.
:::

**3.** Which programs can't be helped by any of this?

:::answer
Those where every step depends on every other, like eight threads that all change one counter. Each order is really different there, or at least we can't know that it isn't. For programs like that, you need smaller tests, or a search that doesn't want to see everything. That's in F4.6.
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
add_braid_test(test_search)

function(add_example name)
  add_executable(${name} examples/${name}.cpp)
  target_link_libraries(${name} PRIVATE braid flags Threads::Threads)
endfunction()
add_example(tickets)
add_example(bank)
add_example(count)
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
#include "braid/tree.hpp"
#include "braid/wait.hpp"

namespace braid {

struct Options {
    Search search = Search::reduced;
    std::uint64_t runs = 1'000'000;                          // at most
    std::string path = {};                                   // only repeat this one run
};

struct Result {
    std::uint64_t runs = 0;
    std::uint64_t repeated = 0;                              // stopped early, because they were like others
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
    Tree tree(options.search);
    if (!options.path.empty()) tree.follow(options.path);
    Result result;
    Run run(tree);
    do {
        run.execute(program, !options.path.empty());
        result.runs++;
        if (run.repeated) result.repeated++;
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
    if (repeated > 0) text += std::format(" ({} of them stopped early)", repeated);
    return text + (complete ? ". These were all orders." : ". There are more orders.");
}

}  // namespace braid
```
:::

:::solution braid/clock.hpp
```cpp
// clock.hpp - who knows about what
#ifndef BRAID_CLOCK_HPP
#define BRAID_CLOCK_HPP

#include <algorithm>
#include <array>
#include <cstdint>

#include "braid/op.hpp"

namespace braid {

// For each thread, how many of its steps have already happened from here. This is called a vector clock.
struct Clock {
    std::array<std::uint32_t, max_threads> steps{};

    void join(const Clock& other) {
        for (std::uint32_t i = 0; i < max_threads; i++) steps[i] = std::max(steps[i], other.steps[i]);
    }
    bool knows(std::uint32_t thread, std::uint32_t step) const { return steps[thread] >= step; }
};

}  // namespace braid

#endif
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
    if (op.kind == Kind::pause) thread.changes = changes_ - own_changes_[self];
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

#include <array>
#include <cstddef>
#include <cstdint>
#include <optional>
#include <string>
#include <string_view>
#include <vector>

#include "braid/clock.hpp"
#include "braid/op.hpp"

namespace braid {

using Set = std::uint32_t;                                   // of threads, one bit each
constexpr bool has(Set set, std::uint32_t thread) { return (set >> thread & 1) != 0; }
constexpr Set only(std::uint32_t thread) { return 1u << thread; }

enum class Search : std::uint8_t {
    every_order,                                             // slow, and simple enough to be trusted
    reduced,                                                 // leaves out orders that can't make a difference
};

inline constexpr std::size_t nowhere = SIZE_MAX;

class Tree {
public:
    explicit Tree(Search search) : search_(search) {}

    // Which thread goes next? `next` holds the next step of each thread. Nothing: this run would only repeat another one.
    std::optional<std::uint32_t> thread(const std::vector<Op>& next, Set possible, std::uint32_t running);
    std::uint32_t number(std::uint32_t count);               // any other decision, from 0 to count - 1

    void started(std::uint32_t parent, std::uint32_t child) { clocks_[child] = clocks_[parent]; }
    void done(std::uint32_t thread, const Op& op);           // this step has been taken
    bool next_run();                                         // false: everything has been tried

    std::string path() const;                                // the decisions of this run
    void follow(std::string_view path);                      // from now on, repeat only this one. Throws std::invalid_argument.

private:
    struct Node {                                            // a decision
        std::uint32_t taken = 0;
        std::uint32_t count = 0;                             // of a number. 0: it's about threads.
        Set possible = 0;
        Set tried = 0;
        Set wanted = 0;                                      // these threads have to be tried here, too
        Set asleep = 0;                                      // no need to try these. It would only repeat another run.
        std::vector<Op> next;
    };
    struct Event {                                           // a step that has been taken
        std::uint32_t thread = 0;
        std::uint32_t step = 0;                              // the how manieth of this thread
        std::size_t node = 0;                                // the decision that led to it
        Op op;
        Clock clock;                                         // all steps that have to come before it, and itself
    };

    std::uint32_t first_choice(Set possible, std::uint32_t running) const;
    void want(std::size_t event, std::uint32_t thread, const Clock& clock);

    Search search_;
    std::vector<Node> nodes_;
    std::size_t depth_ = 0;                                  // so many of them have been used in this run
    std::size_t last_ = nowhere;                             // the last one about threads
    std::size_t known_ = 0;                                  // and so many of them come from the run before
    bool fixed_ = false;                                     // we follow a path
    std::vector<Event> events_;
    std::array<Clock, max_threads> clocks_{};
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

std::optional<std::uint32_t> Tree::thread(const std::vector<Op>& next, Set possible, std::uint32_t running) {
    if (depth_ == nodes_.size()) {
        if (fixed_) throw std::invalid_argument("the path ends before the program does");
        Node node;
        node.possible = possible;
        if (search_ == Search::reduced) {
            if (last_ != nowhere) {
                // Who slept before, or was tried before, goes on sleeping until a step comes that has to do with its own
                const Node& before = nodes_[last_];
                const Set candidates = (before.asleep | before.tried) & ~only(before.taken);
                for (std::uint32_t i = 0; i < before.next.size(); i++) {
                    if (has(candidates, i) && !dependent(before.next[i], before.next[before.taken])) node.asleep |= only(i);
                }
            }
            if ((possible & ~node.asleep) == 0) return std::nullopt;
            node.next = next;
        }
        node.taken = first_choice(possible & ~node.asleep, running);
        node.tried = only(node.taken);
        node.wanted = search_ == Search::every_order ? possible : node.tried;
        nodes_.push_back(std::move(node));
    }
    const Node& node = nodes_[depth_];
    if (node.count != 0 || !has(possible, node.taken) || (!fixed_ && node.possible != possible)) {
        throw std::logic_error("the program did something else than in the run before. It may not depend on a clock, on addresses or on real random numbers.");
    }
    last_ = depth_++;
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

void Tree::done(std::uint32_t thread, const Op& op) {
    if (search_ != Search::reduced || fixed_) return;
    Clock clock = clocks_[thread];
    Clock forced;                                            // steps that could never come after ours
    std::vector<std::size_t> races;
    for (std::size_t i = events_.size(); i-- > 0;) {
        const Event& event = events_[i];
        if (clock.knows(event.thread, event.step) || !dependent(event.op, op)) continue;
        if (!can_meet(event.op, op)) {                       // after an unlock, we still want to see the lock before it
            forced.join(event.clock);
            continue;
        }
        // Nothing between the two makes this order necessary. So the other order has to be tried as well.
        if (last_ >= known_) races.push_back(i);
        clock.join(event.clock);
    }
    clock.join(forced);
    clock.steps[thread]++;
    for (const std::size_t race : races) want(race, thread, clock);
    clocks_[thread] = clock;
    events_.push_back({thread, clock.steps[thread], last_, op, clock});
}

// At the place where this event was decided, somebody has to go first who leads to the other order
void Tree::want(std::size_t event, std::uint32_t thread, const Clock& clock) {
    const Event& first = events_[event];
    std::vector<const Event*> others;                        // what can happen without the first one
    Set starters = 0;                                        // whoever of them can begin
    const auto can_begin = [&](const Clock& known) {
        for (const Event* other : others) {
            if (known.knows(other->thread, other->step)) return false;
        }
        return true;
    };
    for (std::size_t i = event + 1; i < events_.size(); i++) {
        if (events_[i].clock.knows(first.thread, first.step)) continue;
        if (can_begin(events_[i].clock)) starters |= only(events_[i].thread);
        others.push_back(&events_[i]);
    }
    if (can_begin(clock)) starters |= only(thread);
    Node& node = nodes_[first.node];
    if ((starters & (node.wanted | node.asleep)) != 0) return;
    const Set useful = starters & node.possible;
    if (useful == 0) node.wanted |= node.possible;           // no shortcut here: try all of them
    else node.wanted |= has(useful, thread) ? only(thread) : useful & ~(useful - 1);
}

bool Tree::next_run() {
    depth_ = 0;
    last_ = nowhere;
    events_.clear();
    clocks_.fill({});
    if (fixed_) return false;
    // Back to the last decision where something is left to try. Everything behind it begins anew.
    for (; !nodes_.empty(); nodes_.pop_back()) {
        Node& node = nodes_.back();
        if (node.count != 0) {
            if (node.taken + 1 == node.count) continue;
            node.taken++;
            known_ = nodes_.size() - 1;
            return true;
        }
        const Set left = node.wanted & ~node.tried & ~node.asleep;
        if (left == 0) continue;
        node.taken = static_cast<std::uint32_t>(std::countr_zero(left));
        node.tried |= only(node.taken);
        known_ = nodes_.size() - 1;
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

:::solution examples/count.cpp
```cpp
// count.cpp - how many runs does it take to see all orders?
#include <chrono>
#include <format>
#include <print>
#include <string>
#include <utility>
#include <vector>

#include "braid/braid.hpp"

namespace {

// Each thread changes a counter a few times: all of them the same one, or each its own
std::string runs(int threads, int steps, bool shared, braid::Search search) {
    const auto start = std::chrono::steady_clock::now();
    const braid::Result result = braid::explore([&] {
        std::vector<braid::atomic<int>> counters(8);
        std::vector<braid::thread> all;
        for (int i = 0; i < threads; i++) {
            all.emplace_back([&, i] {
                for (int k = 0; k < steps; k++) counters[shared ? 0 : static_cast<std::size_t>(i)].fetch_add(1);
            });
        }
        for (braid::thread& thread : all) thread.join();
    }, {.search = search, .runs = 2'000'000});
    const std::chrono::duration<double> time = std::chrono::steady_clock::now() - start;
    return std::format("{}{} ({:.2f} s)", result.complete ? "" : "more than ", result.runs, time.count());
}

}  // namespace

int main() {
    using enum braid::Search;
    std::println("{:<34} {:>26} {:>20}", "", "every order", "reduced");
    for (const auto& [threads, steps] : {std::pair{2, 2}, {2, 5}, {3, 3}, {4, 3}}) {
        for (const bool shared : {true, false}) {
            std::println("{} threads, {} changes, {:<13} {:>26} {:>20}", threads, steps, shared ? "one counter" : "own counters",
                         runs(threads, steps, shared, every_order), runs(threads, steps, shared, reduced));
        }
    }
}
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

Result every(const std::function<void()>& program) { return explore(program, {.search = Search::every_order}); }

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
                switch (step.what) {
                    case 0: note += std::format(" {}", number.load()); break;
                    case 1: number.store(step.value); break;
                    case 2: note += std::format(" {}", number.fetch_add(step.value)); break;
                    case 3: {
                        std::uint32_t old = step.value - 1;
                        const bool done = number.compare_exchange_strong(old, 7);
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

## Self-check

> [!CHECK]
> - When do two orders belong to the same group?
> - What does a vector clock tell you about two steps?
> - Which mistake in `dependent` is dangerous, and which one is only slow?
> - Why did the deadlock disappear in the short version of `done`?

## Checkpoint

The search is now as small as it can be for a program whose steps all matter, and you know why you may believe it. But it still believes in something itself: that a load gives the newest value. On your computer, and in C++, that isn't true.
