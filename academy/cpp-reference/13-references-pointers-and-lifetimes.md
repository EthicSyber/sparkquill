---
title: References, pointers and lifetimes
group: Language
summary: What references, pointers and views are, how long they're valid, which operations invalidate them, and the patterns that dangle.
---
## Three ways to refer to something

| | Can be empty | Can point elsewhere later | Knows a length |
|---|---|---|---|
| reference `T&` | no | no | no |
| pointer `T*` | yes, `nullptr` | yes | no |
| view `std::span<T>`, `std::string_view` | yes, length 0 | yes | yes |

None of them **owns** anything. A plain pointer in modern C++ means "look at this, if it's there". Whoever has to delete something holds a [smart pointer](/cpp-reference/ownership-and-moving).

```cpp
#include <print>
#include <span>
#include <vector>

int sum(std::span<const int> items) {
    int total = 0;
    for (const int n : items) total += n;
    return total;
}

int main() {
    std::vector<int> list = {1, 2, 3, 4};
    int& first = list.front();
    first = 10;
    std::println("{} {}", sum(list), sum(std::span(list).first(2)));

    const int* none = nullptr;
    std::println("{}", none == nullptr);
}
```

```text
19 12
true
```

## How long objects live

| Kind | Begins | Ends |
|---|---|---|
| local variable | at its line | at the closing brace, in reverse order |
| member | with its object | with its object |
| temporary | in the middle of an expression | at the `;` |
| temporary bound to `const T&` | same | with the reference |
| global, `static` | before `main`, or at first use | after `main` |
| on the heap | `make_unique` and friends | when the last owner lets go |

A reference, pointer or view is good only while the object lives.

## What makes them invalid

| Container | After adding | After removing |
|---|---|---|
| `vector`, `string` | everything, if it had to grow | everything from that place on |
| `deque` | iterators; references stay when adding at an end | mostly everything |
| `map`, `set`, `list` | nothing | only what was removed |
| `unordered_map` | iterators; references stay | only what was removed |

## Patterns that dangle

```cpp
std::string_view name() {
    std::string s = read_name();
    return s;                              // s ends here
}

std::string_view v = std::string("a") + "b";   // the sum ends at the ;

int& first = list[0];
list.push_back(5);                         // the list may move
first = 1;                                 // use after free

for (const char c : load().text()) { }     // before C++23, load()'s result ended too soon

auto later = [&count] { return count; };   // fine here, not after count has ended
```

What to do about it:

- **Views as parameters, objects as members.** A parameter is only needed during the call. A member that's a view depends on somebody else's lifetime.
- **Keep an index, not a reference**, when the vector may grow.
- **Return values.**
- **Test with `-fsanitize=address`**, which finds use after free and use after the end of a scope.

## Pointers in detail

```cpp
int n = 5;
int* p = &n;         // the address of n
*p = 6;              // the object behind it; p must not be nullptr
p->member;           // the same as (*p).member
const int* a = &n;   // can't change the number
int* const b = &n;   // can't point elsewhere
```

`p + 1` is the next item of an array. The arithmetic isn't checked by anything, so leave it to `span`, iterators and `for` loops.
