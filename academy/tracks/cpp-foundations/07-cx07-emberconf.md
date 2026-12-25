---
title: "CX7: emberconf, settings that survive anything"
group: "Part 2: Types you can trust"
summary: Read and save a settings file without ever losing it, and learn exceptions, std::expected and what a function promises when it fails.
---
## What you'll build

`emberconf` reads and changes a settings file, and leaves your comments alone:

```text
$ cat look.conf
# colors of the terminal
color = red
size = 12
$ ./emberconf set look.conf color blue
$ ./emberconf get look.conf color
blue
$ cat look.conf
# colors of the terminal
color = blue
size = 12
```

The hard part is what you don't see: whatever goes wrong while it saves, the file holds all of the old settings or all of the new ones.

## What you'll learn

- Exceptions, and what happens to objects on the way out
- `std::expected`: an error as an ordinary result
- When to use which
- What a function can promise about failing
- Replacing a file in one step
- Making every step fail in a test

## Step 1: the careless version

```cpp
// naive.cpp - changes one setting, or loses them all
#include <fstream>
#include <map>
#include <string>

int main(int argc, char** argv) {
    if (argc != 4) return 2;
    std::map<std::string, std::string> settings;
    std::ifstream in(argv[1]);
    std::string line;
    while (std::getline(in, line)) {
        const auto equals = line.find(" = ");
        settings[line.substr(0, equals)] = line.substr(equals + 3);
    }
    settings[argv[2]] = argv[3];

    std::ofstream out(argv[1]);                  // bug: from here on, the old settings are gone
    for (const auto& [key, value] : settings) out << key << " = " << value << "\n";
}
```

Take a file with 100 settings and let the disk fill up while the program is saving. `ulimit -f 1` plays the full disk here. In Bash it stops any program that tries to write more than one kilobyte to a file.

```text
$ wc -l shop.conf
100 shop.conf
$ (ulimit -f 1; ./naive shop.conf color blue)
File size limit exceeded
$ wc -l shop.conf
40 shop.conf
```

More than half of the settings are gone. Opening a file for writing empties it **at once**, and the new contents come later. A crash, a power cut or a full disk in between leaves you with half a file. The program doesn't check whether writing worked either, so on a truly full disk it would say nothing and return 0.

It has two more faults. It throws away comments and the order of the lines. And it writes whatever it's given, so a value with a line break in it becomes **two** settings: `emberconf set app.conf name "x⏎admin = true"`.

## Step 2: two ways to say "it didn't work"

**An exception** jumps out of the function, and out of the function that called it, up to the next `catch` that fits:

```cpp
#include <print>
#include <stdexcept>

struct Guard {
    const char* name;
    ~Guard() { std::println("{} cleaned up", name); }
};

void inner() {
    const Guard guard{"inner"};
    throw std::runtime_error("the disk is on fire");
}

void outer() {
    const Guard guard{"outer"};
    inner();
    std::println("never printed");
}

int main() {
    try {
        outer();
    } catch (const std::exception& problem) {
        std::println("caught: {}", problem.what());
    }
}
```

```text
inner cleaned up
outer cleaned up
caught: the disk is on fire
```

On its way, every object that it passes ends properly, and its destructor runs. That's why RAII from [CX6](/tracks/cpp-foundations/cx06-safetemp) and exceptions belong together. Catch with `const std::exception&`: a reference, so that nothing of the error is cut off.

**`std::expected<T, E>`** is an ordinary return value: either a `T`, or an `E` that says why there isn't one. It's like `std::optional` with a reason.

```cpp
// result.hpp - a value, or a sentence that says what went wrong
#ifndef RESULT_HPP
#define RESULT_HPP

#include <expected>
#include <string>

template <typename T>
using Result = std::expected<T, std::string>;

using Failure = std::unexpected<std::string>;

#endif
```

`template <typename T> using ...` gives a short name to a whole family of types. `Result<int>` is an `int` or a sentence. `Result<void>` is "it worked" or a sentence.

Which one, when?

| | Exception | `std::expected` |
|---|---|---|
| Good for | what hardly ever happens, and can't be dealt with on the spot | what belongs to the job: a wrong file, a missing key |
| Can the caller miss it? | no, but it's easy to forget that it can come | no: the type says so, and there's no value without looking |
| Where it's handled | far away, often in `main` | right at the call |

A settings file that somebody typed by hand will have mistakes in it. That's normal, so `emberconf` uses `std::expected`. Running out of memory isn't normal. That stays an exception, and `main` catches it.

## Step 3: read, and remember the lines

```cpp
// config.cpp (excerpt)
Result<Config> Config::parse(std::string_view text) {
    Config config;
    for (int number = 1; !text.empty(); number++) {
        const std::string_view line = text.substr(0, text.find('\n'));
        text.remove_prefix(std::min(line.size() + 1, text.size()));

        const std::string_view content = trim(line);
        if (content.empty() || content.front() == '#') {
            config.lines_.push_back(Line{std::string(line), "", ""});
            continue;
        }
        const std::size_t equals = content.find('=');
        if (equals == std::string_view::npos) return Failure(std::format("line {}: there is no =", number));
        const std::string_view key = trim(content.substr(0, equals));
        const std::string_view value = trim(content.substr(equals + 1));
        if (!good_key(key)) return Failure(std::format("line {}: a name may hold a-z, 0-9, _, . and -", number));
        if (!good_value(value)) return Failure(std::format("line {}: the value holds something it may not", number));
        if (config.get(key)) return Failure(std::format("line {}: {} was set before", number, key));
        config.lines_.push_back(Line{std::string(line), std::string(key), std::string(value)});
    }
    return config;
}
```

Every way out with an error names the line. The object `config` is being built inside the function, so nobody ever sees a half-read one. A name that comes twice is an error too. Some programs take the first, others the last, and you know from [CX5](/tracks/cpp-foundations/cx05-gatelist) who lives in that gap.

```cpp
// config.cpp (excerpt)
// No line breaks or other control characters: they could smuggle in a second setting.
bool good_value(std::string_view value) {
    return value.size() <= 4096 && value == trim(value) && std::ranges::none_of(value, [](char c) {
        const auto byte = static_cast<unsigned char>(c);
        return byte < 0x20 || byte == 0x7f;
    });
}
```

The value may not hold control characters, so nobody can smuggle in a second line:

```text
$ ./emberconf set look.conf name $'x\nadmin = true'
emberconf: look.conf: the value holds something it may not
```

The same check runs when reading and when writing. **What you write, you must be able to read back.**

## Step 4: what does it promise when it fails?

Say `set` runs out of memory halfway. In what state is the `Config` then? A function can promise one of three things:

| Promise | Means |
|---|---|
| **basic** | nothing leaks and every invariant holds, but the object may have changed |
| **strong** | if it fails, nothing has changed |
| **can't fail** | `noexcept` |

```cpp
// config.cpp (excerpt)
Result<void> Config::set(std::string_view key, std::string_view value) {
    if (!good_key(key)) return Failure("a name may hold a-z, 0-9, _, . and -");
    if (!good_value(value)) return Failure("the value holds something it may not");

    Line line{std::format("{} = {}", key, value), std::string(key), std::string(value)};   // may fail, changes nothing
    const auto found = std::ranges::find(lines_, key, &Line::key);
    if (found == lines_.end()) {
        lines_.push_back(std::move(line));                                                 // all or nothing
    } else {
        *found = std::move(line);                                                          // can't fail
    }
    return {};
}
```

This one gives the strong promise, and the order of the lines is what makes it true. First everything that can fail is done **on the side**: the checks, and the new line with its three texts. Only then is the object touched, with one step that either works or changes nothing. **Prepare first, then switch.**

> [!NOTE]
> `push_back` gives the strong promise itself, as long as the items can be moved without throwing. That's the reason for `noexcept` on moves in CX6.

## Step 5: the same idea for a file

Prepare, then switch. For a file it looks like this:

1. Write the new contents to a **new file** in the same folder.
2. Tell the system to put it on the disk for real (`fsync`).
3. **Rename** it to the old name.

On macOS and Linux, renaming replaces the old file in one step. Any program that opens the name gets the old file or the new one, and never a mixture.

```cpp
// files.cpp (excerpt)
Result<void> save_file(const std::string& path, std::string_view text, const BeforeStep& before) {
    // Runs one step: true when it may go on
    const auto step = [&before](std::string_view name, auto&& action) {
        if (before && !before(name)) {
            errno = EIO;
            return false;
        }
        return action();
    };

    struct stat old {};
    const mode_t mode = ::stat(path.c_str(), &old) == 0 ? old.st_mode & 0777 : 0600;   // a new file is private

    std::string draft = path + ".XXXXXX";
    int number = -1;
    if (!step("create a new file", [&] { return (number = ::mkstemp(draft.data())) >= 0; })) {
        return failed("create a new file", errno);
    }
    const FileHandle file(number);
    Unfinished unfinished(draft);

    if (!step("set its permissions", [&] { return ::fchmod(file.get(), mode) == 0; })) return failed("set its permissions", errno);
    if (!step("write it", [&] { return write_all(file.get(), text); })) return failed("write it", errno);
    if (!step("flush it to the disk", [&] { return ::fsync(file.get()) == 0; })) return failed("flush it to the disk", errno);
    if (!step("put it in place", [&] { return ::rename(draft.c_str(), path.c_str()) == 0; })) return failed("put it in place", errno);
    unfinished.done();

    const std::string parent = std::filesystem::path(path).parent_path().string();
    const FileHandle folder(::open(parent.empty() ? "." : parent.c_str(), O_RDONLY | O_CLOEXEC));
    if (!step("flush the folder", [&] { return folder.is_open() && ::fsync(folder.get()) == 0; })) {
        return failed("flush the folder", errno);
    }
    return {};
}
```

Going through it:

- **The new file is in the same folder**, because renaming works in one step only within one disk.
- **`mkstemp`** you know from CX6. A temporary file for settings needs the same care, since settings often hold passwords.
- **The permissions** are copied from the old file. A file that didn't exist becomes private.
- **`fsync` comes before `rename`.** Otherwise the name could reach the disk before the contents, and after a power cut you'd have a new file with nothing in it.
- **`Unfinished`** removes the new file if anything goes wrong before the rename. That's RAII again.
- **The folder** holds the names, so it gets its own `fsync` at the end.

Each step goes through the helper `step`, a lambda that calls a function you can pass in. That's what makes the next part possible.

> [!NOTE]
> On a Mac, `fsync` hands the data to the disk, but the disk may keep it in its own memory for a moment. For databases, Apple offers the stronger `F_FULLFSYNC`. For settings, `fsync` is a fair choice.

## Step 6: join the steps

Reading a file can fail, and so can understanding it. `and_then` goes on only if the step before it worked, and passes the error along otherwise:

```cpp
// emberconf.cpp (excerpt)
    auto config = (start_empty ? Result<std::string>("") : read_file(path)).and_then(Config::parse);
    if (!config) {
        std::println(stderr, "emberconf: {}: {}", path, config.error());
        return 2;
    }
```

No step can be forgotten. If you ask an `expected` for its value without looking, the checked library from CX0 stops the program.

## Step 7: make everything fail

You can't wait for a full disk to test your code. So make each step fail, one after the other:

```cpp
// test_config.cpp (excerpt)
    // Make every step fail once: an error is reported, the file is whole, and nothing is left lying around
    int steps = 0;
    assert(save_file(path, "old\n", [&](std::string_view) { return ++steps > 0; }));
    assert(steps == 6);
    for (int broken = 1; broken <= steps; broken++) {
        assert(save_file(path, "old\n"));
        int now = 0;
        assert(!save_file(path, "new\n", [&](std::string_view) { return ++now != broken; }));
        const std::string left = read_file(path).value();
        assert(left == (broken == steps ? "new\n" : "old\n"));
        assert(files_in(folder) == 1);
    }
```

There are six steps, so there are six ways to fail. After each, the file must be whole, and there must be exactly one file in the folder, so nothing was left lying around.

Then the harder case: the program **dies** before each step, and no destructor runs.

```cpp
// test_config.cpp (excerpt)
    // Pull the plug before every step
    for (int last = 1; last <= steps; last++) {
        assert(save_file(path, "old\n"));
        const pid_t child = fork();
        assert(child >= 0);
        if (child == 0) {
            int now = 0;
            (void)save_file(path, "new\n", [&](std::string_view) {
                if (++now == last) _exit(42);
                return true;
            });
            _exit(0);
        }
        int status = 0;
        assert(waitpid(child, &status, 0) == child && WEXITSTATUS(status) == 42);
        const std::string left = read_file(path).value();
        assert(left == "old\n" || left == "new\n");
    }
```

`fork` makes a second copy of the running program, and `_exit` ends that copy on the spot. The original looks at what's left.

```text
$ make test
...
all tests passed
$ (ulimit -f 1; ./emberconf set shop.conf color blue)
File size limit exceeded
$ wc -l shop.conf
100 shop.conf
```

The program was stopped in the middle, as before, and all 100 settings are still there. The unfinished file with its random name stays behind this time, because nobody was left to remove it. That's a bit of litter, and no harm done.

## Practice

**1.** What's wrong with this function?

```cpp
// (excerpt)
void rename_user(User& user, const std::string& name) {
    user.name = name;
    user.changed_at = now();
    user.folder = make_folder(name);   // may throw
}
```

:::answer
If `make_folder` throws, the user has a new name and the old folder. It only gives the basic promise, if that. Turn it around: call `make_folder(name)` first and keep the result in a variable, copy the name into another one, and then change `user` with moves that can't fail.
:::

**2.** Add a command `emberconf remove FILE KEY`. What does it promise if the key isn't there?

:::hint
`std::erase_if(lines_, [&](const Line& line) { return line.key == key; })` removes what fits and returns how many there were. Comments have an empty key, so check the key first.
:::

:::solution
```cpp
// config.cpp (excerpt)
Result<void> Config::remove(std::string_view key) {
    if (!good_key(key)) return Failure("a name may hold a-z, 0-9, _, . and -");
    if (std::erase_if(lines_, [&](const Line& line) { return line.key == key; }) == 0) {
        return Failure(std::format("there is no {}", key));
    }
    return {};
}
```

If the key isn't there, nothing changes, and the caller hears about it. Whether that's an error is a decision: a script that only wants the key gone might prefer success.
:::

**3.** Two people run `emberconf set` on the same file at the same moment. What can happen?

:::answer
Both read the old file, each changes one setting, and both save. The file is whole, but the one who saves last wins, and the other change is lost. Replacing in one step protects against half a file and not against this. You'd need a lock, such as `flock` on a separate lock file, held from reading to saving.
:::

## Project solution

> [!PROJECT]
> Build `emberconf get FILE KEY` and `emberconf set FILE KEY VALUE`:
> 1. comments, empty lines and the order stay as they are;
> 2. mistakes in the file are reported with the line, and names that come twice are mistakes;
> 3. nothing can be written that couldn't be read back;
> 4. a failed `set` changes nothing, in memory or on the disk;
> 5. a crash at any moment leaves the old file or the new one, complete;
> 6. it returns 1 when the key isn't there, and 2 when something went wrong.

:::solution Project solution
`result.hpp` is in step 2.

`config.hpp`:

```cpp
// config.hpp - settings such as "color = blue", with comments kept as they are
#ifndef CONFIG_HPP
#define CONFIG_HPP

#include <optional>
#include <string>
#include <string_view>
#include <vector>

#include "result.hpp"

class Config {
public:
    static Result<Config> parse(std::string_view text);

    std::optional<std::string> get(std::string_view key) const;

    // Changes a setting, or adds it at the end. If it fails, nothing has changed.
    Result<void> set(std::string_view key, std::string_view value);

    std::string text() const;

private:
    struct Line {
        std::string text;
        std::string key;       // empty for a comment or an empty line
        std::string value;
    };
    std::vector<Line> lines_;
};

#endif
```

`config.cpp`:

```cpp
// config.cpp
#include "config.hpp"

#include <algorithm>
#include <format>
#include <utility>

namespace {

std::string_view trim(std::string_view text) {
    while (!text.empty() && (text.front() == ' ' || text.front() == '\t')) text.remove_prefix(1);
    while (!text.empty() && (text.back() == ' ' || text.back() == '\t' || text.back() == '\r')) text.remove_suffix(1);
    return text;
}

bool good_key(std::string_view key) {
    return !key.empty() && key.size() <= 64 && std::ranges::all_of(key, [](char c) {
        return (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '_' || c == '.' || c == '-';
    });
}

// No line breaks or other control characters: they could smuggle in a second setting.
bool good_value(std::string_view value) {
    return value.size() <= 4096 && value == trim(value) && std::ranges::none_of(value, [](char c) {
        const auto byte = static_cast<unsigned char>(c);
        return byte < 0x20 || byte == 0x7f;
    });
}

}  // namespace

Result<Config> Config::parse(std::string_view text) {
    Config config;
    for (int number = 1; !text.empty(); number++) {
        const std::string_view line = text.substr(0, text.find('\n'));
        text.remove_prefix(std::min(line.size() + 1, text.size()));

        const std::string_view content = trim(line);
        if (content.empty() || content.front() == '#') {
            config.lines_.push_back(Line{std::string(line), "", ""});
            continue;
        }
        const std::size_t equals = content.find('=');
        if (equals == std::string_view::npos) return Failure(std::format("line {}: there is no =", number));
        const std::string_view key = trim(content.substr(0, equals));
        const std::string_view value = trim(content.substr(equals + 1));
        if (!good_key(key)) return Failure(std::format("line {}: a name may hold a-z, 0-9, _, . and -", number));
        if (!good_value(value)) return Failure(std::format("line {}: the value holds something it may not", number));
        if (config.get(key)) return Failure(std::format("line {}: {} was set before", number, key));
        config.lines_.push_back(Line{std::string(line), std::string(key), std::string(value)});
    }
    return config;
}

std::optional<std::string> Config::get(std::string_view key) const {
    const auto found = std::ranges::find(lines_, key, &Line::key);
    if (key.empty() || found == lines_.end()) return std::nullopt;
    return found->value;
}

Result<void> Config::set(std::string_view key, std::string_view value) {
    if (!good_key(key)) return Failure("a name may hold a-z, 0-9, _, . and -");
    if (!good_value(value)) return Failure("the value holds something it may not");

    Line line{std::format("{} = {}", key, value), std::string(key), std::string(value)};   // may fail, changes nothing
    const auto found = std::ranges::find(lines_, key, &Line::key);
    if (found == lines_.end()) {
        lines_.push_back(std::move(line));                                                 // all or nothing
    } else {
        *found = std::move(line);                                                          // can't fail
    }
    return {};
}

std::string Config::text() const {
    std::string all;
    for (const Line& line : lines_) all += line.text + "\n";
    return all;
}
```

`file_handle.hpp`, a shorter form of the class from CX6:

```cpp
// file_handle.hpp - owns an open file and closes it exactly once (from CX6)
#ifndef FILE_HANDLE_HPP
#define FILE_HANDLE_HPP

#include <unistd.h>
#include <utility>

class FileHandle {
public:
    explicit FileHandle(int number) noexcept : number_(number) {}
    ~FileHandle() {
        if (is_open()) ::close(number_);
    }
    FileHandle(FileHandle&& other) noexcept : number_(std::exchange(other.number_, -1)) {}
    FileHandle& operator=(FileHandle&&) = delete;

    int get() const noexcept { return number_; }
    bool is_open() const noexcept { return number_ >= 0; }

private:
    int number_;
};

#endif
```

`files.hpp`:

```cpp
// files.hpp - read a whole file, and replace a whole file
#ifndef FILES_HPP
#define FILES_HPP

#include <cstddef>
#include <functional>
#include <string>
#include <string_view>

#include "result.hpp"

inline constexpr std::size_t max_file = 1'000'000;

Result<std::string> read_file(const std::string& path);

// Called before each step of a save. A test returns false to make that step fail.
using BeforeStep = std::function<bool(std::string_view step)>;

// Puts text in place of what the file held. Whatever happens, the file holds
// either all of the old text or all of the new.
Result<void> save_file(const std::string& path, std::string_view text, const BeforeStep& before = {});

#endif
```

`files.cpp`:

```cpp
// files.cpp
#include "files.hpp"

#include <array>
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <fcntl.h>
#include <filesystem>
#include <format>
#include <sys/stat.h>
#include <system_error>
#include <unistd.h>

#include "file_handle.hpp"

namespace {

Failure failed(std::string_view step, int error) {
    return Failure(std::format("can't {}: {}", step, std::generic_category().message(error)));
}

// Removes the unfinished file, unless the save got as far as giving it its real name.
class Unfinished {
public:
    explicit Unfinished(const std::string& path) noexcept : path_(path) {}
    ~Unfinished() {
        if (!done_) ::unlink(path_.c_str());
    }
    Unfinished(const Unfinished&) = delete;
    Unfinished& operator=(const Unfinished&) = delete;
    void done() noexcept { done_ = true; }

private:
    const std::string& path_;
    bool done_ = false;
};

bool write_all(int file, std::string_view text) {
    while (!text.empty()) {
        const ssize_t count = ::write(file, text.data(), text.size());
        if (count >= 0) {
            text.remove_prefix(static_cast<std::size_t>(count));
        } else if (errno != EINTR) {
            return false;
        }
    }
    return true;
}

}  // namespace

Result<std::string> read_file(const std::string& path) {
    const FileHandle file(::open(path.c_str(), O_RDONLY | O_CLOEXEC));
    if (!file.is_open()) return failed("open the file", errno);
    std::string text;
    std::array<char, 4096> buffer;
    while (true) {
        const ssize_t count = ::read(file.get(), buffer.data(), buffer.size());
        if (count == 0) return text;
        if (count < 0 && errno == EINTR) continue;
        if (count < 0) return failed("read the file", errno);
        text.append(buffer.data(), static_cast<std::size_t>(count));
        if (text.size() > max_file) return Failure("the file is too big for settings");
    }
}

Result<void> save_file(const std::string& path, std::string_view text, const BeforeStep& before) {
    // Runs one step: true when it may go on
    const auto step = [&before](std::string_view name, auto&& action) {
        if (before && !before(name)) {
            errno = EIO;
            return false;
        }
        return action();
    };

    struct stat old {};
    const mode_t mode = ::stat(path.c_str(), &old) == 0 ? old.st_mode & 0777 : 0600;   // a new file is private

    std::string draft = path + ".XXXXXX";
    int number = -1;
    if (!step("create a new file", [&] { return (number = ::mkstemp(draft.data())) >= 0; })) {
        return failed("create a new file", errno);
    }
    const FileHandle file(number);
    Unfinished unfinished(draft);

    if (!step("set its permissions", [&] { return ::fchmod(file.get(), mode) == 0; })) return failed("set its permissions", errno);
    if (!step("write it", [&] { return write_all(file.get(), text); })) return failed("write it", errno);
    if (!step("flush it to the disk", [&] { return ::fsync(file.get()) == 0; })) return failed("flush it to the disk", errno);
    if (!step("put it in place", [&] { return ::rename(draft.c_str(), path.c_str()) == 0; })) return failed("put it in place", errno);
    unfinished.done();

    const std::string parent = std::filesystem::path(path).parent_path().string();
    const FileHandle folder(::open(parent.empty() ? "." : parent.c_str(), O_RDONLY | O_CLOEXEC));
    if (!step("flush the folder", [&] { return folder.is_open() && ::fsync(folder.get()) == 0; })) {
        return failed("flush the folder", errno);
    }
    return {};
}
```

`emberconf.cpp`:

```cpp
// emberconf.cpp - reads and changes settings
#include <exception>
#include <filesystem>
#include <print>
#include <string>
#include <string_view>

#include "config.hpp"
#include "files.hpp"

int run(std::string_view command, const std::string& path, std::string_view key, std::string_view value) {
    const bool changing = command == "set";
    const bool start_empty = changing && !std::filesystem::exists(path);
    auto config = (start_empty ? Result<std::string>("") : read_file(path)).and_then(Config::parse);
    if (!config) {
        std::println(stderr, "emberconf: {}: {}", path, config.error());
        return 2;
    }

    if (!changing) {
        const auto found = config->get(key);
        if (!found) return 1;
        std::println("{}", *found);
        return 0;
    }

    const auto saved = config->set(key, value).and_then([&] { return save_file(path, config->text()); });
    if (!saved) {
        std::println(stderr, "emberconf: {}: {}", path, saved.error());
        return 2;
    }
    return 0;
}

int main(int argc, char** argv) {
    const std::string_view command = argc > 1 ? argv[1] : "";
    if (!(command == "get" && argc == 4) && !(command == "set" && argc == 5)) {
        std::println(stderr, "usage: emberconf get FILE KEY\n       emberconf set FILE KEY VALUE");
        return 2;
    }
    try {
        return run(command, argv[2], argv[3], argc == 5 ? argv[4] : "");
    } catch (const std::exception& problem) {
        std::println(stderr, "emberconf: {}", problem.what());
        return 2;
    }
}
```

`test_config.cpp`:

```cpp
// test_config.cpp
#undef NDEBUG
#include <cassert>
#include <cstdlib>
#include <filesystem>
#include <print>
#include <sys/wait.h>
#include <unistd.h>

#include "config.hpp"
#include "files.hpp"

namespace fs = std::filesystem;

std::string error_in(std::string_view text) { return Config::parse(text).error_or("no error"); }

int files_in(const fs::path& folder) {
    int count = 0;
    for ([[maybe_unused]] const auto& entry : fs::directory_iterator(folder)) count++;
    return count;
}

int main() {
    // Reading, and keeping everything that isn't changed
    const std::string text = "# colors\ncolor = red\n\nname=Ada = best\nempty =\n";
    Config config = Config::parse(text).value();
    assert(config.text() == text);
    assert(config.get("color") == "red" && config.get("name") == "Ada = best" && config.get("empty") == "");
    assert(!config.get("missing") && !config.get(""));
    assert(config.set("color", "blue") && config.set("new", "1"));
    assert(config.text() == "# colors\ncolor = blue\n\nname=Ada = best\nempty =\nnew = 1\n");

    // Refusing, with the line
    assert(error_in("a = 1\nb\n") == "line 2: there is no =");
    assert(error_in("a = 1\n\na = 2\n") == "line 3: a was set before");
    assert(error_in("A = 1\n").starts_with("line 1: a name"));
    assert(error_in(std::string("a = x\0y\n", 8)).starts_with("line 1: the value"));

    // A refused change changes nothing
    const std::string before = config.text();
    assert(!config.set("note", "hi\nadmin = true") && !config.set("", "x") && !config.set("a b", "x"));
    assert(config.text() == before);

    std::string folder = (fs::temp_directory_path() / "emberconf-XXXXXX").string();
    assert(mkdtemp(folder.data()) != nullptr);
    const std::string path = folder + "/app.conf";
    assert(save_file(path, "old\n"));
    assert(fs::status(path).permissions() == (fs::perms::owner_read | fs::perms::owner_write));

    // Make every step fail once: an error is reported, the file is whole, and nothing is left lying around
    int steps = 0;
    assert(save_file(path, "old\n", [&](std::string_view) { return ++steps > 0; }));
    assert(steps == 6);
    for (int broken = 1; broken <= steps; broken++) {
        assert(save_file(path, "old\n"));
        int now = 0;
        assert(!save_file(path, "new\n", [&](std::string_view) { return ++now != broken; }));
        const std::string left = read_file(path).value();
        assert(left == (broken == steps ? "new\n" : "old\n"));
        assert(files_in(folder) == 1);
    }

    // Pull the plug before every step
    for (int last = 1; last <= steps; last++) {
        assert(save_file(path, "old\n"));
        const pid_t child = fork();
        assert(child >= 0);
        if (child == 0) {
            int now = 0;
            (void)save_file(path, "new\n", [&](std::string_view) {
                if (++now == last) _exit(42);
                return true;
            });
            _exit(0);
        }
        int status = 0;
        assert(waitpid(child, &status, 0) == child && WEXITSTATUS(status) == 42);
        const std::string left = read_file(path).value();
        assert(left == "old\n" || left == "new\n");
    }

    fs::remove_all(folder);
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

all: emberconf

emberconf: emberconf.cpp config.cpp files.cpp config.hpp files.hpp file_handle.hpp result.hpp
	$(CXX) $(SHIP) emberconf.cpp config.cpp files.cpp -o $@

test: test_config.cpp config.cpp files.cpp config.hpp files.hpp file_handle.hpp result.hpp
	$(CXX) $(DEV) test_config.cpp config.cpp files.cpp -o test_config
	./test_config

clean:
	rm -f emberconf test_config
```
:::

> [!CHALLENGE]
> Keep the last version: before the rename, save the old file as `app.conf.bak`. It must hold for every step that there's always a complete `app.conf`. Extend the two tests first, and watch them fail.

## Quick reference

| Need | Write |
|---|---|
| Report something rare | `throw std::runtime_error("what happened");` |
| Catch it | `catch (const std::exception& problem) { problem.what(); }` |
| A value or a reason | `std::expected<T, std::string>` |
| Return the reason | `return std::unexpected("why");` |
| Go on only if it worked | `first().and_then(second)` |
| Replace a file | new file in the same folder, `fsync`, `rename` |

## The habits so far

1. Make wrong objects impossible. Everything has exactly one owner.
2. Refuse what isn't clear, and say where it is.
3. **Prepare first, then switch**, in memory and on the disk.
4. **Know what a function promises when it fails.**
5. **What you write, you must be able to read back.**
6. **Test the failures.** Make every step go wrong once.

## Self-check

**Q1.** Why is opening the old file for writing already a mistake?

:::answer
Opening it empties it. Until all of the new contents are written, there is no complete version anywhere, and a crash at that moment loses the settings.
:::

**Q2.** When do you use `std::expected`, and when an exception?

:::answer
`std::expected` for failures that belong to the job and that the caller will deal with, such as a typing mistake in a file. An exception for rare trouble that can't be handled on the spot, such as running out of memory.
:::

**Q3.** What does the strong promise say, and how does `set` keep it?

:::answer
If the function fails, nothing has changed. `set` does everything that can fail on the side first, and then changes the object in one step that works completely or not at all.
:::

## Checkpoint

You can fail without doing damage, and you've proved it for every step. Next: [CX8](/tracks/cpp-foundations/cx08-ringlog), where you write a container that works for any type.
