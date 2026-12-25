---
title: "F1.5: Fast, and still right"
group: "Level 1: Solid (cindersift)"
summary: Make the scanner several times faster with one big table, measure the worst case and not only the average, and prove it right against a simple program, a fuzzer and the real YARA.
decks: [cpp]
tags: [cpp, performance, fuzzing, testing]
---
## What you'll build

Nothing new, but the same thing faster, and with better proof. A new command says how fast it is. This is 100 MB of programs against 1000 rules:

```text
$ cindersift speed many.rules big.bin
1000 rules, 999 KB of table, 615.1 MB/s
```

Before this lesson, the same scan took 0.68 seconds. Now it's 0.23, and most of that is reading the file.

## What you'll learn

- Why the memory is what most programs wait for
- Turning a tree into one table
- The worst case, and who gets to choose it
- Four ways to check that a fast program is still right
- Continuous integration that does all of it for you

## Step 1: where does the time go?

The heart of the program so far is this loop from F1.1:

```cpp
std::uint32_t Matcher::step(std::uint32_t state, std::uint8_t byte) const {
    while (true) {
        const auto way = states_[state].next.find(byte);
        if (way != states_[state].next.end()) return way->second;
        if (state == 0) return 0;
        state = states_[state].back;
    }
}
```

For each byte of the file, there's a search in a `std::map`. A map is made of small pieces all over the memory, and each piece says where the next one is. The processor can add numbers in a fraction of a nanosecond. But when it needs something that isn't in its **cache**, it waits about a hundred times as long. So the time isn't spent thinking, it's spent waiting.

And the loop may go around several times for one byte.

## Step 2: one big table

All these questions can be answered **before** the first file is read. For each state and each byte, what's the next state? Write it into a table, with one row per state:

```text
            E  H  I  R  S  other
0  start    0  1  0  0  3  0
1  H        2  1  6  0  3  0
2  HE       0  1  0  8  3  0
3  S        0  4  0  0  3  0
...
```

In row 2, `R` leads to state 8, which is `HER`. Then the loop is this:

```cpp
std::uint32_t state = start_;
for (std::size_t i = 0; i < data.size(); i++) {
    state = next_[state + kind_[data[i]]];
    if (state < first_quiet_) report(state, i + 1, hit);
}
```

One look into the table per byte, no search and no way back. The ways back are already worked out in the table: a row starts as a copy of the row that its way back leads to, and then its own ways are written over it.

```cpp
// The full rows, from the start outwards. A byte that doesn't fit leads where it would lead from the state behind.
std::vector<std::uint32_t> full(states.size() * kinds_, 0);
std::vector<std::uint32_t> order = {0};
for (std::size_t i = 0; i < order.size(); i++) {
    const std::uint32_t from = order[i];
    State& state = states[from];
    const auto row = std::span(full).subspan(std::size_t{from} * kinds_, kinds_);
    if (from != 0) {
        std::ranges::copy(std::span(full).subspan(std::size_t{state.back} * kinds_, kinds_), row.begin());
        const auto& shorter = states[state.back].words;
        state.words.insert(state.words.end(), shorter.begin(), shorter.end());
    }
    for (const auto& [byte, to] : state.next) {
        states[to].back = from == 0 ? 0 : full[std::size_t{state.back} * kinds_ + kind_[byte]];
        row[kind_[byte]] = to;
        order.push_back(to);
    }
}
```

Three ideas keep the table small and the loop short:

- **Kinds of bytes.** Most of the 256 bytes occur in no word at all. They all behave in the same way, so they share a column. Capital and small letters share one too, so `fold` has gone from the loop.
- **A state is the place where its row begins.** That saves a multiplication for each byte.
- **Rows that report something come first.** Then one comparison tells if there's anything to do. That's rare, and the processor guesses it right nearly every time.

There's a price. The table takes more memory than the tree, and it grows with every rule. That's why the constructor checks the size **before** it asks for the memory:

```cpp
if (states.size() > max_table / sizeof(std::uint32_t) / kinds_) throw std::length_error("too many patterns for one table");
```

It divides and doesn't multiply. You know the reason from F1.3.

| Rules | Table | Speed |
|---|---|---|
| 100 | 236 KB | 588 MB/s |
| 1000 | 2.2 MB | 605 MB/s |
| 5000 | 11 MB | 584 MB/s |

The rules here are random texts. The largest table doesn't fit into the fast parts of the cache, and it hardly matters. In a normal file, words rarely get past their second letter, so nearly all the time is spent in a few rows near the start. **Measure before you worry.** A smaller table would have been our next idea, and it would have been work for nothing.

## Break it: fast and wrong

While building this, one line is easy to forget:

```cpp
state.words.insert(state.words.end(), shorter.begin(), shorter.end());
```

It says that whoever has read `SHE` has also read `HE`. Before, the loop with `shorter` did that. We took the line out. The program gets no slower, prints no message, and finds nearly everything. Only words that end inside of a longer one are missing.

```text
$ ./test_core 2>&1 | sort | uniq -c
   1531 tests/test_core.cpp:49: failed
      1 tests/test_core.cpp:24: failed
```

One of the examples noticed it, and 1,531 of the 3,000 random rounds. The random test was written in F1.1, for a completely different matcher. It doesn't care how the answer is found. **A test against a simple program lets you change everything inside.** Without it, you wouldn't dare to touch a loop like this.

## Step 3: the worst case

600 MB per second is the average. What's the worst that somebody can do? The file comes from an attacker, so ask it like one: when does the loop have the most work? When as many words as possible end at each byte. These are 126 rules with `AAA`, `AAAA` and so on, up to 128 letters, and a file of nothing but `A`:

```text
$ cindersift speed worst.rules worst.bin
126 rules, 1 KB of table, 0.1 MB/s
```

More than a thousand times slower. At each byte, 126 patterns are checked, letter by letter. A file of 256 MB would keep a thread busy for more than half an hour.

But is all this needed? The rule only asks **if** `$a` was found, and not how often. After the first time, we can stop checking it:

```cpp
const Target& target = targets_[word];
if (counts[target.slot] > 0 && !target.counted) return;                  // once is enough
```

`counted` is worked out once per rule, by looking for `#a` in its condition.

```text
$ cindersift speed worst.rules worst.bin
126 rules, 1 KB of table, 3.0 MB/s
```

That's still slow, but almost thirty times better, and it takes strange rules to get there at all. A file alone can't do it. If you use rules from people you don't know, run `speed` with such a file before you put them to work.

> [!TIP]
> Always note which sentence you can promise. Ours is: "The time grows with the size of the file, times the number of patterns that end at the same place." An average is no promise.

## Step 4: a fuzzer

Our random tests know what a pattern looks like. A **fuzzer** knows nothing. It changes bytes, watches which lines of the program get used, and keeps every input that reaches something new. The first line of its input is the rules, and the rest is the file:

```cpp
// The fast scanner and the simplest possible one must agree about every rule
std::vector<std::uint32_t> expected;
for (std::uint32_t r = 0; r < rules->size(); r++) {
    std::vector<std::uint64_t> counts;
    for (const Named& string : (*rules)[r].strings) {
        std::uint64_t count = 0;
        for (std::size_t at = 0; at < file.size(); at++) count += fits_at(string.pattern, bytes_of(file), at) ? 1 : 0;
        counts.push_back(count);
    }
    if (is_true((*rules)[r], counts, bytes_of(file))) expected.push_back(r);
}
if (Scanner(*std::move(rules)).scan(bytes_of(file)) != expected) std::abort();
```

It doesn't only wait for a crash. It also compares the scanner with the simple way, for **every** rule that the parser accepts.

```text
$ cmake -S . -B build-fuzz -DFUZZ=ON -DSANITIZE=address,undefined -DCMAKE_CXX_COMPILER=clang++-19
$ cmake --build build-fuzz --target fuzz_scan
$ mkdir -p corpus && build-fuzz/fuzz_scan -max_total_time=60 corpus
```

Our version ran 1.5 million inputs without finding anything. To see if it would find something at all, we gave it the version with the missing line. It needed 50 seconds. Test your tests now and then: a check that can't fail is worth nothing.

> [!NOTE]
> The fuzzer needs Clang 19 or newer. Clang 18 can't use `std::expected` with GCC's library, and its fuzzer doesn't fit together with Clang's own library. Apple's Clang comes without a fuzzer, so on a Mac, install LLVM with Homebrew.

## Step 5: ask the real one

Our language is a part of YARA's. So there's a program that must give the same answers, written by people who have never seen ours. If you can install it (`apt install yara` or `brew install yara`), compare them:

```bash
yara -r rules/demo.rules /usr/lib/python3 | sort > theirs.txt
cindersift scan rules/demo.rules /usr/lib/python3 |
    awk -F '  ' '{ print $1 " " $2 }' | sort > ours.txt
diff theirs.txt ours.txt
```

We did it with 400 random rules, full of `not`, counts, places and holes, and 3,684 files. Both programs reported the same 587,608 hits, and both took about 0.7 seconds. On `/usr/lib`, there was one difference: YARA follows links to files, and we don't. That was our decision in F1.4, so this difference is right.

YARA can do a lot more, such as regular expressions, jumps, modules for file formats. For real work, use it or its successor [YARA-X](https://virustotal.github.io/yara-x/). But now you know what's inside.

## Step 6: let somebody else do it

`.github/workflows/ci.yml` runs all this with each push: GCC and Clang, each sanitizer, and a minute of fuzzing. Two compilers with two different libraries find different mistakes, and the tests run on a computer that doesn't have your settings.

Look at the top of the file:

```yaml
permissions:
  contents: read
```

The programs that run there can read your code, and nothing else. If one of the tools gets taken over one day, it can't change your project.

```text
$ ctest --test-dir build
1/3 Test #1: core .............................   Passed    0.21 sec
2/3 Test #2: disk .............................   Passed    0.03 sec
3/3 Test #3: shape ............................   Passed    0.01 sec
100% tests passed, 0 tests failed out of 3
```

We ran the tests on Linux, with GCC 14 and Clang 18, and the workflow's commands by hand. We haven't tried a Mac.

## Practice

**1.** `kind_` holds numbers of one byte, from 0 to 255. How many kinds can there be, and what would happen if capital and small letters were kept apart?

:::answer
All bytes except the 26 small letters can have a number of their own, and one is for the rest. That's 231 at most, so it fits. Without `fold`, there could be 256 kinds plus the rest, which is 257. The last one would become 0 and be confused with "the rest", so one byte would never be found. When you change `fold`, this has to change too. The comment in the constructor says so, and a test with all 256 bytes would be better still.
:::

**2.** Write that test: words that contain every byte once, compared with the simple search.

:::hint
A word may contain any byte, zero too. Three bytes per word are enough. Small letters aren't found as small letters by `Matcher` alone, so leave them out.
:::

:::solution
```cpp
void test_every_byte() {
    std::vector<std::string> words;
    std::string text;
    for (int byte = 0; byte < 256; byte++) {
        if (byte >= 'a' && byte <= 'z') continue;
        words.push_back("<" + std::string(1, static_cast<char>(byte)) + ">");
        text += words.back();
    }
    check(find(words, text) == slow_find(words, text));
}
```

Put it into `test_core.cpp` and call it in `main`.
:::

**3.** Somebody suggests to skip files that didn't change since yesterday, by their date and size. It would make the daily scan a hundred times faster. What do you say?

:::answer
Every program can set the date of its files to whatever it likes, and keep the size the same. An attacker who knows about this simply does it, and it's one of the oldest tricks there is. A checksum of the contents would be safe, but to compute it, you have to read the whole file, and then you might as well scan it. And with new rules, old files have to be looked at again too.
:::

## The files

:::solution CMakeLists.txt
```cmake
cmake_minimum_required(VERSION 3.25)
project(cindersift VERSION 1.0.0 LANGUAGES CXX)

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

# core knows nothing about files and screens. disk knows nothing about rules. The program knows both.
add_library(core STATIC core/bytes.cpp core/matcher.cpp core/pattern.cpp core/parse.cpp core/scan.cpp)
target_link_libraries(core PUBLIC flags)
find_package(Threads REQUIRED)
add_library(disk STATIC disk/file.cpp disk/walk.cpp)
target_link_libraries(disk PUBLIC Threads::Threads)
target_link_libraries(disk PUBLIC flags)
add_executable(cindersift app/main.cpp)
target_link_libraries(cindersift PRIVATE core disk)
install(TARGETS cindersift)

enable_testing()
add_executable(test_core tests/test_core.cpp)
target_link_libraries(test_core PRIVATE core)
add_test(NAME core COMMAND test_core)
add_executable(test_disk tests/test_disk.cpp)
target_link_libraries(test_disk PRIVATE disk)
add_test(NAME disk COMMAND test_disk)
add_test(NAME shape COMMAND bash ${CMAKE_SOURCE_DIR}/tests/shape.sh ${CMAKE_SOURCE_DIR})

if(FUZZ)
  add_executable(fuzz_scan fuzz/fuzz_scan.cpp core/bytes.cpp core/matcher.cpp core/pattern.cpp core/parse.cpp core/scan.cpp)
  target_link_libraries(fuzz_scan PRIVATE flags)
  target_compile_options(fuzz_scan PRIVATE -fsanitize=fuzzer)
  target_link_options(fuzz_scan PRIVATE -fsanitize=fuzzer)
endif()
```
:::

:::solution core/matcher.hpp and core/matcher.cpp
```cpp
// matcher.hpp - finds many words in one pass (Aho and Corasick, 1975)
#ifndef CORE_MATCHER_HPP
#define CORE_MATCHER_HPP

#include <cstddef>
#include <cstdint>
#include <span>
#include <string>
#include <vector>

#include "core/bytes.hpp"

// Small letters become capitals, and all other bytes stay as they are.
constexpr std::uint8_t fold(std::uint8_t byte) { return byte >= 'a' && byte <= 'z' ? static_cast<std::uint8_t>(byte - 32) : byte; }

class Matcher {
public:
    // Finds the words in capitals and in small letters. No word may be empty.
    explicit Matcher(std::span<const std::string> words);

    // Calls hit(word, end) for every place where a word ends. end is the position behind it.
    template <typename Hit>
    void scan(Bytes data, Hit hit) const {
        std::uint32_t state = start_;
        for (std::size_t i = 0; i < data.size(); i++) {
            state = next_[state + kind_[data[i]]];
            if (state < first_quiet_) report(state, i + 1, hit);
        }
    }

    std::size_t memory() const { return next_.size() * sizeof(next_[0]); }

private:
    template <typename Hit>
    void report(std::uint32_t state, std::size_t end, Hit& hit) const {
        const std::uint32_t row = state / kinds_;
        for (std::uint32_t i = first_word_[row]; i < first_word_[row + 1]; i++) hit(words_[i], end);
    }

    // One big table: next_[state + kind of byte] is the next state. A state is the place where its row begins.
    // Rows in which a word is complete come first, so that one comparison tells whether there's anything to report.
    std::vector<std::uint32_t> next_;
    std::vector<std::uint8_t> kind_;                         // bytes that no word contains are all of one kind
    std::uint32_t kinds_ = 0;
    std::uint32_t start_ = 0;
    std::uint32_t first_quiet_ = 0;
    std::vector<std::uint32_t> first_word_;                  // row r reports words_[first_word_[r]] up to first_word_[r + 1]
    std::vector<std::uint32_t> words_;
};

#endif
```

```cpp
// matcher.cpp
#include "core/matcher.hpp"

#include <algorithm>
#include <map>
#include <stdexcept>

namespace {

constexpr std::size_t max_table = std::size_t{256} << 20;    // bytes

// The tree of all beginnings, only used to make the table
struct State {
    std::map<std::uint8_t, std::uint32_t> next;
    std::uint32_t back = 0;
    std::vector<std::uint32_t> words;                        // everything that ends here, shorter words too
};

std::vector<State> grow_tree(std::span<const std::string> words) {
    std::vector<State> states(1);
    for (std::uint32_t number = 0; number < words.size(); number++) {
        if (words[number].empty()) throw std::invalid_argument("an empty word is everywhere");
        std::uint32_t at = 0;
        for (const std::uint8_t raw : bytes_of(words[number])) {
            const auto next = static_cast<std::uint32_t>(states.size());
            const auto [way, is_new] = states[at].next.try_emplace(fold(raw), next);
            at = way->second;
            if (is_new) states.emplace_back();               // from here on way may point nowhere: the states may have moved
        }
        states[at].words.push_back(number);
    }
    return states;
}

}  // namespace

Matcher::Matcher(std::span<const std::string> words) : kind_(256, 0) {
    std::vector<State> states = grow_tree(words);

    // Give a number to every byte that occurs in a word. All others are number 0.
    std::vector<bool> used(256);
    for (const State& state : states) {
        for (const auto& [byte, to] : state.next) used[byte] = true;
    }
    kinds_ = 1;
    for (std::size_t byte = 0; byte < 256; byte++) {
        if (used[byte]) kind_[byte] = static_cast<std::uint8_t>(kinds_++);       // at most 230: there are no small letters
    }
    for (std::size_t byte = 'a'; byte <= 'z'; byte++) kind_[byte] = kind_[fold(static_cast<std::uint8_t>(byte))];
    if (states.size() > max_table / sizeof(std::uint32_t) / kinds_) throw std::length_error("too many patterns for one table");

    // The full rows, from the start outwards. A byte that doesn't fit leads where it would lead from the state behind.
    std::vector<std::uint32_t> full(states.size() * kinds_, 0);
    std::vector<std::uint32_t> order = {0};
    for (std::size_t i = 0; i < order.size(); i++) {
        const std::uint32_t from = order[i];
        State& state = states[from];
        const auto row = std::span(full).subspan(std::size_t{from} * kinds_, kinds_);
        if (from != 0) {
            std::ranges::copy(std::span(full).subspan(std::size_t{state.back} * kinds_, kinds_), row.begin());
            const auto& shorter = states[state.back].words;
            state.words.insert(state.words.end(), shorter.begin(), shorter.end());
        }
        for (const auto& [byte, to] : state.next) {
            states[to].back = from == 0 ? 0 : full[std::size_t{state.back} * kinds_ + kind_[byte]];
            row[kind_[byte]] = to;
            order.push_back(to);
        }
    }

    // Put the rows that report something first.
    std::ranges::stable_partition(order, [&](std::uint32_t s) { return !states[s].words.empty(); });
    std::vector<std::uint32_t> place(states.size());
    first_word_ = {0};
    for (std::uint32_t row = 0; row < order.size(); row++) {
        place[order[row]] = row * kinds_;
        if (states[order[row]].words.empty()) continue;
        words_.insert(words_.end(), states[order[row]].words.begin(), states[order[row]].words.end());
        first_word_.push_back(static_cast<std::uint32_t>(words_.size()));
        first_quiet_ = (row + 1) * kinds_;
    }
    next_.resize(full.size());
    for (std::size_t s = 0; s < states.size(); s++) {
        for (std::size_t k = 0; k < kinds_; k++) next_[place[s] + k] = place[full[s * kinds_ + k]];
    }
    start_ = place[0];
}
```
:::

:::solution core/scan.hpp and core/scan.cpp
```cpp
// scan.hpp - which rules fit these bytes?
#ifndef CORE_SCAN_HPP
#define CORE_SCAN_HPP

#include <cstdint>
#include <span>
#include <vector>

#include "core/bytes.hpp"
#include "core/matcher.hpp"
#include "core/rule.hpp"

// All rules, ready for use. It never changes, so many threads can use one at the same time.
class Scanner {
public:
    explicit Scanner(std::vector<Rule> rules);

    // The numbers of the rules that fit, in the order of the file they came from
    std::vector<std::uint32_t> scan(Bytes data) const;

    const Rule& rule(std::uint32_t number) const { return rules_.at(number); }
    std::size_t size() const { return rules_.size(); }
    std::size_t memory() const { return matcher_.memory(); }

private:
    struct Target {                      // one string of one rule
        std::uint32_t rule = 0;
        std::uint32_t string = 0;
        std::size_t start = 0;           // where its core begins
        std::size_t length = 0;          // of the core
        std::uint32_t slot = 0;          // where its results are kept
        bool counted = false;            // does the condition ask how often?
    };

    std::vector<Rule> rules_;
    std::vector<Target> targets_;
    std::vector<std::uint32_t> first_slot_;                  // of each rule
    Matcher matcher_;
};

// Is the condition true, if these strings were found that often? Only for a condition that parse_rules made.
bool is_true(const Rule& rule, std::span<const std::uint64_t> counts, Bytes data);

#endif
```

```cpp
// scan.cpp
#include "core/scan.hpp"

#include <algorithm>
#include <string>
#include <utility>

namespace {

template <typename... Cases>
struct Choose : Cases... {
    using Cases::operator()...;
};

std::vector<std::string> cores(const std::vector<Rule>& rules) {
    std::vector<std::string> words;
    for (const Rule& rule : rules) {
        for (const Named& string : rule.strings) words.push_back(core_of(string.pattern).word);
    }
    return words;
}

bool compare(std::uint64_t a, Order order, std::uint64_t b) {
    switch (order) {
        case Order::equal: return a == b;
        case Order::not_equal: return a != b;
        case Order::less: return a < b;
        case Order::less_equal: return a <= b;
        case Order::greater: return a > b;
        case Order::greater_equal: return a >= b;
    }
    return false;
}

bool asks_for_count(const Rule& rule, std::uint32_t string) {
    const auto is_it = [&](const Number& number) {
        const CountOf* count = std::get_if<CountOf>(&number);
        return count != nullptr && count->string == string;
    };
    return std::ranges::any_of(rule.condition, [&](const Part& part) {
        const Compare* compared = std::get_if<Compare>(&part);
        return compared != nullptr && (is_it(compared->left) || is_it(compared->right));
    });
}

}  // namespace

Scanner::Scanner(std::vector<Rule> rules) : rules_(std::move(rules)), matcher_(cores(rules_)) {
    std::uint32_t slot = 0;
    for (std::uint32_t r = 0; r < rules_.size(); r++) {
        first_slot_.push_back(slot);
        for (std::uint32_t s = 0; s < rules_[r].strings.size(); s++) {
            const Core core = core_of(rules_[r].strings[s].pattern);
            targets_.push_back({r, s, core.start, core.word.size(), slot++, asks_for_count(rules_[r], s)});
        }
    }
}

std::vector<std::uint32_t> Scanner::scan(Bytes data) const {
    std::vector<std::uint64_t> counts(targets_.size(), 0);
    matcher_.scan(data, [&](std::uint32_t word, std::size_t end) {
        const Target& target = targets_[word];
        if (counts[target.slot] > 0 && !target.counted) return;                  // once is enough
        const std::size_t before = target.length + target.start;                 // how far back the pattern begins
        if (end < before) return;
        if (fits_at(rules_[target.rule].strings[target.string].pattern, data, end - before)) counts[target.slot]++;
    });

    std::vector<std::uint32_t> fitting;
    for (std::uint32_t r = 0; r < rules_.size(); r++) {
        if (is_true(rules_[r], std::span(counts).subspan(first_slot_[r], rules_[r].strings.size()), data)) fitting.push_back(r);
    }
    return fitting;
}

bool is_true(const Rule& rule, std::span<const std::uint64_t> counts, Bytes data) {
    const auto value = [&](const Number& number) {
        return std::visit(Choose{[](Fixed n) { return n.value; }, [&](FileSize) { return std::uint64_t{data.size()}; },
                                 [&](CountOf n) { return counts[n.string]; }},
                          number);
    };

    // Every part only needs parts that come before it, so one walk through the list is enough.
    std::vector<bool> truth;
    truth.reserve(rule.condition.size());
    for (const Part& part : rule.condition) {
        truth.push_back(std::visit(Choose{
            [&](Found p) { return counts[p.string] > 0; },
            [&](FoundAt p) { return fits_at(rule.strings[p.string].pattern, data, p.place); },
            [&](const Compare& p) { return compare(value(p.left), p.order, value(p.right)); },
            [&](OfThem p) { return static_cast<std::uint64_t>(std::ranges::count_if(counts, [](std::uint64_t n) { return n > 0; })) >= p.count; },
            [&](Not p) { return !truth[p.part]; },
            [&](And p) { return truth[p.left] && truth[p.right]; },
            [&](Or p) { return truth[p.left] || truth[p.right]; },
        }, part));
    }
    return !truth.empty() && truth.back();
}
```
:::

:::solution app/main.cpp
```cpp
// main.cpp - the command line
#include <algorithm>
#include <cerrno>
#include <charconv>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <exception>
#include <format>
#include <print>
#include <span>
#include <stdexcept>
#include <string>
#include <string_view>
#include <system_error>
#include <thread>
#include <utility>
#include <vector>

#include "core/bytes.hpp"
#include "core/matcher.hpp"
#include "core/parse.hpp"
#include "core/scan.hpp"
#include "disk/crew.hpp"
#include "disk/file.hpp"
#include "disk/walk.hpp"

namespace {

constexpr std::string_view help =
    "usage: cindersift COMMAND ...\n"
    "  find FILE WORD...                where are these words?\n"
    "  rules RULES                      check a file with rules\n"
    "  scan [--json] [--threads N] [--max MB] RULES PATH...\n"
    "                                   which rules fit these files and folders?\n"
    "  speed RULES FILE                 how fast is it?\n"
    "";

struct UsageError : std::runtime_error {
    using std::runtime_error::runtime_error;
};

using Words = std::span<const std::string>;

// The whole file, or an exception that says which file it was
std::vector<std::uint8_t> load(const std::string& path, std::size_t limit = default_limit) {
    std::vector<std::uint8_t> data;
    try {
        read_file(path, data, limit);
    } catch (const std::exception& problem) {
        throw std::runtime_error(printable(path) + ": " + problem.what());
    }
    return data;
}

int find(Words words) {
    if (words.size() < 2) throw UsageError("find needs a file and a word");
    const Words wanted = words.subspan(1);
    const Matcher matcher(wanted);
    const std::vector<std::uint8_t> data = load(words[0]);
    std::uint64_t count = 0;
    matcher.scan(data, [&](std::uint32_t word, std::size_t end) {
        if (count++ < 20) std::println("{:>10}  {}", end - wanted[word].size(), printable(wanted[word]));
    });
    std::println("{} found", count);
    return count > 0 ? 1 : 0;
}

std::vector<Rule> load_rules(const std::string& path) {
    const std::vector<std::uint8_t> data = load(path, std::size_t{16} << 20);
    auto rules = parse_rules(std::string(data.begin(), data.end()));
    if (!rules) throw std::runtime_error(path + ":" + std::to_string(rules.error().line) + ": " + rules.error().message);
    if (rules->empty()) throw std::runtime_error(path + ": no rules in there");
    return *std::move(rules);
}

int rules(Words words) {
    if (words.size() != 1) throw UsageError("rules needs one file");
    for (const Rule& rule : load_rules(words[0])) {
        std::println("{:<20} {:>2} strings, {:>2} parts  {}", rule.name, rule.strings.size(), rule.condition.size(), printable(rule.about));
    }
    return 0;
}

struct Options {
    bool json = false;
    unsigned threads = std::clamp(std::thread::hardware_concurrency(), 1u, 64u);
    std::size_t max = default_limit;
};

std::size_t to_number(const std::string& word, std::size_t most) {
    std::size_t value = 0;
    const char* const end = word.data() + word.size();
    const auto [stop, error] = std::from_chars(word.data(), end, value);
    if (error != std::errc() || stop != end || value == 0 || value > most) throw UsageError("not a number from 1 to " + std::to_string(most) + ": " + word);
    return value;
}

Options take_options(Words& words) {
    Options options;
    while (!words.empty() && words[0].starts_with("--")) {
        const std::string name = words[0];
        words = words.subspan(1);
        if (name == "--") break;
        if (name == "--json") {
            options.json = true;
            continue;
        }
        if (words.empty()) throw UsageError(name + " needs a value");
        if (name == "--threads") options.threads = static_cast<unsigned>(to_number(words[0], 64));
        else if (name == "--max") options.max = to_number(words[0], 4096) << 20;
        else throw UsageError("unknown option " + name);
        words = words.subspan(1);
    }
    return options;
}

// Text between quotes, as JSON wants it. Bytes that aren't ASCII are shown as the character with that number.
std::string json_text(std::string_view text) {
    std::string result = "\"";
    for (const char c : text) {
        const auto byte = static_cast<unsigned char>(c);
        if (c == '"' || c == '\\') (result += '\\') += c;
        else if (byte < 0x20 || byte >= 0x7f) result += std::format("\\u{:04x}", byte);
        else result += c;
    }
    return result + '"';
}

int scan(Words words) {
    const Options options = take_options(words);
    if (words.size() < 2) throw UsageError("scan needs a file with rules and something to scan");
    const Scanner scanner(load_rules(words[0]));

    std::vector<std::string> files;
    std::vector<Problem> problems;
    for (const std::string& path : words.subspan(1)) {
        FileList list = find_files(path);
        files.insert(files.end(), list.files.begin(), list.files.end());
        problems.insert(problems.end(), list.problems.begin(), list.problems.end());
    }

    struct Outcome {
        std::vector<std::uint32_t> rules;
        std::string problem;
    };
    std::vector<Outcome> outcomes(files.size());             // every job writes only to its own place
    share_work(files.size(), options.threads, [&] {
        return [&, data = std::vector<std::uint8_t>()](std::size_t i) mutable {
            try {
                read_file(files[i], data, options.max);
                outcomes[i].rules = scanner.scan(data);
            } catch (const std::bad_alloc&) {
                throw;
            } catch (const std::exception& problem) {
                outcomes[i].problem = problem.what();        // one bad file doesn't stop the rest
            }
        };
    });

    std::size_t found = 0;
    for (std::size_t i = 0; i < files.size(); i++) {
        if (!outcomes[i].problem.empty()) problems.push_back({files[i], outcomes[i].problem});
        for (const std::uint32_t number : outcomes[i].rules) {
            const Rule& rule = scanner.rule(number);
            found++;
            if (options.json) std::println("{{\"rule\":{},\"file\":{},\"about\":{}}}", json_text(rule.name), json_text(files[i]), json_text(rule.about));
            else std::println("{}  {}  {}", rule.name, printable(files[i]), printable(rule.about));
        }
    }
    for (const Problem& problem : problems) std::println(stderr, "! {}: {}", printable(problem.path), problem.reason);
    std::println(stderr, "{} files, {} hits, {} problems", files.size(), found, problems.size());
    if (!problems.empty()) return 2;                         // "nothing found" would be a lie
    return found > 0 ? 1 : 0;
}

int speed(Words words) {
    if (words.size() != 2) throw UsageError("speed needs a file with rules and a file to scan");
    const Scanner scanner(load_rules(words[0]));
    const std::vector<std::uint8_t> data = load(words[1]);
    double best = 0;
    for (int round = 0; round < 5; round++) {
        const auto start = std::chrono::steady_clock::now();
        const std::size_t fitting = scanner.scan(data).size();
        const std::chrono::duration<double> taken = std::chrono::steady_clock::now() - start;
        if (fitting <= scanner.size()) best = std::max(best, static_cast<double>(data.size()) / 1e6 / taken.count());
    }
    std::println("{} rules, {} KB of table, {:.1f} MB/s", scanner.size(), scanner.memory() / 1024, best);
    return 0;
}

struct Command {
    std::string_view name;
    int (*run)(Words);
};

constexpr Command commands[] = {
    {"find", find},
    {"rules", rules},
    {"scan", scan},
    {"speed", speed},
};

int run(Words words) {
    if (words.empty()) throw UsageError("what should I do?");
    if (words[0] == "--help") {
        std::print("{}", help);
        return 0;
    }
    for (const Command& command : commands) {
        if (command.name == words[0]) return command.run(words.subspan(1));
    }
    throw UsageError("unknown command " + words[0]);
}

}  // namespace

int main(int argc, char** argv) {
    try {
        const std::vector<std::string> words(argv + std::min(argc, 1), argv + argc);
        const int code = run(words);
        if (std::fflush(stdout) != 0) throw std::system_error(errno, std::generic_category(), "can't write the result");
        return code;
    } catch (const UsageError& problem) {
        std::print(stderr, "cindersift: {}\n{}", problem.what(), help);
    } catch (const std::exception& problem) {
        std::println(stderr, "cindersift: {}", problem.what());
    }
    return 2;
}
```
:::

:::solution fuzz/fuzz_scan.cpp
```cpp
// fuzz_scan.cpp - the first line break divides the input: rules in front of it, the file behind it
#include <algorithm>
#include <cstdint>
#include <cstdlib>
#include <string_view>

#include "core/parse.hpp"
#include "core/scan.hpp"

extern "C" int LLVMFuzzerTestOneInput(const std::uint8_t* data, std::size_t size) {
    const std::string_view all(reinterpret_cast<const char*>(data), size);
    const auto cut = all.find('\n');
    auto rules = parse_rules(all.substr(0, cut));
    if (!rules) return 0;
    const std::string_view file = cut == std::string_view::npos ? "" : all.substr(cut + 1);

    // The fast scanner and the simplest possible one must agree about every rule
    std::vector<std::uint32_t> expected;
    for (std::uint32_t r = 0; r < rules->size(); r++) {
        std::vector<std::uint64_t> counts;
        for (const Named& string : (*rules)[r].strings) {
            std::uint64_t count = 0;
            for (std::size_t at = 0; at < file.size(); at++) count += fits_at(string.pattern, bytes_of(file), at) ? 1 : 0;
            counts.push_back(count);
        }
        if (is_true((*rules)[r], counts, bytes_of(file))) expected.push_back(r);
    }
    if (Scanner(*std::move(rules)).scan(bytes_of(file)) != expected) std::abort();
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
      - run: cmake --build build -j4 --target fuzz_scan
      - run: build/fuzz_scan -max_total_time=60
```
:::

## Self-check

> [!CHECK]
> - Why is a table faster than a map, if both give the same answer?
> - What does a test against a simple program allow you to do?
> - Who chooses the worst case in your last program?
> - What does the fuzzer check, apart from crashes?

## Checkpoint

**cindersift is finished.** It's a scanner with a language of its own, it uses all your cores, keeps up with the best-known tool of its kind on simple rules, and tells you honestly what it couldn't see. You split a program into a core and an outside, wrote a parser that strangers can't break, and changed the heart of it without fear.

Level 1 was about a program that starts, works and ends. The next level is about one that never ends.
