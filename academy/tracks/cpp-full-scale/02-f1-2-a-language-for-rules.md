---
title: "F1.2: A language for rules"
group: "Level 1: Solid (cindersift)"
summary: Give the scanner a language of its own - cut text into tokens, build a syntax with std::variant, say in which line the mistake is, and survive a million parentheses.
decks: [cpp]
tags: [cpp, parsing, secure-coding]
---
## What you'll build

A list of words isn't enough. "A web page that runs commands" is a rule with an **and** and an **or** in it:

```text
rule web_shell {
    meta:
        about = "a web page that runs commands for whoever asks"
    strings:
        $php = "<?php" nocase
        $run1 = "shell_exec(" nocase
        $run2 = "passthru(" nocase
        $ask = "$_GET["
    condition:
        $php and ($run1 or $run2) and $ask
}
```

This is a small part of YARA's language, and this rule works in both programs. Today cindersift learns to read them. When there's a mistake, it says where:

```text
$ cindersift rules rules/demo.rules
antivirus_test        1 strings,  1 parts  the harmless file with which virus scanners are tested
disguised_program     3 strings,  5 parts  a program that begins like a picture
private_key           2 strings,  3 parts  a private key that isn't where it should be
web_shell             6 strings, 11 parts  a web page that runs commands for whoever asks
$ cindersift rules typo.rules
cindersift: typo.rules:6: there is no string $rum
```

In F1.3 the conditions get their answers.

## What you'll learn

- Lexer and parser, the two halves of every program that reads a language
- `std::variant`: a value that's one of several things
- `std::expected`: a result or a mistake
- Why nesting is an attack, and why the finished rule is a flat list

## Step 1: what's a rule?

First the result, then the way to it. A rule has strings and a condition:

```cpp
struct Named {
    std::string name;                    // without the $
    Pattern pattern;
};

// Numbers in a condition
struct Fixed { std::uint64_t value = 0; };
struct FileSize {};
struct CountOf { std::uint32_t string = 0; };                // #a: how often string number .string was found
using Number = std::variant<Fixed, FileSize, CountOf>;
```

A number in a condition is a fixed one, or the size of the file, or how often a string was found. It's exactly one of the three. That's what `std::variant` says. In a struct with three fields and a fourth that says which one counts, somebody will read the wrong field one day. A variant doesn't let you: you get a value out only by saying what you expect, and it's checked.

`#a` stands for "how often was `$a` found", as in YARA.

```cpp
// The parts of a condition. A part refers to others by their place in the list, and they always come before it.
struct Found { std::uint32_t string = 0; };                  // $a
struct FoundAt { std::uint32_t string = 0; std::uint64_t place = 0; };       // $a at 0
struct Compare { Number left; Order order = Order::equal; Number right; };
struct OfThem { std::uint64_t count = 0; };                  // 2 of them
struct Not { std::uint32_t part = 0; };
struct And { std::uint32_t left = 0; std::uint32_t right = 0; };
struct Or { std::uint32_t left = 0; std::uint32_t right = 0; };
using Part = std::variant<Found, FoundAt, Compare, OfThem, Not, And, Or>;
```

Look at `And`: it holds two numbers, and they're places in a list. `$php and $run` becomes a list with three parts:

```text
0  Found $php
1  Found $run
2  And 0 1
```

Most books build a tree with pointers here. Why a list? That's what today's failure is about.

## Break it: a very deep condition

How does the usual tree look, and what can go wrong with it? This little program builds a chain of `not not not ...` in a loop, and then cleans up:

```cpp
#include <cstdlib>
#include <memory>
#include <print>

struct Not {
    std::unique_ptr<Not> inside;
};

int main(int argc, char** argv) {
    const long count = argc > 1 ? std::atol(argv[1]) : 0;
    std::unique_ptr<Not> tree;
    for (long i = 0; i < count; i++) tree = std::make_unique<Not>(std::move(tree));
    std::println("built {} parts, without any recursion", count);
    tree.reset();
    std::println("and cleaned up");
}
```

```text
$ ./tree 1000
built 1000 parts, without any recursion
and cleaned up
$ ./tree 1000000
built 1000000 parts, without any recursion
Segmentation fault
```

There's no function here that calls itself. Or is there? The destructor of the first `Not` cleans up its `unique_ptr`, which calls the destructor of the second, which calls the third. A million calls are open at the same time, and the **stack** has room for about 8 MB. Then the program is dead.

A parser has the same problem on the way in. The function for conditions calls itself for each `(`. We took the limit out of our finished parser, and gave it a file with a million parentheses, only 2 MB in size:

```text
$ ./without_limit rules deep.rules
Segmentation fault
$ cindersift rules deep.rules
cindersift: deep.rules:5: this condition is nested too deeply
```

Rules come from other people, for example from a list on the internet that gets updated every night. One file, and the scanner doesn't start any more. **Whenever a stranger decides how deep something is nested, you need a limit.** The list of parts solves the other half: it's a vector, and it's cleaned up in one go, however long it is.

## Step 2: tokens

The lexer cuts the text into **tokens**: words, names, numbers, texts and signs. Everything after it can forget about spaces, line breaks and comments.

```cpp
enum class Kind { word, string_name, count_name, number, text, sign, end };

struct Token {
    Kind kind = Kind::end;
    std::string text;                    // a text without its quotes and with its escapes resolved
    std::uint64_t number = 0;
    int line = 1;
};
```

The part that recognises them looks at one character and knows what's coming:

```cpp
void advance() {
    skip_space();
    token_ = {};
    token_.line = line_;
    if (rest_.empty()) return;
    const char c = rest_.front();
    if (is_word_start(c)) {
        token_.kind = Kind::word;
        token_.text = take_word();
    } else if (c == '$' || c == '#') {
        token_.kind = c == '$' ? Kind::string_name : Kind::count_name;
        rest_.remove_prefix(1);
        token_.text = take_word();
        if (token_.text.empty()) fail(std::format("a name must follow {}", c));
    } else if (is_digit(c)) {
        token_.kind = Kind::number;
        token_.number = read_number(take_word());
    } else if (c == '"') {
        token_.kind = Kind::text;
        token_.text = read_text();
    } else {
        token_.kind = Kind::sign;
        for (const std::string_view sign : {"==", "!=", "<=", ">=", "<", ">", "{", "}", "(", ")", ":", "="}) {
            if (rest_.starts_with(sign)) {
                token_.text = sign;
                rest_.remove_prefix(sign.size());
                return;
            }
        }
        fail(std::format("I don't understand {}", printable(rest_.substr(0, 1))));
    }
}
```

`peek` shows the next token, and `take` removes it. The parser always looks at one token before it decides. That's enough for this language, and it was made so on purpose.

Two details are about safety:

- `==` stands before `=` in the list of signs. Otherwise `==` would become two times `=`.
- `is_digit` is our own. The `isdigit` of the C library is undefined for characters below zero, and `char` can be negative. A file with an `é` in it is enough.

## Step 3: numbers without surprises

```cpp
std::uint64_t read_number(std::string_view word) const {
    std::uint64_t unit = 1;
    if (word.ends_with("KB")) unit = 1024;
    if (word.ends_with("MB")) unit = 1024 * 1024;
    const std::string_view digits = unit == 1 ? word : word.substr(0, word.size() - 2);
    const bool hex = digits.starts_with("0x");
    const std::string_view plain = hex ? digits.substr(2) : digits;
    std::uint64_t value = 0;
    const auto [end, error] = std::from_chars(plain.data(), plain.data() + plain.size(), value, hex ? 16 : 10);
    if (error == std::errc::result_out_of_range || value > UINT64_MAX / unit) fail(std::format("{} is too big", word));
    if (error != std::errc() || end != plain.data() + plain.size()) fail(std::format("{} is not a number", word));
    return value * unit;
}
```

`std::from_chars` is the strict one in the library. It takes no spaces, no `+`, and it says when a number is too big and where it stopped. `12abc` is a mistake here, and not 12.

`value > UINT64_MAX / unit` asks **before** the multiplication whether the result has room. What happens without that line is the failure of F1.3.

## Step 4: the parser

Now one function per part of the language. `or` binds weaker than `and`, and `and` weaker than `not`. That's exactly how the functions call each other:

```cpp
std::uint32_t any_of(int depth) {
    std::uint32_t left = all_of(depth);
    while (lexer_.take_if("or")) {
        const std::uint32_t right = all_of(depth);
        left = add(Or{left, right});
    }
    return left;
}

std::uint32_t all_of(int depth) {
    std::uint32_t left = single(depth);
    while (lexer_.take_if("and")) {
        const std::uint32_t right = single(depth);
        left = add(And{left, right});
    }
    return left;
}
```

`any_of` collects what's joined by `or`. Each piece comes from `all_of`, which has already swallowed all the `and`s. So `$a or $b and $c` means `$a or ($b and $c)`, and no table of priorities is needed.

```cpp
if (depth > max_depth) lexer_.fail("this condition is nested too deeply");
const int line = lexer_.peek().line;
if (lexer_.take_if("not")) return add(Not{single(depth + 1)});
if (lexer_.take_if("(")) {
    const std::uint32_t inside = any_of(depth + 1);
    expect(")");
    return inside;
}
if (lexer_.peek().kind == Kind::string_name) {
    const std::uint32_t string = string_number();
    if (!lexer_.take_if("at")) return add(Found{string});
    if (lexer_.peek().kind != Kind::number) lexer_.fail("expected a place, such as 0");
    return add(FoundAt{string, lexer_.take().number});
}
```

Here's the limit. `depth` grows with each `(` and each `not`, and nowhere else. 100 is far more than anybody needs. There are limits for the number of rules, strings and parts too.

> [!PITFALL]
> `all_of` first calls `single` and stores the result, and then calls `add`. You could write `add(And{left, single(depth)})` in one line. But what about `add(Compare{number(), comparison(), number()})`? Between braces, C++ promises the order from left to right. Between the parentheses of a function call, it doesn't. When the order matters, give each step a line of its own, and nobody has to know the difference.

## Step 5: a mistake is a result

```cpp
struct ParseError {
    int line = 0;
    std::string message;
};

std::expected<std::vector<Rule>, ParseError> parse_rules(std::string_view text);
```

A mistake in a file with rules isn't an accident, it's something that happens every day. `std::expected` holds either the rules or the mistake, and whoever calls this sees both in the type.

**Inside** of the parser, it's different. Twenty functions would have to pass on every mistake. So `fail` throws, and there's one place that catches it:

```cpp
std::expected<std::vector<Rule>, ParseError> parse_rules(std::string_view text) {
    try {
        return Parser(text).rules();
    } catch (const Mistake& mistake) {
        return std::unexpected(mistake.error);
    }
}
```

`Mistake` is in an unnamed namespace, so it can't leave this file by accident. Exceptions are handy inside, and the border is honest about what can happen.

Our first version had a bug that the tests found. For `there is no string $rum`, it reported the line of the **next** token, because the wrong one was already taken. Now every token knows its line, and the parser looks first and takes later.

## Step 6: what the matcher gets

```cpp
// A byte fits if it equals value in all the bits that are set in mask.
struct Cell {
    std::uint8_t value = 0;
    std::uint8_t mask = 0xff;
    constexpr bool fits(std::uint8_t byte) const { return (byte & mask) == value; }
    bool operator==(const Cell&) const = default;
};

using Pattern = std::vector<Cell>;
```

A pattern can have holes. `{ 4D 5A ?? 0? }` means two fixed bytes, one that can be anything, and one of which only the first half is fixed. A **mask** says it for all of them: only the bits that are set count. `nocase` is the same idea. `a` and `A` differ in exactly one bit, so that bit isn't looked at.

The matcher only knows fixed words. So we give it the longest fixed piece, the **core** of the pattern, and check the rest when the core was found:

```cpp
Core core_of(const Pattern& pattern) {
    Core best;
    Core current;
    for (std::size_t i = 0; i < pattern.size(); i++) {
        if (!is_fixed(pattern[i])) {
            current = {i + 1, ""};
            continue;
        }
        current.word += static_cast<char>(pattern[i].value);
        if (current.word.size() > best.word.size()) best = current;
    }
    return best;
}
```

A pattern without three fixed bytes in a row is refused. `{ 00 ?? }` would be found millions of times in every program, and make every scan slow. It's better to tell the author.

## Step 7: test the mistakes

For a parser, the wrong inputs are the interesting ones. The test has a table with 23 of them, each with the line and a piece of the message:

```cpp
{rule(two, "$c"), 5, "no string $c"},
{rule(two, "$a and"), 6, "true or false"},
{rule(two, "3 of them"), 5, "has 2 strings"},
{rule(two, "0 of them"), 5, "has 2 strings"},
{rule(two, "filesize < 99999999999999999999"), 5, "too big"},
{rule(two, "filesize < 99999999999999999MB"), 5, "too big"},
{rule(two, "filesize < 12abc"), 5, "not a number"},
{rule(two, deep), 5, "nested"},
{rule(two, nots + "$a"), 5, "nested"},
```

And one test that's worth copying into every parser you ever write:

```cpp
// Cut off at every place: a mistake or a rule, never a crash
const std::string whole = rule("$x = { 4D 5A 90 ?? } $y = \"abc\" nocase", "not ($x at 0 and #y > 2) or 2 of them");
for (std::size_t n = 1; n < whole.size() - 2; n++) check(!parse_rules(whole.substr(0, n)));
```

A correct rule, cut off after 1 character, after 2, after 3, and so on. Each time there has to be a clean mistake. With the sanitizers on, this finds nearly every place where a parser reads one character too far.

## Practice

**1.** Add `none of them` to the language. It's true if no string was found.

:::hint
You already have `OfThem` and `Not`. Nothing new is needed in `rule.hpp`.
:::

:::solution
In `single`, before the line with `any`:

```cpp
        if (lexer_.take_if("none")) {
            const std::uint32_t any = of_them(1, line);
            return add(Not{any});
        }
```

The language grew, and everything that works with finished rules stays as it is. If you can say something new with the old parts, do it.
:::

**2.** Why is `"$a = \"abc"` without a closing `"` a mistake at the end of the line, and not at the end of the file?

:::answer
Otherwise the text would go on up to the next `"`, which may be ten rules further down. The message would then name a line where nothing is wrong. A text of one line gives a message in the right line.
:::

**3.** How deep can `$a or $b or $c or ...` with 5000 strings get?

:::answer
Not deep at all. `any_of` has a loop for it, and `depth` stays 0. In the list, each `Or` points to the one before. A tree of pointers would now be 5000 deep, on its left side.
:::

## The files

:::solution CMakeLists.txt
```cmake
cmake_minimum_required(VERSION 3.25)
project(cindersift VERSION 1.0.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 23)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
set(CMAKE_POSITION_INDEPENDENT_CODE ON)
if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release CACHE STRING "Kind of build" FORCE)
endif()

set(SANITIZE "" CACHE STRING "Sanitizers for test builds, such as address,undefined")
option(STRICT "Treat warnings as errors" OFF)

add_library(flags INTERFACE)
target_compile_options(flags INTERFACE -Wall -Wextra -Wpedantic -Wshadow -Wconversion $<$<BOOL:${STRICT}>:-Werror>)
target_compile_definitions(flags INTERFACE _GLIBCXX_ASSERTIONS _LIBCPP_HARDENING_MODE=_LIBCPP_HARDENING_MODE_FAST)
target_include_directories(flags INTERFACE ${CMAKE_SOURCE_DIR})
if(SANITIZE)
  target_compile_options(flags INTERFACE -fsanitize=${SANITIZE} -fno-sanitize-recover=all)
  target_link_options(flags INTERFACE -fsanitize=${SANITIZE})
else()
  target_compile_options(flags INTERFACE -U_FORTIFY_SOURCE -D_FORTIFY_SOURCE=3 -fstack-protector-strong)
endif()

# core knows nothing about files and screens. disk knows nothing about rules. The program knows both.
add_library(core STATIC core/bytes.cpp core/matcher.cpp core/pattern.cpp core/parse.cpp)
target_link_libraries(core PUBLIC flags)
add_library(disk STATIC disk/file.cpp)
target_link_libraries(disk PUBLIC flags)
add_executable(cindersift app/main.cpp)
target_link_libraries(cindersift PRIVATE core disk)
install(TARGETS cindersift)

enable_testing()
add_executable(test_core tests/test_core.cpp)
target_link_libraries(test_core PRIVATE core)
add_test(NAME core COMMAND test_core)
add_test(NAME shape COMMAND bash ${CMAKE_SOURCE_DIR}/tests/shape.sh ${CMAKE_SOURCE_DIR})
```
:::

:::solution core/parse.hpp and core/parse.cpp
```cpp
// parse.hpp - reads rules, in a small part of YARA's language
#ifndef CORE_PARSE_HPP
#define CORE_PARSE_HPP

#include <expected>
#include <string>
#include <string_view>
#include <vector>

#include "core/rule.hpp"

struct ParseError {
    int line = 0;
    std::string message;
};

std::expected<std::vector<Rule>, ParseError> parse_rules(std::string_view text);

#endif
```

```cpp
// parse.cpp
#include "core/parse.hpp"

#include <algorithm>
#include <array>
#include <charconv>
#include <format>
#include <optional>
#include <set>
#include <system_error>
#include <utility>

#include "core/bytes.hpp"

namespace {

constexpr int max_depth = 100;
constexpr std::size_t max_rules = 10'000;
constexpr std::size_t max_strings = 1'000;                   // in one rule
constexpr std::size_t max_parts = 10'000;                    // in one condition

// Thrown inside of this file only. parse_rules turns it into a result.
struct Mistake {
    ParseError error;
};

bool is_word_start(char c) { return (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || c == '_'; }
bool is_digit(char c) { return c >= '0' && c <= '9'; }
bool is_word(char c) { return is_word_start(c) || is_digit(c); }

int hex_value(char c) {
    if (is_digit(c)) return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    return -1;
}

enum class Kind { word, string_name, count_name, number, text, sign, end };

struct Token {
    Kind kind = Kind::end;
    std::string text;                    // a text without its quotes and with its escapes resolved
    std::uint64_t number = 0;
    int line = 1;
};

// Cuts the text into tokens. It looks one token ahead: that's all this language needs.
class Lexer {
public:
    explicit Lexer(std::string_view text) : rest_(text) { advance(); }

    const Token& peek() const { return token_; }

    Token take() {
        Token taken = std::move(token_);
        advance();
        return taken;
    }

    bool take_if(std::string_view text) {
        if ((token_.kind != Kind::word && token_.kind != Kind::sign) || token_.text != text) return false;
        advance();
        return true;
    }

    // Everything up to the }, for patterns in hex. The { has been looked at, but not taken.
    std::string_view braces() {
        const auto end = rest_.find('}');
        if (end == std::string_view::npos) fail("this { has no }");
        const std::string_view inside = rest_.substr(0, end);
        line_ += static_cast<int>(std::ranges::count(inside, '\n'));
        rest_.remove_prefix(end + 1);
        advance();
        return inside;
    }

    // The mistake is in the token that comes next, unless the caller knows better.
    [[noreturn]] void fail(std::string message) const { fail(std::move(message), token_.line); }
    [[noreturn]] void fail(std::string message, int line) const { throw Mistake{{line, std::move(message)}}; }

private:
    void skip_space() {
        while (!rest_.empty()) {
            if (rest_.starts_with("//")) {
                rest_.remove_prefix(std::min(rest_.find('\n'), rest_.size()));
            } else if (rest_.front() == ' ' || rest_.front() == '\t' || rest_.front() == '\r' || rest_.front() == '\n') {
                if (rest_.front() == '\n') line_++;
                rest_.remove_prefix(1);
            } else {
                return;
            }
        }
    }

    std::string take_word() {
        const auto end = std::ranges::find_if_not(rest_, is_word);
        std::string word(rest_.begin(), end);
        rest_.remove_prefix(word.size());
        return word;
    }

    void advance() {
        skip_space();
        token_ = {};
        token_.line = line_;
        if (rest_.empty()) return;
        const char c = rest_.front();
        if (is_word_start(c)) {
            token_.kind = Kind::word;
            token_.text = take_word();
        } else if (c == '$' || c == '#') {
            token_.kind = c == '$' ? Kind::string_name : Kind::count_name;
            rest_.remove_prefix(1);
            token_.text = take_word();
            if (token_.text.empty()) fail(std::format("a name must follow {}", c));
        } else if (is_digit(c)) {
            token_.kind = Kind::number;
            token_.number = read_number(take_word());
        } else if (c == '"') {
            token_.kind = Kind::text;
            token_.text = read_text();
        } else {
            token_.kind = Kind::sign;
            for (const std::string_view sign : {"==", "!=", "<=", ">=", "<", ">", "{", "}", "(", ")", ":", "="}) {
                if (rest_.starts_with(sign)) {
                    token_.text = sign;
                    rest_.remove_prefix(sign.size());
                    return;
                }
            }
            fail(std::format("I don't understand {}", printable(rest_.substr(0, 1))));
        }
    }

    std::uint64_t read_number(std::string_view word) const {
        std::uint64_t unit = 1;
        if (word.ends_with("KB")) unit = 1024;
        if (word.ends_with("MB")) unit = 1024 * 1024;
        const std::string_view digits = unit == 1 ? word : word.substr(0, word.size() - 2);
        const bool hex = digits.starts_with("0x");
        const std::string_view plain = hex ? digits.substr(2) : digits;
        std::uint64_t value = 0;
        const auto [end, error] = std::from_chars(plain.data(), plain.data() + plain.size(), value, hex ? 16 : 10);
        if (error == std::errc::result_out_of_range || value > UINT64_MAX / unit) fail(std::format("{} is too big", word));
        if (error != std::errc() || end != plain.data() + plain.size()) fail(std::format("{} is not a number", word));
        return value * unit;
    }

    std::string read_text() {
        std::string text;
        rest_.remove_prefix(1);
        while (true) {
            if (rest_.empty() || rest_.front() == '\n') fail("this text has no \" at its end");
            const char c = rest_.front();
            rest_.remove_prefix(1);
            if (c == '"') return text;
            if (c != '\\') {
                text += c;
                continue;
            }
            const char escaped = rest_.empty() ? '\0' : rest_.front();
            if (escaped == 'x' && rest_.size() >= 3 && hex_value(rest_[1]) >= 0 && hex_value(rest_[2]) >= 0) {
                text += static_cast<char>(hex_value(rest_[1]) * 16 + hex_value(rest_[2]));
                rest_.remove_prefix(3);
                continue;
            }
            constexpr std::string_view from = "nrt\\\"";
            constexpr std::string_view to = "\n\r\t\\\"";
            const auto at = from.find(escaped);
            if (rest_.empty() || at == std::string_view::npos) fail("only \\n \\r \\t \\\\ \\\" and \\x41 may follow a \\");
            text += to[at];
            rest_.remove_prefix(1);
        }
    }

    std::string_view rest_;
    int line_ = 1;
    Token token_;
};

class Parser {
public:
    explicit Parser(std::string_view text) : lexer_(text) {}

    std::vector<Rule> rules() {
        std::vector<Rule> all;
        std::set<std::string> names;
        while (lexer_.peek().kind != Kind::end) {
            const int line = lexer_.peek().line;
            all.push_back(rule());
            if (!names.insert(all.back().name).second) lexer_.fail(std::format("there are two rules called {}", all.back().name), line);
            if (all.size() > max_rules) lexer_.fail("too many rules");
        }
        return all;
    }

private:
    void expect(std::string_view text) {
        if (!lexer_.take_if(text)) lexer_.fail(std::format("expected {}", text));
    }

    std::string take(Kind kind, std::string_view what) {
        if (lexer_.peek().kind != kind) lexer_.fail(std::format("expected {}", what));
        return lexer_.take().text;
    }

    Rule rule() {
        expect("rule");
        rule_ = {};
        rule_.name = take(Kind::word, "the name of the rule");
        expect("{");
        if (lexer_.take_if("meta")) {
            expect(":");
            expect("about");
            expect("=");
            rule_.about = take(Kind::text, "a text");
        }
        if (lexer_.take_if("strings")) {
            expect(":");
            while (lexer_.peek().kind == Kind::string_name) string();
        }
        expect("condition");
        expect(":");
        any_of(0);
        expect("}");
        return std::move(rule_);
    }

    void string() {
        const int line = lexer_.peek().line;
        Named named;
        named.name = lexer_.take().text;
        if (find(named.name)) lexer_.fail(std::format("there are two strings called ${}", named.name), line);
        expect("=");
        if (lexer_.peek().kind == Kind::text) {
            const std::string text = lexer_.take().text;
            named.pattern = text_pattern(text, lexer_.take_if("nocase"));
        } else if (lexer_.peek().text == "{") {
            named.pattern = hex(lexer_.braces(), line);
        } else {
            lexer_.fail("expected a text or { bytes }");
        }
        if (named.pattern.size() > max_pattern) lexer_.fail(std::format("${} is longer than {} bytes", named.name, max_pattern), line);
        if (core_of(named.pattern).word.size() < min_core) {
            lexer_.fail(std::format("${} needs {} bytes in a row that don't vary", named.name, min_core), line);
        }
        rule_.strings.push_back(std::move(named));
        if (rule_.strings.size() > max_strings) lexer_.fail("too many strings in one rule", line);
    }

    // 4D 5A ?? 0? : a question mark stands for any half of a byte
    Pattern hex(std::string_view text, int line) const {
        Pattern pattern;
        std::optional<Cell> half;
        for (const char c : text) {
            if (c == ' ' || c == '\t' || c == '\r' || c == '\n') {
                if (half) lexer_.fail("half a byte is missing", line);
                continue;
            }
            const int value = hex_value(c);
            if (value < 0 && c != '?') lexer_.fail("only 0-9, A-F and ? may stand between { and }", line);
            const Cell now{static_cast<std::uint8_t>(std::max(value, 0)), static_cast<std::uint8_t>(c == '?' ? 0 : 15)};
            if (!half) {
                half = now;
            } else {
                pattern.push_back({static_cast<std::uint8_t>(half->value << 4 | now.value), static_cast<std::uint8_t>(half->mask << 4 | now.mask)});
                half.reset();
            }
        }
        if (half) lexer_.fail("half a byte is missing", line);
        return pattern;
    }

    std::optional<std::uint32_t> find(std::string_view name) const {
        const auto it = std::ranges::find(rule_.strings, name, &Named::name);
        if (it == rule_.strings.end()) return std::nullopt;
        return static_cast<std::uint32_t>(it - rule_.strings.begin());
    }

    std::uint32_t string_number() {
        const auto number = find(lexer_.peek().text);        // look first, take later: a mistake is in the token we look at
        if (!number) lexer_.fail(std::format("there is no string ${}", lexer_.peek().text));
        lexer_.take();
        return *number;
    }

    // Conditions. Each function adds parts to the list and returns the place of its last one.
    // or binds weaker than and, and that weaker than not.
    std::uint32_t add(Part part) {
        if (rule_.condition.size() == max_parts) lexer_.fail("this condition is too long");
        rule_.condition.push_back(std::move(part));
        return static_cast<std::uint32_t>(rule_.condition.size() - 1);
    }

    std::uint32_t any_of(int depth) {
        std::uint32_t left = all_of(depth);
        while (lexer_.take_if("or")) {
            const std::uint32_t right = all_of(depth);
            left = add(Or{left, right});
        }
        return left;
    }

    std::uint32_t all_of(int depth) {
        std::uint32_t left = single(depth);
        while (lexer_.take_if("and")) {
            const std::uint32_t right = single(depth);
            left = add(And{left, right});
        }
        return left;
    }

    std::uint32_t single(int depth) {
        if (depth > max_depth) lexer_.fail("this condition is nested too deeply");
        const int line = lexer_.peek().line;
        if (lexer_.take_if("not")) return add(Not{single(depth + 1)});
        if (lexer_.take_if("(")) {
            const std::uint32_t inside = any_of(depth + 1);
            expect(")");
            return inside;
        }
        if (lexer_.peek().kind == Kind::string_name) {
            const std::uint32_t string = string_number();
            if (!lexer_.take_if("at")) return add(Found{string});
            if (lexer_.peek().kind != Kind::number) lexer_.fail("expected a place, such as 0");
            return add(FoundAt{string, lexer_.take().number});
        }
        if (lexer_.take_if("any")) return of_them(1, line);
        if (lexer_.take_if("all")) return of_them(rule_.strings.size(), line);
        const Number left = number();
        if (lexer_.peek().text == "of" && std::holds_alternative<Fixed>(left)) return of_them(std::get<Fixed>(left).value, line);
        const Order order = comparison();
        return add(Compare{left, order, number()});
    }

    std::uint32_t of_them(std::uint64_t count, int line) {
        expect("of");
        expect("them");
        if (count == 0 || count > rule_.strings.size()) lexer_.fail(std::format("the rule has {} strings", rule_.strings.size()), line);
        return add(OfThem{count});
    }

    Number number() {
        if (lexer_.peek().kind == Kind::number) return Fixed{lexer_.take().number};
        if (lexer_.peek().kind == Kind::count_name) return CountOf{string_number()};
        if (lexer_.take_if("filesize")) return FileSize{};
        lexer_.fail("expected something that's true or false, such as $a or filesize < 1MB");
    }

    Order comparison() {
        constexpr std::array<std::pair<std::string_view, Order>, 6> signs = {{{"==", Order::equal},
                                                                              {"!=", Order::not_equal},
                                                                              {"<", Order::less},
                                                                              {"<=", Order::less_equal},
                                                                              {">", Order::greater},
                                                                              {">=", Order::greater_equal}}};
        for (const auto& [sign, order] : signs) {
            if (lexer_.take_if(sign)) return order;
        }
        lexer_.fail("expected a comparison, such as <");
    }

    Lexer lexer_;
    Rule rule_;
};

}  // namespace

std::expected<std::vector<Rule>, ParseError> parse_rules(std::string_view text) {
    try {
        return Parser(text).rules();
    } catch (const Mistake& mistake) {
        return std::unexpected(mistake.error);
    }
}
```
:::

:::solution core/pattern.hpp and core/pattern.cpp
```cpp
// pattern.hpp - what a rule looks for: bytes, some of which may vary
#ifndef CORE_PATTERN_HPP
#define CORE_PATTERN_HPP

#include <cstddef>
#include <cstdint>
#include <string>
#include <string_view>
#include <vector>

#include "core/bytes.hpp"

// A byte fits if it equals value in all the bits that are set in mask.
struct Cell {
    std::uint8_t value = 0;
    std::uint8_t mask = 0xff;
    constexpr bool fits(std::uint8_t byte) const { return (byte & mask) == value; }
    bool operator==(const Cell&) const = default;
};

using Pattern = std::vector<Cell>;

inline constexpr std::size_t max_pattern = 128;
inline constexpr std::size_t min_core = 3;

Pattern text_pattern(std::string_view text, bool any_case);

// The longest run of cells that stand for one byte, or for one letter in both cases. The matcher looks for this part.
struct Core {
    std::size_t start = 0;
    std::string word;
};
Core core_of(const Pattern& pattern);

#endif
```

```cpp
// pattern.cpp
#include "core/pattern.hpp"

namespace {

constexpr std::uint8_t case_bit = 0x20;                      // the only bit in which 'a' and 'A' differ

constexpr bool is_letter(std::uint8_t byte) { return (byte >= 'a' && byte <= 'z') || (byte >= 'A' && byte <= 'Z'); }

constexpr bool is_fixed(Cell cell) {
    return cell.mask == 0xff || (cell.mask == static_cast<std::uint8_t>(~case_bit) && is_letter(cell.value));
}

}  // namespace

Pattern text_pattern(std::string_view text, bool any_case) {
    Pattern pattern;
    for (const std::uint8_t byte : bytes_of(text)) {
        const auto mask = static_cast<std::uint8_t>(any_case && is_letter(byte) ? ~case_bit : 0xff);
        pattern.push_back({static_cast<std::uint8_t>(byte & mask), mask});
    }
    return pattern;
}

Core core_of(const Pattern& pattern) {
    Core best;
    Core current;
    for (std::size_t i = 0; i < pattern.size(); i++) {
        if (!is_fixed(pattern[i])) {
            current = {i + 1, ""};
            continue;
        }
        current.word += static_cast<char>(pattern[i].value);
        if (current.word.size() > best.word.size()) best = current;
    }
    return best;
}
```
:::

:::solution core/rule.hpp
```cpp
// rule.hpp - a rule, after it has been understood
#ifndef CORE_RULE_HPP
#define CORE_RULE_HPP

#include <cstdint>
#include <string>
#include <variant>
#include <vector>

#include "core/pattern.hpp"

struct Named {
    std::string name;                    // without the $
    Pattern pattern;
};

// Numbers in a condition
struct Fixed { std::uint64_t value = 0; };
struct FileSize {};
struct CountOf { std::uint32_t string = 0; };                // #a: how often string number .string was found
using Number = std::variant<Fixed, FileSize, CountOf>;

enum class Order { equal, not_equal, less, less_equal, greater, greater_equal };

// The parts of a condition. A part refers to others by their place in the list, and they always come before it.
struct Found { std::uint32_t string = 0; };                  // $a
struct FoundAt { std::uint32_t string = 0; std::uint64_t place = 0; };       // $a at 0
struct Compare { Number left; Order order = Order::equal; Number right; };
struct OfThem { std::uint64_t count = 0; };                  // 2 of them
struct Not { std::uint32_t part = 0; };
struct And { std::uint32_t left = 0; std::uint32_t right = 0; };
struct Or { std::uint32_t left = 0; std::uint32_t right = 0; };
using Part = std::variant<Found, FoundAt, Compare, OfThem, Not, And, Or>;

struct Rule {
    std::string name;
    std::string about;
    std::vector<Named> strings;
    std::vector<Part> condition;         // the last part is the answer
};

#endif
```
:::

:::solution app/main.cpp
```cpp
// main.cpp - the command line
#include <algorithm>
#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <exception>
#include <print>
#include <span>
#include <stdexcept>
#include <string>
#include <string_view>
#include <system_error>
#include <vector>

#include "core/bytes.hpp"
#include "core/matcher.hpp"
#include "core/parse.hpp"
#include "disk/file.hpp"

namespace {

constexpr std::string_view help =
    "usage: cindersift COMMAND ...\n"
    "  find FILE WORD...                where are these words?\n"
    "  rules RULES                      check a file with rules\n"
    "";

struct UsageError : std::runtime_error {
    using std::runtime_error::runtime_error;
};

using Words = std::span<const std::string>;

// The whole file, or an exception that says which file it was
std::vector<std::uint8_t> load(const std::string& path, std::size_t limit = default_limit) {
    std::vector<std::uint8_t> data;
    try {
        read_file(path, data, limit);
    } catch (const std::exception& problem) {
        throw std::runtime_error(printable(path) + ": " + problem.what());
    }
    return data;
}

int find(Words words) {
    if (words.size() < 2) throw UsageError("find needs a file and a word");
    const Words wanted = words.subspan(1);
    const Matcher matcher(wanted);
    const std::vector<std::uint8_t> data = load(words[0]);
    std::uint64_t count = 0;
    matcher.scan(data, [&](std::uint32_t word, std::size_t end) {
        if (count++ < 20) std::println("{:>10}  {}", end - wanted[word].size(), printable(wanted[word]));
    });
    std::println("{} found", count);
    return count > 0 ? 1 : 0;
}

std::vector<Rule> load_rules(const std::string& path) {
    const std::vector<std::uint8_t> data = load(path, std::size_t{16} << 20);
    auto rules = parse_rules(std::string(data.begin(), data.end()));
    if (!rules) throw std::runtime_error(path + ":" + std::to_string(rules.error().line) + ": " + rules.error().message);
    if (rules->empty()) throw std::runtime_error(path + ": no rules in there");
    return *std::move(rules);
}

int rules(Words words) {
    if (words.size() != 1) throw UsageError("rules needs one file");
    for (const Rule& rule : load_rules(words[0])) {
        std::println("{:<20} {:>2} strings, {:>2} parts  {}", rule.name, rule.strings.size(), rule.condition.size(), printable(rule.about));
    }
    return 0;
}

struct Command {
    std::string_view name;
    int (*run)(Words);
};

constexpr Command commands[] = {
    {"find", find},
    {"rules", rules},
};

int run(Words words) {
    if (words.empty()) throw UsageError("what should I do?");
    if (words[0] == "--help") {
        std::print("{}", help);
        return 0;
    }
    for (const Command& command : commands) {
        if (command.name == words[0]) return command.run(words.subspan(1));
    }
    throw UsageError("unknown command " + words[0]);
}

}  // namespace

int main(int argc, char** argv) {
    try {
        const std::vector<std::string> words(argv + std::min(argc, 1), argv + argc);
        const int code = run(words);
        if (std::fflush(stdout) != 0) throw std::system_error(errno, std::generic_category(), "can't write the result");
        return code;
    } catch (const UsageError& problem) {
        std::print(stderr, "cindersift: {}\n{}", problem.what(), help);
    } catch (const std::exception& problem) {
        std::println(stderr, "cindersift: {}", problem.what());
    }
    return 2;
}
```
:::

:::solution rules/demo.rules
```text
// demo.rules - things that don't belong on a normal computer or in a normal folder

rule antivirus_test {
    meta:
        about = "the harmless file with which virus scanners are tested"
    strings:
        $text = "EICAR-STANDARD-ANTIVIRUS-TEST-FILE"
    condition:
        $text
}

rule disguised_program {
    meta:
        about = "a program that begins like a picture"
    strings:
        $jpeg = { FF D8 FF E? }
        $dos = "This program cannot be run in DOS mode"
        $linux = { 7F 45 4C 46 0? 01 01 }
    condition:
        $jpeg at 0 and ($dos or $linux)
}

rule private_key {
    meta:
        about = "a private key that isn't where it should be"
    strings:
        $begin = "-----BEGIN "
        $end = " PRIVATE KEY-----"
    condition:
        all of them and filesize < 64KB
}

rule web_shell {
    meta:
        about = "a web page that runs commands for whoever asks"
    strings:
        $php = "<?php" nocase
        $run1 = "shell_exec(" nocase
        $run2 = "passthru(" nocase
        $ask1 = "$_GET["
        $ask2 = "$_POST["
        $ask3 = "$_REQUEST["
    condition:
        $php and ($run1 or $run2) and ($ask1 or $ask2 or $ask3)
}
```
:::

:::solution tests/test_core.cpp
```cpp
// test_core.cpp
#include <algorithm>
#include <random>
#include <stdexcept>
#include <string>
#include <vector>

#include "core/bytes.hpp"
#include "core/matcher.hpp"
#include "core/parse.hpp"
#include "tests/check.hpp"
#include "tests/slow.hpp"

namespace {

Hits find(const std::vector<std::string>& words, std::string_view text) {
    Hits hits;
    Matcher(words).scan(bytes_of(text), [&](std::uint32_t word, std::size_t end) { hits.insert({word, end}); });
    return hits;
}

void test_matcher() {
    check(find({"HE", "SHE", "HIS", "HERS"}, "USHERS") == Hits{{1, 4}, {0, 4}, {3, 6}});
    check(find({"AA"}, "AAAA") == Hits{{0, 2}, {0, 3}, {0, 4}});
    check(find({"SAME", "SAME"}, "SAME") == Hits{{0, 4}, {1, 4}});
    check(find({"X"}, "").empty() && find({}, "anything").empty());
    check(find({std::string("A\0B", 3), "\xff\xfe"}, std::string_view("..A\0B\xff\xfe", 7)) == Hits{{0, 5}, {1, 7}});

    bool refused = false;
    try {
        find({"A", ""}, "A");
    } catch (const std::invalid_argument&) {
        refused = true;
    }
    check(refused);

    // Many small texts with few letters, so that words overlap in every possible way
    std::mt19937 random(1);
    const auto word = [&](std::size_t longest) {
        std::string text;
        for (std::size_t n = random() % longest + 1; n > 0; n--) text += static_cast<char>('A' + random() % 3);
        return text;
    };
    for (int round = 0; round < 3000; round++) {
        std::vector<std::string> words;
        for (std::size_t n = random() % 8 + 1; n > 0; n--) words.push_back(word(5));
        const std::string text = word(60);
        check(find(words, text) == slow_find(words, text));
    }
}

std::string rule(const std::string& strings, const std::string& condition) {
    return "rule r {\n strings:\n" + strings + "\n condition:\n" + condition + "\n}\n";
}

const std::string two = "$a = \"alpha\" $b = \"beta\" nocase";

void test_patterns() {
    check(text_pattern("aB1", false) == Pattern{{'a', 0xff}, {'B', 0xff}, {'1', 0xff}});
    check(text_pattern("aB1", true) == Pattern{{'A', 0xdf}, {'B', 0xdf}, {'1', 0xff}});
    const Pattern pattern = {{1, 0xff}, {0, 0}, {'a', 0xff}, {'B', 0xdf}, {'3', 0xff}, {0x10, 0xf0}, {7, 0xff}};
    check(core_of(pattern).start == 2 && core_of(pattern).word == "aB3");
    check(core_of({}).word.empty());
}

void test_parse() {
    const auto good = parse_rules("// two rules\n" + rule("$x = { 4D 5a ?? 0? 4? 01 02 03 } $y = \"q\\\"\\x41\\n\"", "$x at 0x10 or #y >= 3") +
                                  "rule empty { meta: about = \"big\" condition: filesize > 2MB }");
    check(good.has_value() && good->size() == 2);
    if (good) {
        const Rule& first = good->front();
        check(first.strings[0].pattern == Pattern{{0x4d, 0xff}, {0x5a, 0xff}, {0, 0}, {0, 0xf0}, {0x40, 0xf0}, {1, 0xff}, {2, 0xff}, {3, 0xff}});
        check(first.strings[1].pattern == text_pattern("q\"A\n", false));
        check(first.condition.size() == 3 && std::get<FoundAt>(first.condition[0]).place == 16);
        check(std::get<Fixed>(std::get<Compare>(good->back().condition[0]).right).value == 2 * 1024 * 1024);
        check(good->back().about == "big");
    }

    struct Bad { std::string text; int line; std::string_view message; };
    const std::string deep(5000, '(');
    std::string nots;
    for (int i = 0; i < 5000; i++) nots += "not ";
    const std::vector<Bad> bad = {
        {"rule", 1, "the name"},
        {"rule r {\n\n condition: }", 3, "true or false"},
        {rule("$a = \"abc", "$a"), 3, "no \""},
        {rule("$a = \"ab\"", "$a"), 3, "3 bytes in a row"},
        {rule("$a = { 41 ?? 42 43 }", "$a"), 3, "3 bytes in a row"},
        {rule("$a = { 41 4 42 }", "$a"), 3, "half a byte"},
        {rule("$a = { 41 zz }", "$a"), 3, "only 0-9"},
        {rule("$a = { 41 42 43", "$a"), 3, "only 0-9"},
        {"rule r { strings: $a = { 41 42 43", 1, "no }"},
        {rule("$a = \"" + std::string(129, 'x') + "\"", "$a"), 3, "longer than"},
        {rule("$a = \"abc\" $a = \"def\"", "$a"), 3, "two strings called $a"},
        {rule("$a = \"a\\qb\"", "$a"), 3, "may follow"},
        {rule(two, "$c"), 5, "no string $c"},
        {rule(two, "$a and"), 6, "true or false"},
        {rule(two, "3 of them"), 5, "has 2 strings"},
        {rule(two, "0 of them"), 5, "has 2 strings"},
        {rule(two, "filesize < 99999999999999999999"), 5, "too big"},
        {rule(two, "filesize < 99999999999999999MB"), 5, "too big"},
        {rule(two, "filesize < 12abc"), 5, "not a number"},
        {rule(two, deep), 5, "nested"},
        {rule(two, nots + "$a"), 5, "nested"},
        {rule(two, "$a") + rule(two, "$a"), 7, "two rules called r"},
        {"rule r { condition: filesize < 1 } \x1b", 1, "\\x1b"},
    };
    for (const Bad& one : bad) {
        const auto result = parse_rules(one.text);
        const std::string got = result ? "a rule" : std::to_string(result.error().line) + ": " + result.error().message;
        if (!check(got.starts_with(std::to_string(one.line) + ": ") && got.contains(one.message))) {
            std::println(stderr, "expected {}: {}, got {}", one.line, one.message, got);
        }
    }

    // Cut off at every place: a mistake or a rule, never a crash
    const std::string whole = rule("$x = { 4D 5A 90 ?? } $y = \"abc\" nocase", "not ($x at 0 and #y > 2) or 2 of them");
    for (std::size_t n = 1; n < whole.size() - 2; n++) check(!parse_rules(whole.substr(0, n)));
    check(parse_rules(whole).has_value());
}

}  // namespace

int main() {
    test_matcher();
    test_patterns();
    test_parse();
    return result();
}
```
:::

## Self-check

> [!CHECK]
> - Where does recursion hide in a program that has only loops?
> - What does a `std::variant` prevent that a struct with four fields allows?
> - Why does the parser throw inside, and return a `std::expected` at the border?
> - What's the core of a pattern?

## Checkpoint

cindersift reads rules, and tells you the line when something is wrong. In F1.3 it finds out whether they're true.
