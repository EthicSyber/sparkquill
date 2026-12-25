---
title: Algorithms and ranges
group: Standard library
summary: Sorting, searching, counting and changing with std::ranges, projections, views that work step by step, and the traps of comparisons and lazy views.
---
## The ones you'll use most

```cpp
#include <algorithm>
#include <functional>
#include <numeric>
#include <print>
#include <string>
#include <vector>

struct Host {
    std::string name;
    int port = 0;
};

int main() {
    std::vector<Host> hosts = {{"web", 443}, {"db", 5432}, {"ssh", 22}};
    std::ranges::sort(hosts, {}, &Host::port);                         // sort by the port
    for (const Host& h : hosts) std::print("{} ", h.name);
    std::println("");

    const auto it = std::ranges::find(hosts, "db", &Host::name);
    std::println("{}", it != hosts.end() ? it->port : -1);
    std::println("{}", std::ranges::count_if(hosts, [](const Host& h) { return h.port < 1024; }));
    std::println("{}", std::ranges::any_of(hosts, [](const Host& h) { return h.port == 23; }));
    std::println("{}", std::ranges::max(hosts, {}, &Host::port).name);

    const std::vector<int> n = {1, 2, 3, 4};
    std::println("{}", std::accumulate(n.begin(), n.end(), 0LL));      // 0LL: add as long long
}
```

```text
ssh web db 
5432
2
false
db
10
```

The third argument is a **projection**: what to look at in each item. It saves you from writing a lambda.

| Need | Function |
|---|---|
| sort; keep the order of equal items | `sort`, `stable_sort` |
| the first few in order | `partial_sort` |
| find | `find`, `find_if`, `binary_search`, `lower_bound` (sorted) |
| ask | `all_of`, `any_of`, `none_of`, `contains`, `equal` |
| count, smallest, largest | `count_if`, `min`, `max`, `minmax` |
| copy, change | `copy`, `copy_if`, `transform`, `replace_if`, `fill` |
| turn round, shuffle | `reverse`, `rotate`, `shuffle` |
| remove neighbors that are equal | `unique`, then `erase` |
| in both, in one of them (sorted) | `set_intersection`, `set_difference` |

## Views

A view does its work step by step, when you go through it. It stores nothing.

```cpp
#include <print>
#include <ranges>
#include <string>
#include <string_view>
#include <vector>

int main() {
    const std::vector<int> n = {1, 2, 3, 4, 5, 6, 7, 8};
    auto result = n | std::views::filter([](int x) { return x % 2 == 0; })
                    | std::views::transform([](int x) { return x * x; })
                    | std::views::take(3);
    for (const int x : result) std::print("{} ", x);
    std::println("");

    for (const auto part : std::views::split(std::string_view("a,b,,c"), ',')) std::print("[{}]", std::string_view(part));
    std::println("");
    for (const auto& [key, value] : std::views::zip(std::vector{1, 2}, std::vector{'x', 'y'})) std::print("{}{} ", key, value);
    std::println("");
}
```

```text
4 16 36 
[a][b][][c]
1x 2y 
```

| View | Gives |
|---|---|
| `iota(1, 10)` | 1 to 9 |
| `filter`, `transform` | some of them; changed ones |
| `take(n)`, `drop(n)`, `take_while` | the beginning; the rest |
| `reverse`, `keys`, `values` | backwards; one half of the pairs in a map |
| `split`, `join` | parts; all in one |
| `zip`, `enumerate` | several ranges side by side; with a number (`enumerate` is missing in older libraries) |

## Traps

- **A comparison must be strict.** Use `<`, never `<=`. With `<=`, `sort` has undefined behavior and can run outside of the vector.
- **Two lists, one length.** The old form `std::equal(a.begin(), a.end(), b.begin())` runs past the end of `b` if it's shorter. `std::ranges::equal(a, b)` doesn't.
- **The target must have room.** `std::ranges::copy(a, b.begin())` doesn't make `b` bigger. Use `std::back_inserter(b)`.
- **`unique` needs a sorted list**, and it only moves the rest to the end: `const auto [first, last] = std::ranges::unique(v); v.erase(first, last);`.
- **A view looks at the original.** If that ends or changes, so does the view. A `transform` runs again every time you go through it.
- **`accumulate` adds in the type of its start value.** With `0` it's an `int`, and it can overflow.
