---
title: "F1.3: True or false"
group: "Level 1: Solid (cindersift)"
summary: Bring rules and bytes together - patterns with holes, capital and small letters, counts and places, and numbers that are too big for the computer.
decks: [cpp]
tags: [cpp, parsing, secure-coding]
---
## What you'll build

The rules get their answers:

```text
$ cindersift scan rules/demo.rules samples/eicar.txt samples/pictures/*.jpg samples/site/*.php
antivirus_test  samples/eicar.txt  the harmless file with which virus scanners are tested
disguised_program  samples/pictures/holiday.jpg  a program that begins like a picture
web_shell  samples/site/help.php  a web page that runs commands for whoever asks
```

`cat.jpg` is an ordinary picture, and nothing is said about it. `holiday.jpg` starts in the same way, but there's a program behind it. The rule that noticed it:

```text
rule disguised_program {
    meta:
        about = "a program that begins like a picture"
    strings:
        $jpeg = { FF D8 FF E? }
        $dos = "This program cannot be run in DOS mode"
        $linux = { 7F 45 4C 46 0? 01 01 }
    condition:
        $jpeg at 0 and ($dos or $linux)
}
```

## What you'll learn

- `std::visit` with one lambda per case, so that the compiler checks if you forgot one
- Finding a pattern by its core, and checking the rest
- Overflow: how a rule falls silent without a message
- Bits, masks, and the wrong way to ignore capital letters

## Break it: a number that's too big

A rule should work for files of any size, and somebody thinks: I'll take a number that's surely big enough. So the rule gets `filesize < 17592186044416MB`. The short way to read this:

```cpp
std::uint64_t size_of(const std::string& word) {
    std::uint64_t value = std::stoull(word);
    if (word.ends_with("KB")) value *= 1024;
    if (word.ends_with("MB")) value *= 1024 * 1024;
    return value;
}
```

```text
$ ./sizes
filesize < 64KB               means smaller than 65536
filesize < 200MB              means smaller than 209715200
filesize < 17592186044416MB   means smaller than 0
filesize < 20000000000000MB   means smaller than 2524775926290448384
filesize < 12abc              means smaller than 12
filesize < 0x10               means smaller than 0
```

Look at the third line, which is this very number. The result has no room in 64 bits, and what's left over is **0**. No file is smaller than 0 bytes, so this rule will never be true. There's no crash and no message. For numbers without a sign, C++ even says that this is how it has to be, so no sanitizer complains by default.

The last two are wrong as well. `12abc` becomes 12, and `0x10` becomes 0, because `stoull` stops at the first character that it doesn't like.

In most programs, a wrong number is noticed at some time. A rule that's never true looks **exactly like a clean computer**. That's why our lexer, back in F1.2, refuses all of this:

```text
$ cindersift rules big.rules
cindersift: big.rules:3: 20000000000000MB is too big
```

Whenever a program protects something, ask about each mistake: would anybody notice?

## Step 1: get everything ready

The `Scanner` takes all rules once and builds one matcher from the strings of **all** of them:

```cpp
Scanner::Scanner(std::vector<Rule> rules) : rules_(std::move(rules)), matcher_(cores(rules_)) {
    std::uint32_t slot = 0;
    for (std::uint32_t r = 0; r < rules_.size(); r++) {
        first_slot_.push_back(slot);
        for (std::uint32_t s = 0; s < rules_[r].strings.size(); s++) {
            const Core core = core_of(rules_[r].strings[s].pattern);
            targets_.push_back({r, s, core.start, core.word.size(), slot++});
        }
    }
}
```

The matcher only says "word 17 ends here". A `Target` knows what that means: which rule, which string, and where the core begins inside of the pattern.

After the constructor, a scanner never changes. All its functions are `const`, and what a scan needs to remember is in local variables. That looks like a matter of taste today. In the next lesson, eight threads use the same scanner at once, and nothing needs a lock.

## Step 2: from the core to the pattern

```cpp
std::vector<std::uint32_t> Scanner::scan(Bytes data) const {
    std::vector<std::uint64_t> counts(targets_.size(), 0);
    matcher_.scan(data, [&](std::uint32_t word, std::size_t end) {
        const Target& target = targets_[word];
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
```

A pattern `{ ?? 4? 41 42 43 ?? }` has the core `41 42 43`. When that's found, the pattern should begin two bytes earlier. But the core may be at the very start of the file, and then there's nothing two bytes earlier. `end - before` would be below zero, and for a `size_t` that's a number with 20 digits. So there's an `if` in front of the subtraction.

```cpp
bool fits_at(const Pattern& pattern, Bytes data, std::size_t start) {
    if (start > data.size() || pattern.size() > data.size() - start) return false;
    for (std::size_t i = 0; i < pattern.size(); i++) {
        if (!pattern[i].fits(data[start + i])) return false;
    }
    return true;
}
```

This function has the same care. `start + pattern.size() > data.size()` is what most people would write. But `start` can come from a rule, `$a at 18446744073709551615`, and then the sum goes around to a small number, and the program reads far outside of the file. **Compare with what's left, and don't add to what a stranger chose.** The first condition makes sure that the subtraction can't go wrong.

## Step 3: capital and small letters

The matcher now makes capitals out of all small letters, in the words and in the file:

```cpp
// Small letters become capitals, and all other bytes stay as they are.
constexpr std::uint8_t fold(std::uint8_t byte) { return byte >= 'a' && byte <= 'z' ? static_cast<std::uint8_t>(byte - 32) : byte; }
```

So it finds more than it should: `$a = "alpha"` without `nocase` is also reported for `ALPHA`. `fits_at` then looks at the real bytes and says no. This two-step way is common in fast programs: first something quick that **never misses anything** but may report too much, then something exact.

There's a famous short cut for `fold`. In ASCII, `a` and `A` differ in one bit, so set that bit in both and compare:

```cpp
for (std::size_t i = 0; i < a.size(); i++) {
    if ((a[i] | 0x20) != (b[i] | 0x20)) return false;
}
return true;
```

```text
$ ./nocase
Password / PASSWORD   true
user@home / user`home true
a[0] / a{0}           true
```

`@` and the backtick also differ in this bit only, and so do `[` and `{`. It works for letters and is wrong for a few signs, so it survives most tests. That's why `text_pattern` asks `is_letter` before it leaves the bit out of the mask.

> [!NOTE]
> All this is about ASCII. `nocase` doesn't know that `é` and `É` belong together. YARA doesn't either: a rule works with bytes, and the same letter has different bytes in different encodings.

## Step 4: the answer

A condition is a list, and each part only needs parts that stand before it. So there's no recursion. Go through the list once, and write down for each part whether it's true:

```cpp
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
```

`std::visit` calls the lambda that fits the type of the part. `Choose` is three lines that put many lambdas into one object:

```cpp
template <typename... Cases>
struct Choose : Cases... {
    using Cases::operator()...;
};
```

What do you get for this strange notation? Suppose you add a new kind of part next month and forget it here. **The program doesn't compile.** With a `switch` over numbers or a chain of `if`s, it would compile and do nothing.

`compare` has no `default:` for the same reason. GCC and Clang then warn when a value of the `enum` is missing.

## Step 5: what's a count?

`#a > 3` asks how often `$a` was found. How often is `AA` in `AAAA`? We say three times, because it begins at three places. Any answer would do, but there has to be **one**, written down in a test. YARA counts the same way.

## Step 6: the simple program again

In F1.1, a simple search checked the clever one. The same works for patterns with holes:

```cpp
void test_scan_against_slow() {
    std::mt19937 random(2);
    for (int round = 0; round < 2000; round++) {
        Pattern pattern;
        const std::size_t length = random() % 6 + 3;
        for (std::size_t i = 0; i < length; i++) {
            const bool fixed = i < 3 || random() % 2 == 0;
            const Pattern letter = text_pattern(std::string(1, static_cast<char>("abAB"[random() % 4])), random() % 2 == 0);
            pattern.push_back(fixed ? letter[0] : Cell{0, 0});
        }
        std::rotate(pattern.begin(), pattern.begin() + static_cast<std::ptrdiff_t>(random() % length), pattern.end());
        if (core_of(pattern).word.empty()) continue;
        std::string text;
        for (std::size_t i = random() % 80; i > 0; i--) text += "abAB"[random() % 4];
        std::uint64_t count = 0;
        for (std::size_t at = 0; at < text.size(); at++) count += fits_at(pattern, bytes_of(text), at) ? 1 : 0;
        const Rule rule{"r", "", {{"p", pattern}}, {Compare{CountOf{0}, Order::equal, Fixed{count}}}};
        check(Scanner({rule}).scan(bytes_of(text)).size() == 1);
    }
}
```

The simple way is to ask `fits_at` at every place. The test then builds a rule that says `#p == ` this number, and expects that the scanner agrees. Text and patterns consist of `a`, `b`, `A` and `B` only, so that the case matters all the time.

```text
$ ctest --test-dir build
1/2 Test #1: core .............................   Passed    0.19 sec
2/2 Test #2: shape ............................   Passed    0.01 sec
100% tests passed, 0 tests failed out of 2
```

## Practice

**1.** Write a rule for a PDF file that runs JavaScript when it's opened. A PDF begins with `%PDF-`. Look for `/JavaScript` and `/OpenAction`.

:::solution
```text
rule pdf_with_script {
    meta:
        about = "a PDF that runs a script when it's opened"
    strings:
        $pdf = "%PDF-"
        $script = "/JavaScript"
        $open = "/OpenAction"
    condition:
        $pdf at 0 and $script and $open
}
```

There are honest PDF files that do this, such as forms that calculate something. A hit is a reason to look, and not a verdict. And a PDF can hide these words by packing its parts, so no hit doesn't mean that it's clean.
:::

**2.** What does `rule r { condition: not filesize > 0 }` find? Does the scanner need any string for it?

:::answer
Empty files. A rule needs no strings, only a condition. The matcher then has no words, stays in its first state and reports nothing.
:::

**3.** The rule `private_key` looks for `-----BEGIN ` and ` PRIVATE KEY-----` separately. Which wrong hits can that give, and why isn't it one text?

:::answer
Between the two there's a word that varies, such as `RSA`, `EC` or `OPENSSH`, or nothing. As two strings, they may be far apart: a program that reads keys often contains both. On our computer, the rule found the Python module `ssh.py` for this reason. YARA has jumps such as `[0-20]` inside of `{ }` for it, and that's a good extension if you want one.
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
add_library(disk STATIC disk/file.cpp)
target_link_libraries(disk PUBLIC flags)
add_executable(cindersift app/main.cpp)
target_link_libraries(cindersift PRIVATE core disk)
install(TARGETS cindersift)

enable_testing()
add_executable(test_core tests/test_core.cpp)
target_link_libraries(test_core PRIVATE core)
add_test(NAME core COMMAND test_core)
add_test(NAME shape COMMAND bash ${CMAKE_SOURCE_DIR}/tests/shape.sh ${CMAKE_SOURCE_DIR})
```
:::

:::solution core/matcher.hpp and core/matcher.cpp
```cpp
// matcher.hpp - finds many words in one pass (Aho and Corasick, 1975)
#ifndef CORE_MATCHER_HPP
#define CORE_MATCHER_HPP

#include <cstddef>
#include <cstdint>
#include <map>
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
        std::uint32_t state = 0;
        for (std::size_t i = 0; i < data.size(); i++) {
            state = step(state, fold(data[i]));
            for (std::uint32_t s = state; s != 0; s = states_[s].shorter) {
                for (const std::uint32_t word : states_[s].words) hit(word, i + 1);
            }
        }
    }

private:
    struct State {
        std::map<std::uint8_t, std::uint32_t> next;          // where each byte leads
        std::uint32_t back = 0;                              // the longest end of this state that is a state too
        std::uint32_t shorter = 0;                           // the longest end that is a whole word
        std::vector<std::uint32_t> words;                    // the words that are complete here
    };

    std::uint32_t step(std::uint32_t state, std::uint8_t byte) const;

    std::vector<State> states_;                              // number 0 is the start
};

#endif
```

```cpp
// matcher.cpp
#include "core/matcher.hpp"

#include <stdexcept>

Matcher::Matcher(std::span<const std::string> words) : states_(1) {
    // 1. A tree of all beginnings: words with the same beginning share their states.
    for (std::uint32_t number = 0; number < words.size(); number++) {
        if (words[number].empty()) throw std::invalid_argument("an empty word is everywhere");
        std::uint32_t at = 0;
        for (const std::uint8_t raw : bytes_of(words[number])) {
            const std::uint8_t byte = fold(raw);
            const auto next = static_cast<std::uint32_t>(states_.size());
            const auto [way, is_new] = states_[at].next.try_emplace(byte, next);
            at = way->second;
            if (is_new) states_.emplace_back();              // from here on way may point nowhere: the states may have moved
        }
        states_[at].words.push_back(number);
    }

    // 2. Where to go on when a byte doesn't fit. States nearer to the start come first, because the others need them.
    std::vector<std::uint32_t> order = {0};
    for (std::size_t i = 0; i < order.size(); i++) {
        const std::uint32_t from = order[i];
        for (const auto& [byte, to] : states_[from].next) {
            const std::uint32_t back = from == 0 ? 0 : step(states_[from].back, byte);
            states_[to].back = back;
            states_[to].shorter = states_[back].words.empty() ? states_[back].shorter : back;
            order.push_back(to);
        }
    }
}

std::uint32_t Matcher::step(std::uint32_t state, std::uint8_t byte) const {
    while (true) {
        const auto way = states_[state].next.find(byte);
        if (way != states_[state].next.end()) return way->second;
        if (state == 0) return 0;
        state = states_[state].back;
    }
}
```
:::

:::solution core/pattern.hpp and core/pattern.cpp
```cpp
// pattern.hpp - what a rule looks for: bytes, some of which may vary
#ifndef CORE_PATTERN_HPP
#define CORE_PATTERN_HPP

#include <cstddef>
#include <cstdint>
#include <string>
#include <string_view>
#include <vector>

#include "core/bytes.hpp"

// A byte fits if it equals value in all the bits that are set in mask.
struct Cell {
    std::uint8_t value = 0;
    std::uint8_t mask = 0xff;
    constexpr bool fits(std::uint8_t byte) const { return (byte & mask) == value; }
    bool operator==(const Cell&) const = default;
};

using Pattern = std::vector<Cell>;

inline constexpr std::size_t max_pattern = 128;
inline constexpr std::size_t min_core = 3;

Pattern text_pattern(std::string_view text, bool any_case);

// The longest run of cells that stand for one byte, or for one letter in both cases. The matcher looks for this part.
struct Core {
    std::size_t start = 0;
    std::string word;
};
Core core_of(const Pattern& pattern);

// Does the pattern fit at this place? start may lie anywhere, outside of data too.
bool fits_at(const Pattern& pattern, Bytes data, std::size_t start);

#endif
```

```cpp
// pattern.cpp
#include "core/pattern.hpp"

namespace {

constexpr std::uint8_t case_bit = 0x20;                      // the only bit in which 'a' and 'A' differ

constexpr bool is_letter(std::uint8_t byte) { return (byte >= 'a' && byte <= 'z') || (byte >= 'A' && byte <= 'Z'); }

constexpr bool is_fixed(Cell cell) {
    return cell.mask == 0xff || (cell.mask == static_cast<std::uint8_t>(~case_bit) && is_letter(cell.value));
}

}  // namespace

Pattern text_pattern(std::string_view text, bool any_case) {
    Pattern pattern;
    for (const std::uint8_t byte : bytes_of(text)) {
        const auto mask = static_cast<std::uint8_t>(any_case && is_letter(byte) ? ~case_bit : 0xff);
        pattern.push_back({static_cast<std::uint8_t>(byte & mask), mask});
    }
    return pattern;
}

Core core_of(const Pattern& pattern) {
    Core best;
    Core current;
    for (std::size_t i = 0; i < pattern.size(); i++) {
        if (!is_fixed(pattern[i])) {
            current = {i + 1, ""};
            continue;
        }
        current.word += static_cast<char>(pattern[i].value);
        if (current.word.size() > best.word.size()) best = current;
    }
    return best;
}

bool fits_at(const Pattern& pattern, Bytes data, std::size_t start) {
    if (start > data.size() || pattern.size() > data.size() - start) return false;
    for (std::size_t i = 0; i < pattern.size(); i++) {
        if (!pattern[i].fits(data[start + i])) return false;
    }
    return true;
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

private:
    struct Target {                      // one string of one rule
        std::uint32_t rule = 0;
        std::uint32_t string = 0;
        std::size_t start = 0;           // where its core begins
        std::size_t length = 0;          // of the core
        std::uint32_t slot = 0;          // where its results are kept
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

}  // namespace

Scanner::Scanner(std::vector<Rule> rules) : rules_(std::move(rules)), matcher_(cores(rules_)) {
    std::uint32_t slot = 0;
    for (std::uint32_t r = 0; r < rules_.size(); r++) {
        first_slot_.push_back(slot);
        for (std::uint32_t s = 0; s < rules_[r].strings.size(); s++) {
            const Core core = core_of(rules_[r].strings[s].pattern);
            targets_.push_back({r, s, core.start, core.word.size(), slot++});
        }
    }
}

std::vector<std::uint32_t> Scanner::scan(Bytes data) const {
    std::vector<std::uint64_t> counts(targets_.size(), 0);
    matcher_.scan(data, [&](std::uint32_t word, std::size_t end) {
        const Target& target = targets_[word];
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
#include <cstdint>
#include <cstdio>
#include <exception>
#include <print>
#include <span>
#include <stdexcept>
#include <string>
#include <string_view>
#include <system_error>
#include <vector>

#include "core/bytes.hpp"
#include "core/matcher.hpp"
#include "core/parse.hpp"
#include "core/scan.hpp"
#include "disk/file.hpp"

namespace {

constexpr std::string_view help =
    "usage: cindersift COMMAND ...\n"
    "  find FILE WORD...                where are these words?\n"
    "  rules RULES                      check a file with rules\n"
    "  scan RULES FILE...               which rules fit these files?\n"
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

int scan(Words words) {
    if (words.size() < 2) throw UsageError("scan needs a file with rules and a file to scan");
    const Scanner scanner(load_rules(words[0]));
    int result = 0;
    for (const std::string& path : words.subspan(1)) {
        const std::vector<std::uint8_t> data = load(path);
        for (const std::uint32_t number : scanner.scan(data)) {
            std::println("{}  {}  {}", scanner.rule(number).name, printable(path), printable(scanner.rule(number).about));
            result = 1;
        }
    }
    return result;
}

struct Command {
    std::string_view name;
    int (*run)(Words);
};

constexpr Command commands[] = {
    {"find", find},
    {"rules", rules},
    {"scan", scan},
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

:::solution tests/test_core.cpp
```cpp
// test_core.cpp
#include <algorithm>
#include <random>
#include <stdexcept>
#include <string>
#include <vector>

#include "core/bytes.hpp"
#include "core/matcher.hpp"
#include "core/parse.hpp"
#include "core/scan.hpp"
#include "tests/check.hpp"
#include "tests/slow.hpp"

namespace {

Hits find(const std::vector<std::string>& words, std::string_view text) {
    Hits hits;
    Matcher(words).scan(bytes_of(text), [&](std::uint32_t word, std::size_t end) { hits.insert({word, end}); });
    return hits;
}

void test_matcher() {
    check(find({"HE", "SHE", "HIS", "HERS"}, "USHERS") == Hits{{1, 4}, {0, 4}, {3, 6}});
    check(find({"AA"}, "AAAA") == Hits{{0, 2}, {0, 3}, {0, 4}});
    check(find({"SAME", "SAME"}, "SAME") == Hits{{0, 4}, {1, 4}});
    check(find({"X"}, "").empty() && find({}, "anything").empty());
    check(find({std::string("A\0B", 3), "\xff\xfe"}, std::string_view("..A\0B\xff\xfe", 7)) == Hits{{0, 5}, {1, 7}});

    bool refused = false;
    try {
        find({"A", ""}, "A");
    } catch (const std::invalid_argument&) {
        refused = true;
    }
    check(refused);

    // Many small texts with few letters, so that words overlap in every possible way
    std::mt19937 random(1);
    const auto word = [&](std::size_t longest) {
        std::string text;
        for (std::size_t n = random() % longest + 1; n > 0; n--) text += static_cast<char>('A' + random() % 3);
        return text;
    };
    for (int round = 0; round < 3000; round++) {
        std::vector<std::string> words;
        for (std::size_t n = random() % 8 + 1; n > 0; n--) words.push_back(word(5));
        const std::string text = word(60);
        check(find(words, text) == slow_find(words, text));
    }
}

std::string rule(const std::string& strings, const std::string& condition) {
    return "rule r {\n strings:\n" + strings + "\n condition:\n" + condition + "\n}\n";
}

const std::string two = "$a = \"alpha\" $b = \"beta\" nocase";

void test_patterns() {
    check(text_pattern("aB1", false) == Pattern{{'a', 0xff}, {'B', 0xff}, {'1', 0xff}});
    check(text_pattern("aB1", true) == Pattern{{'A', 0xdf}, {'B', 0xdf}, {'1', 0xff}});
    const Pattern pattern = {{1, 0xff}, {0, 0}, {'a', 0xff}, {'B', 0xdf}, {'3', 0xff}, {0x10, 0xf0}, {7, 0xff}};
    check(core_of(pattern).start == 2 && core_of(pattern).word == "aB3");
    check(core_of({}).word.empty());
}

void test_parse() {
    const auto good = parse_rules("// two rules\n" + rule("$x = { 4D 5a ?? 0? 4? 01 02 03 } $y = \"q\\\"\\x41\\n\"", "$x at 0x10 or #y >= 3") +
                                  "rule empty { meta: about = \"big\" condition: filesize > 2MB }");
    check(good.has_value() && good->size() == 2);
    if (good) {
        const Rule& first = good->front();
        check(first.strings[0].pattern == Pattern{{0x4d, 0xff}, {0x5a, 0xff}, {0, 0}, {0, 0xf0}, {0x40, 0xf0}, {1, 0xff}, {2, 0xff}, {3, 0xff}});
        check(first.strings[1].pattern == text_pattern("q\"A\n", false));
        check(first.condition.size() == 3 && std::get<FoundAt>(first.condition[0]).place == 16);
        check(std::get<Fixed>(std::get<Compare>(good->back().condition[0]).right).value == 2 * 1024 * 1024);
        check(good->back().about == "big");
    }

    struct Bad { std::string text; int line; std::string_view message; };
    const std::string deep(5000, '(');
    std::string nots;
    for (int i = 0; i < 5000; i++) nots += "not ";
    const std::vector<Bad> bad = {
        {"rule", 1, "the name"},
        {"rule r {\n\n condition: }", 3, "true or false"},
        {rule("$a = \"abc", "$a"), 3, "no \""},
        {rule("$a = \"ab\"", "$a"), 3, "3 bytes in a row"},
        {rule("$a = { 41 ?? 42 43 }", "$a"), 3, "3 bytes in a row"},
        {rule("$a = { 41 4 42 }", "$a"), 3, "half a byte"},
        {rule("$a = { 41 zz }", "$a"), 3, "only 0-9"},
        {rule("$a = { 41 42 43", "$a"), 3, "only 0-9"},
        {"rule r { strings: $a = { 41 42 43", 1, "no }"},
        {rule("$a = \"" + std::string(129, 'x') + "\"", "$a"), 3, "longer than"},
        {rule("$a = \"abc\" $a = \"def\"", "$a"), 3, "two strings called $a"},
        {rule("$a = \"a\\qb\"", "$a"), 3, "may follow"},
        {rule(two, "$c"), 5, "no string $c"},
        {rule(two, "$a and"), 6, "true or false"},
        {rule(two, "3 of them"), 5, "has 2 strings"},
        {rule(two, "0 of them"), 5, "has 2 strings"},
        {rule(two, "filesize < 99999999999999999999"), 5, "too big"},
        {rule(two, "filesize < 99999999999999999MB"), 5, "too big"},
        {rule(two, "filesize < 12abc"), 5, "not a number"},
        {rule(two, deep), 5, "nested"},
        {rule(two, nots + "$a"), 5, "nested"},
        {rule(two, "$a") + rule(two, "$a"), 7, "two rules called r"},
        {"rule r { condition: filesize < 1 } \x1b", 1, "\\x1b"},
    };
    for (const Bad& one : bad) {
        const auto result = parse_rules(one.text);
        const std::string got = result ? "a rule" : std::to_string(result.error().line) + ": " + result.error().message;
        if (!check(got.starts_with(std::to_string(one.line) + ": ") && got.contains(one.message))) {
            std::println(stderr, "expected {}: {}, got {}", one.line, one.message, got);
        }
    }

    // Cut off at every place: a mistake or a rule, never a crash
    const std::string whole = rule("$x = { 4D 5A 90 ?? } $y = \"abc\" nocase", "not ($x at 0 and #y > 2) or 2 of them");
    for (std::size_t n = 1; n < whole.size() - 2; n++) check(!parse_rules(whole.substr(0, n)));
    check(parse_rules(whole).has_value());
}

bool fits(const std::string& strings, const std::string& condition, std::string_view data) {
    auto rules = parse_rules(rule(strings, condition));
    if (!rules) {
        std::println(stderr, "{}: {}", rules.error().line, rules.error().message);
        throw std::runtime_error("a rule of the test is wrong");
    }
    return !Scanner(*std::move(rules)).scan(bytes_of(data)).empty();
}

void test_scan() {
    const std::string_view text = "alpha BeTa alpha";
    check(fits(two, "$a and $b", text) && fits(two, "all of them", text) && fits(two, "#a == 2 and #b == 1", text));
    check(!fits(two, "$a", "ALPHA") && fits(two, "$b", "BETA") && !fits(two, "any of them", "alph beto"));
    check(fits(two, "$a at 0 and $a at 11 and not $a at 5", text));
    check(!fits(two, "$a at 12", text) && !fits(two, "$a at 18446744073709551615", text));
    check(fits(two, "filesize == 16 and filesize < 1KB and filesize != 3 and 5 <= filesize", text));
    check(fits(two, "$a or $b and not $a", "alpha"));                    // and binds tighter than or
    check(!fits(two, "($a or $b) and not $a", "alpha"));
    check(fits(two, "not not $a", "alpha") && fits(two, "not any of them", ""));

    // The core is in the middle, and the ends hang over the edge of the file
    const std::string hex = "$x = { ?? 4? 41 42 43 ?? }";
    check(fits(hex, "$x", "\x01" "FABC!") && fits(hex, "$x at 2", "..xFABC!"));
    check(!fits(hex, "$x", "FABC!") && !fits(hex, "$x", "xFABC") && !fits(hex, "$x", "x!ABC!") && !fits(hex, "$x", "xFabc!"));

    // A very long condition is no problem, because nothing calls itself
    std::string chain = "$a";
    for (int i = 0; i < 4000; i++) chain += " and $a";
    check(fits(two, chain, "alpha"));

    // The numbers belong to the right rules
    auto rules = parse_rules("rule a { strings: $s = \"one\" $t = \"two\" condition: $t }\n rule b { condition: filesize == 3 }\n"
                             "rule c { strings: $s = \"two\" $t = \"one\" condition: $t }");
    check(rules.has_value() && Scanner(*std::move(rules)).scan(bytes_of("two")) == std::vector<std::uint32_t>{0, 1});
}

void test_scan_against_slow() {
    std::mt19937 random(2);
    for (int round = 0; round < 2000; round++) {
        Pattern pattern;
        const std::size_t length = random() % 6 + 3;
        for (std::size_t i = 0; i < length; i++) {
            const bool fixed = i < 3 || random() % 2 == 0;
            const Pattern letter = text_pattern(std::string(1, static_cast<char>("abAB"[random() % 4])), random() % 2 == 0);
            pattern.push_back(fixed ? letter[0] : Cell{0, 0});
        }
        std::rotate(pattern.begin(), pattern.begin() + static_cast<std::ptrdiff_t>(random() % length), pattern.end());
        if (core_of(pattern).word.empty()) continue;
        std::string text;
        for (std::size_t i = random() % 80; i > 0; i--) text += "abAB"[random() % 4];
        std::uint64_t count = 0;
        for (std::size_t at = 0; at < text.size(); at++) count += fits_at(pattern, bytes_of(text), at) ? 1 : 0;
        const Rule rule{"r", "", {{"p", pattern}}, {Compare{CountOf{0}, Order::equal, Fixed{count}}}};
        check(Scanner({rule}).scan(bytes_of(text)).size() == 1);
    }
}

}  // namespace

int main() {
    test_matcher();
    test_patterns();
    test_parse();
    test_scan();
    test_scan_against_slow();
    return result();
}
```
:::

## Self-check

> [!CHECK]
> - What's so bad about a rule that's never true?
> - Why does `fits_at` compare `pattern.size()` with `data.size() - start`?
> - Why may the matcher report too much, but never too little?
> - What happens when you forget a case in `std::visit`?

## Checkpoint

The rules work, on the files that you name. In F1.4, cindersift goes through whole folders with many threads, and meets files that change while it reads them.
