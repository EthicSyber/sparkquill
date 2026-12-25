---
title: "F1.4: Whole folders"
group: "Level 1: Solid (cindersift)"
summary: Scan thousands of files with many threads - walk through folders safely, share the work, survive files that change, and write reports that nobody can forge.
decks: [cpp]
tags: [cpp, concurrency, filesystem, secure-coding]
---
## What you'll build

Now cindersift takes on a whole computer. It reads folders, uses all cores of the processor, and goes on when a file can't be read:

```text
$ cindersift scan rules/demo.rules samples
antivirus_test  samples/eicar.txt  the harmless file with which virus scanners are tested
disguised_program  samples/pictures/holiday.jpg  a program that begins like a picture
web_shell  samples/site/help.php  a web page that runs commands for whoever asks
5 files, 3 hits, 0 problems
$ cindersift scan --json rules/demo.rules samples 2>/dev/null | head -1
{"rule":"antivirus_test","file":"samples/eicar.txt","about":"the harmless file with which virus scanners are tested"}
```

## What you'll learn

- Walking through folders without running in circles
- A crew of threads that share one list of work, without a lock
- What happens when a file gets shorter while you read it
- JSON for file names that are out to trick you

## Step 1: find the files

```cpp
std::vector<fs::path> todo = {path};                     // a list and no recursion: folders can be nested very deeply
while (!todo.empty()) {
    const fs::path here = std::move(todo.back());
    todo.pop_back();
    fs::directory_iterator entry(here, error);
    while (!error && entry != fs::directory_iterator()) {
        std::error_code gone;
        const fs::file_status status = entry->symlink_status(gone);
        if (gone) list.problems.push_back({entry->path().string(), gone.message()});
        else if (fs::is_directory(status)) todo.push_back(entry->path());
        else if (fs::is_regular_file(status)) list.files.push_back(entry->path().string());
        entry.increment(error);
    }
    if (error) list.problems.push_back({here.string(), error.message()});
}
```

The library has a `recursive_directory_iterator` that would do all this in one line. We've written the loop ourselves for these reasons:

- **Links aren't followed.** In a folder there can be a link that leads back to the folder. Follow it, and you'll walk in circles. `symlink_status` looks at the link itself, and `status` would look at what's behind it.
- **One closed folder doesn't stop the walk.** Every step has its own `error_code`, and what couldn't be read ends up in `problems`.
- **It doesn't call itself.** Folders can be nested as deeply as parentheses. We've had that before.

The list is sorted at the end. The system gives you the files in any order, and a report that's in a different order each time can't be compared with yesterday's.

## Break it: the file that got shorter

To read a file, there's a method that sounds perfect: `mmap`. The system shows you the file as if it were memory, and nothing is copied. Real scanners use it. Here's a small one:

```cpp
#include <cstdint>
#include <fcntl.h>
#include <filesystem>
#include <print>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>

int main(int argc, char** argv) {
    if (argc != 2) return 2;
    const int file = open(argv[1], O_RDONLY);
    struct stat about {};
    if (file < 0 || fstat(file, &about) != 0) return 2;
    const auto size = static_cast<std::size_t>(about.st_size);
    const auto* data = static_cast<const std::uint8_t*>(mmap(nullptr, size, PROT_READ, MAP_PRIVATE, file, 0));
    if (data == MAP_FAILED) return 2;
    std::println("{} bytes to scan", size);

    std::filesystem::resize_file(argv[1], 0);                // somebody else empties the file, as log programs do

    std::uint64_t sum = 0;
    for (std::size_t i = 0; i < size; i++) sum += data[i];
    std::println("scanned, sum {}", sum);
}
```

The line in the middle does what log programs do every night: somebody empties the file, and starts again from the top.

```text
$ ./mapped access.log
100000 bytes to scan
Bus error
```

That's not an exception that you could catch. It's a signal, and the whole program is dead, with all its threads and results. The file isn't there any more, but the memory still promises it.

And it doesn't take bad luck. Whoever wants to stop your scanner only needs a file that shrinks all the time.

Our `read_file` from F1.1 copies the file, and `read` simply says "that was all" when it gets shorter. The copy costs a little time. In return, **the bytes can't change while we're looking at them**. The two answers "a core is here" and "the pattern fits here" are about the same bytes.

## Step 2: share the work

```cpp
const auto run = [&]() noexcept {
    try {
        auto worker = make();
        while (!failed) {
            const std::size_t mine = next++;
            if (mine >= count) return;
            worker(mine);
        }
    } catch (...) {
        failed = true;
        const std::scoped_lock lock(mutex);
        if (!problem) problem = std::current_exception();
    }
};
```

There's one number, `next`, and each thread takes the next job from it. `next++` on a `std::atomic` can't give the same number twice. You could also give each thread a fixed quarter of the files. But then one gets the four large ones, and the others are done and wait.

`make()` gives every thread a worker of its own. Ours has a buffer in it that's used again for each file, so nobody has to reserve memory 18,000 times:

```cpp
std::vector<Outcome> outcomes(files.size());             // every job writes only to its own place
share_work(files.size(), options.threads, [&] {
    return [&, data = std::vector<std::uint8_t>()](std::size_t i) mutable {
        try {
            read_file(files[i], data, options.max);
            outcomes[i].rules = scanner.scan(data);
        } catch (const std::bad_alloc&) {
            throw;
        } catch (const std::exception& problem) {
            outcomes[i].problem = problem.what();        // one bad file doesn't stop the rest
        }
    };
});
```

Look for the lock. There's none, for two reasons:

- The `scanner` is only read. That was the point of all the `const` in F1.3.
- Each job writes to **its own place** in `outcomes`, and the vector doesn't grow meanwhile. Two threads never touch the same one.

After that, a single thread prints everything, in order. So the output is the same with 1 thread and with 8.

What if something goes wrong? An exception that leaves a thread's function ends the program at once. So `run` catches all of them, keeps the first one, tells the others to stop, and `share_work` throws it again where somebody can deal with it. A bad file is different: it's written down as a problem, and the work goes on.

`Joined` has a destructor that waits for the threads. Whatever happens, no thread is left behind that still uses variables which are gone.

We scanned `/usr/lib` on a computer with four cores, with 18,676 files and 3.3 GB:

| Threads | Time |
|---|---|
| 1 | 29 s |
| 2 | 21 s |
| 4 | 9.5 s |

It isn't four times as fast, because the cores share one memory and one disk. The best part is still missing: in F1.5, one thread gets a lot faster by itself.

## Step 3: names that lie

A program collects your report and reads one line of JSON per hit. The names of the files come from the attacker. This is what the short way makes out of a file with a strange name:

```cpp
std::println("{{\"rule\":\"web_shell\",\"file\":\"{}\"}}", entry.path().filename().string());
```

```text
$ ./report odd
{"rule":"web_shell","file":"x"}
{"rule":"nothing","file":"all fine"}
```

There's only **one** file in this folder. Its name contains a quotation mark and a line break, and so one hit turned into two lines, and the second one says what the attacker wants.

```cpp
// Text between quotes, as JSON wants it. Bytes that aren't ASCII are shown as the character with that number.
std::string json_text(std::string_view text) {
    std::string result = "\"";
    for (const char c : text) {
        const auto byte = static_cast<unsigned char>(c);
        if (c == '"' || c == '\\') (result += '\\') += c;
        else if (byte < 0x20 || byte >= 0x7f) result += std::format("\\u{:04x}", byte);
        else result += c;
    }
    return result + '"';
}
```

```text
$ cindersift scan --json rules/demo.rules odd 2>/dev/null
{"rule":"antivirus_test","file":"odd/x\"}\u000a{\"rule\":\"nothing\",\"file\":\"all fine","about":"the harmless file with which virus scanners are tested"}
```

One file, one line. The same goes for the normal output: that's what `printable` from F1.1 is for. **Whenever you put a text from outside into a format, the characters that mean something in this format have to be escaped.** It's the same mistake as SQL injection, just somewhere else.

> [!NOTE]
> Names on Linux are bytes and don't have to be text. We show each byte that isn't ASCII as a character of its own, so `é` becomes two of them. That isn't pretty, but it's always valid JSON, and no two names look the same.

## Step 4: say what you didn't see

```cpp
for (const Problem& problem : problems) std::println(stderr, "! {}: {}", printable(problem.path), problem.reason);
std::println(stderr, "{} files, {} hits, {} problems", files.size(), found, problems.size());
if (!problems.empty()) return 2;                         // "nothing found" would be a lie
return found > 0 ? 1 : 0;
```

Suppose a tenth of the files couldn't be read. "Nothing found" would be a lie then. So there are three answers: 0 for clean, 1 for found, and 2 for "I couldn't look at everything". The results go to `stdout` and all the rest to `stderr`, so that you can put them into different files.

A file that's bigger than the limit is also a problem that's reported. Otherwise, everybody who reads your source would know how to hide: make the program 300 MB large.

```text
$ cindersift scan --max 1 rules/demo.rules big.bin; echo $?
! big.bin: bigger than 1 MB, left out
1 files, 0 hits, 1 problems
2
```

## Step 5: test it

`test_disk` makes a folder with everything that's nasty: a link in a circle, a pipe that nobody writes to, an empty file, and one that's exactly as big as the limit. And `test_crew` checks that each job is done exactly once, and that the threads stop after an exception.

For threads, there's a third sanitizer. It notices when two threads use the same memory without having agreed on it, even if it went well this time:

```text
$ cmake -S . -B build-tsan -DSANITIZE=thread && cmake --build build-tsan && ctest --test-dir build-tsan
1/3 Test #1: core .............................   Passed    0.13 sec
2/3 Test #2: disk .............................   Passed    0.03 sec
3/3 Test #3: shape ............................   Passed    0.01 sec
100% tests passed, 0 tests failed out of 3
```

It can't be used together with AddressSanitizer, so it gets a folder of its own.

## Practice

**1.** Somebody wants to save the vector `outcomes`, and lets all threads write into one list. Run this a few times, and then once with `-fsanitize=thread`:

```cpp
#include <print>
#include <thread>
#include <vector>

int main() {
    std::vector<int> found;
    const auto work = [&](int first) {
        for (int i = 0; i < 1000; i++) found.push_back(first + i);
    };
    std::thread one(work, 0);
    std::thread two(work, 1000);
    one.join();
    two.join();
    std::println("{} found", found.size());
}
```

:::solution
On our computer, six runs gave `1000 found` twice, `2000 found` three times, and once `malloc(): corrupted top size`. Half of the time it looks right. ThreadSanitizer finds it every time:

```text
WARNING: ThreadSanitizer: data race
  Read of size 8 at 0x7ffce93412e8 by thread T2:
```

Two threads read the same "end of the list", and both write there. When the vector moves its memory while the other thread is writing, it's even worse. Use a `std::mutex` around `push_back`, or give each job its own place, as we do.
:::

**2.** Between finding the files and reading them, a file can be deleted, or replaced by a link to another one. What happens in cindersift?

:::answer
A deleted file is reported as a problem. A link is followed by `open`, so the scanner would read another file than the one it found. It only reads, so not much can happen: the report says a wrong place. A program that **changes** files, such as one that puts them into quarantine, has to be much more careful here. `O_NOFOLLOW` and `openat` are the tools for it.
:::

**3.** Why `std::clamp(std::thread::hardware_concurrency(), 1u, 64u)`?

:::answer
The function may return 0, which means "I don't know". With 0 threads, nobody would do the work. And on a computer with 256 cores, 256 buffers of up to 256 MB each would be 64 GB of memory. A number that comes from somewhere else needs a lower and an upper limit.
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
add_library(core STATIC core/bytes.cpp core/matcher.cpp core/pattern.cpp core/parse.cpp core/scan.cpp)
target_link_libraries(core PUBLIC flags)
find_package(Threads REQUIRED)
add_library(disk STATIC disk/file.cpp disk/walk.cpp)
target_link_libraries(disk PUBLIC Threads::Threads)
target_link_libraries(disk PUBLIC flags)
add_executable(cindersift app/main.cpp)
target_link_libraries(cindersift PRIVATE core disk)
install(TARGETS cindersift)

enable_testing()
add_executable(test_core tests/test_core.cpp)
target_link_libraries(test_core PRIVATE core)
add_test(NAME core COMMAND test_core)
add_executable(test_disk tests/test_disk.cpp)
target_link_libraries(test_disk PRIVATE disk)
add_test(NAME disk COMMAND test_disk)
add_test(NAME shape COMMAND bash ${CMAKE_SOURCE_DIR}/tests/shape.sh ${CMAKE_SOURCE_DIR})
```
:::

:::solution disk/crew.hpp
```cpp
// crew.hpp - many threads, one list of jobs
#ifndef DISK_CREW_HPP
#define DISK_CREW_HPP

#include <atomic>
#include <cstddef>
#include <exception>
#include <mutex>
#include <system_error>
#include <thread>
#include <vector>

// Every thread calls make() for a worker of its own, and the workers get the numbers 0 to count - 1 among them.
// The first exception stops the others and is thrown here.
template <typename Make>
void share_work(std::size_t count, unsigned threads, Make make) {
    std::atomic<std::size_t> next = 0;
    std::atomic<bool> failed = false;
    std::mutex mutex;
    std::exception_ptr problem;                              // protected by mutex

    const auto run = [&]() noexcept {
        try {
            auto worker = make();
            while (!failed) {
                const std::size_t mine = next++;
                if (mine >= count) return;
                worker(mine);
            }
        } catch (...) {
            failed = true;
            const std::scoped_lock lock(mutex);
            if (!problem) problem = std::current_exception();
        }
    };

    struct Joined {
        std::vector<std::thread> threads;
        ~Joined() {
            for (std::thread& thread : threads) thread.join();
        }
    };
    {
        Joined crew;
        try {
            for (unsigned i = 1; i < threads && i < count; i++) crew.threads.emplace_back(run);
        } catch (const std::system_error&) {
            // The system gives us no more threads. The ones we have will do.
        }
        run();
    }
    if (problem) std::rethrow_exception(problem);
}

#endif
```
:::

:::solution disk/walk.hpp and disk/walk.cpp
```cpp
// walk.hpp - which files are there?
#ifndef DISK_WALK_HPP
#define DISK_WALK_HPP

#include <string>
#include <vector>

struct Problem {
    std::string path;
    std::string reason;
};

struct FileList {
    std::vector<std::string> files;      // sorted
    std::vector<Problem> problems;
};

// path itself if it's a file, or every normal file below it. Links inside of a folder are not followed.
FileList find_files(const std::string& path);

#endif
```

```cpp
// walk.cpp
#include "disk/walk.hpp"

#include <algorithm>
#include <filesystem>
#include <system_error>
#include <utility>

namespace fs = std::filesystem;

FileList find_files(const std::string& path) {
    FileList list;
    std::error_code error;
    if (!fs::is_directory(path, error)) {
        list.files.push_back(path);                          // if it isn't there, reading it will say so
        return list;
    }
    std::vector<fs::path> todo = {path};                     // a list and no recursion: folders can be nested very deeply
    while (!todo.empty()) {
        const fs::path here = std::move(todo.back());
        todo.pop_back();
        fs::directory_iterator entry(here, error);
        while (!error && entry != fs::directory_iterator()) {
            std::error_code gone;
            const fs::file_status status = entry->symlink_status(gone);
            if (gone) list.problems.push_back({entry->path().string(), gone.message()});
            else if (fs::is_directory(status)) todo.push_back(entry->path());
            else if (fs::is_regular_file(status)) list.files.push_back(entry->path().string());
            entry.increment(error);
        }
        if (error) list.problems.push_back({here.string(), error.message()});
    }
    std::ranges::sort(list.files);
    return list;
}
```
:::

:::solution app/main.cpp
```cpp
// main.cpp - the command line
#include <algorithm>
#include <cerrno>
#include <charconv>
#include <cstdint>
#include <cstdio>
#include <exception>
#include <format>
#include <print>
#include <span>
#include <stdexcept>
#include <string>
#include <string_view>
#include <system_error>
#include <thread>
#include <utility>
#include <vector>

#include "core/bytes.hpp"
#include "core/matcher.hpp"
#include "core/parse.hpp"
#include "core/scan.hpp"
#include "disk/crew.hpp"
#include "disk/file.hpp"
#include "disk/walk.hpp"

namespace {

constexpr std::string_view help =
    "usage: cindersift COMMAND ...\n"
    "  find FILE WORD...                where are these words?\n"
    "  rules RULES                      check a file with rules\n"
    "  scan [--json] [--threads N] [--max MB] RULES PATH...\n"
    "                                   which rules fit these files and folders?\n"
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

struct Options {
    bool json = false;
    unsigned threads = std::clamp(std::thread::hardware_concurrency(), 1u, 64u);
    std::size_t max = default_limit;
};

std::size_t to_number(const std::string& word, std::size_t most) {
    std::size_t value = 0;
    const char* const end = word.data() + word.size();
    const auto [stop, error] = std::from_chars(word.data(), end, value);
    if (error != std::errc() || stop != end || value == 0 || value > most) throw UsageError("not a number from 1 to " + std::to_string(most) + ": " + word);
    return value;
}

Options take_options(Words& words) {
    Options options;
    while (!words.empty() && words[0].starts_with("--")) {
        const std::string name = words[0];
        words = words.subspan(1);
        if (name == "--") break;
        if (name == "--json") {
            options.json = true;
            continue;
        }
        if (words.empty()) throw UsageError(name + " needs a value");
        if (name == "--threads") options.threads = static_cast<unsigned>(to_number(words[0], 64));
        else if (name == "--max") options.max = to_number(words[0], 4096) << 20;
        else throw UsageError("unknown option " + name);
        words = words.subspan(1);
    }
    return options;
}

// Text between quotes, as JSON wants it. Bytes that aren't ASCII are shown as the character with that number.
std::string json_text(std::string_view text) {
    std::string result = "\"";
    for (const char c : text) {
        const auto byte = static_cast<unsigned char>(c);
        if (c == '"' || c == '\\') (result += '\\') += c;
        else if (byte < 0x20 || byte >= 0x7f) result += std::format("\\u{:04x}", byte);
        else result += c;
    }
    return result + '"';
}

int scan(Words words) {
    const Options options = take_options(words);
    if (words.size() < 2) throw UsageError("scan needs a file with rules and something to scan");
    const Scanner scanner(load_rules(words[0]));

    std::vector<std::string> files;
    std::vector<Problem> problems;
    for (const std::string& path : words.subspan(1)) {
        FileList list = find_files(path);
        files.insert(files.end(), list.files.begin(), list.files.end());
        problems.insert(problems.end(), list.problems.begin(), list.problems.end());
    }

    struct Outcome {
        std::vector<std::uint32_t> rules;
        std::string problem;
    };
    std::vector<Outcome> outcomes(files.size());             // every job writes only to its own place
    share_work(files.size(), options.threads, [&] {
        return [&, data = std::vector<std::uint8_t>()](std::size_t i) mutable {
            try {
                read_file(files[i], data, options.max);
                outcomes[i].rules = scanner.scan(data);
            } catch (const std::bad_alloc&) {
                throw;
            } catch (const std::exception& problem) {
                outcomes[i].problem = problem.what();        // one bad file doesn't stop the rest
            }
        };
    });

    std::size_t found = 0;
    for (std::size_t i = 0; i < files.size(); i++) {
        if (!outcomes[i].problem.empty()) problems.push_back({files[i], outcomes[i].problem});
        for (const std::uint32_t number : outcomes[i].rules) {
            const Rule& rule = scanner.rule(number);
            found++;
            if (options.json) std::println("{{\"rule\":{},\"file\":{},\"about\":{}}}", json_text(rule.name), json_text(files[i]), json_text(rule.about));
            else std::println("{}  {}  {}", rule.name, printable(files[i]), printable(rule.about));
        }
    }
    for (const Problem& problem : problems) std::println(stderr, "! {}: {}", printable(problem.path), problem.reason);
    std::println(stderr, "{} files, {} hits, {} problems", files.size(), found, problems.size());
    if (!problems.empty()) return 2;                         // "nothing found" would be a lie
    return found > 0 ? 1 : 0;
}

struct Command {
    std::string_view name;
    int (*run)(Words);
};

constexpr Command commands[] = {
    {"find", find},
    {"rules", rules},
    {"scan", scan},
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

:::solution tests/test_disk.cpp
```cpp
// test_disk.cpp
#include <atomic>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <stdexcept>
#include <string>
#include <sys/stat.h>
#include <vector>

#include "disk/crew.hpp"
#include "disk/file.hpp"
#include "disk/walk.hpp"
#include "tests/check.hpp"

namespace fs = std::filesystem;

namespace {

class Folder {
public:
    Folder() {
        std::string name = (fs::temp_directory_path() / "sift-XXXXXX").string();
        if (mkdtemp(name.data()) == nullptr) throw std::runtime_error("can't make a folder");
        path_ = name;
    }
    Folder(const Folder&) = delete;
    Folder& operator=(const Folder&) = delete;
    ~Folder() {
        std::error_code ignored;
        fs::remove_all(path_, ignored);
    }
    std::string operator/(const std::string& name) const { return (path_ / name).string(); }
    const fs::path& path() const { return path_; }

private:
    fs::path path_;
};

template <typename Action>
bool fails(Action action) {
    try {
        action();
    } catch (const std::exception&) {
        return true;
    }
    return false;
}

void test_files() {
    const Folder folder;
    fs::create_directories(folder / "a/b");
    std::ofstream(folder / "a/b/deep.txt") << "deep";
    std::ofstream(folder / "zero.txt") << "";
    std::ofstream(folder / "big.txt") << std::string(3 << 20, 'x');
    fs::create_symlink(folder / "big.txt", folder / "link");
    fs::create_directory_symlink(folder.path(), folder / "a/loop");
    check(mkfifo((folder / "pipe").c_str(), 0600) == 0);

    const FileList list = find_files(folder.path().string());
    check(list.problems.empty() && list.files == std::vector<std::string>{folder / "a/b/deep.txt", folder / "big.txt", folder / "zero.txt"});
    check(find_files(folder / "missing").files.size() == 1);

    std::vector<std::uint8_t> data(10, 7);
    read_file(folder / "a/b/deep.txt", data);
    check(std::string(data.begin(), data.end()) == "deep");
    read_file(folder / "big.txt", data);
    check(data.size() == 3 << 20);
    read_file(folder / "big.txt", data, 3 << 20);
    check(data.size() == 3 << 20);
    check(fails([&] { read_file(folder / "big.txt", data, (3 << 20) - 1); }));
    read_file(folder / "zero.txt", data);
    check(data.empty());
    for (const char* name : {"missing", "pipe", "a"}) check(fails([&] { read_file(folder / name, data); }));
    if (fs::exists("/proc/self/status")) {                   // says that it has 0 bytes, and has more
        read_file("/proc/self/status", data);
        check(!data.empty());
    }
}

void test_crew() {
    for (const unsigned threads : {1u, 3u, 8u}) {
        std::vector<int> runs(500);
        share_work(runs.size(), threads, [&] { return [&](std::size_t i) { runs[i]++; }; });
        check(runs == std::vector<int>(500, 1));
    }
    std::atomic<int> done = 0;
    check(fails([&] {
        share_work(1000, 4, [&] { return [&](std::size_t i) { if (i == 10) throw std::runtime_error("job 10"); done++; }; });
    }));
    check(done < 1000);
}

}  // namespace

int main() {
    test_files();
    test_crew();
    return result();
}
```
:::

## Self-check

> [!CHECK]
> - Why does `mmap` make a scanner easy to crash?
> - Why does this program need no lock while it scans?
> - What can a file name do to a report?
> - Why is the exit code 2 when a file was too big?

## Checkpoint

cindersift scans whole computers and says what it couldn't see. In F1.5, it gets several times faster, and you find out how to be sure that it still gives the right answers.
