---
title: "F4.6: A promise to defend"
group: "Level 4: Expert (emberbraid)"
summary: Write a queue without a lock, find out that it doesn't promise what you thought, search programs that are too large for all orders, and ship the tool with a list of what it can't do.
decks: [cpp]
tags: [cpp, threads, lock-free, testing, packaging, secure-coding]
---
## What you'll build

A queue for any number of threads, tested in all orders, in random orders, and with real threads:

```text
$ build/test_queue
small program: 947 runs, nothing found (113 of them stopped early). These were all orders.
large program: 5000 runs, nothing found. There are more orders.
all tests passed
```

And a library, so that any project can test its own code like this. Here's another one, with a lock that somebody wrote:

```text
$ build-demo/test_lock
8 runs, nothing found. These were all orders.
```

## What you'll learn

- A queue in which each place knows whose turn it is
- To write down what a program promises, and what it doesn't
- To search where there are too many orders
- When going without a lock is worth it, and when it isn't

## Step 1: a queue with numbers

The idea comes from Dmitry Vyukov, and many programs use it. There's a fixed number of places in a ring. A counter says how many pushes have begun, another one how many pops. And each place has a number that says **whose turn it is**:

```cpp
// Each place has a number that says whose turn it is. For the first round, in place i:
//   i          free, and the i-th push may use it
//   i + 1      filled, and the i-th pop may take it
//   i + Size   free again, for the push of the next round
```

A push takes the next number, like at the baker's, and that's the only thing the pushing threads fight for:

```cpp
// Takes the value only if it returns true. False: full, or the pop that will make room isn't finished yet.
bool push(T& value) {
    std::uint32_t mine = pushes_.load(relaxed);
    while (true) {
        Place& place = places_[mine % Size];
        const std::uint32_t turn = place.turn.load(acquire);
        if (turn == mine) {
            if (!pushes_.compare_exchange_weak(mine, mine + 1, relaxed, relaxed)) continue;
            place.value.set(std::move(value));
            place.turn.store(mine + 1, release);         // from here on, a pop may see the value
            return true;
        }
        if (turn - mine > UINT32_MAX / 2) return false;  // turn is behind: this place is still used by the round before
        mine = pushes_.load(relaxed);                    // somebody was faster
    }
}
```

`pushes_` is only a counter, so `relaxed` is enough for it. The value travels with `turn`: the push ends with `release`, and the pop begins with `acquire`.

There's no ABA here. The numbers of a place never come back, or only after four billion rounds. At that point they start again at 0, and `turn - mine > UINT32_MAX / 2` still gives the right answer, because it looks at the distance and not at the size. The test begins at 4,294,967,295, so this happens right in the middle of it. **Whatever happens rarely belongs at the beginning of a test.**

## Break it: one word

What if somebody writes `relaxed` where the push ends, and not `release`? First, the test with real threads: 200,000 values, two writers, two readers, on x86. Then emberbraid:

```text
$ build/test_queue
real threads: nothing found
run 1: data race: thread 2 uses what thread 1 has written in line 34 (queue.hpp:51)
```

The first run finds it. The value and the number that announces it have nothing to do with each other any more, so a pop on another processor may see the number and an empty place.

## Step 2: what does it promise?

As in the last lesson, we begin with the strict model, a `std::deque`. And the queue fails, although every line in it is right:

```text
$ build/test_queue
run 2: no order of these calls makes sense:
    thread 0: pop() = nothing
    thread 1: push(1) = true
    thread 2: push(2) = true
    thread 2: pop() = nothing
    thread 0: pop() = 1
    thread 0: pop() = 2
  (test_queue.cpp:72)
```

Look at thread 2. It pushes a 2, and gets `true`. Then it pops, and the queue says "nothing". It has just put something in there itself!

This is why: `push(1)` came first and has the first place, but thread 2 doesn't see yet that it's finished. A pop has to take the first place, and that one isn't ready. The 2 lies behind it, and has to wait for its turn.

So this well-known queue **isn't linearizable**. Is it broken? Not if you know it. This is what it really promises:

```cpp
// What this queue promises: "full" and "empty" may also mean "not now". Everything else has to be exact.
struct Honest {
    Strict queue;
    auto operator<=>(const Honest&) const = default;
    bool push(int value, bool done) { return !done || queue.push(value); }
    bool pop(std::optional<int> value) { return !value || queue.pop() == value; }
};
```

What comes out has the right order, nothing gets lost, and nothing comes twice. But `nothing` means "not now", and not "empty".

For a loop that keeps asking, that's fine. For a program that ends when the queue is empty, it isn't: it would leave with a job still inside. **Mistakes like this don't sit in the queue, and not in the program that uses it. They sit between the two**, where nobody has written down what holds.

## Step 3: too many orders

The small program has three threads and seven calls, and 947 runs show all of it. With four threads and four calls each, it's hopeless. But most mistakes don't need a special order from beginning to end. They need one or two changes of threads **in exactly the wrong place**.

The random search is built for that. Before each run, every thread gets a random rank, and the highest one that can go on does. At three random moments, the running thread falls behind all others:

```cpp
std::uint32_t Tree::first_choice(Set possible, std::uint32_t running) {
    if (search_ != Search::random) {                         // go on with the same thread if we can. That's easier to read.
        return has(possible, running) ? running : static_cast<std::uint32_t>(std::countr_zero(possible));
    }
    for (std::uint32_t i = 0; i < swaps_at_.size(); i++) {
        if (swaps_at_[i] == depth_) ranks_[running] = i;
    }
    std::uint32_t best = static_cast<std::uint32_t>(std::countr_zero(possible));
    for (std::uint32_t thread = best; thread < max_threads; thread++) {
        if (has(possible, thread) && ranks_[thread] > ranks_[best]) best = thread;
    }
    return best;
}
```

This idea has a name, PCT, for "probabilistic concurrency testing", and it's from 2010. It's quite different from flipping a coin at every step. With a coin, no thread ever gets far while the others stand still.

How good is it? We took the stack from the last lesson without its counter, and counted the runs until ABA was found. For the random search, we took 21 different seeds:

| Program | All orders | Random, typical | Random, worst |
|---|---|---|---|
| 6 calls | 22,153 | 51 | 353 |
| 12 calls | nothing after 3 million | 21 | 179 |

That's no contest. So why search all orders at all? Because only one of the two can say **"These were all orders"**. The random one says "There are more orders", and it's right. Use all orders for a small program that contains the idea, and random ones for a large program that looks like real use.

Every number comes from the seed, so a run can be repeated, and the path works as before. In CI, use a new seed each time, and print it.

## Step 4: is it worth it?

```text
$ build/speed
1 writers, 1 readers:   8.3 million/s with a mutex,  85.4 without a lock
2 writers, 2 readers:   8.7 million/s with a mutex,   6.2 without a lock
4 writers, 4 readers:  14.0 million/s with a mutex,   4.8 without a lock
```

With one writer and one reader, it's ten times faster. With more of them, **the mutex wins**. On this computer with four cores, the threads keep taking the counters away from each other, and each failed `compare_exchange` was for nothing. The one with the mutex sleeps, and lets the others work.

It's not a law of nature. On another processor, with more work between the calls, it looks different. But "without a lock" doesn't mean "fast". It means that no sleeping thread can stop the others. If you want speed, measure first.

## Step 5: ship it

`cmake --install` puts the library and its headers in place, and another project only needs this:

```cmake
find_package(emberbraid 1.0 REQUIRED)
add_executable(test_lock test_lock.cpp)
target_link_libraries(test_lock PRIVATE emberbraid::braid)
```

```bash
cmake --install build --prefix ~/.local
cmake -S demo -B build-demo -DCMAKE_PREFIX_PATH=$HOME/.local
cmake --build build-demo
```

The demo tests a lock that waits in a loop. It's a template with a `World`, like our stack:

```cpp
template <typename World>
class SpinLock {
public:
    void lock() {
        while (taken_.exchange(true, std::memory_order::acquire)) World::pause();
    }
    void unlock() { taken_.store(false, std::memory_order::release); }

private:
    typename World::template atomic<bool> taken_{false};
};
```

`.github/workflows/ci.yml` runs all tests with two compilers and with sanitizers. In addition, `test_search` compares 300 new random programs each time, because the number of the CI run is the seed. ThreadSanitizer gets a job of its own. It doesn't know our fibers, so it only looks at the queue between real threads. **These two tools don't replace each other.** One knows all orders of a small program, the other a few orders of the real one.

## Step 6: what it can't do

These limits belong in the documentation, so the short version stands at the top of `braid.hpp`:

- At most 8 threads, 5,000 steps per run, and 20 calls in a `History`.
- `compare_exchange_weak` never fails without a reason, and `wait` never wakes up without one. Both may happen in C++. So always use them in a loop.
- It doesn't show results for which there's no order of single steps. The numbers are in F4.4.
- It sees only what goes through `atomic`, `var`, `mutex` and the others. A normal variable that you forgot to wrap is invisible.
- A program in the test has to do the same thing every time. No clocks, no real random numbers, no files that change.
- "Nothing found" is about this one small program, and not about everything that you can do with your class.

Would you rather use something finished? For C++, look at Relacy, from the same Dmitry Vyukov, and for C at GenMC. After these six lessons, you know what happens inside.

## Practice

**1.** In the demo, replace `acquire` with `relaxed`. What does the test say?

:::solution
```text
$ build-demo/test_lock
run 1: data race: thread 2 uses what thread 1 has written in line 26 (test_lock.cpp:26)
  thread 1   test_lock.cpp:12  change #1 from false to true
  thread 1   test_lock.cpp:14  store #1 = false
  thread 0   test_lock.cpp:30  join #2
  thread 2   test_lock.cpp:12  change #1 from false to true
  path 1.1.0.2
```

The lock still lets only one thread in at a time. But the second one doesn't know what the first one did. So a lock has two jobs, and keeping the others out is only one of them.
:::

**2.** Somebody writes `lock` in two steps: wait until `taken_` is false, then store `true`. Which bug from this level is it?

:::solution
```text
$ build-demo/test_lock
run 3: data race: thread 2 uses what thread 1 has written in line 27 (test_lock.cpp:27)
```

It's the ticket from F4.1. First look, then act, with a gap in between. `exchange` does both in one step.
:::

**3.** Your company's program has a queue with a mutex and a condition variable, and it "sometimes hangs". You have an afternoon. What do you do?

:::answer
Give the class a `World`, or in a copy, replace its types with those of `braid`. Write a program with one thread that pushes and one that pops, one value each, and run it in all orders. Then two and two. If it hangs there, you get the order in which it does. If not, make the program look more like the real one: closing the queue, a full queue, two that wait for one message. Hangs are nearly always about one lost wake-up, and that needs only two or three threads.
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
target_include_directories(braid PUBLIC $<BUILD_INTERFACE:${CMAKE_SOURCE_DIR}> $<INSTALL_INTERFACE:include>)
target_link_libraries(braid PRIVATE $<BUILD_INTERFACE:flags>)
target_compile_features(braid PUBLIC cxx_std_23)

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
add_braid_test(test_queue)

function(add_example name)
  add_executable(${name} examples/${name}.cpp)
  target_link_libraries(${name} PRIVATE braid flags Threads::Threads)
endfunction()
add_example(tickets)
add_example(bank)
add_example(count)
add_example(message)
add_example(speed)

add_executable(litmus tools/litmus.cpp)
target_link_libraries(litmus PRIVATE braid flags)

# cmake --install build --prefix ~/.local, and other projects say find_package(emberbraid)
include(CMakePackageConfigHelpers)
install(TARGETS braid EXPORT emberbraidTargets)
install(DIRECTORY braid/ DESTINATION include/braid FILES_MATCHING PATTERN "*.hpp")
install(EXPORT emberbraidTargets NAMESPACE emberbraid:: DESTINATION lib/cmake/emberbraid)
write_basic_package_version_file(emberbraidConfigVersion.cmake COMPATIBILITY SameMajorVersion)
install(FILES cmake/emberbraidConfig.cmake ${CMAKE_BINARY_DIR}/emberbraidConfigVersion.cmake DESTINATION lib/cmake/emberbraid)
```
:::

:::solution braid/braid.hpp and braid/braid.cpp
```cpp
// braid.hpp - explore() runs a program with threads in all orders. This header is all that a test needs.
//
// "Nothing found" is about this one program, and only about what goes through braid::atomic, var, mutex and the others.
// Limits: 8 threads, 5,000 steps per run. The program has to do the same thing every time (no clock, no random_device).
// Never shown, although C++ allows it: compare_exchange_weak that fails for no reason, wait() that wakes up for no
// reason, and results for which there's no order of single steps (such as two relaxed loads that both see later stores).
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
    std::uint64_t seed = 1;                                  // for the random search
    std::uint32_t swaps = 3;                                 // at so many places, the running thread has to wait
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
    Tree tree(options.search, options.seed, options.swaps);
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

:::solution braid/tree.hpp and braid/tree.cpp
```cpp
// tree.hpp - all decisions of a run, and which ones are still to be tried
#ifndef BRAID_TREE_HPP
#define BRAID_TREE_HPP

#include <array>
#include <cstddef>
#include <cstdint>
#include <optional>
#include <random>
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
    random,                                                  // for programs that are too large for the others
};

inline constexpr std::size_t nowhere = SIZE_MAX;

class Tree {
public:
    Tree(Search search, std::uint64_t seed, std::uint32_t swaps);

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

    void prepare();
    std::uint32_t first_choice(Set possible, std::uint32_t running);
    void want(std::size_t event, std::uint32_t thread, const Clock& clock);

    Search search_;
    std::uint32_t swaps_;
    std::mt19937_64 random_;
    std::vector<Node> nodes_;
    std::size_t depth_ = 0;                                  // so many of them have been used in this run
    std::size_t last_ = nowhere;                             // the last one about threads
    std::size_t known_ = 0;                                  // and so many of them come from the run before
    bool fixed_ = false;                                     // we follow a path
    std::vector<Event> events_;
    std::array<Clock, max_threads> clocks_{};
    std::array<std::uint64_t, max_threads> ranks_{};         // for the random search: the highest one goes first
    std::vector<std::size_t> swaps_at_;                      // the decisions at which the running thread falls to the end
    std::size_t longest_ = 1;
};

}  // namespace braid

#endif
```

```cpp
// tree.cpp
#include "braid/tree.hpp"

#include <algorithm>
#include <bit>
#include <charconv>
#include <stdexcept>
#include <utility>

namespace braid {

Tree::Tree(Search search, std::uint64_t seed, std::uint32_t swaps) : search_(search), swaps_(swaps), random_(seed) { prepare(); }

// The threads get random ranks, and at a few random places the running one falls behind all others.
// Most bugs need only one or two of these swaps, at the right place.
void Tree::prepare() {
    if (search_ != Search::random) return;
    for (std::uint64_t& rank : ranks_) rank = swaps_ + random_() / 2;
    swaps_at_.clear();
    for (std::uint32_t i = 0; i < swaps_; i++) swaps_at_.push_back(random_() % longest_);
}

std::uint32_t Tree::first_choice(Set possible, std::uint32_t running) {
    if (search_ != Search::random) {                         // go on with the same thread if we can. That's easier to read.
        return has(possible, running) ? running : static_cast<std::uint32_t>(std::countr_zero(possible));
    }
    for (std::uint32_t i = 0; i < swaps_at_.size(); i++) {
        if (swaps_at_[i] == depth_) ranks_[running] = i;
    }
    std::uint32_t best = static_cast<std::uint32_t>(std::countr_zero(possible));
    for (std::uint32_t thread = best; thread < max_threads; thread++) {
        if (has(possible, thread) && ranks_[thread] > ranks_[best]) best = thread;
    }
    return best;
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
        if (search_ == Search::random) node.taken = static_cast<std::uint32_t>(random_() % count);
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
    longest_ = std::max(longest_, depth_);
    depth_ = 0;
    last_ = nowhere;
    events_.clear();
    clocks_.fill({});
    if (fixed_) return false;
    if (search_ == Search::random) {
        nodes_.clear();
        prepare();
        return true;
    }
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

:::solution examples/queue.hpp
```cpp
// queue.hpp - a queue without a lock, for any number of threads, after an idea by Dmitry Vyukov
#ifndef EXAMPLES_QUEUE_HPP
#define EXAMPLES_QUEUE_HPP

#include <array>
#include <atomic>
#include <bit>
#include <cstdint>
#include <optional>
#include <utility>

// Each place has a number that says whose turn it is. For the first round, in place i:
//   i          free, and the i-th push may use it
//   i + 1      filled, and the i-th pop may take it
//   i + Size   free again, for the push of the next round
template <typename World, typename T, std::uint32_t Size>
class Queue {
    static_assert(std::has_single_bit(Size) && Size >= 2);   // so that i % Size still fits when i starts again at 0

public:
    // A test can begin just before the numbers start again at 0
    explicit Queue(std::uint32_t start = 0) : pushes_(start), pops_(start) {
        for (std::uint32_t i = start; i != start + Size; i++) places_[i % Size].turn.store(i, relaxed);
    }

    // Takes the value only if it returns true. False: full, or the pop that will make room isn't finished yet.
    bool push(T& value) {
        std::uint32_t mine = pushes_.load(relaxed);
        while (true) {
            Place& place = places_[mine % Size];
            const std::uint32_t turn = place.turn.load(acquire);
            if (turn == mine) {
                if (!pushes_.compare_exchange_weak(mine, mine + 1, relaxed, relaxed)) continue;
                place.value.set(std::move(value));
                place.turn.store(mine + 1, release);         // from here on, a pop may see the value
                return true;
            }
            if (turn - mine > UINT32_MAX / 2) return false;  // turn is behind: this place is still used by the round before
            mine = pushes_.load(relaxed);                    // somebody was faster
        }
    }

    // Nothing: empty, or the next push isn't finished yet, even if one after it is.
    std::optional<T> pop() {
        std::uint32_t mine = pops_.load(relaxed);
        while (true) {
            Place& place = places_[mine % Size];
            const std::uint32_t turn = place.turn.load(acquire);
            if (turn == mine + 1) {
                if (!pops_.compare_exchange_weak(mine, mine + 1, relaxed, relaxed)) continue;
                std::optional<T> value = place.value.take();
                place.turn.store(mine + Size, release);
                return value;
            }
            if (turn - (mine + 1) > UINT32_MAX / 2) return std::nullopt;
            mine = pops_.load(relaxed);
        }
    }

private:
    using enum std::memory_order;
    struct Place {
        typename World::template atomic<std::uint32_t> turn{0};
        typename World::template var<T> value;
    };
    std::array<Place, Size> places_;
    // Pushing and popping threads change different numbers. On one cache line, they'd still slow each other down.
    alignas(64) typename World::template atomic<std::uint32_t> pushes_;
    alignas(64) typename World::template atomic<std::uint32_t> pops_;
};

#endif
```
:::

:::solution examples/speed.cpp
```cpp
// speed.cpp - the queue without a lock against a std::deque with one, on this computer
#include <chrono>
#include <deque>
#include <mutex>
#include <optional>
#include <print>
#include <string>
#include <thread>
#include <vector>

#include "braid/world.hpp"
#include "examples/queue.hpp"

namespace {

constexpr std::uint32_t size = 1024;

class Locked {
public:
    bool push(int& value) {
        const std::lock_guard guard(mutex_);
        if (values_.size() == size) return false;
        values_.push_back(value);
        return true;
    }
    std::optional<int> pop() {
        const std::lock_guard guard(mutex_);
        if (values_.empty()) return std::nullopt;
        const int value = values_.front();
        values_.pop_front();
        return value;
    }

private:
    std::mutex mutex_;
    std::deque<int> values_;
};

// Million values per second, from `pairs` threads to as many others
template <typename Tested>
double speed(int pairs, int each) {
    Tested queue;
    const auto start = std::chrono::steady_clock::now();
    std::vector<std::thread> threads;
    for (int p = 0; p < pairs; p++) {
        threads.emplace_back([&] {
            for (int i = 0; i < each; i++) {
                while (!queue.push(i)) std::this_thread::yield();
            }
        });
        threads.emplace_back([&] {
            for (int i = 0; i < each;) {
                if (queue.pop()) i++;
                else std::this_thread::yield();
            }
        });
    }
    for (std::thread& thread : threads) thread.join();
    const std::chrono::duration<double> time = std::chrono::steady_clock::now() - start;
    return pairs * each / time.count() / 1e6;
}

}  // namespace

int main(int argc, char** argv) {
    const int each = argc > 1 ? std::stoi(argv[1]) : 2'000'000;
    for (const int pairs : {1, 2, 4}) {
        std::println("{} writers, {} readers: {:5.1f} million/s with a mutex, {:5.1f} without a lock", pairs, pairs,
                     speed<Locked>(pairs, each), speed<Queue<braid::Real, int, size>>(pairs, each));
    }
}
```
:::

:::solution tests/test_queue.cpp
```cpp
// test_queue.cpp - the queue in all orders, in random orders, and with real threads
#include <algorithm>
#include <atomic>
#include <compare>
#include <deque>
#include <optional>
#include <thread>
#include <vector>

#include "braid/history.hpp"
#include "braid/world.hpp"
#include "examples/queue.hpp"
#include "tests/expect.hpp"

using namespace braid;

namespace {

constexpr std::uint32_t size = 2;

struct Strict {                                              // what you'd expect of a queue
    std::deque<int> values;
    auto operator<=>(const Strict&) const = default;
    bool push(int value) {
        if (values.size() == size) return false;
        values.push_back(value);
        return true;
    }
    std::optional<int> pop() {
        if (values.empty()) return std::nullopt;
        const int value = values.front();
        values.pop_front();
        return value;
    }
};

// What this queue promises: "full" and "empty" may also mean "not now". Everything else has to be exact.
struct Honest {
    Strict queue;
    auto operator<=>(const Honest&) const = default;
    bool push(int value, bool done) { return !done || queue.push(value); }
    bool pop(std::optional<int> value) { return !value || queue.pop() == value; }
};

using Tested = Queue<Braided, int, size>;

void push(Tested& queue, History<Strict>& history, int value) {
    history.call(std::format("push({})", value), [&] { int copy = value; return queue.push(copy); }, [=](Strict& ideal) { return ideal.push(value); });
}
void pop(Tested& queue, History<Strict>& history) {
    history.call("pop()", [&] { return queue.pop(); }, [](Strict& ideal) { return ideal.pop(); });
}
void push(Tested& queue, History<Honest>& history, int value) {
    history.call(std::format("push({})", value), [&] { int copy = value; return queue.push(copy); }, [=](Honest& ideal, bool done) { return ideal.push(value, done); });
}
void pop(Tested& queue, History<Honest>& history) {
    history.call("pop()", [&] { return queue.pop(); }, [](Honest& ideal, std::optional<int> value) { return ideal.pop(value); });
}

// One thread pushes, one pushes and pops, and one pops
template <typename Ideal>
void small_program() {
    Tested queue(UINT32_MAX);                                // the numbers start again at 0 in the middle of the test
    History<Ideal> history;
    thread a([&] { push(queue, history, 1); });
    thread b([&] { push(queue, history, 2); pop(queue, history); });
    pop(queue, history);
    a.join();
    b.join();
    pop(queue, history);
    pop(queue, history);
    history.check();
}

void test_all_orders() {
    const Result strict = explore(small_program<Strict>);
    expect(strict.failure.contains("no order of these calls makes sense"));
    const Result honest = explore(small_program<Honest>);
    if (!expect(honest.complete && honest.failure.empty())) std::println(stderr, "{}", honest.text());
    std::println("small program: {}", honest.text());
}

void test_random_orders() {
    const Result result = explore([] {
        Tested queue;
        History<Honest> history;
        std::vector<thread> threads;
        for (int i = 0; i < 4; i++) {
            threads.emplace_back([&, i] {
                push(queue, history, i);
                pop(queue, history);
                push(queue, history, 10 + i);
                pop(queue, history);
            });
        }
        for (thread& t : threads) t.join();
        history.check();
    }, {.search = Search::random, .runs = 5'000});
    if (!expect(result.failure.empty())) std::println(stderr, "{}", result.text());
    std::println("large program: {}", result.text());
}

// Nothing gets lost, nothing comes twice, and what one thread has pushed comes out in the same order
void test_real_threads() {
    constexpr int writers = 2, readers = 2, each = 100'000;
    Queue<Real, int, 64> queue;
    std::vector<std::vector<int>> got(readers);
    {
        std::vector<std::thread> threads;
        std::atomic<int> left{writers * each};
        for (int w = 0; w < writers; w++) {
            threads.emplace_back([&, w] {
                for (int i = 0; i < each; i++) {
                    int value = w * each + i;
                    while (!queue.push(value)) std::this_thread::yield();
                }
            });
        }
        for (std::vector<int>& mine : got) {
            threads.emplace_back([&] {
                while (left.load() > 0) {
                    if (const std::optional<int> value = queue.pop()) {
                        mine.push_back(*value);
                        left.fetch_sub(1);
                    } else {
                        std::this_thread::yield();
                    }
                }
            });
        }
        for (std::thread& t : threads) t.join();
    }
    std::vector<int> seen(writers * each);
    for (const std::vector<int>& mine : got) {
        std::vector<int> last(writers, -1);
        for (const int value : mine) {
            int& before = last[static_cast<std::size_t>(value / each)];
            if (value <= before) expect(false);
            before = value;
            seen[static_cast<std::size_t>(value)]++;
        }
    }
    expect(std::ranges::count(seen, 1) == writers * each);
}

}  // namespace

int main() {
    test_all_orders();
    test_random_orders();
    test_real_threads();
    return result();
}
```
:::

:::solution cmake/emberbraidConfig.cmake
```cmake
include(${CMAKE_CURRENT_LIST_DIR}/emberbraidTargets.cmake)
```
:::

:::solution demo/CMakeLists.txt
```cmake
cmake_minimum_required(VERSION 3.25)
project(demo LANGUAGES CXX)

find_package(emberbraid 1.0 REQUIRED)
add_executable(test_lock test_lock.cpp)
target_link_libraries(test_lock PRIVATE emberbraid::braid)
```
:::

:::solution demo/test_lock.cpp
```cpp
// test_lock.cpp - another project tests its own lock with emberbraid
#include <atomic>
#include <print>

#include "braid/world.hpp"

// A program would use SpinLock<braid::Real>, and this test uses SpinLock<braid::Braided>
template <typename World>
class SpinLock {
public:
    void lock() {
        while (taken_.exchange(true, std::memory_order::acquire)) World::pause();
    }
    void unlock() { taken_.store(false, std::memory_order::release); }

private:
    typename World::template atomic<bool> taken_{false};
};

int main() {
    const braid::Result result = braid::explore([] {
        SpinLock<braid::Braided> lock;
        braid::var<int> counter{0};
        const auto count = [&] {
            lock.lock();
            counter.set(counter.get() + 1);
            lock.unlock();
        };
        braid::thread a(count), b(count);
        a.join();
        b.join();
        braid::check(counter.get() == 2, "a count got lost");
    });
    std::println("{}", result.text());
    return result.failure.empty() ? 0 : 1;
}
```
:::

:::solution .github/workflows/ci.yml
```yaml
name: CI
on:
  push:
  pull_request:

permissions:
  contents: read

jobs:
  test:
    runs-on: ubuntu-24.04
    strategy:
      matrix:
        include:
          - { cxx: g++-14, flags: '', sanitize: '' }
          - { cxx: g++-14, flags: '', sanitize: 'address,undefined' }
          - { cxx: clang++-18, flags: '-stdlib=libc++', sanitize: '' }
    env: { CXX: '${{ matrix.cxx }}', CXXFLAGS: '${{ matrix.flags }}' }
    steps:
      - uses: actions/checkout@v7
      - run: sudo apt-get update && sudo apt-get install -y g++-14 clang-18 libc++-18-dev libc++abi-18-dev
      - run: cmake -B build -DSTRICT=ON -DSANITIZE=${{ matrix.sanitize }}
      - run: cmake --build build -j4
      - run: ctest --test-dir build --output-on-failure
      - run: build/test_search ${{ github.run_number }}000 300

  # The queue between real threads. ThreadSanitizer doesn't know our fibers, so it only gets this program.
  threads:
    runs-on: ubuntu-24.04
    env: { CXX: g++-14 }
    steps:
      - uses: actions/checkout@v7
      - run: sudo apt-get update && sudo apt-get install -y g++-14
      - run: cmake -B build -DSTRICT=ON -DSANITIZE=thread
      - run: cmake --build build -j4 --target speed
      - run: build/speed 100000
```
:::

## Self-check

> [!CHECK]
> - What does the number in each place of the queue say?
> - Why can this queue say "nothing" although something is in it?
> - When do you use all orders, and when random ones?
> - Name three things that "nothing found" doesn't tell you.

## Checkpoint

Four levels, four programs, 22 lessons. You've written a scanner that strangers' files can't break, a decoy that runs for weeks, a box for programs that you don't trust, and a tool that finds the bugs nobody can reproduce.

They have one thing in common. In each of them, somebody else decides what comes in: a file, a visitor, a program, or the worst possible moment. And in each of them, you didn't stop at "it works". You wrote down what has to be true, and then built something that tries to prove you wrong: a slow version next to the fast one, a simulated week, 18,000 tests by other people, every order.

That's the habit to keep. The next program is yours.
