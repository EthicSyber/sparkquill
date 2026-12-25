---
title: Control flow
group: Language
summary: if with a variable of its own, switch without falling through, the loops, early returns, and variant with visit for one of several types.
---
## if

```cpp
#include <map>
#include <print>
#include <string>

int main() {
    const std::map<std::string, int> stock = {{"apple", 3}, {"pear", 0}};
    if (const auto it = stock.find("pear"); it == stock.end()) {
        std::println("unknown");
    } else if (it->second == 0) {
        std::println("sold out");
    } else {
        std::println("{} left", it->second);
    }
}
```

```text
sold out
```

The part before the `;` makes a variable that lives only inside the `if`. Use it to keep names from hanging around.

`if (a = b)` assigns and then tests. Compilers warn about it with `-Wall`.

## switch

```cpp
#include <print>

enum class Level { info, warning, error };

const char* name(Level level) {
    switch (level) {
        case Level::info: return "info";
        case Level::warning: return "warning";
        case Level::error: return "error";
    }
    return "unknown";
}

int main() { std::println("{}", name(Level::warning)); }
```

```text
warning
```

Leave out `default` when you switch over an `enum class`. Then `-Wall` tells you about every case you forgot, also the ones added next year.

Without `break` or `return`, the program runs on into the next case. If you want that, say so with `[[fallthrough]];`.

## Loops

| Loop | When |
|---|---|
| `for (const auto& x : items)` | every item: the first choice, since there's no index to get wrong |
| `for (std::size_t i = 0; i < v.size(); i++)` | you need the index |
| `while (condition)` | you don't know how often |
| `do { } while (condition);` | at least once |

Counting down with an unsigned number is a trap, because `i >= 0` is always true. Go through it backwards like this:

```cpp
#include <print>
#include <ranges>
#include <vector>

int main() {
    const std::vector<int> numbers = {1, 2, 3};
    for (const int n : numbers | std::views::reverse) std::print("{} ", n);
    std::println("");
}
```

```text
3 2 1 
```

`break` leaves the loop, and `continue` goes to the next round. To leave two loops at once, put them into a function and `return`.

## Return early

Handle the bad cases first and leave. Then the good case isn't buried in five levels of braces:

```cpp
std::optional<User> load(std::string_view name) {
    if (name.empty()) return std::nullopt;
    if (name.size() > 64) return std::nullopt;
    return find_user(name);
}
```

## One of several types

`std::variant` holds exactly one of the types you list, and `std::visit` calls the right function for it:

```cpp
#include <print>
#include <string>
#include <variant>

template <typename... Fs>
struct Cases : Fs... {
    using Fs::operator()...;
};

void show(const std::variant<int, std::string>& value) {
    std::visit(Cases{
        [](int n) { std::println("number {}", n); },
        [](const std::string& s) { std::println("text {}", s); },
    }, value);
}

int main() {
    show(42);
    show(std::string("hi"));
}
```

```text
number 42
text hi
```

If you forget a type, it doesn't compile.
