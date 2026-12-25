---
title: "How to: test C++ code"
group: How to
summary: Tests with nothing but assert, code that can be tested, failures on purpose, comparing with a simple version, and when to take a test library.
---
## Start with assert

```cpp
#undef NDEBUG
#include <cassert>
#include <optional>
#include <print>
#include <string_view>

std::optional<int> parse_digit(std::string_view text) {
    if (text.size() != 1 || text[0] < '0' || text[0] > '9') return std::nullopt;
    return text[0] - '0';
}

int main() {
    assert(parse_digit("7") == 7);
    for (const std::string_view bad : {"", "77", "a", " ", "-1"}) assert(!parse_digit(bad));
    std::println("all tests passed");
}
```

```text
all tests passed
```

`#undef NDEBUG` before `<cassert>` matters. A release build switches `assert` off, and your test would check nothing and report success.

Run the tests with `-fsanitize=address,undefined` and with the checks of the library on. Then every test also looks for memory mistakes, without any extra work.

## Make code testable

- **Pure functions first.** Something goes in, something comes out: no files, no clock, no printing.
- **Pass in what comes from outside.** `summarize(std::istream& in)` works with a file and with a `std::istringstream`.
- **Pass in the time and the random numbers.** `is_expired(ticket, now)` can be tested for any day.
- **Keep `main` small**: read arguments, call, print.

## What to test

| Kind | Examples |
|---|---|
| ordinary | one or two are enough |
| edges | empty, one, exactly the limit, one more |
| nonsense | wrong letters, too long, cut off at every place |
| failures | disk full, file gone, exception in the middle |
| the bug from last week | every bug you fix gets a test first |

## Compare with a simple version

If your version is clever, write a simple one too, and compare them for many inputs:

```cpp
#undef NDEBUG
#include <algorithm>
#include <cassert>
#include <print>
#include <random>
#include <vector>

int clever_count(const std::vector<int>& sorted, int value) {
    const auto [first, last] = std::ranges::equal_range(sorted, value);
    return static_cast<int>(last - first);
}

int main() {
    std::mt19937 generator(1);                      // the same inputs every time
    std::uniform_int_distribution<int> size(0, 20);
    std::uniform_int_distribution<int> item(0, 5);
    for (int round = 0; round < 2000; round++) {
        std::vector<int> v(static_cast<std::size_t>(size(generator)));
        for (int& n : v) n = item(generator);
        std::ranges::sort(v);
        for (int value = -1; value <= 6; value++) assert(clever_count(v, value) == std::ranges::count(v, value));
    }
    std::println("all tests passed");
}
```

```text
all tests passed
```

## Fail on purpose

Give the code a step that can be told to fail, and let each step fail once. Then check that nothing was lost and nothing leaked. The lesson [emberconf](/tracks/cpp-foundations/cx07-emberconf) does this for saving a file.

## While compiling

`static_assert(largest(3, 7) == 7);` tests a `constexpr` function without running anything. Also test what must **not** work: `static_assert(!std::is_copy_constructible_v<FileHandle>);`.

## Is the test any good?

Break the code on purpose: change a `<` to `<=`. If no test fails, one is missing.

To see which lines ran at all, build with `--coverage` (GCC) and read the result with `gcov` or `gcovr`. A line that ran isn't a line that was checked, but one that never ran certainly wasn't.

## When to take a library

When you want names for the tests, better messages, or to run just one of them: [doctest](https://github.com/doctest/doctest) and [Catch2](https://github.com/catchorg/Catch2) are small, and [GoogleTest](https://github.com/google/googletest) can also replace parts of a program with stand-ins. All of them work with `ctest`.
