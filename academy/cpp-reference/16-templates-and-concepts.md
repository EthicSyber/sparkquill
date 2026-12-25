---
title: Templates and concepts
group: Language
summary: Function and class templates, concepts and requires, if constexpr, any number of parameters, and how to read the errors.
---
## A blank for the type

```cpp
#include <concepts>
#include <print>
#include <string>
#include <vector>

template <typename T>
    requires std::integral<T> || std::floating_point<T>
double average(const std::vector<T>& values) {
    double sum = 0;
    for (const T value : values) sum += static_cast<double>(value);
    return values.empty() ? 0 : sum / static_cast<double>(values.size());
}

template <typename T, std::size_t N>
class Shelf {
public:
    static constexpr std::size_t size() { return N; }
    T& at(std::size_t i) { return items_.at(i); }

private:
    std::vector<T> items_ = std::vector<T>(N);
};

int main() {
    std::println("{} {}", average(std::vector{1, 2, 4}), average(std::vector<double>{}));
    Shelf<std::string, 3> shelf;
    shelf.at(0) = "book";
    std::println("{} of {}", shelf.at(0), shelf.size());
}
```

```text
2.3333333333333335 0
book of 3
```

The compiler makes a separate function or class for each type you use. It needs the whole template for that, so templates live in headers.

## Concepts

Without a concept, a template takes everything, and the error comes from deep inside it. With one, the error stands at the call.

```cpp
#include <concepts>
#include <ranges>
#include <string>

template <typename T>
concept Printable = requires(const T& value) {
    { value.to_text() } -> std::convertible_to<std::string>;
};

template <Printable T>
std::string framed(const T& value) { return "[" + value.to_text() + "]"; }

void short_form(const Printable auto& value) { (void)framed(value); }

struct Dot { std::string to_text() const { return "."; } };
static_assert(Printable<Dot> && !Printable<int>);

int main() { short_form(Dot{}); }
```

| Concept | Accepts |
|---|---|
| `std::integral`, `std::floating_point` | whole numbers, numbers with a fraction |
| `std::same_as<T>`, `std::convertible_to<T>` | exactly this type; what can become it |
| `std::totally_ordered`, `std::equality_comparable` | types you can compare |
| `std::movable`, `std::copyable`, `std::regular` | types you can move, copy, use like an `int` |
| `std::invocable<Args...>` | things you can call that way |
| `std::ranges::range`, `std::ranges::random_access_range` | things you can loop over; with an index |

A concept checks what the code **can do**, not what it **means**. `char` is an integral type too, and `const char*` can be compared, by address.

## Different code for different types

```cpp
#include <print>
#include <string>
#include <type_traits>

template <typename T>
std::string describe(const T& value) {
    if constexpr (std::is_same_v<T, bool>) {
        return value ? "yes" : "no";
    } else if constexpr (std::is_arithmetic_v<T>) {
        return "number " + std::to_string(value);
    } else {
        return "text " + std::string(value);
    }
}

int main() { std::println("{}, {}, {}", describe(true), describe(7), describe("hi")); }
```

```text
yes, number 7, text hi
```

The branches that don't fit aren't compiled at all, so they may contain code that wouldn't work for that type.

## Any number of parameters

```cpp
#include <print>

template <typename... Numbers>
constexpr auto sum(Numbers... numbers) { return (numbers + ... + 0); }

int main() { std::println("{} {}", sum(1, 2, 3), sum()); }
```

```text
6 0
```

`...` with an operator is a *fold*: it puts the operator between all the values.

## Pass on without changing

`T&&` for a template parameter accepts everything, copies and things that may be moved from. `std::forward<T>(x)` passes it on just as it came:

```cpp
template <typename T, typename... Args>
std::unique_ptr<T> make_logged(Args&&... args) {
    log("making one");
    return std::make_unique<T>(std::forward<Args>(args)...);
}
```

## Read the errors

- Look for the first line with **`error:`** and the first line with **the name of your file**.
- `constraints not satisfied` tells you which demand failed.
- `required from here` is the place that used the template.
- Test your templates with `static_assert`, and with a type that can only be moved, such as `std::unique_ptr<int>`. It shows every hidden copy.
