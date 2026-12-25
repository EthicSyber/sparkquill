---
title: "Errors: exceptions, expected and optional"
group: Language
summary: Which way to report an error, how exceptions travel and clean up, what a function promises when it fails, and std::expected step by step.
---
## Which one?

| Situation | Use |
|---|---|
| "not found" is a normal answer | `std::optional<T>` |
| it can fail, and the caller will want to know why | `std::expected<T, Error>` |
| rare trouble that can't be handled here | an exception |
| a mistake in the program itself | `assert`, or stop at once |

Decide it once for each part of a program, and don't mix them without a reason.

## Exceptions

```cpp
#include <print>
#include <stdexcept>
#include <string>

struct Guard {
    std::string name;
    ~Guard() { std::println("{} cleaned up", name); }
};

int parse_port(const std::string& text) {
    const Guard guard{"parser"};
    const int port = std::stoi(text);
    if (port < 1 || port > 65535) throw std::out_of_range("no such port: " + text);
    return port;
}

int main() {
    try {
        std::println("{}", parse_port("443"));
        std::println("{}", parse_port("70000"));
    } catch (const std::out_of_range& e) {
        std::println("caught: {}", e.what());
    } catch (const std::exception& e) {
        std::println("something else: {}", e.what());
    }
}
```

```text
parser cleaned up
443
parser cleaned up
caught: no such port: 70000
```

- Throw **by value**, catch **by `const` reference**. Put the more exact types first.
- Every local object between `throw` and `catch` is destroyed. That's why owners make exceptions safe.
- `throw;` without a value passes on the one you just caught.
- A **destructor** must not let one out. Neither must a `noexcept` function or the function of a thread. The program would end.
- Catch at the top of `main`, print one line, and return a number that isn't 0.

| Type | For |
|---|---|
| `std::runtime_error` | trouble from outside |
| `std::invalid_argument`, `std::out_of_range` | bad values |
| `std::system_error` | errors of the operating system, with their number |
| `std::bad_alloc` | no memory |

## What does it promise when it fails?

| Promise | Means |
|---|---|
| no-throw | never fails: destructors, `swap`, moving |
| **strong** | if it fails, nothing has changed |
| **basic** | if it fails, everything is still valid, but may be different |
| none | anything can be left behind; don't write such code |

For the strong promise, do everything that can fail on a copy, and then `swap`, which can't fail.

## std::expected

```cpp
#include <charconv>
#include <expected>
#include <print>
#include <string>
#include <string_view>

using Port = int;

std::expected<int, std::string> to_number(std::string_view text) {
    int value = 0;
    const auto [end, error] = std::from_chars(text.data(), text.data() + text.size(), value);
    if (error != std::errc() || end != text.data() + text.size()) return std::unexpected("not a number: " + std::string(text));
    return value;
}

std::expected<Port, std::string> to_port(int value) {
    if (value < 1 || value > 65535) return std::unexpected("no such port");
    return value;
}

int main() {
    for (const std::string_view text : {"443", "0", "44x"}) {
        const auto port = to_number(text).and_then(to_port);
        if (port) std::println("port {}", *port);
        else std::println("error: {}", port.error());
    }
}
```

```text
port 443
error: no such port
error: not a number: 44x
```

| Write | Effect |
|---|---|
| `if (r)` | did it work? |
| `*r`, `r.value()` | the value; `*` without asking first is undefined behavior, `value()` throws |
| `r.error()` | what went wrong |
| `r.value_or(80)` | the value, or this instead |
| `r.and_then(f)` | go on with a step that can fail too |
| `r.transform(f)` | change the value with a step that can't fail |
| `r.or_else(f)` | deal with the error |

Mark functions that return one `[[nodiscard]]`, so that nobody can overlook the error.

## optional

`std::optional` has the same functions, without an error. `find(...).transform(...).value_or(...)` works for it too.

> [!PITFALL]
> `value_or` works out its argument even if it isn't needed. And a default can hide an error: `read_limit().value_or(0)` turns "the file is broken" into "no limit". Think about what the default means.

## assert

`assert(x > 0)` stops the program if it isn't true, but only in builds without `NDEBUG`. Use it for things that can't happen unless the program is wrong. Never use it to check input, and never put code into it that has to run.
