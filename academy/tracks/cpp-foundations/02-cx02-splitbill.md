---
title: "CX2: splitbill, money without mistakes"
group: "Part 1: First tools"
summary: Split a restaurant bill to the last cent, and learn number types, overflow, safe parsing with from_chars and std::optional, and how to spread a program over several files with real tests.
labs: [bash-basics]
---
## What you'll build

`splitbill` adds a tip and shares the total, so that the shares add up to exactly what is owed:

```text
$ ./splitbill 84.50 3 15
bill 84.50  tip 12.68  total 97.18
    1 x 32.40
    2 x 32.39
$ ./splitbill 90 4
bill 90.00  tip 0.00  total 90.00
    4 x 22.50
$ ./splitbill 84.50 3people
splitbill: people must be a whole number from 1 to 1000
```

## What you'll learn

- Number types: `int`, `std::int64_t`, `double`, and what each can't do
- Overflow: what happens when a number doesn't fit
- Turning text into a number without being fooled
- `std::optional`, for an answer that may not exist
- Headers and source files, and a test program of your own

## Step 1: the first try, and four ways to break it

Values on the command line reach `main` through `argc`, how many there are, and `argv`, the texts themselves. `argv[0]` is the name of the program, so the first real value is `argv[1]`.

```cpp
// naive.cpp - splits a bill, wrongly
#include <print>
#include <string>

int main(int argc, char** argv) {
    if (argc != 3) return 2;
    double bill = std::stod(argv[1]);
    int people = std::stoi(argv[2]);
    int cents = static_cast<int>(bill * 100);
    std::println("{} cents each for {} people", cents / people, people);
}
```

`double` is a number with a decimal point, and `std::stod` and `std::stoi` turn text into a `double` or an `int`. It looks reasonable. Now use it like a customer, and then like an attacker:

```text
$ ./naive 19.99 1
1998 cents each for 1 people
$ ./naive 90 3people
3000 cents each for 3 people
$ ./naive 30000000 2
-1073741824 cents each for 2 people
$ ./naive 90 0
naive.cpp:10:55: runtime error: division by zero
...
```

1. **19.99 became 1998 cents.** A cent is gone.
2. **`3people` was accepted as 3.** `std::stoi` reads as far as it can and ignores the rest.
3. **30 million became a negative amount.** Someone gets money back.
4. **Zero people crashed it.** Dividing by zero is undefined behavior too.

Notice which one the sanitizer reported: only the last. The first two are perfectly valid C++ that does the wrong thing, and the third slips past the checks that `-fsanitize=undefined` turns on. **Tools find broken code. They can't find wrong ideas.** For those you need to think about the values, and to test.

## Step 2: count cents

```text
$ ./exact
19.98999999999999844
0.30000000000000004
```

A `double` stores fractions in binary, and most decimal fractions don't fit, just as 1/3 doesn't fit in decimals. 19.99 is stored as a number slightly below it, times 100 gives slightly less than 1999, and turning that into an `int` cuts it off to 1998.

The cure is to never have a fraction. Count in the smallest unit, cents, with whole numbers:

```cpp
// money.hpp (excerpt)
using Cents = std::int64_t;

inline constexpr Cents max_amount = 100'000'000;   // 1,000,000.00
inline constexpr int max_people = 1000;
inline constexpr int max_tip = 100;                // percent
```

`using Cents = std::int64_t;` gives a type a name that says what it means. `std::int64_t` is a whole number of 64 bits. The `'` in `100'000'000` is only there to make it readable.

| Type | Holds | Watch out for |
|---|---|---|
| `int` | whole numbers up to about 2.1 billion | overflow |
| `std::int64_t` | whole numbers up to about 9.2 quintillion | overflow, but much later |
| `std::size_t` | sizes, never negative | subtracting |
| `double` | fractions, about 15 digits | never exact, so not for money |

## Step 3: make overflow impossible

When an `int` gets too big, the result is undefined. You could check before every calculation. It's easier to **limit what comes in**, and then prove once that nothing can go wrong after that:

- An amount is at most 100,000,000 cents.
- A tip is at most 100 percent.
- So `bill * percent` is at most 10,000,000,000. That doesn't fit in an `int`, but it uses only about a billionth of what fits in 64 bits.

```cpp
// money.cpp (excerpt)
Cents tip_for(Cents bill, int percent) {
    return (bill * percent + 50) / 100;
}
```

Whole-number division cuts off the rest, so adding half of 100 first rounds to the nearest cent. Because of the limits, this line needs no check of its own.

> [!TIP]
> Write such a proof in a comment or a test whenever you multiply numbers that came from outside. "It will never be that big" is a guess. "It was refused above this limit" is a fact.

## Step 4: a number, or nothing

What should a function return when the text isn't a number? Not 0, because 0 is a number too. C++ has a type for "a value, or nothing":

```cpp
// money.cpp (excerpt)
std::optional<int> parse_count(std::string_view text, int max) {
    int value = 0;
    const char* end = text.data() + text.size();
    const auto [stopped, error] = std::from_chars(text.data(), end, value);
    if (error != std::errc{} || stopped != end) return std::nullopt;   // not a number, or more after it
    if (value < 0 || value > max) return std::nullopt;
    return value;
}
```

- `std::optional<int>` holds an `int`, or nothing. `std::nullopt` is the nothing.
- `std::from_chars` reads a number from a piece of text. It takes the start and the end of the text, and returns **where it stopped** and **what went wrong**.
- `const auto [stopped, error] = ...` puts those two into two variables. `auto` lets the compiler work out the types.

The two comparisons do the work that `std::stoi` skipped. `error` catches text that isn't a number, and numbers that don't fit in an `int`. `stopped != end` catches everything left over: `3people` stops at the `p`, and that isn't the end.

The third line checks the range. **A parser that returns a value should return a good one**, so that nobody after it has to wonder.

The caller asks whether there is a value, and then takes it out with `*`:

```cpp
// splitbill.cpp (excerpt)
    const auto people = parse_count(argv[2], max_people);
    if (!people || *people == 0) {
        std::println(stderr, "splitbill: people must be a whole number from 1 to {}", max_people);
        return 2;
    }
```

> [!PITFALL]
> `*people` on an empty optional is undefined behavior, just like reading past the end of a list. The checked library from CX0 stops it, but the habit is to **test first, in the same place**, as here. `||` helps: if the left side is true, C++ never looks at the right side, so `*people` is only used when there is something in it.

## Step 5: an amount of money

`parse_money` splits the text at the dot and uses `parse_count` for both parts:

```cpp
// money.cpp (excerpt)
std::optional<Cents> parse_money(std::string_view text) {
    const std::size_t dot = text.find('.');
    const std::string_view whole = text.substr(0, dot);
    const auto units = parse_count(whole, static_cast<int>(max_amount / 100));
    if (!units) return std::nullopt;

    int cents = 0;
    if (dot != std::string_view::npos) {
        const std::string_view rest = text.substr(dot + 1);
        const auto digits = parse_count(rest, 99);
        if (!digits || rest.size() > 2) return std::nullopt;
        cents = rest.size() == 1 ? *digits * 10 : *digits;             // 84.5 means 84.50
    }

    const Cents amount = Cents{*units} * 100 + cents;
    if (amount > max_amount) return std::nullopt;
    return amount;
}
```

`substr(0, dot)` is the part before the dot. If there is no dot, `find` returns `std::string_view::npos`, a special value for "not found", and `substr` then takes everything.

Two traps are hidden here. `84.5` means 50 cents and `84.05` means 5, so the number of digits counts, not only their value. And `Cents{*units} * 100` turns the number into 64 bits **before** it multiplies. `*units * 100` would be calculated as an `int` first.

It refuses `84,50`, `1e3` and `.50`. You could accept some of these, but every extra form is one more way to misunderstand someone. If a comma means a decimal point to one person and thousands to another, asking again is the honest answer.

## Step 6: share it fairly

100.00 for 3 people is 33.33 each, and one cent is left over. Someone has to pay it:

```cpp
// money.cpp (excerpt)
std::vector<Cents> split(Cents total, int people) {
    if (total < 0 || people < 1) throw std::invalid_argument("split needs a total of 0 or more and at least 1 person");
    const Cents share = total / people;
    const Cents left_over = total % people;                            // always less than people
    std::vector<Cents> shares;
    for (int i = 0; i < people; i++) {
        shares.push_back(i < left_over ? share + 1 : share);
    }
    return shares;
}
```

`%` gives what's left after division. If two cents are left over, the first two people pay one more. `condition ? a : b` is a short `if` that gives a value. `shares.push_back(...)` adds an item to the end of the list.

Splitting among zero people makes no sense, and the function can't return a sensible list for it, so it **throws an exception**: it stops and reports the problem to whoever called it. `splitbill` never lets that happen, because `main` refuses zero first. The check is there for the next program that uses this function. You'll do a whole lesson on errors in CX7.

## Step 7: three files instead of one

The part that calculates should be usable without the part that talks to people. So the program is split:

| File | Holds |
|---|---|
| `money.hpp` | the **header**: which functions there are and what they promise |
| `money.cpp` | the functions themselves |
| `splitbill.cpp` | `main`: reads the command line, prints the result |
| `test_money.cpp` | another `main`, which tests the functions |

A file that uses the functions says `#include "money.hpp"`. The lines with `#ifndef`, `#define` and `#endif` in the header make sure that it counts only once, even if it's included twice.

Give the compiler all the `.cpp` files that belong together:

```text
$ cxdev splitbill.cpp money.cpp -o splitbill
$ cxdev test_money.cpp money.cpp -o test_money
$ ./test_money
all tests passed
```

`assert(something)` stops the program when that something isn't true. The first line of the test, `#undef NDEBUG`, makes sure asserts are on, because some build settings turn them off without a word, and then every test passes.

The most useful test isn't about one bill. It is a rule that must hold for **every** bill:

```cpp
// test_money.cpp (excerpt)
    // However a total is split, nothing is lost and nobody pays 2 cents more than anyone else
    for (Cents total : {Cents{0}, Cents{1}, Cents{9718}, Cents{10000}, max_amount * 2}) {
        for (int people : {1, 2, 3, 7, max_people}) {
            const auto shares = split(total, people);
            assert(std::ssize(shares) == people);
            assert(std::accumulate(shares.begin(), shares.end(), Cents{0}) == total);
            assert(shares.front() - shares.back() <= 1);
        }
    }
```

The outer loops try 25 combinations, from nothing to two million, for one person up to a thousand. If the sum of the shares ever differs from the total, a cent was made or lost. Rules like this find bugs you didn't think of.

## Practice

**1.** What's wrong with this check?

```cpp
// (excerpt)
int total = price * amount;
if (total < 0) return std::nullopt;   // it overflowed
```

:::answer
It checks too late. The overflow has already happened, and for an `int` that's undefined behavior. The compiler may assume it never happens, conclude that the product of two positive numbers can't be negative, and remove the check completely. Limit both numbers before you multiply, or calculate in a type where the result surely fits.
:::

**2.** Let `splitbill` accept a currency sign in front, so that `$84.50` works.

:::hint
`text.starts_with('$')` asks, and `text.remove_prefix(1)` makes a `string_view` begin one character later. Do it once, at the start of `parse_money`.
:::

:::solution
```cpp
// money.cpp (excerpt)
std::optional<Cents> parse_money(std::string_view text) {
    if (text.starts_with('$')) text.remove_prefix(1);
    // ... the rest stays the same
```

Tests: `assert(parse_money("$84.50") == 8450);`, and add `"$"`, `"$$5"` and `"5$"` to the list of bad ones. In the shell, write `'$84.50'` in single quotes. Without them the shell replaces `$8` before your program sees it.
:::

**3.** `split` gives the extra cents to the first people in the list. If a shop did this with thousands of orders, always in the same order, who would notice?

:::answer
The person who is always first pays a cent more every time. It's small, but it isn't fair, and in a real payment system it should be written down who carries the difference. Some systems rotate, or give the extra cent to the largest share. The important thing is that it's a decision and not an accident.
:::

## Project solution

> [!PROJECT]
> Build `splitbill AMOUNT PEOPLE [TIP%]`:
> 1. all amounts are whole cents, at most 1,000,000.00;
> 2. anything that isn't completely a number, or is out of range, is refused with a message that shows the right form, and the program returns 2;
> 3. the tip is rounded to the nearest cent;
> 4. the shares add up to the total exactly, and no two differ by more than a cent;
> 5. the test program passes.

:::solution Project solution
`money.hpp`:

```cpp
// money.hpp - amounts of money, counted in cents
#ifndef MONEY_HPP
#define MONEY_HPP

#include <cstdint>
#include <optional>
#include <string>
#include <string_view>
#include <vector>

using Cents = std::int64_t;

inline constexpr Cents max_amount = 100'000'000;   // 1,000,000.00
inline constexpr int max_people = 1000;
inline constexpr int max_tip = 100;                // percent

// Reads a whole number from 0 to max. The whole text must be the number.
std::optional<int> parse_count(std::string_view text, int max);

// Reads an amount such as 84, 84.5 or 84.50, up to max_amount.
std::optional<Cents> parse_money(std::string_view text);

// 8450 becomes "84.50".
std::string show(Cents amount);

// The tip on a bill, rounded to the nearest cent.
Cents tip_for(Cents bill, int percent);

// Splits a total so that the shares add up to it exactly. people must be at least 1.
std::vector<Cents> split(Cents total, int people);

#endif
```

`money.cpp`:

```cpp
// money.cpp
#include "money.hpp"

#include <charconv>
#include <cstddef>
#include <format>
#include <stdexcept>
#include <system_error>

std::optional<int> parse_count(std::string_view text, int max) {
    int value = 0;
    const char* end = text.data() + text.size();
    const auto [stopped, error] = std::from_chars(text.data(), end, value);
    if (error != std::errc{} || stopped != end) return std::nullopt;   // not a number, or more after it
    if (value < 0 || value > max) return std::nullopt;
    return value;
}

std::optional<Cents> parse_money(std::string_view text) {
    const std::size_t dot = text.find('.');
    const std::string_view whole = text.substr(0, dot);
    const auto units = parse_count(whole, static_cast<int>(max_amount / 100));
    if (!units) return std::nullopt;

    int cents = 0;
    if (dot != std::string_view::npos) {
        const std::string_view rest = text.substr(dot + 1);
        const auto digits = parse_count(rest, 99);
        if (!digits || rest.size() > 2) return std::nullopt;
        cents = rest.size() == 1 ? *digits * 10 : *digits;             // 84.5 means 84.50
    }

    const Cents amount = Cents{*units} * 100 + cents;
    if (amount > max_amount) return std::nullopt;
    return amount;
}

std::string show(Cents amount) {
    return std::format("{}.{:02}", amount / 100, amount % 100);
}

Cents tip_for(Cents bill, int percent) {
    return (bill * percent + 50) / 100;
}

std::vector<Cents> split(Cents total, int people) {
    if (total < 0 || people < 1) throw std::invalid_argument("split needs a total of 0 or more and at least 1 person");
    const Cents share = total / people;
    const Cents left_over = total % people;                            // always less than people
    std::vector<Cents> shares;
    for (int i = 0; i < people; i++) {
        shares.push_back(i < left_over ? share + 1 : share);
    }
    return shares;
}
```

`splitbill.cpp`:

```cpp
// splitbill.cpp - who pays what?
#include <print>
#include <string_view>

#include "money.hpp"

int main(int argc, char** argv) {
    if (argc < 3 || argc > 4) {
        std::println(stderr, "usage: splitbill AMOUNT PEOPLE [TIP%]");
        return 2;
    }

    const auto bill = parse_money(argv[1]);
    if (!bill) {
        std::println(stderr, "splitbill: the amount must look like 84.50, up to {}", show(max_amount));
        return 2;
    }
    const auto people = parse_count(argv[2], max_people);
    if (!people || *people == 0) {
        std::println(stderr, "splitbill: people must be a whole number from 1 to {}", max_people);
        return 2;
    }
    const auto percent = parse_count(argc == 4 ? argv[3] : "0", max_tip);
    if (!percent) {
        std::println(stderr, "splitbill: the tip must be a whole number from 0 to {}", max_tip);
        return 2;
    }

    const Cents tip = tip_for(*bill, *percent);
    const Cents total = *bill + tip;
    std::println("bill {}  tip {}  total {}", show(*bill), show(tip), show(total));

    const auto shares = split(total, *people);
    int pay_more = 0;
    for (const Cents share : shares) {
        if (share > shares.back()) pay_more++;
    }
    if (pay_more > 0) std::println("{:>5} x {}", pay_more, show(shares.front()));
    std::println("{:>5} x {}", *people - pay_more, show(shares.back()));
    return 0;
}
```

`test_money.cpp`:

```cpp
// test_money.cpp
#undef NDEBUG
#include <cassert>
#include <numeric>
#include <print>
#include <stdexcept>

#include "money.hpp"

int main() {
    // Whole numbers
    assert(parse_count("0", 10) == 0);
    assert(parse_count("10", 10) == 10);
    for (const char* bad : {"", " 3", "3 ", "3people", "-1", "+3", "11", "99999999999", "0x3", "three"}) {
        assert(!parse_count(bad, 10));
    }

    // Money
    assert(parse_money("84") == 8400);
    assert(parse_money("84.5") == 8450);
    assert(parse_money("84.05") == 8405);
    assert(parse_money("19.99") == 1999);
    assert(parse_money("1000000") == max_amount);
    for (const char* bad : {"", ".", "84.", ".50", "84.505", "84,50", "84.-5", "-84", "1000000.01", "1e3", "nan"}) {
        assert(!parse_money(bad));
    }
    assert(show(8405) == "84.05");
    assert(show(7) == "0.07");

    // Tips are rounded to the nearest cent
    assert(tip_for(8450, 15) == 1268);          // 12.675
    assert(tip_for(100, 0) == 0);

    // However a total is split, nothing is lost and nobody pays 2 cents more than anyone else
    for (Cents total : {Cents{0}, Cents{1}, Cents{9718}, Cents{10000}, max_amount * 2}) {
        for (int people : {1, 2, 3, 7, max_people}) {
            const auto shares = split(total, people);
            assert(std::ssize(shares) == people);
            assert(std::accumulate(shares.begin(), shares.end(), Cents{0}) == total);
            assert(shares.front() - shares.back() <= 1);
        }
    }

    bool refused = false;
    try {
        split(100, 0);
    } catch (const std::invalid_argument&) {
        refused = true;
    }
    assert(refused);

    std::println("all tests passed");
}
```
:::

> [!CHALLENGE]
> Add `--weights 2,1,1` for a table where one person had twice as much. The shares must still add up exactly. Write the test for that rule first, and then the code.

## Quick reference

| Need | Write |
|---|---|
| Text to number | `std::from_chars(begin, end, value)`, then check the error **and** where it stopped |
| Maybe a value | `std::optional<int>`, with `return std::nullopt;` for nothing |
| Is there one? | `if (value)`, and then `*value` |
| A whole number with room | `std::int64_t` |
| What's left after division | `a % b` |
| Print with two digits | `std::format("{:02}", n)` |
| Several files | `cxdev main.cpp part.cpp -o app` |

## The habits so far

1. Check every read, limit every input, and build with all three nets.
2. **Parse completely or refuse.** Half a number is not a number.
3. **Limit first, then calculate**, so that overflow can't happen.
4. **Money is whole cents.**
5. **Test rules, not only examples.**

## Self-check

**Q1.** Why does `19.99 * 100` turn into 1998?

:::answer
19.99 can't be stored exactly as a `double`. The stored number is slightly smaller, the product is slightly less than 1999, and turning it into an `int` cuts off everything after the point.
:::

**Q2.** `std::from_chars` reported no error for `3people`. How do you find out that the text was wrong?

:::answer
By looking at where it stopped. It returns a pointer to the first character it didn't use. If that isn't the end of the text, something was left over, and the text wasn't just a number.
:::

**Q3.** Why is checking for a negative result a bad way to detect overflow?

:::answer
Overflow of a signed number is undefined behavior, so it's too late, and the compiler is allowed to remove a check that only makes sense after an overflow. Limit the values before the calculation.
:::

## Checkpoint

Your program now refuses what it can't understand, and it proves its own arithmetic. Next: [CX3](/tracks/cpp-foundations/cx03-wordforge), where you make passphrases that even you couldn't guess.
