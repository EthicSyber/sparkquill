---
title: Functions and lambdas
group: Language
summary: How to pass and return values, overloads and defaults, lambdas and what they capture, std::function, constexpr, and attributes that catch mistakes.
---
## How to pass something

| You want to | Write |
|---|---|
| read a small value | `int n`, `Point p` |
| read something big | `const Report& report` |
| read text | `std::string_view text` |
| read a list of items | `std::span<const int> items` |
| change the caller's object | `Report& report` |
| keep it for yourself | `std::string name`, then `std::move(name)` |
| take ownership | `std::unique_ptr<Job> job` |

Return results as values. `std::vector<int> primes()` doesn't copy the list: the compiler builds it right where the caller wants it. For several results, return a small struct with names.

> [!PITFALL]
> Never return a reference, a `string_view` or a `span` to a local variable. The variable ends with the function.

## Overloads and default values

```cpp
void log(std::string_view text, int level = 1);   // log("hi") uses level 1
void draw(const Circle& c);
void draw(const Square& s);                       // the parameters decide which one runs
```

Two `bool` parameters side by side are easy to mix up: what does `open(name, true, false)` mean? Use an `enum class` with names.

## Lambdas

```cpp
#include <algorithm>
#include <print>
#include <string>
#include <vector>

int main() {
    std::vector<std::string> words = {"pear", "fig", "banana"};
    std::ranges::sort(words, [](const auto& a, const auto& b) { return a.size() < b.size(); });
    std::println("{}", words.front());

    int total = 0;
    std::ranges::for_each(words, [&total](const auto& w) { total += static_cast<int>(w.size()); });
    std::println("{}", total);
}
```

```text
fig
13
```

| Capture | Takes |
|---|---|
| `[]` | nothing |
| `[x]` | a copy of `x` |
| `[&x]` | a reference to `x` |
| `[p = std::move(p)]` | ownership |
| `[this]` | the current object, as a pointer |
| `[=]`, `[&]` | whatever is used, as copies or references |

A lambda that captures by reference mustn't live longer than those variables. If you store it, hand it to a thread or return it, capture copies.

## Store a function

```cpp
#include <functional>
#include <map>
#include <print>
#include <string>

int main() {
    const std::map<std::string, std::function<int(int, int)>> operations = {
        {"add", [](int a, int b) { return a + b; }},
        {"mul", [](int a, int b) { return a * b; }},
    };
    std::println("{}", operations.at("mul")(6, 7));
}
```

```text
42
```

`std::function` holds anything that can be called that way. An empty one throws `std::bad_function_call`. For a parameter that you only call and don't keep, a template is faster: `template <std::invocable<int> F> void each(F f)`.

## Worked out by the compiler

```cpp
#include <print>

constexpr long long factorial(int n) { return n <= 1 ? 1 : n * factorial(n - 1); }
static_assert(factorial(10) == 3'628'800);

int main() { std::println("{}", factorial(15)); }
```

```text
1307674368000
```

`constexpr` functions can run in the compiler, `consteval` ones must. `static_assert` turns that into tests that need no program. Undefined behavior in them is an error.

## Attributes that help

| Attribute | Effect |
|---|---|
| `[[nodiscard]]` | a warning when somebody ignores the result |
| `[[maybe_unused]]` | no warning when it isn't used |
| `[[fallthrough]]` | "yes, this `case` runs on" |
| `[[deprecated("use open2")]]` | a warning for everyone who still uses it |
| `noexcept` | throws nothing; if it does, the program ends |
