---
title: C++ syntax cheat sheet
group: Start here
summary: The everyday syntax of modern C++ on one page - variables, control flow, functions, classes, lambdas, templates and the containers you use most.
---
## A program

```cpp
#include <print>
#include <string>
#include <vector>

int main() {
    const std::vector<std::string> names = {"Ada", "Linus", "Grace"};
    for (const std::string& name : names) {
        std::println("Hello, {}!", name);
    }
}
```

```text
Hello, Ada!
Hello, Linus!
Hello, Grace!
```

Build it with `c++ -std=c++23 -Wall -Wextra hello.cpp -o hello`.

## Variables

```cpp
int count = 0;                        // always give a value
const int limit = 100;                // can't change
constexpr int seconds = 24 * 60 * 60; // worked out by the compiler
auto ratio = 0.75;                    // the type comes from the value: double
std::string name = "Ada";
std::optional<int> age;               // a value or nothing
int& alias = count;                   // another name for count
const auto [key, value] = pair;       // take a pair or struct apart
```

## Decisions and loops

```cpp
if (count > limit) {
} else if (count == limit) {
} else {
}

if (const auto it = ages.find("Ada"); it != ages.end()) { }   // a variable just for the if

switch (color) {
    case Color::red: stop(); break;
    case Color::green: go(); break;
}

for (int i = 0; i < 10; i++) { }
for (const auto& item : items) { }
while (std::getline(input, line)) { }
```

## Functions

```cpp
int add(int a, int b) { return a + b; }
void show(const std::string& text);          // reads a big object without a copy
void append(std::vector<int>& list, int n);  // changes the caller's list
[[nodiscard]] std::optional<int> parse(std::string_view text);   // warns if ignored
auto twice = [](int n) { return n * 2; };    // a lambda
```

## Types of your own

```cpp
enum class Color { red, green };

struct Point {
    int x = 0;
    int y = 0;
    bool operator==(const Point&) const = default;
};

class Counter {
public:
    explicit Counter(int start) : value_(start) {}
    void add() { ++value_; }
    int value() const { return value_; }     // const: doesn't change the object

private:
    int value_ = 0;
};
```

## Templates

```cpp
template <std::totally_ordered T>
T largest(T a, T b) { return a < b ? b : a; }
```

## Errors

```cpp
throw std::runtime_error("disk full");
try { work(); } catch (const std::exception& e) { std::println(stderr, "{}", e.what()); }

std::expected<int, std::string> r = std::unexpected("not a number");
if (r) use(*r); else report(r.error());
```

## The containers you use most

| Need | Type | Add | Look up |
|---|---|---|---|
| a list | `std::vector<T>` | `v.push_back(x)` | `v.at(i)` |
| a fixed number | `std::array<T, N>` | | `a.at(i)` |
| key to value, sorted | `std::map<K, V>` | `m[key] = value` | `m.find(key)` |
| key to value, fast | `std::unordered_map<K, V>` | `m[key] = value` | `m.find(key)` |
| no duplicates | `std::set<T>` | `s.insert(x)` | `s.contains(x)` |
