---
title: "CX6: safetemp, files that clean up after themselves"
group: "Part 2: Types you can trust"
summary: Write types that own a file or a folder and always give it back, and learn RAII, moving, smart pointers and the rule of zero.
---
## What you'll build

Have you ever done this?

```text
$ printf 'pear\napple\n' > list.txt
$ sort list.txt > list.txt
$ wc -c list.txt
0 list.txt
```

The list is gone. The shell empties `list.txt` before `sort` gets to read it. `soakup` first collects everything in a private temporary file, and only then writes:

```text
$ printf 'pear\napple\n' > list.txt
$ sort list.txt | ./soakup list.txt
$ cat list.txt
apple
pear
```

Behind it is a small library, `safetemp`, for files and folders that nobody else can open and that disappear when you're done.

## What you'll learn

- **RAII**: an object takes something when it's made, and gives it back when it ends
- Copying and moving, and why some things mustn't be copied
- `std::unique_ptr` and `std::shared_ptr`
- The rule of zero, and the rule of five
- Temporary files that an attacker can't guess, open or swap

## Step 1: things you have to give back

When a program opens a file, the operating system gives it a small number, a *file descriptor*. When it's done, it calls `close` with that number. Memory, locks and connections work the same way: take, use, **give back exactly once**.

Giving back is easy to forget, because a function has many ways out: an early `return`, an exception, an error halfway. C++ has an answer that few languages have. When an object ends, its **destructor** runs, always, on every one of those ways. So put the giving back there:

```cpp
// (excerpt)
class File {
public:
    explicit File(const char* path) : number_(open(path, O_RDONLY)) {}
    ~File() { close(number_); }
    // ...
```

`~File()` is the destructor. This pattern has a clumsy name, *Resource Acquisition Is Initialization*, or **RAII**. It may be the most important idea in C++. `std::string`, `std::vector` and `std::ifstream` all work this way, which is why you've never had to clean up after them.

## Step 2: the careless version

There's a trap, though. Here's a program with that class, and one innocent call:

```cpp
// naive_fd.cpp - closes a file that belongs to someone else
#include <cstdio>
#include <fcntl.h>
#include <print>
#include <unistd.h>

class File {
public:
    explicit File(const char* path) : number_(open(path, O_WRONLY | O_CREAT | O_TRUNC, 0600)) {}
    ~File() { close(number_); }
    int number() const { return number_; }

private:
    int number_;
};

void show(File file) { std::println("the log is file number {}", file.number()); }

int main() {
    File log("log.txt");
    show(log);                                    // bug: this makes a copy
    File diary("diary.txt");
    std::println("the diary is file number {}", diary.number());
    if (write(log.number(), "user 7 logged in\n", 17) != 17) std::perror("log");
}
```

```text
$ ./naive_fd
the log is file number 3
the diary is file number 3
$ cat log.txt
$ cat diary.txt
user 7 logged in
```

The log is empty, and the log line stands in the **diary**. No error, and nothing from the sanitizers. What happened?

1. `show(log)` takes a `File`, so C++ copies the object. A copy of the class is a copy of the number: now two objects hold 3.
2. When `show` ends, the copy ends, and its destructor closes file 3.
3. The diary is opened. The system hands out the lowest free number: 3.
4. `log` still thinks that 3 is its file, and writes into the diary.

Imagine that the second file was a connection to another customer. This is the use after free of [CX3](/tracks/cpp-foundations/cx03-wordforge) again, with a file in place of memory.

## Step 3: one owner

The mistake is that two objects believe they own the same file. So forbid copying:

```cpp
// safetemp.hpp (excerpt)
// Owns an open file. Closes it exactly once.
class FileHandle {
public:
    FileHandle() = default;
    explicit FileHandle(int number) noexcept : number_(number) {}
    ~FileHandle();

    FileHandle(FileHandle&& other) noexcept;
    FileHandle& operator=(FileHandle&& other) noexcept;
    FileHandle(const FileHandle&) = delete;
    FileHandle& operator=(const FileHandle&) = delete;

    int get() const noexcept { return number_; }
    bool is_open() const noexcept { return number_ >= 0; }

private:
    int number_ = -1;
};
```

`= delete` makes the compiler refuse a copy. Then `show(log)` doesn't compile any more, and you have to say what you mean: lend it, with `const FileHandle&`, or give it away for good.

Giving away is called **moving**. A constructor that takes `FileHandle&&` receives an object whose contents it may take:

```cpp
// safetemp.cpp (excerpt)
FileHandle::~FileHandle() {
    if (is_open()) ::close(number_);
}

FileHandle::FileHandle(FileHandle&& other) noexcept : number_(std::exchange(other.number_, -1)) {}

FileHandle& FileHandle::operator=(FileHandle&& other) noexcept {
    FileHandle taken(std::move(other));
    std::swap(number_, taken.number_);                   // taken closes the old file
    return *this;
}
```

`std::exchange(other.number_, -1)` does two things at once: it takes the number, and leaves -1 behind, which means "no file". So the old owner's destructor does nothing. **A moved-from object must still keep its promise**, here "a file, or -1".

The other function assigns to a handle that may already own a file. It takes the new one into a helper called `taken` and swaps. When `taken` ends, it closes the old file. This also works if somebody moves a handle to itself.

`noexcept` promises that a function never throws. Moving should always promise it: `std::vector` moves its items when it grows only if they do, and copies them otherwise.

At the call, `std::move` gives permission:

```cpp
// (excerpt)
FileHandle a(::open("/dev/null", O_RDONLY | O_CLOEXEC));
FileHandle b = std::move(a);     // b owns the file, a owns nothing
```

## Step 4: a folder that disappears

`OwnedPath` does the same for something on the disk. Its destructor removes it:

```cpp
// safetemp.cpp (excerpt)
OwnedPath::~OwnedPath() {
    if (path_.empty()) return;
    std::error_code ignored;                             // a destructor must not throw
    std::filesystem::remove_all(path_, ignored);
}

OwnedPath::OwnedPath(OwnedPath&& other) noexcept : path_(std::exchange(other.path_, {})) {}
```

Two details matter:

- **A destructor must not throw.** It may be running because of an exception, and a second one at that moment ends the program. That's why the error goes into a variable that nobody reads.
- `std::exchange(other.path_, {})` empties the old path. A plain `std::move(other.path_)` leaves the old text in a state that the standard doesn't fix. If anything were left in it, two objects would remove the same folder.

## Step 5: the rule of zero

Now the temporary file itself. It owns an open file **and** a path:

```cpp
// safetemp.hpp (excerpt)
// A new file that only you can open. It needs no destructor: its members clean up.
class TempFile {
public:
    TempFile();                                          // throws std::system_error

    void write(std::string_view text);                   // all of it, or throws
    void rewind();
    std::size_t read(std::span<char> buffer);            // 0 at the end
    const std::filesystem::path& path() const noexcept { return path_.get(); }

private:
    struct Parts {
        FileHandle file;
        OwnedPath path;
    };
```

It has no destructor, no copying and no moving of its own. It doesn't need any: its members know how to clean up, so the compiler puts the right functions together from theirs. That's the **rule of zero**: let small types own one thing each, and build everything else out of them.

If you do write one of these five, you nearly always need all of them: destructor, copy constructor, copy assignment, move constructor, move assignment. That's the **rule of five**, and `naive_fd.cpp` is what happens when you stop after the first.

Members end in the opposite order of their declaration. `file_` is declared last, so the file is closed first, and then the path is removed.

## Step 6: a name nobody can guess

Many programs write to a fixed name, such as `/tmp/report.tmp`:

```cpp
// naive_temp.cpp - writes a file whose name anyone can guess
#include <fstream>

int main() {
    std::ofstream file("shared/report.tmp");
    file << "draft\n";
}
```

Someone else who can write in that folder only has to be there first. They leave a **link** with that name, which points to one of your files. (This plays both parts inside one harmless folder.)

```text
$ echo 'years of work' > important.txt
$ ln -s ../important.txt shared/report.tmp
$ ./naive_temp
$ cat important.txt
draft
```

The program followed the link and wrote over the file **with your permissions**. Many Linux systems now block this trick in `/tmp`, but not in every shared folder, and not on every system.

```cpp
// safetemp.cpp (excerpt)
TempFile::Parts TempFile::create() {
    std::string name = name_pattern();
    FileHandle file(::mkstemp(name.data()));
    if (!file.is_open()) fail("can't create a temporary file");
    OwnedPath path(name);
    if (::fcntl(file.get(), F_SETFD, FD_CLOEXEC) != 0) fail("can't set up a temporary file");
    return Parts{std::move(file), std::move(path)};
}
```

`mkstemp` is made for this. It replaces the six `X` with something random, refuses a name that already exists, link or not, and creates the file so that only you can read it. Finding a free name and creating the file happen **in one step**. If you checked first and created afterwards, someone could slip in between. That kind of bug has a name: *time of check to time of use*.

`FD_CLOEXEC` stops other programs that you start from inheriting the open file.

Look at the order. The file is put into a `FileHandle` in the same line that opens it, and the path gets its owner right after. If the `fcntl` below fails and throws, both are already in good hands. **Give every resource an owner at once**, and not after the next line.

## Step 7: what about memory?

Memory works the same way, and the owner is in the standard library already:

```cpp
#include <memory>
#include <print>
#include <string>

struct Report {
    std::string title;
};

void print(const Report& report) { std::println("{}", report.title); }

int main() {
    std::unique_ptr<Report> mine = std::make_unique<Report>("Q4");
    print(*mine);                                        // lend it
    std::unique_ptr<Report> yours = std::move(mine);     // give it away
    std::println("{}", mine == nullptr);                 // true: nothing left here
    print(*yours);
}                                                        // yours ends, and the memory is given back
```

- `std::unique_ptr` has one owner. Use it when an object must live longer than the function that made it, or when you don't know its exact type beforehand.
- `std::shared_ptr` counts its owners, and the last one cleans up. Use it only if there really is no single owner.
- Most of the time you need neither. A plain variable, a `std::vector` or a `std::string` is an owner too.

You may find `new` and `delete` in older code. In code you write today, there's hardly ever a reason for them.

## Step 8: the tool

```cpp
// soakup.cpp (excerpt)
void copy_input_to(const char* target) {
    std::array<char, 65536> buffer;
    TempFile collected;
    while (const std::size_t count = read_some(STDIN_FILENO, buffer)) {
        collected.write({buffer.data(), count});
    }

    collected.rewind();
    const FileHandle out(::open(target, O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0666));
    if (!out.is_open()) throw std::system_error(errno, std::generic_category(), target);
    while (const std::size_t count = collected.read(buffer)) {
        write_all(out.get(), {buffer.data(), count});
    }
}
```

If reading the input fails, `read_some` throws, `collected` cleans up, and the target hasn't been touched. There isn't a line of cleaning up in the function.

```text
$ make test
...
all tests passed
```

> [!PITFALL]
> Destructors run when a function ends or an exception passes through. They do **not** run when the program is killed, when it calls `std::exit` in the middle, or, possibly, when no one catches the exception. That's why `main` has a `try`. For files that must disappear even then, remove the name right after opening: on macOS and Linux an open file without a name works until it's closed.

## Practice

**1.** `soakup` can still lose data. When?

:::answer
While it writes the target. The file is emptied first, and if the disk is full or the power fails halfway, the old contents are gone and the new ones aren't complete. The next lesson solves this. Also, if the command in front fails halfway, `soakup` sees only a normal end of the input. In a script, `set -o pipefail` at least tells you.
:::

**2.** What's wrong here?

```cpp
// (excerpt)
std::string text = "hello";
save(std::move(text));
std::println("{}", text);
```

:::answer
After the move, `text` still exists, but what it holds isn't promised. Printing it may show nothing or something. Give it a new value before you read it again, or don't move it if you still need it. `clang-tidy` finds this with its check `bugprone-use-after-move`.
:::

**3.** Write a class `Restore` that remembers the current folder and goes back to it at the end of the block. Can it be copied?

:::hint
`std::filesystem::current_path()` reads the folder, and `std::filesystem::current_path(path, error)` changes it without throwing.
:::

:::solution
```cpp
#include <filesystem>
#include <print>
#include <system_error>

class Restore {
public:
    Restore() : old_(std::filesystem::current_path()) {}
    ~Restore() {
        std::error_code ignored;
        std::filesystem::current_path(old_, ignored);
    }
    Restore(const Restore&) = delete;
    Restore& operator=(const Restore&) = delete;

private:
    std::filesystem::path old_;
};

int main() {
    {
        const Restore restore;
        std::filesystem::current_path("/");
        std::println("{}", std::filesystem::current_path().string());
    }
    std::println("{}", std::filesystem::current_path() != "/");
}
```

A copy would go back twice, at two different moments, so copying is deleted. With copying deleted and no moving declared, it can't be moved either, which is right for a guard that belongs to one block.
:::

## Project solution

> [!PROJECT]
> Build the library `safetemp` and the tool `soakup FILE`:
> 1. a file or folder is private, has a name nobody can guess, and is created in one step;
> 2. it can be moved but not copied, and it's cleaned up exactly once;
> 3. everything is cleaned up when an exception passes by;
> 4. `soakup` touches its target only after it has read all of the input;
> 5. `make test` passes.

:::solution Project solution
`safetemp.hpp`:

```cpp
// safetemp.hpp - files and folders that are private and clean up after themselves
#ifndef SAFETEMP_HPP
#define SAFETEMP_HPP

#include <cstddef>
#include <filesystem>
#include <span>
#include <string>
#include <string_view>

// Owns an open file. Closes it exactly once.
class FileHandle {
public:
    FileHandle() = default;
    explicit FileHandle(int number) noexcept : number_(number) {}
    ~FileHandle();

    FileHandle(FileHandle&& other) noexcept;
    FileHandle& operator=(FileHandle&& other) noexcept;
    FileHandle(const FileHandle&) = delete;
    FileHandle& operator=(const FileHandle&) = delete;

    int get() const noexcept { return number_; }
    bool is_open() const noexcept { return number_ >= 0; }

private:
    int number_ = -1;
};

// Owns a file or folder on the disk. Removes it, with everything in it, exactly once.
class OwnedPath {
public:
    explicit OwnedPath(std::filesystem::path path) noexcept : path_(std::move(path)) {}
    ~OwnedPath();

    OwnedPath(OwnedPath&& other) noexcept;
    OwnedPath& operator=(OwnedPath&& other) noexcept;
    OwnedPath(const OwnedPath&) = delete;
    OwnedPath& operator=(const OwnedPath&) = delete;

    const std::filesystem::path& get() const noexcept { return path_; }

private:
    std::filesystem::path path_;
};

// A new file that only you can open. It needs no destructor: its members clean up.
class TempFile {
public:
    TempFile();                                          // throws std::system_error

    void write(std::string_view text);                   // all of it, or throws
    void rewind();
    std::size_t read(std::span<char> buffer);            // 0 at the end
    const std::filesystem::path& path() const noexcept { return path_.get(); }

private:
    struct Parts {
        FileHandle file;
        OwnedPath path;
    };
    static Parts create();
    explicit TempFile(Parts parts) noexcept;

    OwnedPath path_;
    FileHandle file_;
};

// A new folder that only you can enter.
class TempFolder {
public:
    TempFolder();                                        // throws std::system_error
    const std::filesystem::path& path() const noexcept { return path_.get(); }

private:
    OwnedPath path_;
};

// Reads and writes all of it, however many steps the system takes. Both throw std::system_error.
std::size_t read_some(int file, std::span<char> buffer);
void write_all(int file, std::string_view text);

#endif
```

`safetemp.cpp`:

```cpp
// safetemp.cpp
#include "safetemp.hpp"

#include <cerrno>
#include <cstdlib>
#include <fcntl.h>
#include <system_error>
#include <unistd.h>
#include <utility>

namespace {

[[noreturn]] void fail(const char* what) {
    throw std::system_error(errno, std::generic_category(), what);
}

// A name for mkstemp and mkdtemp: they replace the six X with something nobody can guess.
std::string name_pattern() {
    return (std::filesystem::temp_directory_path() / "safetemp-XXXXXX").string();
}

OwnedPath create_folder() {
    std::string name = name_pattern();
    if (mkdtemp(name.data()) == nullptr) fail("can't create a temporary folder");
    return OwnedPath(name);
}

}  // namespace

FileHandle::~FileHandle() {
    if (is_open()) ::close(number_);
}

FileHandle::FileHandle(FileHandle&& other) noexcept : number_(std::exchange(other.number_, -1)) {}

FileHandle& FileHandle::operator=(FileHandle&& other) noexcept {
    FileHandle taken(std::move(other));
    std::swap(number_, taken.number_);                   // taken closes the old file
    return *this;
}

OwnedPath::~OwnedPath() {
    if (path_.empty()) return;
    std::error_code ignored;                             // a destructor must not throw
    std::filesystem::remove_all(path_, ignored);
}

OwnedPath::OwnedPath(OwnedPath&& other) noexcept : path_(std::exchange(other.path_, {})) {}

OwnedPath& OwnedPath::operator=(OwnedPath&& other) noexcept {
    OwnedPath taken(std::move(other));
    std::swap(path_, taken.path_);
    return *this;
}

TempFile::Parts TempFile::create() {
    std::string name = name_pattern();
    FileHandle file(::mkstemp(name.data()));
    if (!file.is_open()) fail("can't create a temporary file");
    OwnedPath path(name);
    if (::fcntl(file.get(), F_SETFD, FD_CLOEXEC) != 0) fail("can't set up a temporary file");
    return Parts{std::move(file), std::move(path)};
}

TempFile::TempFile() : TempFile(create()) {}

TempFile::TempFile(Parts parts) noexcept : path_(std::move(parts.path)), file_(std::move(parts.file)) {}

void TempFile::write(std::string_view text) { write_all(file_.get(), text); }

void TempFile::rewind() {
    if (::lseek(file_.get(), 0, SEEK_SET) != 0) fail("can't go back to the start");
}

std::size_t TempFile::read(std::span<char> buffer) { return read_some(file_.get(), buffer); }

TempFolder::TempFolder() : path_(create_folder()) {}

std::size_t read_some(int file, std::span<char> buffer) {
    while (true) {
        const ssize_t count = ::read(file, buffer.data(), buffer.size());
        if (count >= 0) return static_cast<std::size_t>(count);
        if (errno != EINTR) fail("reading failed");
    }
}

void write_all(int file, std::string_view text) {
    while (!text.empty()) {
        const ssize_t count = ::write(file, text.data(), text.size());
        if (count >= 0) {
            text.remove_prefix(static_cast<std::size_t>(count));
        } else if (errno != EINTR) {
            fail("writing failed");
        }
    }
}
```

`soakup.cpp`:

```cpp
// soakup.cpp - reads everything first, and only then writes the file
#include <array>
#include <cerrno>
#include <exception>
#include <fcntl.h>
#include <print>
#include <system_error>
#include <unistd.h>

#include "safetemp.hpp"

void copy_input_to(const char* target) {
    std::array<char, 65536> buffer;
    TempFile collected;
    while (const std::size_t count = read_some(STDIN_FILENO, buffer)) {
        collected.write({buffer.data(), count});
    }

    collected.rewind();
    const FileHandle out(::open(target, O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0666));
    if (!out.is_open()) throw std::system_error(errno, std::generic_category(), target);
    while (const std::size_t count = collected.read(buffer)) {
        write_all(out.get(), {buffer.data(), count});
    }
}

int main(int argc, char** argv) {
    if (argc != 2) {
        std::println(stderr, "usage: COMMAND | soakup FILE");
        return 2;
    }
    try {
        copy_input_to(argv[1]);
        return 0;
    } catch (const std::exception& problem) {
        std::println(stderr, "soakup: {}", problem.what());
        return 1;
    }
}
```

`test_temp.cpp`:

```cpp
// test_temp.cpp
#undef NDEBUG
#include <array>
#include <cassert>
#include <fcntl.h>
#include <fstream>
#include <print>
#include <stdexcept>
#include <type_traits>
#include <utility>

#include "safetemp.hpp"

namespace fs = std::filesystem;

static_assert(!std::is_copy_constructible_v<FileHandle> && !std::is_copy_constructible_v<TempFile>);
static_assert(std::is_nothrow_move_constructible_v<FileHandle> && std::is_nothrow_move_constructible_v<TempFile>);

bool is_open(int number) { return ::fcntl(number, F_GETFD) != -1; }

int main() {
    // The file is there, it's private, and it goes away with its owner
    fs::path where;
    {
        TempFile file;
        where = file.path();
        assert(fs::status(where).permissions() == (fs::perms::owner_read | fs::perms::owner_write));
        file.write("hello");
        file.rewind();
        std::array<char, 16> buffer;
        assert(file.read(buffer) == 5 && buffer[0] == 'h');
        assert(file.read(buffer) == 0);
    }
    assert(!fs::exists(where));

    // Moving hands over the job of cleaning up
    int number = -1;
    {
        FileHandle a(::open("/dev/null", O_RDONLY | O_CLOEXEC));
        number = a.get();
        FileHandle b = std::move(a);
        assert(!a.is_open() && b.get() == number);       // reading a again is fine: its promise still holds
        b = FileHandle(::open("/dev/null", O_RDONLY | O_CLOEXEC));
        assert(!is_open(number));                        // the old file was closed
        number = b.get();
    }
    assert(!is_open(number));

    // A folder goes away with everything in it, also when an exception passes by
    try {
        TempFolder folder;
        where = folder.path();
        fs::create_directory(where / "deep");
        std::ofstream(where / "deep" / "file.txt") << "x";
        throw std::runtime_error("something went wrong");
    } catch (const std::runtime_error&) {
        assert(!fs::exists(where));
    }

    // Two of them never share a name
    TempFile one;
    TempFile two;
    assert(one.path() != two.path());
    one = std::move(two);
    assert(fs::exists(one.path()));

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

all: soakup

soakup: soakup.cpp safetemp.cpp safetemp.hpp
	$(CXX) $(SHIP) soakup.cpp safetemp.cpp -o $@

test: test_temp.cpp safetemp.cpp safetemp.hpp
	$(CXX) $(DEV) test_temp.cpp safetemp.cpp -o test_temp
	./test_temp

clean:
	rm -f soakup test_temp
```
:::

> [!CHALLENGE]
> Write a tool `inbox COMMAND...` that makes a `TempFolder`, runs the command inside it, and removes the folder when the command has ended. What should happen to the folder when you press Ctrl+C? Try it before you decide.

## Quick reference

| Need | Write |
|---|---|
| Give back on every way out | a class with a destructor |
| Forbid copying | `T(const T&) = delete; T& operator=(const T&) = delete;` |
| Take over from another object | `T(T&& other) noexcept : x_(std::exchange(other.x_, nothing)) {}` |
| Allow taking | `std::move(object)` |
| One owner for memory | `std::unique_ptr<T> p = std::make_unique<T>(...);` |
| Lend | `const T&` |
| A private temporary file | `mkstemp`, or `mkdtemp` for a folder |

## The habits so far

1. Limit every input, parse completely or refuse. Make wrong objects impossible.
2. **Everything has exactly one owner**, from the moment you get it.
3. **Lend with a reference, give with `std::move`.**
4. **Small types own one thing each. The rest needs no destructor.**
5. **Check and act in one step**, or somebody gets in between.

## Self-check

**Q1.** Why did the log line end up in the diary?

:::answer
The object was copied, and the copy closed the file when it ended. The system gave the same number to the next file that was opened, and the first object kept using it.
:::

**Q2.** What does the rule of zero say?

:::answer
A class should need no destructor, copy or move functions of its own. Let small members own one thing each, and the compiler puts the right functions together.
:::

**Q3.** Why isn't it enough to check that a file name is free before you create the file?

:::answer
Someone can create it between the check and the creation. `mkstemp` does both in one step, and refuses if the name exists.
:::

## Checkpoint

Whatever your program takes, it gives back, on every way out. Next: [CX7](/tracks/cpp-foundations/cx07-emberconf), where you replace a file so that not even a power cut can ruin it.
