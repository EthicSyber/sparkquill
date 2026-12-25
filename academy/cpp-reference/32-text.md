---
title: Text
group: Standard library
summary: string and string_view, formatting and parsing numbers, searching and splitting, Unicode, regular expressions, and cleaning text before you show it.
---
## string and string_view

| Type | Owns the text | Use it for |
|---|---|---|
| `std::string` | yes | keeping text |
| `std::string_view` | no | looking at text: parameters, parts of a string |

```cpp
#include <print>
#include <string>
#include <string_view>

int main() {
    std::string s = "key = value";
    const std::string_view v = s;
    const auto at = v.find('=');
    if (at != std::string_view::npos) std::println("[{}] [{}]", v.substr(0, at), v.substr(at + 1));
    std::println("{} {} {}", s.starts_with("key"), s.ends_with(";"), s.contains("val"));
    s.replace(0, 3, "name");
    s += '!';
    std::println("{} ({} bytes)", s, s.size());
    std::println("{}", std::string(10, '-'));
}
```

```text
[key ] [ value]
true false true
name = value! (13 bytes)
----------
```

`find` returns `npos` when there's nothing, which is the largest number there is. Always compare before you calculate with it.

> [!PITFALL]
> A `string_view` doesn't have to end with a zero byte. Don't pass `v.data()` to a C function that expects one. Make a `std::string` first and use `c_str()`.

## Format

```cpp
#include <format>
#include <print>
#include <string>

int main() {
    std::println("[{:>8}] [{:<8}] [{:^8}]", "right", "left", "mid");
    std::println("{:.2f} {:08.3f} {:+d}", 3.14159, 3.14159, 5);
    std::println("{:x} {:#x} {:08b} {:o}", 255, 255, 5, 8);
    std::println("{0} {1} {0}", "a", "b");
    std::println("{:*^{}}", "wide", 12);
    const std::string s = std::format("{}-{:03}", "id", 7);
    std::println("{} {{}}", s);
}
```

```text
[   right] [left    ] [  mid   ]
3.14 0003.142 +5
ff 0xff 00000101 10
a b a
****wide****
id-007 {}
```

The compiler checks that the format fits the values. Text from a user is always a **value**, `println("{}", text)`, and never the format itself.

## Numbers from text

```cpp
#include <charconv>
#include <optional>
#include <print>
#include <string_view>

template <typename T>
std::optional<T> to(std::string_view text) {
    T value{};
    const auto [end, error] = std::from_chars(text.data(), text.data() + text.size(), value);
    if (error != std::errc() || end != text.data() + text.size()) return std::nullopt;
    return value;
}

int main() {
    std::println("{}", to<int>("42").value_or(-1));
    std::println("{}", to<int>("42abc").value_or(-1));
    std::println("{}", to<int>(" 42").value_or(-1));
    std::println("{}", to<unsigned char>("300").has_value());
}
```

```text
42
-1
-1
false
```

`from_chars` doesn't throw, ignores the language settings of the computer, and tells you where it stopped. Check that this is the end. `std::stoi` accepts `42abc` and gives you 42. Clang's library learned `from_chars` for `double` only in version 20.

## Read lines

```cpp
std::string line;
while (std::getline(input, line)) {
    if (line.ends_with('\r')) line.pop_back();     // files from Windows
}
```

`std::getline` reads a line of any length. If strangers send it, set a limit.

## Letters aren't bytes

`size()` counts **bytes**. In UTF-8, é has 2 of them and 🔥 has 4. Cutting in the middle leaves half a letter. The library has no full support for Unicode, so for upper and lower case, sorting or counting letters in other languages, use a library such as ICU.

`std::isalpha`, `std::tolower` and their family want an `unsigned char`: `std::tolower(static_cast<unsigned char>(c))`. A negative `char` is undefined behavior.

## Regular expressions

```cpp
#include <print>
#include <regex>
#include <string>

int main() {
    const std::regex date(R"((\d{4})-(\d{2})-(\d{2}))");
    const std::string text = "from 2026-12-25 on";
    if (std::smatch m; std::regex_search(text, m, date)) std::println("{} {}", m[1].str(), m[3].str());
    std::println("{}", std::regex_match(text, date));
}
```

```text
2026 25
false
```

`std::regex` is slow, and a long line can use up the whole stack. Limit the length, and never build the expression from a user's text. For simple jobs, `find` and `split` are clearer.

## Clean text for where it goes

| It goes to | Then |
|---|---|
| a terminal or a log | replace control characters, so nobody can fake lines or send commands |
| a web page | escape `& < > " '` |
| a database | parameters of the query, never joined text |
| another program | a list of arguments, never one line for the shell |
| a file name | allow only the characters you know |
