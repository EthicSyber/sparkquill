---
title: Containers
group: Standard library
summary: Which container to choose, how to use vector, map, set and the others without surprises, and what each operation costs.
---
## Which one?

| You need | Take |
|---|---|
| a list | `std::vector`: the right answer nine times out of ten |
| a list whose length never changes | `std::array<T, N>` |
| adding and removing at both ends | `std::deque` |
| look up by key, in order | `std::map` |
| look up by key, as fast as possible | `std::unordered_map` |
| each value only once | `std::set`, `std::unordered_set` |
| the largest item first | `std::priority_queue` |
| look at somebody else's items | `std::span` |

`std::list` is almost never faster than a vector, even for inserting in the middle, because its items are spread all over the memory.

## vector

```cpp
#include <print>
#include <stdexcept>
#include <vector>

int main() {
    std::vector<int> v = {5, 3, 8};
    v.push_back(1);
    v.insert(v.begin(), 9);
    std::erase(v, 3);                    // remove every 3
    std::erase_if(v, [](int n) { return n > 8; });
    std::println("{} items, first {}, last {}", v.size(), v.front(), v.back());
    for (const int n : v) std::print("{} ", n);
    std::println("");
    try {
        std::println("{}", v.at(3));
    } catch (const std::out_of_range&) {
        std::println("no item 3");
    }
}
```

```text
3 items, first 5, last 1
5 8 1 
no item 3
```

- `v[i]` doesn't check unless the library checks are on. `v.at(i)` always checks and throws.
- `front`, `back` and `pop_back` on an empty vector are undefined behavior. Ask `empty()` first.
- `reserve(n)` gets memory for n items at once. `resize(n)` really **makes** n items. Limit n if it comes from outside.
- When a vector grows, it may move. All references, pointers and iterators into it are then invalid.
- `std::vector<bool>` is a special case that packs bits. Its items aren't real `bool`s.

## map and unordered_map

```cpp
#include <map>
#include <print>
#include <string>

int main() {
    std::map<std::string, int, std::less<>> visits;
    visits["ada"] += 1;                       // not there yet: starts at 0
    visits["ada"] += 1;
    visits.insert_or_assign("linus", 7);
    const bool added = visits.try_emplace("ada", 100).second;      // leaves an existing one alone
    for (const auto& [name, count] : visits) std::println("{}: {}", name, count);
    std::println("{} {}", added, visits.contains("grace"));
    if (const auto it = visits.find("linus"); it != visits.end()) std::println("{}", it->second);
}
```

```text
ada: 2
linus: 7
false false
7
```

> [!PITFALL]
> `m[key]` **adds** the key if it's missing. For looking, use `find`, `contains` or `at`. A program that looks up names from strangers with `[]` fills its memory with them.

With `std::less<>` as the third type, you can look up a `std::string` key with a `string_view` without a copy.

`std::unordered_map` is faster, but has no order: never rely on the order in which it gives you things. For a key type of your own it needs a hash and `==`. Someone who can choose the keys may choose them so that they all collide, and the map gets very slow. For keys from strangers, `std::map` is the steadier choice, together with a limit.

## What it costs

| | Look up by index or key | Add at the end | Add in the middle |
|---|---|---|---|
| `vector` | by index: at once | at once, usually | moves everything after it |
| `deque` | by index: at once | at once, both ends | moves a part |
| `map`, `set` | about 20 steps for a million | | about 20 steps |
| `unordered_map` | at once, usually | | at once, usually |

A sorted vector with `std::ranges::binary_search` is often the fastest way to look things up in a list that rarely changes.
