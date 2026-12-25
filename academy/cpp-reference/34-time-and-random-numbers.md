---
title: Time and random numbers
group: Standard library
summary: Durations, clocks and dates with chrono, measuring correctly, and random numbers for games and for secrets, which are two different things.
---
## Durations and clocks

```cpp
#include <chrono>
#include <print>

using namespace std::chrono_literals;

int main() {
    const std::chrono::milliseconds timeout = 2s + 500ms;
    std::println("{} ms", timeout.count());
    std::println("{} s", std::chrono::duration_cast<std::chrono::seconds>(timeout).count());

    const std::chrono::year_month_day day{std::chrono::year(2026), std::chrono::month(2), std::chrono::day(29)};
    std::println("{}", day.ok());                                      // 2026 has no February 29
    const std::chrono::sys_days start = std::chrono::year(2026) / 12 / 25;
    const std::chrono::year_month_day later = start + std::chrono::days(10);
    std::println("{}-{:02}-{:02}", static_cast<int>(later.year()), static_cast<unsigned>(later.month()), static_cast<unsigned>(later.day()));
}
```

```text
2500 ms
2 s
false
2027-01-04
```

| Clock | For |
|---|---|
| `std::chrono::steady_clock` | measuring and timeouts: it never jumps |
| `std::chrono::system_clock` | the date and the time of day: somebody can set it |

Give durations a type. `void wait(std::chrono::milliseconds)` can't be called with seconds by mistake, and `void wait(int)` can.

## Measure

```cpp
#include <chrono>
#include <print>

int main() {
    const auto start = std::chrono::steady_clock::now();
    long long sum = 0;
    for (int i = 0; i < 1'000'000; i++) sum += i;
    const std::chrono::duration<double, std::milli> taken = std::chrono::steady_clock::now() - start;
    std::println("{} in {:.2f} ms", sum, taken.count());
}
```

Measure the release build, several times, and use the result, or the compiler removes the work.

## Random numbers for games and tests

```cpp
#include <print>
#include <random>

int main() {
    std::mt19937 generator(42);                      // a fixed seed: the same numbers each time
    std::uniform_int_distribution<int> die(1, 6);
    int smallest = 6;
    int largest = 1;
    for (int i = 0; i < 1000; i++) {
        const int n = die(generator);
        smallest = std::min(smallest, n);
        largest = std::max(largest, n);
    }
    std::println("{} to {}", smallest, largest);
}
```

```text
1 to 6
```

`generator() % 6` prefers some numbers a little. The distribution doesn't. Different libraries give different numbers for the same seed, as soon as a distribution is used.

## Random numbers for secrets

`std::mt19937` is **not** for passwords, keys, tokens or session ids. Everything it makes follows from its seed, and after 624 outputs an observer can work out the rest. Take numbers from the operating system:

```cpp
#include <print>
#include <random>
#include <string>

std::string make_token(std::size_t length) {
    constexpr std::string_view letters = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789";
    std::random_device device;                       // asks the system on Linux, macOS and Windows
    std::uniform_int_distribution<std::size_t> pick(0, letters.size() - 1);
    std::string token;
    for (std::size_t i = 0; i < length; i++) token += letters[pick(device)];
    return token;
}

int main() { std::println("{} letters", make_token(32).size()); }
```

```text
32 letters
```

The standard doesn't promise that `std::random_device` is good enough, but the common compilers on those three systems use the system's generator. For encryption and signatures, use a library made for it, such as libsodium, with its own random numbers.
