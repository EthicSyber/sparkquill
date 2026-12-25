---
title: "CX8: ringlog, the last thousand events"
group: "Part 2: Types you can trust"
summary: Write a container of your own that works for any type, and learn templates, concepts, iterators and ranges.
---
## What you'll build

When something breaks, you want to know what happened **just before**. `ringlog` watches a stream of lines and shows the last few before each match:

```text
$ ./ringlog 3 error < app.log
     2  user 7 logged in
     3  user 7 opened /report
     4  disk almost full
     5  error: could not save  <--
```

It can run for months, because it never remembers more than you asked for. The part that remembers is a container you write yourself: `Ring<T>`, for any type `T`.

## What you'll learn

- Templates: code with a blank for the type
- Concepts: saying what may go into the blank
- Iterators, so that `for` and the standard algorithms work with your container
- Views: `filter`, `transform` and `take`
- Tests that run while you compile
- Checking a clever version against a simple one

## Step 1: a ring

To remember the last ten events, you could add at the end of a list and remove at the front. Removing at the front of a `std::vector` moves all the others, though. A **ring** never moves anything: it has a fixed number of places, and when they're all used, the newest item takes the place of the oldest.

```text
places:   0   1   2   3
          e5  e2  e3  e4
              ^ oldest
```

The next event, `e6`, replaces `e2`, and the oldest is then at place 2. After the last place comes place 0 again. That's `(place + 1) % count`.

## Step 2: the careless version

```cpp
// naive.cpp - remembers the last ten events, and mixes them up
#include <array>
#include <cstddef>
#include <print>

std::array<int, 10> events;
std::size_t next = 0;

void add(int event) {
    events[next] = event;
    next = (next + 1) % events.size();
}

int back(std::size_t steps) { return events[(next - 1 - steps) % events.size()]; }

int main() {
    for (int i = 1; i <= 12; i++) add(i);
    std::println("after 12: the last three are {} {} {}", back(0), back(1), back(2));
}
```

```text
$ ./naive
after 12: the last three are 12 11 6
```

12, 11, **6**? It should be 10. After twelve events, `next` is 2. For `back(2)` the program calculates `2 - 1 - 2`, which should be -1. But these are sizes, and they wrap around to 18,446,744,073,709,551,615, as in [CX1](/tracks/cpp-foundations/cx01-passcheck). Then comes `% 10`, and the result is 5. That's a valid place, so no check complains. The report just shows the wrong event.

It gets nastier. With 8 or 16 places the answer would be right, because the huge number happens to fit evenly. Whoever tests with 8 finds nothing. **An index that wraps isn't always out of range. Sometimes it's only wrong.**

> [!PITFALL]
> `%` doesn't repair a subtraction that went below zero. Add instead: start at the oldest item and go forward.

## Step 3: a blank for the type

A ring of numbers and a ring of texts are the same code. A **template** leaves a blank for the type, and the compiler fills it in for every type you use:

```cpp
// largest.cpp - compiles, but for the wrong type
#include <print>

template <typename T>
T largest(T a, T b) {
    return a < b ? b : a;
}

int main() {
    std::println("{}", largest(3, 7));
    std::println("{}", largest("apple", "zebra"));
    std::println("{}", largest("zebra", "apple"));
}
```

```text
$ ./largest
7
apple
apple
```

For numbers it's right. For the words it says `apple` both times, though `zebra` should win. Text in quotes has the type `const char*`, an address in memory. The template compares the two **addresses**. It compiled, because addresses can be compared, but that was never the question.

A template takes every type for which the code happens to compile. That's too much. A **concept** says which types are meant:

```cpp
#include <concepts>
#include <print>
#include <string>
#include <type_traits>

template <std::totally_ordered T>
    requires(!std::is_pointer_v<T>)
T largest(T a, T b) {
    return a < b ? b : a;
}

int main() {
    std::println("{}", largest(3, 7));
    std::println("{}", largest(std::string("apple"), std::string("zebra")));
}
```

`std::totally_ordered` means "can be compared with `<`, `==` and the others", and `requires` adds a condition of your own. Now `largest("apple", "zebra")` is refused, and the error names the condition.

## Step 4: the container

```cpp
// ring.hpp (excerpt)
// Promise: it never holds more than capacity() items. Item 0 is the oldest one.
template <std::movable T>
class Ring {
public:
    explicit constexpr Ring(std::size_t capacity) : capacity_(capacity) {
        if (capacity == 0) throw std::invalid_argument("a ring needs room for at least one item");
        items_.reserve(capacity);
    }

    constexpr void add(T item) {
        if (items_.empty()) oldest_ = 0;                 // after clear, or after someone moved the items away
        if (items_.size() < capacity_) {
            items_.push_back(std::move(item));
        } else {
            items_[oldest_] = std::move(item);
            oldest_ = (oldest_ + 1) % capacity_;
        }
    }

    constexpr void clear() noexcept { items_.clear(); }

    constexpr const T& at(std::size_t i) const {
        if (i >= items_.size()) throw std::out_of_range("the ring has no such item");
        return items_[(oldest_ + i) % items_.size()];    // both are small, so the sum can't wrap
    }

    constexpr std::size_t size() const noexcept { return items_.size(); }
```

`std::movable` is the only thing the ring asks of `T`: its values can be moved from one place to another. What happens with a type that can't?

```cpp
// bad.cpp
// does not compile
#include "ring.hpp"

struct Fixed {
    const int id = 0;          // can't be assigned, so it can't be moved into a used place
};

int main() { Ring<Fixed> ring(3); }
```

```text
$ c++ -std=c++23 -fsyntax-only bad.cpp
...
bad.cpp:9:24: error: template constraint failure for ‘template<class T>  requires  movable<T> class Ring’
...
bad.cpp:9:24: note: constraints not satisfied
...
```

One line says which demand wasn't met. Without the concept you'd get an error from the inside of `add`, about code that the user of your class has never seen.

The rest is made of habits you already have:

- **The invariant** stands at the top: never more than `capacity()` items, and item 0 is the oldest.
- **The constructor** refuses 0, because `% 0` is undefined behavior.
- **`at` checks**, and only adds. `oldest_ + i` can't wrap, since both are smaller than the capacity.
- **`add` takes the item by value** and moves it into its place. So a caller can hand over a copy or give the original away.
- **There's no destructor.** The `std::vector` inside owns the items: the rule of zero.

Everything stands in the header. The compiler has to see the whole template to fill in the blank, so there's no `.cpp` file for it.

## Step 5: make `for` work

A `for` loop over a container needs `begin()` and `end()`, and they return **iterators**: small objects that know a place, can move on with `++`, and give you the item with `*`.

```cpp
// ring.hpp (excerpt)
    // What a for loop needs: something that knows its place, can move on, and can be compared
    class Iterator {
    public:
        using value_type = T;
        using difference_type = std::ptrdiff_t;

        constexpr Iterator() = default;
        constexpr Iterator(const Ring* ring, std::size_t i) : ring_(ring), i_(i) {}

        constexpr const T& operator*() const { return ring_->at(i_); }
        constexpr Iterator& operator++() {
            i_++;
            return *this;
        }
        constexpr Iterator operator++(int) {
            Iterator old = *this;
            i_++;
            return old;
        }
        constexpr bool operator==(const Iterator&) const = default;

    private:
        const Ring* ring_ = nullptr;
        std::size_t i_ = 0;
    };

    constexpr Iterator begin() const { return Iterator(this, 0); }
    constexpr Iterator end() const { return Iterator(this, size()); }
```

The two lines with `value_type` and `difference_type` tell the standard library what it's dealing with. And this line at the end of the header proves that nothing is missing:

```cpp
// ring.hpp (excerpt)
static_assert(std::forward_iterator<Ring<int>::Iterator>);
```

Now all of this works, though you've written none of it:

```cpp
// (excerpt)
for (const std::string& line : recent) std::println("{}", line);
std::ranges::count(ring, 7);
auto even = numbers | std::views::filter([](int n) { return n % 2 == 0; });
```

The last line is a **view**. It copies nothing and does nothing until you go through it. `filter` leaves items out, `transform` changes them, `take(5)` stops after five, and `|` joins them from left to right.

> [!PITFALL]
> An iterator and a view are like a `string_view`: they **look** at a container. If the container ends or changes, they're no good any more. Look, don't keep. In this ring, adding an item while you loop over it gives you an item twice or leaves one out, though `at` makes sure that you never leave the memory.

## Step 6: tests before the program exists

`constexpr` functions can run inside the compiler, and `static_assert` checks the result:

```cpp
// test_ring.cpp (excerpt)
// These run while the compiler works. If one is wrong, there is no program.
constexpr int sum_of_last(int count, std::size_t capacity) {
    Ring<int> ring(capacity);
    for (int i = 1; i <= count; i++) ring.add(i);
    int sum = 0;
    for (const int item : ring) sum += item;
    return sum;
}
static_assert(sum_of_last(0, 3) == 0);
static_assert(sum_of_last(2, 3) == 1 + 2);
static_assert(sum_of_last(12, 3) == 10 + 11 + 12);
static_assert(std::ranges::forward_range<Ring<std::string>>);
```

The compiler accepts no undefined behavior while it runs your code. If the ring read outside its memory in one of these tests, you'd get an error and no program.

For everything else, compare with something simple:

```cpp
// test_ring.cpp (excerpt)
    // Next to a slow, simple version that is easy to trust: they must always agree
    for (std::size_t capacity = 1; capacity <= 12; capacity++) {
        Ring<int> ring(capacity);
        std::deque<int> simple;
        for (int i = 0; i < 50; i++) {
            ring.add(i);
            simple.push_back(i);
            if (simple.size() > capacity) simple.pop_front();
            assert(ring.size() == simple.size() && std::ranges::equal(ring, simple));
            assert(ring.at(0) == simple.front() && ring.at(ring.size() - 1) == simple.back());
        }
```

`std::deque` with `push_back` and `pop_front` does the same job. It's slower, and so simple that you can see that it's right. The test tries every size from 1 to 12, so the bug from step 2 has nowhere to hide. **If you write a clever version, keep a simple one to check it.**

```text
$ make test
...
all tests passed
```

## Step 7: the tool

```cpp
// ringlog.cpp (excerpt)
int watch(std::istream& in, std::string_view wanted, std::size_t before) {
    Ring<std::string> recent(before);
    std::string line;
    int found = 0;
    for (long number = 1; std::getline(in, line); number++) {
        std::string shown = std::format("{:>6}  {}", number, printable(line));
        if (!line.contains(wanted)) {
            recent.add(std::move(shown));
            continue;
        }
        found++;
        for (const std::string& old : recent) std::println("{}", old);
        std::println("{}  <--", shown);
        recent.clear();
    }
    return found;
}
```

Each line is cleaned and shortened **before** it's kept, with the `printable` you know from [CX4](/tracks/cpp-foundations/cx04-probewatch). So the memory it needs has an upper limit: the number of lines times the longest piece it keeps. That limit makes it possible to leave it running for months.

After a match the ring is emptied, so that no line is shown twice.

## Practice

**1.** Write a function template `clamp_to` that brings a value between a lowest and a highest one. Which concept does it need, and what does it do when lowest is bigger than highest?

:::solution
```cpp
#include <concepts>
#include <print>
#include <stdexcept>

template <std::totally_ordered T>
constexpr T clamp_to(T value, T lowest, T highest) {
    if (highest < lowest) throw std::invalid_argument("lowest is above highest");
    if (value < lowest) return lowest;
    if (highest < value) return highest;
    return value;
}

static_assert(clamp_to(5, 1, 3) == 3);
static_assert(clamp_to(-5, 1, 3) == 1);
static_assert(clamp_to(2, 1, 3) == 2);

int main() { std::println("{}", clamp_to(1.5, 0.0, 1.0)); }
```

The standard library has `std::clamp`. With the limits the wrong way round, its behavior is undefined.
:::

**2.** What does this print, and why?

```cpp
#include <print>
#include <ranges>
#include <vector>

int main() {
    std::vector<int> numbers = {1, 2, 3, 4};
    auto big = numbers | std::views::filter([](int n) { return n > 2; });
    numbers[0] = 9;
    for (const int n : big) std::print("{} ", n);
    std::println("");
}
```

:::answer
`9 3 4`. The view does its work only when the loop goes through it, and by then the first number is 9. That can be useful, or a surprise. If you want the state of this moment, turn it into a container: `std::ranges::to<std::vector>()` at the end of the chain, where your library has it.
:::

**3.** Why does `Ring` throw for a capacity of 0, and not just keep nothing?

:::answer
`(oldest_ + 1) % capacity_` with 0 is undefined behavior, so something has to be done. A ring that keeps nothing would be possible with a special case. But a 0 here is far more likely to be a mistake, such as a setting that couldn't be read, and then you'd have a log that silently remembers nothing.
:::

## Project solution

> [!PROJECT]
> Build `Ring<T>` and `COMMAND | ringlog LINES TEXT`:
> 1. a ring never holds more than its capacity, and item 0 is the oldest;
> 2. it works with every type that can be moved, also with `std::unique_ptr`, and refuses others with a clear message;
> 3. it works in `for` loops, with algorithms and with views;
> 4. `ringlog` shows up to LINES lines before each match, with their numbers;
> 5. its memory has an upper limit, and nothing from the input reaches the terminal uncleaned.

:::solution Project solution
`ring.hpp`:

```cpp
// ring.hpp - remembers the newest items and forgets the oldest
#ifndef RING_HPP
#define RING_HPP

#include <concepts>
#include <cstddef>
#include <iterator>
#include <stdexcept>
#include <utility>
#include <vector>

// Promise: it never holds more than capacity() items. Item 0 is the oldest one.
template <std::movable T>
class Ring {
public:
    explicit constexpr Ring(std::size_t capacity) : capacity_(capacity) {
        if (capacity == 0) throw std::invalid_argument("a ring needs room for at least one item");
        items_.reserve(capacity);
    }

    constexpr void add(T item) {
        if (items_.empty()) oldest_ = 0;                 // after clear, or after someone moved the items away
        if (items_.size() < capacity_) {
            items_.push_back(std::move(item));
        } else {
            items_[oldest_] = std::move(item);
            oldest_ = (oldest_ + 1) % capacity_;
        }
    }

    constexpr void clear() noexcept { items_.clear(); }

    constexpr const T& at(std::size_t i) const {
        if (i >= items_.size()) throw std::out_of_range("the ring has no such item");
        return items_[(oldest_ + i) % items_.size()];    // both are small, so the sum can't wrap
    }

    constexpr std::size_t size() const noexcept { return items_.size(); }
    constexpr std::size_t capacity() const noexcept { return capacity_; }

    // What a for loop needs: something that knows its place, can move on, and can be compared
    class Iterator {
    public:
        using value_type = T;
        using difference_type = std::ptrdiff_t;

        constexpr Iterator() = default;
        constexpr Iterator(const Ring* ring, std::size_t i) : ring_(ring), i_(i) {}

        constexpr const T& operator*() const { return ring_->at(i_); }
        constexpr Iterator& operator++() {
            i_++;
            return *this;
        }
        constexpr Iterator operator++(int) {
            Iterator old = *this;
            i_++;
            return old;
        }
        constexpr bool operator==(const Iterator&) const = default;

    private:
        const Ring* ring_ = nullptr;
        std::size_t i_ = 0;
    };

    constexpr Iterator begin() const { return Iterator(this, 0); }
    constexpr Iterator end() const { return Iterator(this, size()); }

private:
    std::size_t capacity_;
    std::size_t oldest_ = 0;
    std::vector<T> items_;
};

static_assert(std::forward_iterator<Ring<int>::Iterator>);

#endif
```

`ringlog.cpp`:

```cpp
// ringlog.cpp - what happened just before it went wrong?
#include <charconv>
#include <exception>
#include <format>
#include <iostream>
#include <print>
#include <string>
#include <string_view>

#include "ring.hpp"

constexpr std::size_t max_lines = 100'000;
constexpr std::size_t max_kept = 500;             // bytes of one line

// The start of a line, with everything a terminal could act on written out.
std::string printable(std::string_view text) {
    std::string result;
    for (const char c : text.substr(0, max_kept)) {
        const auto byte = static_cast<unsigned char>(c);
        if ((byte >= 0x20 && byte < 0x7f) || c == '\t') {
            result += c;
        } else {
            result += std::format("\\x{:02x}", byte);
        }
    }
    if (text.size() > max_kept) result += "...";
    return result;
}

int watch(std::istream& in, std::string_view wanted, std::size_t before) {
    Ring<std::string> recent(before);
    std::string line;
    int found = 0;
    for (long number = 1; std::getline(in, line); number++) {
        std::string shown = std::format("{:>6}  {}", number, printable(line));
        if (!line.contains(wanted)) {
            recent.add(std::move(shown));
            continue;
        }
        found++;
        for (const std::string& old : recent) std::println("{}", old);
        std::println("{}  <--", shown);
        recent.clear();
    }
    return found;
}

int main(int argc, char** argv) {
    if (argc != 3) {
        std::println(stderr, "usage: COMMAND | ringlog LINES TEXT");
        return 2;
    }
    const std::string_view text = argv[1];
    std::size_t before = 0;
    const auto [stopped, error] = std::from_chars(text.data(), text.data() + text.size(), before);
    if (error != std::errc{} || stopped != text.data() + text.size() || before == 0 || before > max_lines) {
        std::println(stderr, "ringlog: LINES must be a whole number from 1 to {}", max_lines);
        return 2;
    }
    try {
        const int found = watch(std::cin, argv[2], before);
        if (std::cin.bad()) {
            std::println(stderr, "ringlog: reading failed");
            return 2;
        }
        return found > 0 ? 0 : 1;
    } catch (const std::exception& problem) {
        std::println(stderr, "ringlog: {}", problem.what());
        return 2;
    }
}
```

`test_ring.cpp`:

```cpp
// test_ring.cpp
#undef NDEBUG
#include <algorithm>
#include <array>
#include <cassert>
#include <deque>
#include <memory>
#include <print>
#include <ranges>
#include <string>
#include <utility>

#include "ring.hpp"

// These run while the compiler works. If one is wrong, there is no program.
constexpr int sum_of_last(int count, std::size_t capacity) {
    Ring<int> ring(capacity);
    for (int i = 1; i <= count; i++) ring.add(i);
    int sum = 0;
    for (const int item : ring) sum += item;
    return sum;
}
static_assert(sum_of_last(0, 3) == 0);
static_assert(sum_of_last(2, 3) == 1 + 2);
static_assert(sum_of_last(12, 3) == 10 + 11 + 12);
static_assert(std::ranges::forward_range<Ring<std::string>>);

int main() {
    // Next to a slow, simple version that is easy to trust: they must always agree
    for (std::size_t capacity = 1; capacity <= 12; capacity++) {
        Ring<int> ring(capacity);
        std::deque<int> simple;
        for (int i = 0; i < 50; i++) {
            ring.add(i);
            simple.push_back(i);
            if (simple.size() > capacity) simple.pop_front();
            assert(ring.size() == simple.size() && std::ranges::equal(ring, simple));
            assert(ring.at(0) == simple.front() && ring.at(ring.size() - 1) == simple.back());
        }
        ring.clear();
        for (const int i : {7, 8}) ring.add(i);
        assert(ring.at(ring.size() - 1) == 8);

        // A ring whose items were moved to another one can be used again
        for (int i = 0; i < 17; i++) ring.add(i);
        const Ring<int> other = std::move(ring);
        assert(other.at(other.size() - 1) == 16);
        ring.add(1);
        ring.add(2);
        assert(ring.at(ring.size() - 1) == 2);
    }

    // Things that can be moved but not copied
    Ring<std::unique_ptr<int>> owners(2);
    for (int i = 0; i < 5; i++) owners.add(std::make_unique<int>(i));
    assert(*owners.at(0) == 3 && *owners.at(1) == 4);

    // Views work with it
    Ring<int> numbers(5);
    for (int i = 0; i < 20; i++) numbers.add(i);
    auto even = numbers | std::views::filter([](int n) { return n % 2 == 0; });
    assert(std::ranges::equal(even, std::array{16, 18}));

    int refused = 0;
    try { Ring<int> none(0); } catch (const std::invalid_argument&) { refused++; }
    try { numbers.at(5); } catch (const std::out_of_range&) { refused++; }
    assert(refused == 2);

    std::println("all tests passed");
}
```

`Makefile`:

```makefile
# Makefile
CXX      ?= c++
WARN     := -std=c++23 -Wall -Wextra -Wpedantic -Wshadow -Wconversion
CHECKED  := -D_GLIBCXX_ASSERTIONS -D_LIBCPP_HARDENING_MODE=_LIBCPP_HARDENING_MODE_FAST
DEV      := $(WARN) $(CHECKED) -g -fsanitize=address,undefined -fno-sanitize-recover=all
SHIP     := $(WARN) $(CHECKED) -O2 -U_FORTIFY_SOURCE -D_FORTIFY_SOURCE=3 -fstack-protector-strong

.PHONY: all test clean

all: ringlog

ringlog: ringlog.cpp ring.hpp
	$(CXX) $(SHIP) ringlog.cpp -o $@

test: test_ring.cpp ring.hpp
	$(CXX) $(DEV) test_ring.cpp -o test_ring
	./test_ring

clean:
	rm -f ringlog test_ring
```
:::

> [!CHALLENGE]
> Show lines **after** the match too, like `grep -A`. What happens when another match comes during those lines? Decide first, write the expected output for three cases, and then the code.

## Quick reference

| Need | Write |
|---|---|
| Code for any type | `template <typename T>` |
| Only for certain types | `template <std::totally_ordered T>`, or `requires(condition)` |
| A type you can compare | `std::totally_ordered` |
| A type you can move | `std::movable` |
| Let `for` work | `begin()` and `end()` that return iterators |
| Check an iterator | `static_assert(std::forward_iterator<It>);` |
| Leave out, change, stop early | `views::filter`, `views::transform`, `views::take` |

## The habits so far

1. Make wrong objects impossible. Everything has exactly one owner.
2. Prepare first, then switch. Test the failures.
3. **Count forward, don't subtract.** A wrapped index can look valid.
4. **Say what a template expects**, so mistakes stop at the door.
5. **Check the clever version against a simple one.**
6. **What runs for months needs an upper limit.**

## Self-check

**Q1.** Why did no safety net notice the wrong event in step 2?

:::answer
The place was wrong but valid. The subtraction of sizes wraps around by definition, and `%` brought the huge number back into the range. Only a test that knows the right answer can find it.
:::

**Q2.** What does a concept do for the person who uses your template?

:::answer
It says what the type must be able to do. If it can't, the compiler names the missing demand at the place of the call, and doesn't show errors from inside your code. It also keeps out types that would compile and do the wrong thing.
:::

**Q3.** Why does the test compare the ring with a `std::deque`?

:::answer
The simple version is easy to trust. If both agree for every size and every number of items, the clever one is right in all of those cases, including the ones you wouldn't have thought of.
:::

## Checkpoint

That's Part 2. Your types keep their promises, clean up after themselves, fail without damage and work with everything the standard library offers. In Part 3 you take them outside: to files that lie, to many threads at once, and to other people's computers.
