---
title: "F2.5: A storm from a seed"
group: "Level 2: Running (emberlure)"
summary: Write down what your server promises, and send weeks of invented visitors through it in under a second - until one of them breaks a promise that every other test believed.
decks: [cpp]
labs: [linux-networking]
tags: [cpp, networking, testing, fuzzing]
---
## What you'll build

A test that invents visitors. They come at random moments, speak in pieces, stop in the middle, never read, send nonsense, and hang up whenever they like. Each run is called a **storm**, and it's made from a number:

```text
$ time ./test_storm 5000
all tests passed
real    0m0.690s
```

That's 5000 storms with up to 40 visitors each, and about 17 days of server time. The first time, it didn't look like this.

## What you'll learn

- Promises: what must be true, whoever comes
- Simulation from a seed, so that every accident can be repeated
- A fuzzer for a server
- What's left to test when all tests pass

## Step 1: write down the promises

Our tests so far say: this visitor does that, and then this must happen. For every line of these tests, we had to think of a case. For a storm, you need sentences that are true for **every** visitor:

1. Nobody stays longer than three minutes.
2. Every connection is closed, exactly once.
3. For each "came" in the journal there's a "left".
4. After "stop", everything is over within five seconds.

Such sentences are called **invariants**. In code, it's only a few lines:

```cpp
bool good = net.open == 0 && !net.closed_twice && net.now() <= stop + 5s;
good = good && count(notes.text, "\"came\"") == visits && count(notes.text, "\"left\"") == visits;
for (const Guest& guest : net.guests) {
    if (guest.taken != never) good = good && guest.closed != never && guest.closed - guest.taken <= limits.visit;
}
```

If you can't write down such sentences for a program, that's the real problem. Then nobody knows what it's supposed to do.

## Step 2: invent visitors

```cpp
std::vector<Guest> invent(std::mt19937& random) {
    const auto below = [&](unsigned n) { return static_cast<unsigned>(random() % n); };
    const std::vector<std::string> pieces = {"root\r\n", "admin\n", "x", "\n", "\r\n\r\n", "id;ls\n", "exit\n", "wget http://192.0.2.7/a\n",
                                             "\xff\xfd", "\xff", std::string(700, 'y'), "GET / HTTP/1.1\r\n", std::string(1, '\0')};
    std::vector<Guest> guests(1 + below(40));
    for (Guest& guest : guests) {
        guest.address = "192.0.2." + std::to_string(below(6));
        guest.comes = Time(below(300'000));
        guest.door = static_cast<int>(below(2));
        Time when = guest.comes;
        for (unsigned n = below(30); n > 0; n--) {
            when += Time(below(3) == 0 ? below(100'000) : below(50));
            guest.says.emplace_back(when, pieces[below(static_cast<unsigned>(pieces.size()))]);
        }
        if (below(2) == 0) guest.leaves = guest.comes + Time(below(300'000));
        if (below(4) == 0) guest.room = below(200);
    }
    return guests;
}
```

The pieces are chosen so that something happens. Completely random letters would never be a login, and they'd never get to the shell. So there are whole commands, half ones, broken telnet, a line that's too long, and an empty one. Only six addresses share 40 visitors, so the limits are reached all the time.

The network in the test joins in. It delivers what was sent in pieces of random size, and takes only a part of what we write.

And everything comes from `seed`. No clock, no real network, no threads. **The same number gives the same storm, on every computer, each time.**

## Break it: 286 milliseconds

We were sure about the first promise. All tests passed, on two compilers and with sanitizers, and `test_limits` checked this very case. Then the first storm:

```text
$ ./test_storm 300
tests/test_storm.cpp:78: failed
with seed 78
```

We printed how long each visitor of storm 78 had stayed, in milliseconds. One of 14 stood out:

```text
came 262070, closed 442356, stayed 180286
```

Three minutes are 180,000. So this one was there for 286 milliseconds too long. How?

At that time, the pause after a password was `co_await loop_.sleep(2s)`. All reading and writing had the limit, but this pause didn't. The visitor sent a password right before the end of the three minutes, and then the pause went on past it. With a pause of two seconds, nobody would ever have noticed.

But the mistake is the kind that grows. Suppose somebody adds a pause of ten minutes later on. Or a second one in a loop. So the pause moved into the connection, where the limit is, and got the name `pause`. You've been using it since F2.2.

Look at what happened there. We had said "there's no way to wait without the limit", and it was wrong. **A sentence in a comment is a hope. A sentence in a test is a promise.** You can bring the bug back: replace the `std::min(...)` in `pause` with its first half, and run the test.

## Step 3: use the seed

A failure with a seed is worth more than any report from a user. You can:

- run it again with `./test_storm 1 78`, as often as you like, in the debugger too
- add output, and nothing changes in the storm
- check afterwards whether it's really fixed

In CI, 300 storms run with each push. When you change something important, let more of them run, with numbers that nobody has tried: `./test_storm 1000000 5000`.

> [!TIP]
> When you've found a failure, write a small normal test for it as well. The storms change when you change `invent`, and then seed 78 is a different one.

## Step 4: the fuzzer

The storms are made from pieces that we chose. A fuzzer has no such ideas. Here its input is all that one visitor says, and the invariants are about the journal:

```cpp
// Every line of the journal is plain ASCII, and only the program itself begins new ones.
for (const char c : notes.text) {
    if ((c < 0x20 && c != '\n') || c == 0x7f) std::abort();
}
```

The second check is a promise that we haven't written down yet: **only the program begins a new line in the journal.** Whatever a visitor sends, there's no line that they made themselves.

In our runs, 440,000 inputs found nothing.

## Step 5: what's still missing?

All of this runs in an invented network. What if the invented one is nicer than the real one? So there's one more test, with real connections, and that's `crowd.py`. When we first ran it, the slowest of 1000 visitors waited for more than a second. In the simulation, nobody had to wait.

The reason was in `listen(id, 128)`. That's the number of visitors who may stand in front of the door before they're let in. The others were ignored by the system and tried again after one second. With 1024, the slowest needed 132 milliseconds. No simulation could have found that, because ours didn't know that there's a queue.

| Test | Finds |
|---|---|
| single cases | what you've thought of |
| storms | combinations that nobody thinks of |
| fuzzer | inputs that nobody would write |
| a real crowd | what your model doesn't know |

Each of them found something that the others couldn't. That's the reason to have all four, and not one of them ten times as large.

```text
$ ctest --test-dir build
1/4 Test #1: core .............................   Passed    0.74 sec
2/4 Test #2: diary ............................   Passed    0.02 sec
3/4 Test #3: storm ............................   Passed    0.35 sec
4/4 Test #4: shape ............................   Passed    0.01 sec
100% tests passed, 0 tests failed out of 4
```

## Practice

**1.** Add a fifth promise: at no time are there more conversations than `limits.visitors`. What do you have to watch out for?

:::hint
`SimNet` already counts `most_open`. But who's counted there?
:::

:::answer
`most_open` also counts visitors who are turned away. They're let in for a moment, get no seat, and their connection is closed at once. So `most_open` can be larger by one: the one who's just being turned away. `net.most_open <= limits.visitors + 1` is the right check. We tried it with 20,000 storms, and it holds.
:::

**2.** A storm with 40 visitors fails. How do you find out which of them are needed for that?

:::answer
Take one visitor away and run it again. If it still fails, leave them out, otherwise put them back. Go on until nobody can be taken away any more. Then do the same with what each one says. A computer does this in a moment, and often two visitors and three messages are left. It's called **shrinking**, and it's the second half of every good tool for random tests.
:::

**3.** Why does the simulation throw an exception when everybody waits and nothing will ever happen?

:::answer
In a real server, that would be a program that hangs, and in the test it would be a test that never ends. In the simulation, we know that nothing more is coming, so we can say it: this is a **deadlock**. That's a bug which is very hard to find in any other way.
:::

## The files

:::solution CMakeLists.txt
```cmake
cmake_minimum_required(VERSION 3.25)
project(emberlure VERSION 1.0.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 23)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
set(CMAKE_POSITION_INDEPENDENT_CODE ON)
if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release CACHE STRING "Kind of build" FORCE)
endif()

set(SANITIZE "" CACHE STRING "Sanitizers for test builds, such as address,undefined")
option(STRICT "Treat warnings as errors" OFF)
option(FUZZ "Build the fuzzer (needs Clang 19)" OFF)

add_library(flags INTERFACE)
target_compile_options(flags INTERFACE -Wall -Wextra -Wpedantic -Wshadow -Wconversion $<$<BOOL:${STRICT}>:-Werror>)
target_compile_definitions(flags INTERFACE _GLIBCXX_ASSERTIONS _LIBCPP_HARDENING_MODE=_LIBCPP_HARDENING_MODE_FAST)
target_include_directories(flags INTERFACE ${CMAKE_SOURCE_DIR})
if(SANITIZE)
  target_compile_options(flags INTERFACE -fsanitize=${SANITIZE} -fno-sanitize-recover=all)
  target_link_options(flags INTERFACE -fsanitize=${SANITIZE})
else()
  target_compile_options(flags INTERFACE -U_FORTIFY_SOURCE -D_FORTIFY_SOURCE=3 -fstack-protector-strong)
endif()

# core knows no sockets, files or clocks. net has the real ones. The program puts them together.
add_library(core STATIC core/loop.cpp core/connection.cpp core/journal.cpp core/telnet.cpp core/shell.cpp core/lure.cpp)
target_link_libraries(core PUBLIC flags)
add_library(net STATIC net/real.cpp net/date.cpp net/diary.cpp)
target_link_libraries(net PUBLIC core)
add_executable(emberlure app/main.cpp)
target_link_libraries(emberlure PRIVATE core net)
install(TARGETS emberlure)

enable_testing()
add_executable(test_core tests/test_core.cpp)
target_link_libraries(test_core PRIVATE core)
add_test(NAME core COMMAND test_core)
add_executable(test_diary tests/test_diary.cpp)
target_link_libraries(test_diary PRIVATE net)
add_test(NAME diary COMMAND test_diary)
add_executable(test_storm tests/test_storm.cpp)
target_link_libraries(test_storm PRIVATE core)
add_test(NAME storm COMMAND test_storm 300)
add_test(NAME shape COMMAND bash ${CMAKE_SOURCE_DIR}/tests/shape.sh ${CMAKE_SOURCE_DIR})

if(FUZZ)
  add_executable(fuzz_lure fuzz/fuzz_lure.cpp core/loop.cpp core/connection.cpp core/journal.cpp core/telnet.cpp core/shell.cpp core/lure.cpp)
  target_link_libraries(fuzz_lure PRIVATE flags)
  target_compile_options(fuzz_lure PRIVATE -fsanitize=fuzzer)
  target_link_options(fuzz_lure PRIVATE -fsanitize=fuzzer)
endif()
```
:::

:::solution tests/test_storm.cpp
```cpp
// test_storm.cpp COUNT [FIRST] - random visitors of the worst kind, one storm per seed
#include <array>
#include <chrono>
#include <cstdlib>
#include <print>
#include <random>
#include <string>

#include "core/lure.hpp"
#include "tests/check.hpp"
#include "tests/sim.hpp"

using namespace std::chrono_literals;

namespace {

std::vector<Guest> invent(std::mt19937& random) {
    const auto below = [&](unsigned n) { return static_cast<unsigned>(random() % n); };
    const std::vector<std::string> pieces = {"root\r\n", "admin\n", "x", "\n", "\r\n\r\n", "id;ls\n", "exit\n", "wget http://192.0.2.7/a\n",
                                             "\xff\xfd", "\xff", std::string(700, 'y'), "GET / HTTP/1.1\r\n", std::string(1, '\0')};
    std::vector<Guest> guests(1 + below(40));
    for (Guest& guest : guests) {
        guest.address = "192.0.2." + std::to_string(below(6));
        guest.comes = Time(below(300'000));
        guest.door = static_cast<int>(below(2));
        Time when = guest.comes;
        for (unsigned n = below(30); n > 0; n--) {
            when += Time(below(3) == 0 ? below(100'000) : below(50));
            guest.says.emplace_back(when, pieces[below(static_cast<unsigned>(pieces.size()))]);
        }
        if (below(2) == 0) guest.leaves = guest.comes + Time(below(300'000));
        if (below(4) == 0) guest.room = below(200);
    }
    return guests;
}

// What must be true, whoever comes
bool storm(unsigned seed) {
    std::mt19937 random(seed);
    SimNet net(invent(random), seed);
    Notes notes;
    const Limits limits{.visit = 3min, .visitors = 1 + random() % 20, .per_address = 1 + random() % 5};
    const Time stop = Time(random() % 600'000);
    std::uint64_t visits = 0;
    {
        Loop loop(net);
        Lure lure(loop, notes, limits);
        loop.spawn(lure.welcome(0, Lure::Kind::terminal));
        loop.spawn(lure.welcome(1, Lure::Kind::web));
        loop.spawn([](Loop& l, Time when) -> Task<> {
            co_await l.sleep(when);
            const std::array doors = {0, 1};
            l.finish_by(l.net().now() + 5s, doors);
        }(loop, stop));
        loop.run();
        visits = lure.counts().visits;
    }
    bool good = net.open == 0 && !net.closed_twice && net.now() <= stop + 5s;
    good = good && count(notes.text, "\"came\"") == visits && count(notes.text, "\"left\"") == visits;
    for (const Guest& guest : net.guests) {
        if (guest.taken != never) good = good && guest.closed != never && guest.closed - guest.taken <= limits.visit;
    }
    return good;
}

}  // namespace

int main(int argc, char** argv) {
    const unsigned count = argc > 1 ? static_cast<unsigned>(std::atoi(argv[1])) : 300;
    const unsigned first = argc > 2 ? static_cast<unsigned>(std::atoi(argv[2])) : 1;
    for (unsigned seed = first; seed < first + count; seed++) {
        bool good = false;
        try {
            good = storm(seed);
        } catch (const std::exception& problem) {
            std::println(stderr, "{}", problem.what());
        }
        if (!check(good)) {
            std::println(stderr, "with seed {}", seed);
            break;
        }
    }
    return result();
}
```
:::

:::solution fuzz/fuzz_lure.cpp
```cpp
// fuzz_lure.cpp - the input is what visitors say. The first byte picks the door and how it's cut into pieces.
#include <array>
#include <chrono>
#include <cstdint>
#include <cstdlib>
#include <string>

#include "core/lure.hpp"
#include "tests/sim.hpp"

using namespace std::chrono_literals;

extern "C" int LLVMFuzzerTestOneInput(const std::uint8_t* data, std::size_t size) {
    if (size == 0) return 0;
    const std::string text(reinterpret_cast<const char*>(data) + 1, size - 1);
    SimNet net({{.says = {{0s, text}}, .leaves = 1h, .door = data[0] % 2}}, data[0]);
    if (text.empty()) net.guests[0].says.clear();
    Notes notes;
    {
        Loop loop(net);
        Lure lure(loop, notes, Limits{});
        loop.spawn(lure.welcome(0, Lure::Kind::terminal));
        loop.spawn(lure.welcome(1, Lure::Kind::web));
        loop.spawn([](Loop& l) -> Task<> {
            co_await l.sleep(10min);
            const std::array doors = {0, 1};
            l.finish_by(l.net().now(), doors);
        }(loop));
        loop.run();
    }
    // Every line of the journal is plain ASCII, and only the program itself begins new ones.
    for (const char c : notes.text) {
        if ((c < 0x20 && c != '\n') || c == 0x7f) std::abort();
    }
    if (count(notes.text, "\n") != count(notes.text, "{\"time\":\"today\",\"visit\":")) std::abort();
    if (net.open != 0 || net.closed_twice || count(notes.text, "\"left\"") < 1) std::abort();
    return 0;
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
          - { cxx: g++-14, flags: '', sanitize: 'thread' }
          - { cxx: clang++-18, flags: '-stdlib=libc++', sanitize: '' }
    env: { CXX: '${{ matrix.cxx }}', CXXFLAGS: '${{ matrix.flags }}' }
    steps:
      - uses: actions/checkout@v7
      - run: sudo apt-get update && sudo apt-get install -y g++-14 clang-18 libc++-18-dev libc++abi-18-dev
      - run: cmake -B build -DSTRICT=ON -DSANITIZE=${{ matrix.sanitize }}
      - run: cmake --build build -j4
      - run: ctest --test-dir build --output-on-failure

  fuzz:
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@v7
      - run: sudo apt-get update && sudo apt-get install -y clang-19 libclang-rt-19-dev g++-14
      - run: cmake -B build -DFUZZ=ON -DSANITIZE=address,undefined
        env: { CXX: clang++-19 }
      - run: cmake --build build -j4 --target fuzz_lure
      - run: build/fuzz_lure -max_total_time=60
```
:::

## Self-check

> [!CHECK]
> - What's an invariant, and how is it different from a single test?
> - Why may nothing in a storm depend on the real clock?
> - Why did all the other tests miss the 286 milliseconds?
> - What did the real crowd find that no simulation could?

## Checkpoint

**emberlure is finished.** It talks to thousands of visitors in one thread, throws out whoever stays too long, can't be turned against you, stops in order, and has survived more bad visitors than most servers meet in a year.

In level 2, the visitors were strangers. In level 3, the **program** is a stranger: you'll run code that somebody else wrote, and make sure that it can't get out of its box.
