---
title: "How to: write a command-line tool"
group: How to
summary: A complete small tool with options, input from a file or a pipe, errors on the right channel, useful exit codes and an answer to a closed pipe.
---
## What a good tool does

- Reads files or standard input, so it works in a pipe.
- Writes results to **standard output** and messages to **standard error**.
- Returns 0 when it worked, 1 for "no" or "not found", and 2 for wrong use or an error.
- Explains itself with `--help`.
- Refuses what it doesn't understand.

## The whole tool

`countline` counts the lines that contain a text:

```cpp
// countline.cpp
#include <charconv>
#include <exception>
#include <fstream>
#include <iostream>
#include <optional>
#include <print>
#include <span>
#include <stdexcept>
#include <string>
#include <string_view>

namespace {

constexpr std::string_view help = "usage: countline [--at-least N] TEXT [FILE]\n"
                                  "Counts the lines that contain TEXT. Without FILE it reads standard input.\n";

struct Options {
    std::string text;
    std::optional<std::string> file;
    long long at_least = 1;
    bool help = false;
};

struct UsageError : std::runtime_error {
    using std::runtime_error::runtime_error;
};

Options read_options(std::span<char*> arguments) {
    Options options;
    bool only_names = false;                         // after --
    int names = 0;
    for (std::size_t i = 0; i < arguments.size(); i++) {
        const std::string_view word = arguments[i];
        if (!only_names && word == "--") {
            only_names = true;
        } else if (!only_names && word == "--help") {
            options.help = true;
            return options;
        } else if (!only_names && word == "--at-least") {
            if (++i == arguments.size()) throw UsageError("--at-least needs a number");
            const std::string_view value = arguments[i];
            const auto [end, error] = std::from_chars(value.data(), value.data() + value.size(), options.at_least);
            if (error != std::errc() || end != value.data() + value.size() || options.at_least < 0) {
                throw UsageError("--at-least needs a number");
            }
        } else if (!only_names && word.size() > 1 && word.starts_with('-')) {
            throw UsageError("unknown option " + std::string(word));
        } else if (names++ == 0) {
            options.text = word;
        } else if (names == 2) {
            options.file = word;
        } else {
            throw UsageError("too many arguments");
        }
    }
    if (options.text.empty()) throw UsageError("TEXT is missing");
    return options;
}

long long count(std::istream& input, std::string_view text) {
    long long found = 0;
    for (std::string line; std::getline(input, line);) {
        if (line.contains(text)) found++;
    }
    if (input.bad()) throw std::runtime_error("reading failed");
    return found;
}

}  // namespace

int main(int argc, char** argv) {
    try {
        const Options options = read_options(std::span(argv, static_cast<std::size_t>(argc)).subspan(argc > 0 ? 1 : 0));
        if (options.help) {
            std::print("{}", help);
            return 0;
        }
        std::ifstream file;
        if (options.file) {
            file.open(*options.file);
            if (!file) throw std::runtime_error("can't open " + *options.file);
        }
        const long long found = count(options.file ? file : std::cin, options.text);
        std::cout << found << '\n' << std::flush;
        if (!std::cout) throw std::runtime_error("writing failed");
        return found >= options.at_least ? 0 : 1;
    } catch (const UsageError& problem) {
        std::print(stderr, "countline: {}\n{}", problem.what(), help);
    } catch (const std::exception& problem) {
        std::println(stderr, "countline: {}", problem.what());
    }
    return 2;
}
```

```text
$ printf 'start\nerror: disk\nok\nerror: net\n' > app.log
$ ./countline error app.log
2
$ ./countline --at-least 3 error < app.log; echo $?
2
1
$ ./countline --at-lest 3 error app.log; echo $?
countline: unknown option --at-lest
usage: countline [--at-least N] TEXT [FILE]
Counts the lines that contain TEXT. Without FILE it reads standard input.
2
$ ./countline error app.log > /dev/full; echo $?
countline: writing failed
2
```

## Why it's built this way

- **`read_options` and `count` don't print and don't end the program.** They return or throw, so a test can call them.
- **An unknown option is an error.** If `--at-lest 5` were quietly ignored, the tool would answer another question than the one you asked.
- **`--` ends the options.** So you can also search for a text that starts with `-`.
- **It checks whether writing worked.** On a full disk, a tool that doesn't look reports success and leaves half a file.
- **`--at-least` makes it useful in scripts**: `if countline --at-least 3 error app.log; then ...`.

For a tool with many options, take a library such as [CLI11](https://github.com/CLIUtils/CLI11).

## Take care with text from files

`countline` prints only a number. If your tool prints lines from a file, replace control characters first, as in [text](/cpp-reference/text). Somebody else may have written that file.
