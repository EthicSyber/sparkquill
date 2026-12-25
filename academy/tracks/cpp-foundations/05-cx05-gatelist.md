---
title: "CX5: gatelist, a list of who may come in"
group: "Part 2: Types you can trust"
summary: Build an allow list for network addresses, and learn to write classes whose objects can't exist in a wrong state.
---
## What you'll build

`gatelist` decides whether an address may come in, and says which rule decided:

```text
$ cat rules.txt
# who may reach the admin page
deny  192.0.2.66        # the old printer
allow 192.0.2.0/24      # the office
allow 198.51.100.7      # the backup server
$ ./gatelist rules.txt 192.0.2.10
allow 192.0.2.10 (line 3, 192.0.2.0/24)
$ ./gatelist rules.txt 192.0.2.66
deny 192.0.2.66 (line 2, 192.0.2.66/32)
$ ./gatelist rules.txt 203.0.113.9
deny 203.0.113.9 (no rule fits)
```

## What you'll learn

- `class`, `private` and `public`
- **Invariants**: promises that an object keeps for its whole life
- Constructors, `explicit`, and functions that make an object or nothing
- `const` functions, `enum class`, and comparing with `<=>`
- Letting the compiler refuse mistakes

## Step 1: addresses and networks

An IPv4 address such as `192.0.2.10` is one number of 32 bits, written as four parts of 8 bits. A **network** is a block of neighbours: `192.0.2.0/24` means that the first 24 bits are fixed and the other 8 can be anything, so it covers `192.0.2.0` to `192.0.2.255`. `/32` is a single address, and `/0` fixes nothing. It is **everyone**.

## Step 2: the careless version

With a `struct`, as in [CX4](/tracks/cpp-foundations/cx04-probewatch):

```cpp
// naive.cpp - an allow list that lets everyone in
#include <charconv>
#include <cstdint>
#include <print>
#include <string>
#include <string_view>

struct Network {
    std::uint32_t first = 0;
    int bits = 0;              // how many bits at the front must match
};

std::uint32_t read_address(std::string_view text) {
    std::uint32_t value = 0;
    const char* at = text.data();
    const char* end = at + text.size();
    for (int i = 0; i < 4; i++) {
        std::uint32_t part = 0;
        at = std::from_chars(at, end, part).ptr;
        value = value * 256 + part;
        if (at != end) at++;   // skip the dot
    }
    return value;
}

Network read_network(std::string_view text) {
    Network network;
    const auto slash = text.find('/');
    network.first = read_address(text.substr(0, slash));
    if (slash != std::string_view::npos) {
        std::from_chars(text.data() + slash + 1, text.data() + text.size(), network.bits);
    }
    return network;
}

bool contains(Network network, std::uint32_t address) {
    const auto shift = static_cast<unsigned>(32 - network.bits);
    return (static_cast<std::uint64_t>(address) >> shift) == (static_cast<std::uint64_t>(network.first) >> shift);
}

int main(int argc, char** argv) {
    if (argc != 3) return 2;
    std::println("{}", contains(read_network(argv[1]), read_address(argv[2])) ? "allow" : "deny");
}
```

It even follows the habit from the last lesson: every number has a value. Is `203.0.113.9` allowed?

```text
$ ./naive 192.0.2.0/24 203.0.113.9
deny
$ ./naive 192.0.2.0/ 203.0.113.9
allow
$ ./naive 192.0.2.0,24 203.0.113.9
allow
```

The first answer is right. Then someone forgets the 24, or types a comma, and the whole world gets in. `bits` stays 0, and 0 means everyone. No crash, no warning, and nothing for a sanitizer to find.

There are two mistakes here. The parser goes on after an error. And underneath lies a deeper one: **a `Network` can exist before anyone has said what it is**. As long as that's possible, someone will use such an object sooner or later.

## Step 3: a class keeps its promises

```cpp
// network.hpp (excerpt)
// A block of addresses, such as 192.0.2.0/24.
// Promise: 0 <= prefix <= 32, and first is the first address of the block.
class Network {
public:
    // Reads 192.0.2.0/24, or a single address, which is a block of one.
    static std::optional<Network> parse(std::string_view text);

    bool contains(Address address) const;
    std::string text() const;

    bool operator==(const Network&) const = default;

private:
    Network(Address first, int prefix) : first_(first), prefix_(prefix) {}

    Address first_;
    int prefix_;
};
```

`class` is like `struct`, except that everything is **private** until you write `public:`. Code outside can't touch `first_` and `prefix_`. It can only call the public functions.

That makes the comment above the class more than a comment. *The prefix is between 0 and 32, and `first` is the first address of the block.* Such a promise is called an **invariant**. Only the functions of the class can break it, so those are the only ones you have to check. With a `struct`, it's every line in the program.

The line `Network(Address first, int prefix) : ...` is a **constructor**. It runs when an object is made, and the part after the colon fills in the members. This one is private, so nobody outside can make a `Network` from two numbers they picked themselves. The only way is through `parse`:

```cpp
// network.cpp (excerpt)
std::optional<Network> Network::parse(std::string_view text) {
    const std::size_t slash = text.find('/');
    const auto first = Address::parse(text.substr(0, slash));
    if (!first) return std::nullopt;
    if (slash == std::string_view::npos) return Network(*first, 32);
    const auto prefix = plain_number(text.substr(slash + 1), 32);
    if (!prefix) return std::nullopt;
    if ((first->number() & ~mask(*prefix)) != 0) return std::nullopt;       // 192.0.2.7/24: which one is meant?
    return Network(*first, *prefix);
}
```

`static` means that `parse` belongs to the class and not to one object. You call it as `Network::parse("192.0.2.0/24")`. Either you get a good network, or you get none. **There is no third case**, and that's the idea of this lesson: don't check for bad objects, make them impossible.

Look at the last check. `192.0.2.7/24` could mean the block that 7 is in, or just that one address with a wrong number behind it. Many programs guess. This one asks again.

## Step 4: read the address strictly

```cpp
// network.cpp (excerpt)
// A number from 0 to max without a sign, a space or a leading zero.
std::optional<int> plain_number(std::string_view text, int max) {
    if (text.empty() || text.size() > 3) return std::nullopt;
    if (text.size() > 1 && text.front() == '0') return std::nullopt;
    int value = 0;
    const char* end = text.data() + text.size();
    const auto [stopped, error] = std::from_chars(text.data(), end, value);
    if (error != std::errc{} || stopped != end || value < 0 || value > max) return std::nullopt;
    return value;
}
```

Why refuse the leading zero in `192.0.2.010`? Because programs disagree about it. Some read `010` as ten, others as eight, since a leading zero means *octal* in C and its relatives. If the program that checks and the program that connects disagree, the check is about a different address. That has been a real security hole in the standard libraries of several languages.

> [!PITFALL]
> **When two programs read the same text in two ways, attackers live in the gap.** Refuse what isn't clear, even if you think you know what is meant.

## Step 5: a trap in the bits

To compare only the first bits, you need a **mask**: as many ones as the prefix says, and then zeros.

```cpp
// network.cpp (excerpt)
// The bits that must match: prefix ones, and then zeros.
constexpr std::uint32_t mask(int prefix) {
    return prefix == 0 ? 0 : ~std::uint32_t{0} << (32 - prefix);
}

static_assert(mask(0) == 0);
static_assert(mask(24) == 0xffffff00);
static_assert(mask(32) == 0xffffffff);
```

`~` turns all bits around, so `~0` is 32 ones. `<<` pushes them to the left and fills up with zeros. For a prefix of 0 that would be a shift by 32, and **shifting a 32-bit number by 32 is undefined behavior**. On most PCs it does nothing at all, so the mask for "everyone" would come out as the mask for "exactly one address". The special case for 0 isn't decoration.

`constexpr` lets the compiler run the function while it compiles, and `static_assert` checks the result right there. If one of these three lines is wrong, there won't be a program.

## Step 6: `explicit`, and no accidents

```cpp
// network.hpp (excerpt)
class Address {
public:
    explicit constexpr Address(std::uint32_t number) : number_(number) {}

    // Reads 192.0.2.10. Every part must be a plain number from 0 to 255.
    static std::optional<Address> parse(std::string_view text);

    std::string text() const;
    constexpr std::uint32_t number() const { return number_; }

    auto operator<=>(const Address&) const = default;

private:
    std::uint32_t number_;
};
```

- `explicit` forbids the compiler to turn a number into an `Address` on its own. Without it, `gate.decide(10)` would compile, and ask about `0.0.0.10`.
- `const` behind a function says that it doesn't change the object. You can call it on objects that are `const`.
- `operator<=>(...) = default` gives you `<`, `>`, `==` and the others in one line. They compare the members, in order.

See what the compiler does with three bad ideas:

```cpp
// wrong.cpp
// does not compile
#include "gate.hpp"

int main() {
    Address nobody;
    Address five = 5;
    Network everyone(Address(0), 0);
}
```

```text
$ c++ -std=c++23 -fsyntax-only wrong.cpp
...
wrong.cpp:6:13: error: no matching function for call to ‘Address::Address()’
...
wrong.cpp:7:20: error: conversion from ‘int’ to non-scalar type ‘Address’ requested
...
wrong.cpp:8:35: error: ‘Network::Network(Address, int)’ is private within this context
...
```

No address without a number, no number that becomes an address by accident, no network around the back door. You can't forget a check that the compiler does.

## Step 7: the rules

```cpp
// gate.hpp (excerpt)
enum class Verdict { deny, allow };

struct Rule {
    Verdict verdict;
    Network network;
    int line;                  // where it stands in the file
};

struct Decision {
    Verdict verdict = Verdict::deny;
    std::string reason;
};

class Gate {
```

An `enum class` is a type with a fixed list of values. `Verdict::allow` says more than `true`, and it can't be mixed up with a number. Look at `Decision`: its verdict starts as `deny`. **If a value has to have a default, make it the harmless one.** That is what was wrong with `bits = 0`.

```cpp
// gate.cpp (excerpt)
Gate Gate::read(std::istream& in) {
    Gate gate;
    std::string line;
    for (int number = 1; std::getline(in, line); number++) {
        std::istringstream words(line.substr(0, line.find('#')));       // the rest is a comment
        std::string action;
        std::string where;
        std::string extra;
        if (!(words >> action)) continue;                               // nothing on this line
        if (!(words >> where) || words >> extra) refuse(number, "write \"allow NETWORK\" or \"deny NETWORK\"");

        Verdict verdict = Verdict::deny;
        if (action == "allow") {
            verdict = Verdict::allow;
        } else if (action != "deny") {
            refuse(number, "the first word must be allow or deny");
        }
        const auto network = Network::parse(where);
        if (!network) refuse(number, "that is not a network such as 192.0.2.0/24");
        if (gate.rules_.size() == max_rules) refuse(number, "too many rules");
        gate.rules_.push_back(Rule{verdict, *network, number});
    }
    if (in.bad()) throw std::runtime_error("reading the rules failed");
    return gate;
}
```

`std::istringstream` lets you read words from a text the way `std::cin` reads them from the keyboard. Anything that doesn't fit ends in `refuse`, which throws an exception with the line number.

Couldn't it skip a bad line and use the others? Imagine that the bad line was `deny 192.0.2.66`. The program would start, look healthy, and let in the one address you wanted to keep out. **A security rule that wasn't understood must stop everything.**

```cpp
// gate.cpp (excerpt)
Decision Gate::decide(Address address) const {
    for (const Rule& rule : rules_) {
        if (rule.network.contains(address)) {
            return Decision{rule.verdict, std::format("line {}, {}", rule.line, rule.network.text())};
        }
    }
    return Decision{Verdict::deny, "no rule fits"};
}
```

The first rule that fits decides, so `deny 192.0.2.66` has to stand above `allow 192.0.2.0/24`. If none fits, the answer is no. This is called *deny by default*, and it's how firewalls are set up.

```text
$ cat typo.txt
allow 192.0.2.0/24
allow 198.51.100.0/
$ ./gatelist typo.txt 192.0.2.10; echo $?
gatelist: typo.txt: line 2: that is not a network such as 192.0.2.0/24
2
```

It returns 0 for allowed, 1 for denied and 2 for "couldn't decide". Whatever calls it should let people in on 0 and on **nothing else**.

```text
$ make test
...
all tests passed
```

## Practice

**1.** What's wrong with this class?

```cpp
// (excerpt)
class Percent {
public:
    explicit Percent(int value) : value_(value) {}
    int& value() { return value_; }

private:
    int value_;   // promise: 0 to 100
};
```

:::answer
Two things break the promise. The constructor takes any number. And `value()` returns a reference without `const`, so `p.value() = 500;` changes the private member from outside. Check in a `parse` or `make` function with a private constructor, and return the number by value: `int value() const { return value_; }`.
:::

**2.** Write a class `Port` for a number from 1 to 65535, which can only be made with a function that returns `std::optional<Port>`.

:::solution
```cpp
#include <optional>
#include <print>

class Port {
public:
    static constexpr std::optional<Port> make(int number) {
        if (number < 1 || number > 65535) return std::nullopt;
        return Port(number);
    }
    constexpr int number() const { return number_; }

private:
    explicit constexpr Port(int number) : number_(number) {}
    int number_;
};

static_assert(Port::make(443)->number() == 443);
static_assert(!Port::make(0) && !Port::make(65536));

int main() {
    if (const auto port = Port::make(8080)) std::println("port {}", port->number());
}
```

A function that takes a `Port` never has to check it again. The type is the proof that somebody did.
:::

**3.** A web server behind a proxy uses `gatelist` with the address from a header that the visitor sends. Does the allow list help?

:::answer
No. The visitor writes that header, so they can write an allowed address into it. The logic of the list is right, and its input is a lie. Take the address from the connection itself. If there is a proxy, use the one that your own proxy adds, and only when the connection really comes from that proxy.
:::

## Project solution

> [!PROJECT]
> Build `gatelist RULES ADDRESS`:
> 1. an `Address` and a `Network` can only hold valid values;
> 2. leading zeros, missing prefixes and addresses inside a block are refused;
> 3. the first rule that fits decides, and no rule means deny;
> 4. a file with one bad line is refused as a whole, with the line number;
> 5. it returns 0 for allow, 1 for deny, and 2 if it couldn't decide.

:::solution Project solution
`network.hpp`:

```cpp
// network.hpp - IPv4 addresses and networks that are always valid
#ifndef NETWORK_HPP
#define NETWORK_HPP

#include <compare>
#include <cstdint>
#include <optional>
#include <string>
#include <string_view>

class Address {
public:
    explicit constexpr Address(std::uint32_t number) : number_(number) {}

    // Reads 192.0.2.10. Every part must be a plain number from 0 to 255.
    static std::optional<Address> parse(std::string_view text);

    std::string text() const;
    constexpr std::uint32_t number() const { return number_; }

    auto operator<=>(const Address&) const = default;

private:
    std::uint32_t number_;
};

// A block of addresses, such as 192.0.2.0/24.
// Promise: 0 <= prefix <= 32, and first is the first address of the block.
class Network {
public:
    // Reads 192.0.2.0/24, or a single address, which is a block of one.
    static std::optional<Network> parse(std::string_view text);

    bool contains(Address address) const;
    std::string text() const;

    bool operator==(const Network&) const = default;

private:
    Network(Address first, int prefix) : first_(first), prefix_(prefix) {}

    Address first_;
    int prefix_;
};

#endif
```

`network.cpp`:

```cpp
// network.cpp
#include "network.hpp"

#include <charconv>
#include <cstddef>
#include <format>
#include <system_error>

namespace {

// A number from 0 to max without a sign, a space or a leading zero.
std::optional<int> plain_number(std::string_view text, int max) {
    if (text.empty() || text.size() > 3) return std::nullopt;
    if (text.size() > 1 && text.front() == '0') return std::nullopt;
    int value = 0;
    const char* end = text.data() + text.size();
    const auto [stopped, error] = std::from_chars(text.data(), end, value);
    if (error != std::errc{} || stopped != end || value < 0 || value > max) return std::nullopt;
    return value;
}

// The bits that must match: prefix ones, and then zeros.
constexpr std::uint32_t mask(int prefix) {
    return prefix == 0 ? 0 : ~std::uint32_t{0} << (32 - prefix);
}

static_assert(mask(0) == 0);
static_assert(mask(24) == 0xffffff00);
static_assert(mask(32) == 0xffffffff);

}  // namespace

std::optional<Address> Address::parse(std::string_view text) {
    std::uint32_t number = 0;
    for (int part = 0; part < 4; part++) {
        const std::size_t dot = text.find('.');
        const bool last = part == 3;
        if (last != (dot == std::string_view::npos)) return std::nullopt;   // a dot too few or too many
        const auto value = plain_number(text.substr(0, dot), 255);
        if (!value) return std::nullopt;
        number = number * 256 + static_cast<std::uint32_t>(*value);
        if (!last) text.remove_prefix(dot + 1);
    }
    return Address(number);
}

std::string Address::text() const {
    return std::format("{}.{}.{}.{}", number_ >> 24, number_ >> 16 & 255, number_ >> 8 & 255, number_ & 255);
}

std::optional<Network> Network::parse(std::string_view text) {
    const std::size_t slash = text.find('/');
    const auto first = Address::parse(text.substr(0, slash));
    if (!first) return std::nullopt;
    if (slash == std::string_view::npos) return Network(*first, 32);
    const auto prefix = plain_number(text.substr(slash + 1), 32);
    if (!prefix) return std::nullopt;
    if ((first->number() & ~mask(*prefix)) != 0) return std::nullopt;       // 192.0.2.7/24: which one is meant?
    return Network(*first, *prefix);
}

bool Network::contains(Address address) const {
    return (address.number() & mask(prefix_)) == first_.number();
}

std::string Network::text() const {
    return std::format("{}/{}", first_.text(), prefix_);
}
```

`gate.hpp`:

```cpp
// gate.hpp - an ordered list of rules: the first one that fits decides
#ifndef GATE_HPP
#define GATE_HPP

#include <cstddef>
#include <istream>
#include <string>
#include <vector>

#include "network.hpp"

enum class Verdict { deny, allow };

struct Rule {
    Verdict verdict;
    Network network;
    int line;                  // where it stands in the file
};

struct Decision {
    Verdict verdict = Verdict::deny;
    std::string reason;
};

class Gate {
public:
    static constexpr std::size_t max_rules = 10'000;

    // Reads lines such as "allow 192.0.2.0/24" and "deny 192.0.2.66".
    // Throws std::runtime_error, with the line number, if anything is not understood.
    static Gate read(std::istream& in);

    Decision decide(Address address) const;
    std::size_t size() const { return rules_.size(); }

private:
    std::vector<Rule> rules_;
};

#endif
```

`gate.cpp`:

```cpp
// gate.cpp
#include "gate.hpp"

#include <format>
#include <sstream>
#include <stdexcept>

namespace {

[[noreturn]] void refuse(int line, const std::string& why) {
    throw std::runtime_error(std::format("line {}: {}", line, why));
}

}  // namespace

Gate Gate::read(std::istream& in) {
    Gate gate;
    std::string line;
    for (int number = 1; std::getline(in, line); number++) {
        std::istringstream words(line.substr(0, line.find('#')));       // the rest is a comment
        std::string action;
        std::string where;
        std::string extra;
        if (!(words >> action)) continue;                               // nothing on this line
        if (!(words >> where) || words >> extra) refuse(number, "write \"allow NETWORK\" or \"deny NETWORK\"");

        Verdict verdict = Verdict::deny;
        if (action == "allow") {
            verdict = Verdict::allow;
        } else if (action != "deny") {
            refuse(number, "the first word must be allow or deny");
        }
        const auto network = Network::parse(where);
        if (!network) refuse(number, "that is not a network such as 192.0.2.0/24");
        if (gate.rules_.size() == max_rules) refuse(number, "too many rules");
        gate.rules_.push_back(Rule{verdict, *network, number});
    }
    if (in.bad()) throw std::runtime_error("reading the rules failed");
    return gate;
}

Decision Gate::decide(Address address) const {
    for (const Rule& rule : rules_) {
        if (rule.network.contains(address)) {
            return Decision{rule.verdict, std::format("line {}, {}", rule.line, rule.network.text())};
        }
    }
    return Decision{Verdict::deny, "no rule fits"};
}
```

`gatelist.cpp`:

```cpp
// gatelist.cpp - may this address come in?
#include <exception>
#include <fstream>
#include <print>

#include "gate.hpp"

int main(int argc, char** argv) {
    if (argc != 3) {
        std::println(stderr, "usage: gatelist RULES ADDRESS");
        return 2;
    }
    const auto address = Address::parse(argv[2]);
    if (!address) {
        std::println(stderr, "gatelist: that is not an address such as 192.0.2.10");
        return 2;
    }
    std::ifstream file(argv[1]);
    if (!file) {
        std::println(stderr, "gatelist: can't open {}", argv[1]);
        return 2;
    }
    try {
        const Gate gate = Gate::read(file);
        const Decision decision = gate.decide(*address);
        const bool allowed = decision.verdict == Verdict::allow;
        std::println("{} {} ({})", allowed ? "allow" : "deny", address->text(), decision.reason);
        return allowed ? 0 : 1;
    } catch (const std::exception& problem) {
        std::println(stderr, "gatelist: {}: {}", argv[1], problem.what());
        return 2;
    }
}
```

`test_gate.cpp`:

```cpp
// test_gate.cpp
#undef NDEBUG
#include <cassert>
#include <print>
#include <sstream>
#include <stdexcept>
#include <type_traits>

#include "gate.hpp"

// Promises that the compiler checks: no empty address, and no number that turns into one by accident
static_assert(!std::is_default_constructible_v<Address>);
static_assert(!std::is_convertible_v<std::uint32_t, Address>);
static_assert(!std::is_default_constructible_v<Network>);

Address at(const char* text) { return Address::parse(text).value(); }

Verdict ask(const char* rules, const char* address) {
    std::istringstream in(rules);
    return Gate::read(in).decide(at(address)).verdict;
}

bool refused(const char* rules) {
    std::istringstream in(rules);
    try {
        Gate::read(in);
    } catch (const std::runtime_error&) {
        return true;
    }
    return false;
}

int main() {
    assert(at("0.0.0.0").number() == 0);
    assert(at("255.255.255.255").number() == 0xffffffff);
    assert(at("192.0.2.10").text() == "192.0.2.10");
    assert(at("9.0.0.0") < at("10.0.0.0"));
    for (const char* bad : {"", "192.0.2", "192.0.2.", "192.0.2.1.5", "192.0.2.256", "192.0.2.-1", "192.0.2.+1",
                            "192.0.2.010", " 192.0.2.1", "192.0.2.1 ", "0xC0.0.2.1", "192..2.1", "3221225994"}) {
        assert(!Address::parse(bad));
    }

    assert(Network::parse("192.0.2.0/24")->contains(at("192.0.2.255")));
    assert(!Network::parse("192.0.2.0/24")->contains(at("192.0.3.0")));
    assert(Network::parse("0.0.0.0/0")->contains(at("203.0.113.9")));
    assert(Network::parse("192.0.2.10") == Network::parse("192.0.2.10/32"));
    for (const char* bad : {"192.0.2.0/", "192.0.2.0/33", "192.0.2.0/-1", "192.0.2.7/24", "192.0.2.0/24/1", "/24", "192.0.2.0/024"}) {
        assert(!Network::parse(bad));
    }

    const char* rules = "# office\ndeny 192.0.2.66\nallow 192.0.2.0/24   # everyone else there\n\n";
    assert(ask(rules, "192.0.2.10") == Verdict::allow);
    assert(ask(rules, "192.0.2.66") == Verdict::deny);
    assert(ask(rules, "203.0.113.9") == Verdict::deny);
    assert(ask("", "192.0.2.10") == Verdict::deny);

    for (const char* bad : {"allow", "allow 192.0.2.0/", "Allow 192.0.2.0/24", "allow 192.0.2.0 /24", "permit 192.0.2.1",
                            "allow 192.0.2.0/24\nallow all\n"}) {
        assert(refused(bad));
    }
    std::println("all tests passed");
}
```

`Makefile`:

```makefile
# Makefile
CXX      ?= c++
WARN     := -std=c++23 -Wall -Wextra -Wpedantic -Wshadow -Wconversion
CHECKED  := -D_GLIBCXX_ASSERTIONS -D_LIBCPP_HARDENING_MODE=_LIBCPP_HARDENING_MODE_FAST
DEV      := $(WARN) $(CHECKED) -g -fsanitize=address,undefined -fno-sanitize-recover=all
SHIP     := $(WARN) $(CHECKED) -O2 -U_FORTIFY_SOURCE -D_FORTIFY_SOURCE=3 -fstack-protector-strong

.PHONY: all test clean

all: gatelist

gatelist: gatelist.cpp gate.cpp network.cpp gate.hpp network.hpp
	$(CXX) $(SHIP) gatelist.cpp gate.cpp network.cpp -o $@

test: test_gate.cpp gate.cpp network.cpp gate.hpp network.hpp
	$(CXX) $(DEV) test_gate.cpp gate.cpp network.cpp -o test_gate
	./test_gate

clean:
	rm -f gatelist test_gate
```
:::

> [!CHALLENGE]
> A rule below a wider one never gets a turn: in `allow 192.0.2.0/24` followed by `deny 192.0.2.66`, the second line does nothing. Let `gatelist` find such rules when it reads the file, and refuse them. You need a function that tells whether one network lies completely inside another.

## Quick reference

| Need | Write |
|---|---|
| A type that keeps a promise | `class` with private members |
| Make one, or nothing | `static std::optional<T> parse(...)` and a private constructor |
| No accidental conversion | `explicit` before a constructor |
| A function that only looks | `int size() const` |
| All comparisons | `auto operator<=>(const T&) const = default;` |
| A fixed set of values | `enum class Verdict { deny, allow };` |
| A check while compiling | `static_assert(condition);` |

## The habits so far

1. Check every read, limit every input, parse completely or refuse.
2. Look with `string_view`, keep with `string`. Clean text for the place it goes to.
3. **Make wrong objects impossible**, so nobody has to check for them.
4. **If there's a default, it's the harmless one.** For access, that's no.
5. **One rule you don't understand stops them all.**

## Self-check

**Q1.** What is an invariant, and why does `private` help to keep it?

:::answer
A promise that is true for an object during its whole life. Private members can only be changed by the functions of the class, so only those can break the promise, and only those need checking.
:::

**Q2.** The careless version gave `bits` a starting value, as you had learned. Why did that cause the hole?

:::answer
Because 0 is a valid value with a dangerous meaning: everyone. A default is only good if it's harmless. Better still is a type that can't be made without a real value.
:::

**Q3.** Why does the program refuse a file with one bad line, and not skip the line?

:::answer
The bad line may be the one that keeps somebody out. A list that is only partly read looks healthy and gives wrong answers.
:::

## Checkpoint

Your types now refuse nonsense before your program sees it. Next: [CX6](/tracks/cpp-foundations/cx06-safetemp), where objects look after something outside the program: files, which must be closed and removed whatever happens.
