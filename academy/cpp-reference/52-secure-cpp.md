---
title: Secure C++
group: Tools and safety
summary: The kinds of holes found in C++ programs, with the code that closes each one, how to run other programs and open files safely, and a checklist for a review.
---
Most of the serious holes in browsers, phones and operating systems are memory mistakes. Modern C++ can prevent nearly all of them, but it doesn't force you to. This page is the list to go through.

| Hole | CWE | What closes it |
|---|---|---|
| writing or reading outside | CWE-787, CWE-125 | `for (const auto& x : v)`, `at()`, `span` with a check, library checks on |
| use after free | CWE-416 | owners, values, no stored views |
| giving back twice | CWE-415 | `unique_ptr`, the rule of zero |
| overflow in a calculation | CWE-190 | limits first, then calculate |
| a value nobody set | CWE-457 | a value in every declaration |
| data race | CWE-362 | don't share, or lock |
| check, then use | CWE-367 | one step that does both |
| commands from a user's text | CWE-78 | no shell |
| paths that lead out | CWE-22 | allow a list of names |
| too much of everything | CWE-400, CWE-770 | an upper limit for each input, list and wait |
| secrets that can be guessed | CWE-338 | random numbers from the system |
| secrets in logs and errors | CWE-532 | leave them out |

## Sizes from outside

```cpp
#include <cstddef>
#include <optional>
#include <print>
#include <span>
#include <vector>

std::optional<std::span<const std::byte>> part(std::span<const std::byte> data, std::size_t start, std::size_t count) {
    if (start > data.size() || count > data.size() - start) return std::nullopt;     // nothing is added
    return data.subspan(start, count);
}

int main() {
    const std::vector<std::byte> data(100);
    std::println("{}", part(data, 90, 10).has_value());
    std::println("{}", part(data, 90, 11).has_value());
    std::println("{}", part(data, 90, static_cast<std::size_t>(-1)).has_value());
}
```

```text
true
false
false
```

`if (start + count > data.size())` looks the same and lets the third call through, because the sum wraps around.

Don't get memory for an announced size, either. Read what really arrives, up to a limit.

## Files with names from outside

A name such as `../../etc/passwd` leads out of your folder, and so does one that starts with `/`. The safest way is not to use the name at all: save the file under a number, and keep the name in a list. If you need the name, allow only what you know:

```cpp
#include <algorithm>
#include <print>
#include <string_view>

bool good_name(std::string_view name) {
    if (name.empty() || name.size() > 64 || name.front() == '.') return false;
    return std::ranges::all_of(name, [](char c) {
        return (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '.' || c == '_' || c == '-';
    });
}

int main() {
    for (const std::string_view name : {"report-2026.pdf", "../secret", "/etc/passwd", "a b"}) {
        std::println("{} {}", name, good_name(name));
    }
}
```

```text
report-2026.pdf true
../secret false
/etc/passwd false
a b false
```

Also:

- Create temporary files with `mkstemp`, never under a name that can be guessed.
- In folders that others can write to, open with `O_NOFOLLOW`, so that nobody can put a link there.
- Give secrets the mode `0600` when you **create** the file, not afterwards.

## Other programs

`std::system("convert " + name)` hands the name to a shell, and a name such as `x; rm -rf ~` becomes a second command. Start the program directly, with a list of arguments:

```cpp
#include <print>
#include <spawn.h>
#include <string>
#include <sys/wait.h>
#include <vector>

extern char** environ;

int run(std::vector<std::string> words) {
    if (words.empty()) return -1;
    std::vector<char*> arguments;
    for (std::string& word : words) arguments.push_back(word.data());
    arguments.push_back(nullptr);
    pid_t child = 0;
    if (posix_spawn(&child, arguments[0], nullptr, nullptr, arguments.data(), environ) != 0) return -1;
    int status = 0;
    if (waitpid(child, &status, 0) != child) return -1;
    return WIFEXITED(status) ? WEXITSTATUS(status) : -1;
}

int main() {
    std::println("{}", run({"/bin/test", "x; exit 7", "=", "x; exit 7"}));
}
```

```text
0
```

(For Linux and macOS.) Give the full path of the program. If a name from a user may start with `-`, put `--` in front of it, so that it isn't taken for an option.

## Secrets

- Compare tokens in a way that always takes the same time, with a function from a crypto library such as `sodium_memcmp`. `==` stops at the first difference, and the time gives away how much was right.
- Passwords are stored with Argon2id from a library, never with a plain hash.
- Don't build your own encryption.
- Keep secrets out of exceptions, logs and command lines. Other users of the computer can see command lines.
- Overwriting a secret with zeros can be removed by the compiler, since nobody reads the memory again. Use `explicit_bzero` or `sodium_memzero`.

## Output

Text from strangers goes to a terminal, a web page or a database. Clean it for **that** place, right before it goes there. See [text](/cpp-reference/text).

## Before a release

1. Warnings on, and none left.
2. Tests pass with AddressSanitizer and UBSan, and with ThreadSanitizer if there are threads.
3. Every function that reads something from outside has been fuzzed.
4. The release has the checks of the library, `_FORTIFY_SOURCE` and the stack protector. You've **looked at the finished program** to make sure, as in [Ship it](/tracks/cpp-foundations/cx11-ship-it).
5. Every library has a fixed version and a checksum, and you'd hear about a hole in it.

## Read code like an attacker

Search a project for these words first:

| Look for | Ask |
|---|---|
| `memcpy`, `strcpy`, `sprintf`, `data()` | who says how long it is? |
| `reinterpret_cast`, `const_cast`, `(char*)` | is this memory really what the code thinks? |
| `new`, `delete`, `release()`, `get()` | who owns it, on every way out? |
| `+`, `*` and `<<` with sizes | can it overflow? |
| `string_view` or `&` as a member | what if the original ends first? |
| `system`, `popen` | where does the text come from? |
| `catch (...)` with nothing in it | which error is hidden here? |
| `// can't happen` | can it? |

Every one of these can be fine. But this is where the holes are, if there are any.
