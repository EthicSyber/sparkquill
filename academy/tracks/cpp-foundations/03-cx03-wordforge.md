---
title: "CX3: wordforge, passphrases nobody can guess"
group: "Part 1: First tools"
summary: Make strong passphrases from a word list, and learn vectors, references, reading files, sorting, and the difference between numbers that look random and numbers that are.
labs: [bash-basics]
---
## What you'll build

`wordforge` picks words from a list until the result is strong enough:

```text
$ ./wordforge words.txt
tours-dudes-ruined-eighths-masons-perfume
6 words from a list of 24412: 87 bits
$ ./wordforge words.txt 100
tousles-bunging-deaths-butted-sliding-honed-plank
7 words from a list of 24412: 102 bits
```

Yours will be different every time. That's the point, and this lesson is about making sure of it.

## What you'll learn

- `std::vector`, the list you'll use for almost everything
- References: working with the original, or with a copy
- Reading a file, and noticing when that fails
- Sorting and removing repeats with the standard library
- Predictable and unpredictable random numbers
- How to work out how strong a secret is

## Step 1: get some words

You need a file with one word per line. Your system may already have one:

```bash
mkdir -p ~/cpp/cx3
cd ~/cpp/cx3
sudo apt install wamerican        # Linux only; a Mac has a list already
grep -E '^[a-z]{4,7}$' /usr/share/dict/words > words.txt
wc -l words.txt
```

`grep` keeps the lines with 4 to 7 small letters and nothing else. The runs on this page use the Linux list, which leaves 24,412 words. The list on a Mac is longer and has many words you've never seen.

A list made for this is nicer. The [EFF's long list](https://www.eff.org/dice) has 7,776 common words, chosen to be easy to type and remember. Its lines look like `11111`, a gap, and a word. The program reads both kinds.

## Step 2: a list that grows

`std::vector<std::string>` is a list of texts. It keeps its items next to each other in memory, and grows when you add to it:

```cpp
#include <print>
#include <string>
#include <vector>

int main() {
    std::vector<std::string> words = {"ember", "kiln"};
    words.push_back("spark");                       // add to the end
    std::println("{} words", words.size());
    std::println("first: {}", words.at(0));
    for (const std::string& word : words) std::println("- {}", word);
}
```

There are two ways to get one item. `words[7]` trusts you. `words.at(7)` checks, in every build and with every compiler, and throws an exception when there is no item 7. Best is the loop at the end, which needs no number.

`const std::string& word` is a **reference**: another name for an item in the list. Without the `&`, the loop would copy every word. Without the `const`, you could change the list by accident.

## Step 3: what a reference costs

A reference is only good while the thing it refers to stays where it is. This program adds an item while walking through the list:

```cpp
// grow.cpp - adds to a list while walking through it
#include <print>
#include <string>
#include <vector>

int main() {
    std::vector<std::string> words = {"ember", "kiln", "spark"};
    for (const std::string& word : words) {
        if (word.size() == 4) words.push_back(word + "s");   // bug: the list may move
    }
    std::println("{} words", words.size());
}
```

```text
$ ./grow
...
==25605==ERROR: AddressSanitizer: heap-use-after-free on address 0x508000000068 at pc 0x55b595df27f3 bp 0x7ffccfe211a0 sp 0x7ffccfe21190
...
    #1 0x55b595df105e in main /home/ada/cx3/grow.cpp:9
...
freed by thread T0 here:
...
```

When a vector runs out of room, it takes a bigger piece of memory, moves everything there and gives the old piece back. The loop still looks at the old piece. This is a **use after free**, one of the most exploited kinds of bug there is: if an attacker can get their own data into the memory that was given back, the program works with their data as if it were its own.

Built without the sanitizers, the same program prints `4 words` and seems fine.

> [!PITFALL]
> **Don't add to or remove from a list while something points into it**: a loop, a reference, or a `string_view`. Collect the new items in a second list, and add them when the loop is done.

## Step 4: read the file, and don't trust it

```cpp
// words.cpp (excerpt)
std::vector<std::string> read_words(std::istream& in) {
    std::vector<std::string> words;
    std::string line;
    while (words.size() < max_words && std::getline(in, line)) {
        if (!line.empty() && line.back() == '\r') line.pop_back();     // a file saved on Windows
        const std::size_t gap = line.find_last_of(" \t");
        const std::string word = gap == std::string::npos ? line : line.substr(gap + 1);
        if (is_plain_word(word)) words.push_back(word);
    }
    std::ranges::sort(words);
    const auto repeated = std::ranges::unique(words);
    words.erase(repeated.begin(), repeated.end());
    return words;
}
```

- `std::istream&` is "anything you can read from". The program passes a file, and the tests pass a text. That's why the function doesn't open the file itself.
- The loop ends when there are no more lines, **or** when the list has a million words. A file from somewhere else doesn't get to decide how much memory you use.
- A file written on Windows has an invisible `\r` at the end of each line. It's removed first.
- `is_plain_word` lets through 3 to 12 letters from a to z. It's a list of what's **allowed**. A list of what's forbidden always misses something.

The last three lines sort the words and remove the repeats. That matters more than it looks: if a word is in the file twice, it is picked twice as often, and the result is easier to guess than the program claims.

`std::ranges::unique` moves the repeats to the end and tells you where they start, and `erase` cuts them off. It only finds repeats that are next to each other, so sort first.

In `main`, two checks belong to a file:

```cpp
// wordforge.cpp (excerpt)
    std::ifstream file(argv[1]);
    if (!file) {
        std::println(stderr, "wordforge: can't open {}", argv[1]);
        return 1;
    }
    const auto words = read_words(file);
    if (file.bad()) {
        std::println(stderr, "wordforge: reading {} failed", argv[1]);
        return 1;
    }
    if (words.size() < min_words) {
        std::println(stderr, "wordforge: {} has only {} usable words, at least {} are needed", argv[1], words.size(), min_words);
        return 1;
    }
```

`if (!file)` catches a file that can't be opened. `file.bad()` catches one that fails halfway, such as a disk error. And a list with fewer than 1,000 words is refused. **Without that check, the wrong file gives you a weak passphrase that looks just like a strong one.** When something protects you, make it fail loudly.

## Step 5: how random is random?

Here is a version you can find in many tutorials:

```cpp
// naive.cpp - a passphrase that only looks random
#include <ctime>
#include <fstream>
#include <print>
#include <random>

#include "words.hpp"

int main() {
    std::ifstream file("words.txt");
    const auto words = read_words(file);
    std::mt19937 random(static_cast<unsigned>(std::time(nullptr)));   // bug: the seed is the time
    for (int i = 0; i < 6; i++) std::print("{} ", words.at(random() % words.size()));
    std::println("");
}
```

`std::mt19937` makes numbers that look random and pass statistical tests. But they are **calculated**, starting from one number, the *seed*. With the same seed you get the same numbers, always. Here the seed is the time in seconds.

So put yourself in the attacker's place. You know that someone made a passphrase with this program some time in the last week. A week has 604,800 seconds. Try them all:

```cpp
// replay.cpp - finds a phrase from naive by trying every second of the last week
#include <ctime>
#include <fstream>
#include <iostream>
#include <print>
#include <random>

#include "words.hpp"

int main() {
    std::ifstream file("words.txt");
    const auto words = read_words(file);
    std::string wanted;
    std::getline(std::cin, wanted);

    const std::time_t now = std::time(nullptr);
    for (std::time_t second = now; second > now - 7 * 24 * 60 * 60; second--) {
        std::mt19937 random(static_cast<unsigned>(second));
        std::string phrase;
        for (int i = 0; i < 6; i++) phrase += words.at(random() % words.size()) + " ";
        if (phrase == wanted) {
            std::println("found it: made {} seconds ago", now - second);
            return 0;
        }
    }
    std::println("not found");
    return 1;
}
```

```text
$ ./naive > phrase.txt; sleep 3; cat phrase.txt
braying erratum gunk ducting lither hocking
$ ./replay < phrase.txt
found it: made 3 seconds ago
```

Trying the **whole** week takes about one second on one ordinary computer. The phrase looks as if it had 87 bits of strength, more than a computer could ever try. In fact it has about 19, because that is how many different seconds there are to choose from.

This isn't a textbook problem. Session tokens, password reset links and even keys have been broken this way.

> [!PITFALL]
> `std::mt19937` and `rand()` are fine for games, simulations and shuffling a playlist. **Never use them for anything an attacker would like to know.** A better seed doesn't save them: someone who sees enough of the output can work out the rest.

## Step 6: ask the operating system

Your system collects real unpredictability from its hardware, and `std::random_device` hands it out:

```cpp
// words.cpp (excerpt)
std::vector<std::string> pick(const std::vector<std::string>& words, std::size_t count, std::random_device& random) {
    if (words.empty()) throw std::invalid_argument("can't pick from an empty list");
    std::uniform_int_distribution<std::size_t> any(0, words.size() - 1);
    std::vector<std::string> picked;
    for (std::size_t i = 0; i < count; i++) {
        picked.push_back(words.at(any(random)));
    }
    return picked;
}
```

`std::uniform_int_distribution` turns raw random bits into a number from 0 to the last place, each with the same chance. Don't do that yourself with `random() % words.size()`: unless the size divides the range evenly, some words come up more often than others.

And look at `words.size() - 1`: a subtraction from a size, the thing [CX1](/tracks/cpp-foundations/cx01-passcheck) warned about. The line above it makes it safe, by refusing an empty list.

> [!NOTE]
> The C++ standard doesn't promise that `std::random_device` is unpredictable. In practice it gets its numbers from the operating system or the processor with GCC and Clang on Linux and with Apple's compiler, and that is good enough for a passphrase. For encryption keys, use a library made for that, such as [libsodium](https://doc.libsodium.org/generating_random_data), which makes that promise.

## Step 7: how strong is it?

Strength is counted in **bits**: how many yes-or-no guesses it takes. One word from a list of 1,024 is worth 10 bits, because 2 multiplied by itself 10 times is 1,024. Words add up: two of them are worth 20.

```cpp
// words.cpp (excerpt)
double bits_per_word(std::size_t list_size) {
    return std::log2(static_cast<double>(list_size));
}

std::size_t words_needed(double bits, std::size_t list_size) {
    if (list_size < 2) throw std::invalid_argument("a list of fewer than 2 words has nothing to guess");
    return static_cast<std::size_t>(std::ceil(bits / bits_per_word(list_size)));
}
```

`std::log2` answers "2 to the power of what gives this number?", and `std::ceil` rounds up.

| Bits | Different passphrases | At 100 billion guesses per second |
|---|---|---|
| 40 | about 1.1 trillion | all tried in 11 seconds |
| 50 | about 1.1 quadrillion | about 3 hours |
| 75 | about 38 sextillion | about 12,000 years |

This is why `wordforge` asks for the strength and not for the number of words: the number of words you need depends on the list. It starts at 75 bits, and refuses anything below 50. **The safe choice should be the one you get without choosing.**

The strength is printed to `stderr` and the passphrase to `stdout`. So `./wordforge words.txt | pbcopy` on a Mac copies the passphrase and nothing else.

## Step 8: test something random

How do you test a program that answers differently every time? Test what must always be true:

```cpp
// test_words.cpp (excerpt)
    // Picking: every word comes up, about as often as the others
    std::random_device random;
    std::map<std::string, int> seen;
    for (const std::string& word : pick(words, 30000, random)) seen[word]++;
    assert(seen.size() == 3);
    for (const auto& [word, times] : seen) assert(times > 9400 && times < 10600);
    assert(pick(words, 0, random).empty());
```

Out of 30,000 picks from three words, each should come up about 10,000 times. The limits are so wide that an honest generator practically never fails, while a mistake like leaving out the last word fails at once.

From here on, a **Makefile** remembers the commands. Lines under a target must start with a **tab**, not with spaces:

```makefile
# Makefile
CXX      ?= c++
WARN     := -std=c++23 -Wall -Wextra -Wpedantic -Wshadow -Wconversion
CHECKED  := -D_GLIBCXX_ASSERTIONS -D_LIBCPP_HARDENING_MODE=_LIBCPP_HARDENING_MODE_FAST
DEV      := $(WARN) $(CHECKED) -g -fsanitize=address,undefined -fno-sanitize-recover=all
SHIP     := $(WARN) $(CHECKED) -O2 -U_FORTIFY_SOURCE -D_FORTIFY_SOURCE=3 -fstack-protector-strong

.PHONY: all test clean

all: wordforge

wordforge: wordforge.cpp words.cpp words.hpp
	$(CXX) $(SHIP) wordforge.cpp words.cpp -o $@

test: test_words.cpp words.cpp words.hpp
	$(CXX) $(DEV) test_words.cpp words.cpp -o test_words
	./test_words

clean:
	rm -f wordforge test_words
```

```text
$ make test
...
all tests passed
$ make
g++-14 -std=c++23 -Wall -Wextra -Wpedantic -Wshadow -Wconversion -D_GLIBCXX_ASSERTIONS -D_LIBCPP_HARDENING_MODE=_LIBCPP_HARDENING_MODE_FAST -O2 -U_FORTIFY_SOURCE -D_FORTIFY_SOURCE=3 -fstack-protector-strong wordforge.cpp words.cpp -o wordforge
```

`make test` builds with everything on. The setting `-fno-sanitize-recover=all` makes the program stop at the first problem, so that a failed check can't scroll by.

## Practice

**1.** Why is this function wrong, even though it often works?

```cpp
// (excerpt)
const std::string& longest(const std::vector<std::string>& words) {
    std::string best;
    for (const std::string& word : words) {
        if (word.size() > best.size()) best = word;
    }
    return best;
}
```

:::answer
It returns a reference to `best`, which stops existing when the function ends. The caller gets a name for something that is gone. GCC and Clang warn about it. Return a `std::string` instead of a reference: C++ hands the text over without copying it.
:::

**2.** Add an option for sites that insist on a digit: put a random digit from 0 to 9 at the end of the phrase. How many bits does it add?

:::hint
You can use the same tools as `pick`: a `std::uniform_int_distribution<int>` from 0 to 9, called with `random`.
:::

:::solution
```cpp
// wordforge.cpp (excerpt)
    std::uniform_int_distribution<int> digit(0, 9);
    phrase += '-';
    phrase += std::to_string(digit(random));
```

It adds log2(10), about 3.3 bits. A word from a list of 7,776 adds 12.9, so one more word does more for you than a digit. A fixed digit adds nothing: once the attacker knows the program, it knows the digit.
:::

**3.** Someone runs `wordforge` ten times and takes the phrase they like best. Is that a problem?

:::answer
A small one. In the worst case, an attacker who knew their taste exactly could skip nine out of ten phrases, which costs about 3.3 bits. With 87 bits that doesn't matter. Changing words by hand is worse: people choose words that are easy to think of, and nobody can calculate what is left.
:::

## Project solution

> [!PROJECT]
> Build `wordforge WORDLIST [BITS]`:
> 1. it reads plain words, numbered lists and files from Windows, and counts each word once;
> 2. it refuses a list with fewer than 1,000 usable words;
> 3. it picks with `std::random_device`, every word with the same chance;
> 4. it uses as many words as the strength needs: 75 bits unless told otherwise, and never fewer than 50;
> 5. the phrase goes to `stdout`, everything else to `stderr`;
> 6. `make test` passes.

:::solution Project solution
`words.hpp`:

```cpp
// words.hpp - a word list, and fair picks from it
#ifndef WORDS_HPP
#define WORDS_HPP

#include <cstddef>
#include <istream>
#include <random>
#include <string>
#include <vector>

inline constexpr std::size_t min_words = 1000;         // a shorter list is probably the wrong file
inline constexpr std::size_t max_words = 1'000'000;

// Reads one word per line (the last field of the line, so numbered lists work too).
// The result is sorted and holds every word once. Lines that aren't a plain word are skipped.
std::vector<std::string> read_words(std::istream& in);

// How many bits of guessing one word from a list of this size is worth.
double bits_per_word(std::size_t list_size);

// How many words it takes to reach this many bits.
std::size_t words_needed(double bits, std::size_t list_size);

// Picks count words, each one independently and with the same chance. The list must not be empty.
std::vector<std::string> pick(const std::vector<std::string>& words, std::size_t count, std::random_device& random);

#endif
```

`words.cpp`:

```cpp
// words.cpp
#include "words.hpp"

#include <algorithm>
#include <cmath>
#include <stdexcept>

namespace {

bool is_plain_word(const std::string& word) {
    return word.size() >= 3 && word.size() <= 12
        && std::ranges::all_of(word, [](char c) { return c >= 'a' && c <= 'z'; });
}

}  // namespace

std::vector<std::string> read_words(std::istream& in) {
    std::vector<std::string> words;
    std::string line;
    while (words.size() < max_words && std::getline(in, line)) {
        if (!line.empty() && line.back() == '\r') line.pop_back();     // a file saved on Windows
        const std::size_t gap = line.find_last_of(" \t");
        const std::string word = gap == std::string::npos ? line : line.substr(gap + 1);
        if (is_plain_word(word)) words.push_back(word);
    }
    std::ranges::sort(words);
    const auto repeated = std::ranges::unique(words);
    words.erase(repeated.begin(), repeated.end());
    return words;
}

double bits_per_word(std::size_t list_size) {
    return std::log2(static_cast<double>(list_size));
}

std::size_t words_needed(double bits, std::size_t list_size) {
    if (list_size < 2) throw std::invalid_argument("a list of fewer than 2 words has nothing to guess");
    return static_cast<std::size_t>(std::ceil(bits / bits_per_word(list_size)));
}

std::vector<std::string> pick(const std::vector<std::string>& words, std::size_t count, std::random_device& random) {
    if (words.empty()) throw std::invalid_argument("can't pick from an empty list");
    std::uniform_int_distribution<std::size_t> any(0, words.size() - 1);
    std::vector<std::string> picked;
    for (std::size_t i = 0; i < count; i++) {
        picked.push_back(words.at(any(random)));
    }
    return picked;
}
```

`wordforge.cpp`:

```cpp
// wordforge.cpp - makes passphrases from a word list
#include <charconv>
#include <fstream>
#include <print>
#include <random>
#include <string>
#include <string_view>

#include "words.hpp"

constexpr int default_bits = 75;
constexpr int min_bits = 50;
constexpr int max_bits = 256;

int main(int argc, char** argv) {
    if (argc < 2 || argc > 3) {
        std::println(stderr, "usage: wordforge WORDLIST [BITS]");
        return 2;
    }

    int bits = default_bits;
    if (argc == 3) {
        const std::string_view text = argv[2];
        const char* end = text.data() + text.size();
        const auto [stopped, error] = std::from_chars(text.data(), end, bits);
        if (error != std::errc{} || stopped != end || bits < min_bits || bits > max_bits) {
            std::println(stderr, "wordforge: bits must be a whole number from {} to {}", min_bits, max_bits);
            return 2;
        }
    }

    std::ifstream file(argv[1]);
    if (!file) {
        std::println(stderr, "wordforge: can't open {}", argv[1]);
        return 1;
    }
    const auto words = read_words(file);
    if (file.bad()) {
        std::println(stderr, "wordforge: reading {} failed", argv[1]);
        return 1;
    }
    if (words.size() < min_words) {
        std::println(stderr, "wordforge: {} has only {} usable words, at least {} are needed", argv[1], words.size(), min_words);
        return 1;
    }

    std::random_device random;
    std::string phrase;
    const std::size_t count = words_needed(bits, words.size());
    for (const std::string& word : pick(words, count, random)) {
        if (!phrase.empty()) phrase += '-';
        phrase += word;
    }
    std::println("{}", phrase);
    std::println(stderr, "{} words from a list of {}: {:.0f} bits", count, words.size(),
                 static_cast<double>(count) * bits_per_word(words.size()));
    return 0;
}
```

`test_words.cpp`:

```cpp
// test_words.cpp
#undef NDEBUG
#include <cassert>
#include <map>
#include <print>
#include <sstream>
#include <stdexcept>

#include "words.hpp"

int main() {
    // Reading: numbered lines, repeats, Windows line ends, and lines that aren't words
    std::istringstream in("zebra\n11111\tabacus\napple\r\napple\n\nit's\nNASA\nab\nabcdefghijklm\n");
    const std::vector<std::string> words = read_words(in);
    assert((words == std::vector<std::string>{"abacus", "apple", "zebra"}));

    std::istringstream nothing("");
    assert(read_words(nothing).empty());

    // Strength
    assert(bits_per_word(1024) == 10.0);
    assert(words_needed(75, 7776) == 6);
    assert(words_needed(80, 1024) == 8);
    assert(words_needed(81, 1024) == 9);

    // Picking: every word comes up, about as often as the others
    std::random_device random;
    std::map<std::string, int> seen;
    for (const std::string& word : pick(words, 30000, random)) seen[word]++;
    assert(seen.size() == 3);
    for (const auto& [word, times] : seen) assert(times > 9400 && times < 10600);
    assert(pick(words, 0, random).empty());

    // An empty list is refused, not read past its end
    bool refused = false;
    try {
        pick({}, 1, random);
    } catch (const std::invalid_argument&) {
        refused = true;
    }
    assert(refused);

    std::println("all tests passed");
}
```

The `Makefile` is in step 8.
:::

> [!CHALLENGE]
> Some pairs of words can be read in two ways when a site doesn't allow `-`: `the-rapist` and `therapist`, for example. Write a function that finds out whether two words from the list, put together, form a third one. Then decide: is it worth refusing such pairs, and what does that do to the strength?

## Quick reference

| Need | Write |
|---|---|
| A list | `std::vector<std::string> words;` |
| Add to it | `words.push_back(word)` |
| One item, checked | `words.at(i)` |
| Sort, remove repeats | `std::ranges::sort(v)`, then `std::ranges::unique` and `erase` |
| Open a file to read | `std::ifstream file(path); if (!file) { ... }` |
| An unpredictable number from a to b | `std::random_device r; std::uniform_int_distribution<int> d(a, b); d(r)` |
| A predictable one, for games and tests | `std::mt19937 r(seed);` |

## The habits so far

1. Check every read, limit every input, parse completely or refuse.
2. **Allow what's good.** Don't list what's bad.
3. **Nothing changes a list while something points into it.**
4. **Secrets come from the operating system**, never from a seed.
5. **Safe without choosing, loud when it fails.**

## Self-check

**Q1.** What happens to a reference into a vector when the vector grows?

:::answer
It may point to memory that has been given back, because a vector moves its items to a bigger place when it runs out of room. Using it then is a use after free.
:::

**Q2.** Why is a passphrase made with `std::mt19937` and the time so weak, although it has six words?

:::answer
Everything it produces follows from the seed, and the seed is one of a small number of seconds. An attacker doesn't guess words. They try each second and compare the result.
:::

**Q3.** Why does the program remove repeated words from the list?

:::answer
A word that is there twice is picked twice as often, and the list has fewer different words than its number of lines suggests. The phrase would be weaker than the strength the program prints.
:::

## Checkpoint

You can fill lists from files, you know when a reference goes bad, and your secrets are secret. Next: [CX4](/tracks/cpp-foundations/cx04-probewatch), where the input is written by attackers.
