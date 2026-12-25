---
title: Classes
group: Language
summary: struct and class, constructors that establish an invariant, const functions, operators and comparisons, static members, inheritance and virtual functions.
---
## struct or class

They're the same, except that members of a `struct` are public by default and those of a `class` private. Use `struct` for plain data where every combination of values is fine. Use `class` when there's a rule to protect.

```cpp
#include <optional>
#include <print>

class Percent {
public:
    static std::optional<Percent> from(int value) {
        if (value < 0 || value > 100) return std::nullopt;
        return Percent(value);
    }
    int value() const { return value_; }
    auto operator<=>(const Percent&) const = default;

private:
    explicit Percent(int value) : value_(value) {}
    int value_;
};

int main() {
    const auto ok = Percent::from(80);
    std::println("{} {}", ok->value(), Percent::from(180).has_value());
    std::println("{}", *ok > *Percent::from(20));
}
```

```text
80 false
true
```

There's no way to get a `Percent` of 180, so no function that takes one has to check it.

## Constructors

```cpp
class Connection {
public:
    Connection(std::string host, int port)
        : host_(std::move(host)), port_(port) {}   // members are set here, before the body

private:
    std::string host_;                  // set in this order, whatever the list above says
    int port_ = 0;
};
```

- Mark a constructor with **one** parameter `explicit`.
- If the arguments make no sense, throw, or use a function that returns `std::optional` or `std::expected`.
- When a constructor throws, the members that are already done are cleaned up. The destructor of the class itself doesn't run.

## The special functions

| Function | Written | Usually |
|---|---|---|
| destructor | `~T()` | not needed, if members clean up themselves |
| copy | `T(const T&)`, `T& operator=(const T&)` | made by the compiler |
| move | `T(T&&) noexcept`, `T& operator=(T&&) noexcept` | made by the compiler |

Write none of them (the **rule of zero**), or think about all five. `= delete` forbids one: `T(const T&) = delete;`. See [ownership and moving](/cpp-reference/ownership-and-moving).

## Operators

```cpp
#include <format>
#include <print>
#include <string>

struct Money {
    long long cents = 0;
    Money& operator+=(Money other) { cents += other.cents; return *this; }
    friend Money operator+(Money a, Money b) { return a += b; }
    auto operator<=>(const Money&) const = default;
};

template <>
struct std::formatter<Money> : std::formatter<std::string> {
    auto format(Money m, auto& context) const {
        return std::formatter<std::string>::format(std::format("{}.{:02}", m.cents / 100, m.cents % 100), context);
    }
};

int main() {
    const Money sum = Money{1999} + Money{501};
    std::println("[{:>8}] {}", sum, sum == Money{2500});
}
```

```text
[   25.00] true
```

`= default` for `<=>` gives you all six comparisons, member by member. Only define operators whose meaning nobody has to look up.

## Inheritance

```cpp
#include <memory>
#include <print>
#include <vector>

class Shape {
public:
    virtual ~Shape() = default;
    virtual double area() const = 0;
};

class Square final : public Shape {
public:
    explicit Square(double side) : side_(side) {}
    double area() const override { return side_ * side_; }

private:
    double side_;
};

int main() {
    std::vector<std::unique_ptr<Shape>> shapes;
    shapes.push_back(std::make_unique<Square>(3));
    for (const auto& shape : shapes) std::println("{}", shape->area());
}
```

```text
9
```

- A base class needs a **virtual destructor**, or deleting through it is undefined behavior.
- Write **`override`**. If the function in the base has other parameters, it won't compile, and you won't look for the bug for hours.
- Don't pass a derived object **by value** as its base. Everything the derived class added is cut off. Pass a reference.
- Don't call virtual functions in a constructor. The derived part doesn't exist yet.
- Prefer a **member** to a base class. Inherit only when the new type really can be used everywhere the base can. For a closed list of types, `std::variant` is simpler.
