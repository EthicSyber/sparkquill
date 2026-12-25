---
title: Types and conversions
group: Language
summary: Number types and their sizes, how values are set, conversions that lose something, signed and unsigned, casts, and arithmetic that can't overflow.
---
## Number types

| Type | Usual size | For |
|---|---|---|
| `bool` | 1 byte | true or false |
| `char` | 1 byte | one byte of text; may be signed or unsigned |
| `int` | 4 bytes | ordinary whole numbers, up to 2,147,483,647 |
| `long long` | 8 bytes | bigger whole numbers |
| `std::int32_t`, `std::uint64_t`... | exactly that | files, networks, hashes (`<cstdint>`) |
| `std::size_t` | 8 bytes | sizes and indexes; never below 0 |
| `double` | 8 bytes | numbers with a fraction, about 15 digits |
| `std::byte` | 1 byte | raw data that isn't a number or text |

`long` has 8 bytes on Linux and macOS and 4 on Windows. Avoid it where the size matters.

## Give every variable a value

```cpp
int a = 5;
int b{5};          // refuses values that don't fit
int c{};           // 0
int d;             // not set: reading it is a mistake
```

Braces catch conversions that lose something: `int n{3.7};` doesn't compile, and `int n = 3.7;` quietly gives 3 (`-Wconversion` warns).

## Conversions that surprise

```cpp
#include <print>
#include <utility>

int main() {
    std::println("{}", 7 / 2);                                // two ints: the rest is dropped
    std::println("{}", 7 / 2.0);
    const double price = 19.99;
    std::println("{}", static_cast<int>(price * 100));        // 1998.99... cut off
    std::println("{}", static_cast<unsigned char>(300));      // starts again at 256
    std::println("{}", 0.1 + 0.2 == 0.3);
    std::println("{}", std::cmp_less(-1, 1u));                // compares the real values
}
```

```text
3
3.5
1998
44
false
true
```

If you compare a signed and an unsigned number with `<`, the signed one is converted first, and -1 becomes the largest number there is. `-Wall -Wextra` warns about it. `std::cmp_less`, `std::cmp_equal` and `std::in_range` in `<utility>` do it right.

## Casts

| Write | For |
|---|---|
| `static_cast<int>(x)` | an ordinary conversion that you want on purpose |
| `std::bit_cast<std::uint32_t>(f)` | the same bits as another type of the same size |
| `const_cast` | removing `const`; nearly always a sign of a design problem |
| `reinterpret_cast` | treating memory as something else; easily undefined behavior |
| `(int)x` | don't: it tries all of the above without saying which |

## Arithmetic that can't overflow

For signed numbers, overflow is undefined behavior. For unsigned ones, the result wraps around. Both are wrong when the numbers come from outside. Check **before** you calculate:

```cpp
#include <cstdint>
#include <limits>
#include <optional>
#include <print>

std::optional<std::int64_t> checked_add(std::int64_t a, std::int64_t b) {
    using Limits = std::numeric_limits<std::int64_t>;
    if (b > 0 && a > Limits::max() - b) return std::nullopt;
    if (b < 0 && a < Limits::min() - b) return std::nullopt;
    return a + b;
}

int main() {
    std::println("{}", checked_add(2, 3).value_or(-1));
    std::println("{}", checked_add(std::numeric_limits<std::int64_t>::max(), 1).has_value());
}
```

```text
5
false
```

GCC and Clang also have `__builtin_add_overflow(a, b, &result)`, and the same with `sub` and `mul`. They return true when the result doesn't fit.

> [!PITFALL]
> Don't keep money in a `double`. Count whole cents in a `std::int64_t`.
