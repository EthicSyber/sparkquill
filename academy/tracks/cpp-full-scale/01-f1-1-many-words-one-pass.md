---
title: "F1.1: Many words, one pass"
group: "Level 1: Solid (cindersift)"
summary: Start a file scanner - find a thousand words as quickly as one, with an algorithm from 1975, and check it against the simplest search there is.
decks: [cpp]
tags: [cpp, algorithms, secure-coding]
---
## What you'll build

Somebody broke into a web server. You know a few traces that the attackers leave: a text in their programs, a line in their web pages, a few bytes at the start of a file. Which of the 200,000 files on that server have them?

People who do this for a living write **rules**, and a scanner checks every file against all of them. The best-known one is [YARA](https://virustotal.github.io/yara/). In this level you write a scanner like it, for a small part of its language. By the end, **cindersift** does this:

```text
$ cindersift scan rules/demo.rules samples
antivirus_test  samples/eicar.txt  the harmless file with which virus scanners are tested
disguised_program  samples/pictures/holiday.jpg  a program that begins like a picture
web_shell  samples/site/help.php  a web page that runs commands for whoever asks
5 files, 3 hits, 0 problems
```

Today it learns the hard part first, which is finding many words at once:

```text
$ cindersift find samples/pictures/holiday.jpg JFIF ELF libc
         6  JFIF
        21  ELF
        49  libc
3 found
```

## What you'll learn

- Splitting a program into a **core** that decides and an outside that reads and prints
- The **Aho-Corasick** algorithm: all words in one pass
- Testing a clever program against a stupid one
- Reading a file from somebody else without surprises

## Step 1: the project

```bash
mkdir -p cindersift/{core,disk,app,tests,tools}
cd cindersift && git init
```

Take `CMakeLists.txt`, `tests/check.hpp` and `tools/samples.sh` from [the files](#the-files). `bash tools/samples.sh` makes a folder with five harmless files for you to scan.

The folders are the most important decision of the level:

```text
core/   thinks: bytes in, answers out
disk/   reads files, knows no rules
app/    the command line, knows both
```

**The core never opens a file, prints, or looks at the clock.** So a test for it is a text and a line that checks the answer. When threads come in F1.4, it won't change at all. And when there's a bug, you know which side to look at. A small test, `tests/shape.sh`, looks at the `#include` lines and fails if somebody crosses the border.

## Break it: one word at a time

The obvious program searches for the first word, then for the second, and so on. The library's `find` is very fast, so why not?

```cpp
#include <cstdint>
#include <print>
#include <string>
#include <vector>

#include "core/matcher.hpp"
#include "disk/file.hpp"

int main(int argc, char** argv) {
    std::vector<std::uint8_t> data;
    read_file(argv[1], data);
    const std::string_view text(reinterpret_cast<const char*>(data.data()), data.size());

    std::uint64_t count = 0;
    for (int i = 2; i < argc; i++) {
        const std::string_view word = argv[i];
        for (auto at = text.find(word); at != text.npos; at = text.find(word, at + 1)) count++;
    }
    std::println("{} found", count);
}
```

We tried it with 100 MB of programs from `/usr/bin`, and with more and more words:

| Words | One at a time | One pass |
|---|---|---|
| 1 | 0.07 s | 0.67 s |
| 10 | 0.20 s | 0.64 s |
| 100 | 1.4 s | 0.65 s |
| 1000 | 13.7 s | 0.77 s |

For one word, the simple program wins by far. But its time grows with every word, and a real collection has thousands. The right column is what we're about to build. It hardly notices how many words there are.

There's a second trap. Large files don't fit into memory, so people read them piece by piece:

```cpp
std::string block(65536, '\0');
int count = 0;
while (file.read(block.data(), 65536) || file.gcount() > 0) {
    const std::string_view text(block.data(), static_cast<std::size_t>(file.gcount()));
    for (auto at = text.find(argv[2]); at != text.npos; at = text.find(argv[2], at + 1)) count++;
}
```

The file `border.bin` has the text twice. The second time, it begins 16 bytes before the end of the first piece:

```text
$ ./pieces border.bin EICAR-STANDARD-ANTIVIRUS-TEST-FILE
1 found
$ cindersift find border.bin EICAR-STANDARD-ANTIVIRUS-TEST-FILE
      1000  EICAR-STANDARD-ANTIVIRUS-TEST-FILE
     65520  EICAR-STANDARD-ANTIVIRUS-TEST-FILE
2 found
```

One is missing, and nothing says so. **A scanner that misses something is worse than one that crashes**, because everybody believes it. So we read whole files, and we have a limit for their size, which gets reported.

## Step 2: a tree of beginnings

Put all words into one tree. Words with the same beginning share their way. Here are `HE`, `SHE`, `HIS` and `HERS`, and a `*` means that a word is complete:

```text
start - H - E* - R - S*
      |   `- I - S*
      `- S - H - E*
```

Each point in the tree is a **state**. It stands for "these are the last letters that I've seen".

```cpp
// 1. A tree of all beginnings: words with the same beginning share their states.
for (std::uint32_t number = 0; number < words.size(); number++) {
    if (words[number].empty()) throw std::invalid_argument("an empty word is everywhere");
    std::uint32_t at = 0;
    for (const std::uint8_t raw : bytes_of(words[number])) {
        const std::uint8_t byte = raw;
        const auto next = static_cast<std::uint32_t>(states_.size());
        const auto [way, is_new] = states_[at].next.try_emplace(byte, next);
        at = way->second;
        if (is_new) states_.emplace_back();              // from here on way may point nowhere: the states may have moved
    }
    states_[at].words.push_back(number);
}
```

States are numbers and not pointers. A vector may move its contents when it grows, and then every pointer into it is wrong. A number stays right. Look at the comment on `emplace_back`: it's the same trap, one line long.

## Step 3: where to go when it doesn't fit

Read `USHERS`. After `S`, `H`, `E` you're at the end of `SHE`. Now comes `R`, and there's no way on from here. Do you have to go back in the text and try again?

No. You've just read `SHE`, so you've also read `HE`. That's the longest end of `SHE` which is itself in the tree. Continue there, and `R` fits. Every state gets such a way **back**:

```cpp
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
```

The way back always leads to a shorter state. So if you go through the states from the start outwards, everything that you need is already known. That's what the list `order` is for: it's the line of people waiting, and it grows while we walk along it.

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

Can this loop make it slow? Each step back makes the state shorter, and each letter makes it longer by one at most. So there can't be more steps back than letters. The time grows with the size of the file, **whatever is in it**. For a program that reads files from attackers, that's worth more than a good average.

## Step 4: words inside of words

`SHE` ends at the same place as `HE`, and both have to be reported. `shorter` leads to the next word that ends here too:

```cpp
template <typename Hit>
void scan(Bytes data, Hit hit) const {
    std::uint32_t state = 0;
    for (std::size_t i = 0; i < data.size(); i++) {
        state = step(state, data[i]);
        for (std::uint32_t s = state; s != 0; s = states_[s].shorter) {
            for (const std::uint32_t word : states_[s].words) hit(word, i + 1);
        }
    }
}
```

`scan` calls whatever you pass in for every hit. The core doesn't need to know if you want to count, print or stop. As `Hit` is a template parameter, the compiler can build the call right into the loop.

`Bytes` is a `std::span`: a pointer that knows its length. The core never copies the file.

## Step 5: read the file

```cpp
// The size is only a hint: the file can grow or shrink while we read. One more byte shows whether it's too big.
const std::size_t hint = std::min(static_cast<std::size_t>(about.st_size), limit) + 1;
if (data.size() < hint) data.resize(hint);
std::size_t used = 0;
while (true) {
    if (used == data.size()) data.resize(std::min(data.size() * 2, limit + 1));
    const ssize_t n = ::read(file.number(), data.data() + used, data.size() - used);
    if (n < 0 && errno == EINTR) continue;
    if (n < 0) fail();
    if (n == 0) break;
    used += static_cast<std::size_t>(n);
    if (used > limit) throw std::runtime_error(std::format("bigger than {} MB, left out", limit >> 20));
}
data.resize(used);
```

Four things here are easy to get wrong:

- **The size is a hint.** Somebody may be writing to the file right now. Some files on Linux even say that they have 0 bytes, and then have more. So we read until the end comes.
- **There's a limit**, and one byte more than the limit shows that it was too big. Half a file is never treated as a whole one.
- **`O_NONBLOCK` and `S_ISREG`.** In a folder from somebody else, there may be a pipe with the name `letter.txt`. Opening it would wait forever.
- **The handle closes itself.** `Handle` has a destructor, so every way out of this function closes the file, exceptions too.

## Step 6: show it safely

The words in a file can contain anything, also the invisible codes that control your terminal. They can delete lines from the screen, or change what was written before. So `printable` replaces everything that isn't plain text:

```cpp
std::string printable(std::string_view text) {
    std::string safe;
    for (const char c : text) {
        const auto byte = static_cast<unsigned char>(c);
        if (byte < 0x20 || byte >= 0x7f || c == '\\') {
            safe += std::format("\\x{:02x}", byte);
        } else {
            safe += c;
        }
    }
    return safe;
}
```

And at the end of `main`, `fflush` asks whether the output really went out. If the disk is full, the program says so and doesn't answer "all fine".

The exit code is 0 for "nothing found", 1 for "found something" and 2 for "couldn't do it". Another program can rely on that.

## Step 7: test it against a stupid program

How do you test such a clever loop? A few examples by hand are a start. But you'll only think of the cases that you thought of while writing it. So write the simplest search there is, and compare:

```cpp
inline Hits slow_find(std::span<const std::string> words, std::string_view text) {
    Hits hits;
    for (std::uint32_t w = 0; w < words.size(); w++) {
        for (std::size_t at = text.find(words[w]); at != std::string_view::npos; at = text.find(words[w], at + 1)) {
            hits.insert({w, at + words[w].size()});
        }
    }
    return hits;
}
```

It's slow, and nobody would doubt it. Then invent texts by the thousand:

```cpp
for (int round = 0; round < 3000; round++) {
    std::vector<std::string> words;
    for (std::size_t n = random() % 8 + 1; n > 0; n--) words.push_back(word(5));
    const std::string text = word(60);
    check(find(words, text) == slow_find(words, text));
}
```

The words have only three different letters. With 26 letters, words would hardly ever overlap, and the hard cases would never come up. **Choose random data so that the hard case is common.**

The seed is fixed, so a failure happens again when you run it again.

```text
$ cmake -S . -B build -DSANITIZE=address,undefined && cmake --build build && ctest --test-dir build
1/2 Test #1: core .............................   Passed    0.10 sec
2/2 Test #2: shape ............................   Passed    0.01 sec
100% tests passed, 0 tests failed out of 2
```

## Practice

**1.** Take the words `HE`, `SHE`, `HIS` and `HERS`, and the text `HISHERS`. Write down the state after each letter, and what's reported.

:::answer
`H`, `HI`, `HIS` (reports HIS), then `H` comes. From `HIS` there's no way on, and the way back leads to `S`. From there, `H` leads to `SH`. Then `SHE` (reports SHE and HE), `HER` by way of `HE`, and `HERS` (reports HERS).
:::

**2.** Write a small program `tally FILE WORD...` that says how often each word is in the file. Use the matcher.

:::hint
You need a vector with one number per word. The first thing that `hit` gets is the number of the word.
:::

:::solution
```cpp
// tally.cpp - how often is each word in the file?
#include <print>
#include <string>
#include <vector>

#include "core/matcher.hpp"
#include "disk/file.hpp"

int main(int argc, char** argv) {
    if (argc < 3) return 2;
    const std::vector<std::string> words(argv + 2, argv + argc);
    std::vector<std::uint8_t> data;
    read_file(argv[1], data);

    std::vector<std::uint64_t> counts(words.size());
    Matcher(words).scan(data, [&](std::uint32_t word, std::size_t) { counts[word]++; });
    for (std::size_t i = 0; i < words.size(); i++) std::println("{:>8}  {}", counts[i], words[i]);
}
```

This is why `scan` doesn't print anything itself.
:::

**3.** Why does the constructor refuse an empty word, when `find` in the library allows one?

:::answer
An empty word is at every place in every file. As a rule it would always be true, and it's surely a mistake of whoever wrote it. It's better to say so at the start than to report a million hits.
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
add_library(core STATIC core/bytes.cpp core/matcher.cpp)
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

:::solution .gitignore
```text
build*/
samples/
```
:::

:::solution core/bytes.hpp and core/bytes.cpp
```cpp
// bytes.hpp - names that every part of core uses
#ifndef CORE_BYTES_HPP
#define CORE_BYTES_HPP

#include <cstdint>
#include <span>
#include <string>
#include <string_view>

using Bytes = std::span<const std::uint8_t>;                 // looks at bytes, doesn't own them

inline Bytes bytes_of(std::string_view text) {
    return {reinterpret_cast<const std::uint8_t*>(text.data()), text.size()};
}

// Text that's safe to show: everything that isn't plain ASCII becomes \x1b.
std::string printable(std::string_view text);

#endif
```

```cpp
// bytes.cpp
#include "core/bytes.hpp"

#include <format>

std::string printable(std::string_view text) {
    std::string safe;
    for (const char c : text) {
        const auto byte = static_cast<unsigned char>(c);
        if (byte < 0x20 || byte >= 0x7f || c == '\\') {
            safe += std::format("\\x{:02x}", byte);
        } else {
            safe += c;
        }
    }
    return safe;
}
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

class Matcher {
public:
    // No word may be empty.
    explicit Matcher(std::span<const std::string> words);

    // Calls hit(word, end) for every place where a word ends. end is the position behind it.
    template <typename Hit>
    void scan(Bytes data, Hit hit) const {
        std::uint32_t state = 0;
        for (std::size_t i = 0; i < data.size(); i++) {
            state = step(state, data[i]);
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
            const std::uint8_t byte = raw;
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

:::solution disk/file.hpp and disk/file.cpp
```cpp
// file.hpp - reads whole files, up to a limit
#ifndef DISK_FILE_HPP
#define DISK_FILE_HPP

#include <cstddef>
#include <cstdint>
#include <string>
#include <vector>

inline constexpr std::size_t default_limit = std::size_t{256} << 20;

// Puts the contents of the file into data, which can be used again for the next file.
// Throws std::system_error or std::runtime_error if it can't be read, isn't a normal file, or is bigger than limit.
void read_file(const std::string& path, std::vector<std::uint8_t>& data, std::size_t limit = default_limit);

#endif
```

```cpp
// file.cpp
#include "disk/file.hpp"

#include <algorithm>
#include <cerrno>
#include <fcntl.h>
#include <format>
#include <stdexcept>
#include <sys/stat.h>
#include <system_error>
#include <unistd.h>
#include <utility>

namespace {

class Handle {
public:
    explicit Handle(int number) noexcept : number_(number) {}
    Handle(const Handle&) = delete;
    Handle& operator=(const Handle&) = delete;
    ~Handle() {
        if (number_ >= 0) ::close(number_);
    }
    int number() const noexcept { return number_; }

private:
    int number_;
};

[[noreturn]] void fail() { throw std::system_error(errno, std::generic_category()); }

}  // namespace

void read_file(const std::string& path, std::vector<std::uint8_t>& data, std::size_t limit) {
    const Handle file(::open(path.c_str(), O_RDONLY | O_CLOEXEC | O_NONBLOCK));  // don't wait for somebody to feed a pipe
    if (file.number() < 0) fail();
    struct stat about {};
    if (::fstat(file.number(), &about) != 0) fail();
    if (!S_ISREG(about.st_mode)) throw std::runtime_error("not a normal file");

    // The size is only a hint: the file can grow or shrink while we read. One more byte shows whether it's too big.
    const std::size_t hint = std::min(static_cast<std::size_t>(about.st_size), limit) + 1;
    if (data.size() < hint) data.resize(hint);
    std::size_t used = 0;
    while (true) {
        if (used == data.size()) data.resize(std::min(data.size() * 2, limit + 1));
        const ssize_t n = ::read(file.number(), data.data() + used, data.size() - used);
        if (n < 0 && errno == EINTR) continue;
        if (n < 0) fail();
        if (n == 0) break;
        used += static_cast<std::size_t>(n);
        if (used > limit) throw std::runtime_error(std::format("bigger than {} MB, left out", limit >> 20));
    }
    data.resize(used);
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
#include "disk/file.hpp"

namespace {

constexpr std::string_view help =
    "usage: cindersift COMMAND ...\n"
    "  find FILE WORD...                where are these words?\n"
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

struct Command {
    std::string_view name;
    int (*run)(Words);
};

constexpr Command commands[] = {
    {"find", find},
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

:::solution tools/samples.sh
```bash
#!/usr/bin/env bash
# samples.sh - makes a folder with five harmless files, three of which look suspicious.
# The texts are put together here, so that a virus scanner doesn't get excited about this script.
set -eu
mkdir -p samples/pictures samples/site
printf 'I only contain EICAR-%s-TEST-FILE and do nothing.\n' STANDARD-ANTIVIRUS > samples/eicar.txt
printf '\377\330\377\340\000\020JFIF a normal picture' > samples/pictures/cat.jpg
printf '\377\330\377\340\000\020JFIF and then \177ELF\002\001\001 a program for Linux, libc.so.6' > samples/pictures/holiday.jpg
printf '<?php echo %s($_GET["c"]); ?>\n' shell_exec > samples/site/help.php
printf '<?php echo date("Y"); ?>\n' > samples/site/index.php
```
:::

:::solution tests/check.hpp
```cpp
// check.hpp - a test that fails says where, and the others go on
#ifndef TESTS_CHECK_HPP
#define TESTS_CHECK_HPP

#include <print>
#include <source_location>

inline int failures = 0;

inline bool check(bool ok, std::source_location where = std::source_location::current()) {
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

:::solution tests/shape.sh
```bash
#!/usr/bin/env bash
# shape.sh SOURCE - core must not know the outside world, and disk must not know what's being searched
cd "$1" || exit 2
bad=$(grep -nE '#include (<(fstream|iostream|print|filesystem|chrono|thread|unistd\.h|fcntl\.h|cstdio)>|"(disk|app)/)' core/*
      grep -nE '#include (<(iostream|print)>|"(core|app)/)' disk/*)
if [ -n "$bad" ]; then
    echo "$bad"
    exit 1
fi
```
:::

:::solution tests/slow.hpp
```cpp
// slow.hpp - the same answers, found in the simplest way there is
#ifndef TESTS_SLOW_HPP
#define TESTS_SLOW_HPP

#include <cstdint>
#include <set>
#include <span>
#include <string>
#include <string_view>
#include <utility>

using Hits = std::multiset<std::pair<std::uint32_t, std::size_t>>;

inline Hits slow_find(std::span<const std::string> words, std::string_view text) {
    Hits hits;
    for (std::uint32_t w = 0; w < words.size(); w++) {
        for (std::size_t at = text.find(words[w]); at != std::string_view::npos; at = text.find(words[w], at + 1)) {
            hits.insert({w, at + words[w].size()});
        }
    }
    return hits;
}

#endif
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

}  // namespace

int main() {
    test_matcher();
    return result();
}
```
:::

## Self-check

> [!CHECK]
> - Why does the time hardly grow with the number of words?
> - What does the way back stand for?
> - What goes wrong when a file is searched piece by piece?
> - Why does the random test use only three letters?

## Checkpoint

cindersift finds as many words as you like in one pass, and thousands of random tests agree. In F1.2 the words get a home: a small language for rules, with your own lexer and parser.
