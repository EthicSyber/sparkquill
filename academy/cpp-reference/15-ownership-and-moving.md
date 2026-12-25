---
title: Ownership and moving
group: Language
summary: RAII, unique_ptr and shared_ptr, what std::move does, the rule of zero and the rule of five, and wrapping something from the operating system.
---
## Every resource has one owner

Memory, files, locks and connections must be given back exactly once. In C++, an **object** does it: it takes the resource in its constructor and gives it back in its destructor. The destructor runs on every way out of a block: at the end, at a `return`, and when an exception flies past. This is called **RAII**.

| Resource | Owner in the library |
|---|---|
| memory for many items | `std::vector`, `std::string` |
| one object | `std::unique_ptr`, or simply a member |
| a file | `std::ifstream`, `std::ofstream` |
| a lock | `std::scoped_lock` |
| a thread | `std::jthread` |

## unique_ptr and shared_ptr

```cpp
#include <memory>
#include <print>
#include <string>
#include <utility>

struct Job {
    std::string name;
    ~Job() { std::println("{} ends", name); }
};

void finish(std::unique_ptr<Job> job) { std::println("finishing {}", job->name); }

int main() {
    auto job = std::make_unique<Job>("backup");
    finish(std::move(job));
    std::println("{}", job == nullptr);

    auto a = std::make_shared<Job>("report");
    {
        const auto b = a;
        std::println("{} owners", a.use_count());
    }
    std::println("{} owner", a.use_count());
}
```

```text
finishing backup
backup ends
true
2 owners
1 owner
report ends
```

- **`unique_ptr`**: one owner. Costs nothing extra. The first choice, when you need a pointer at all.
- **`shared_ptr`**: the last one deletes. Only when it's really unclear who will be last.
- **`weak_ptr`**: looks at a shared object without keeping it alive. It breaks circles, in which two objects would keep each other alive forever.

Often you need none of them. A plain member or a `std::vector<Job>` owns its objects already.

## What moving does

`std::move` moves nothing. It says: "I don't need this any more, you may take it." The constructor or assignment that receives it does the work.

```cpp
#include <print>
#include <string>
#include <utility>
#include <vector>

int main() {
    std::vector<std::string> list;
    std::string line(1000, 'x');
    list.push_back(line);                // a copy
    list.push_back(std::move(line));     // hands over the memory
    line = "new text";                   // give it a new value before you read it
    std::println("{} {} {}", list[0].size(), list[1].size(), line);
}
```

```text
1000 1000 new text
```

A moved-from object of the library is still valid, but you don't know what's in it. Assign to it or let it end. (`unique_ptr` promises more: it's empty.)

Don't write `return std::move(result);`. The compiler already avoids the copy, and the `move` gets in its way.

## Wrap something from the system

```cpp
#include <unistd.h>
#include <utility>

class FileHandle {
public:
    explicit FileHandle(int number) noexcept : number_(number) {}
    ~FileHandle() { if (number_ >= 0) ::close(number_); }

    FileHandle(FileHandle&& other) noexcept : number_(std::exchange(other.number_, -1)) {}
    FileHandle& operator=(FileHandle&& other) noexcept {
        std::swap(number_, other.number_);
        return *this;
    }
    FileHandle(const FileHandle&) = delete;
    FileHandle& operator=(const FileHandle&) = delete;

    int number() const noexcept { return number_; }

private:
    int number_ = -1;
};

int main() {
    const FileHandle copy(::dup(1));
    return copy.number() >= 0 ? 0 : 1;
}
```

This is the **rule of five**: a class that gives something back by hand has to say what happens when it's copied and moved. Write one such class for each kind of resource, and nothing else in it. All other classes use it as a member and need no destructor: the **rule of zero**.

For a C library, a `unique_ptr` with its own way to delete is often enough:

```cpp
#include <cstdio>
#include <memory>
#include <print>

struct CloseFile {
    void operator()(std::FILE* file) const { std::fclose(file); }
};
using File = std::unique_ptr<std::FILE, CloseFile>;

int main() {
    const File file(std::tmpfile());
    std::println("{}", file != nullptr);
}
```

```text
true
```

## Mistakes to look for

| Code | Problem |
|---|---|
| `delete p;` in your own code | who else has `p`? Use an owner |
| a class with a destructor and no copy functions | a copy gives the resource back twice |
| `shared_ptr<T>(this)` | a second group of owners, so it's deleted twice |
| `p.get()` stored somewhere | dangles when `p` ends |
| `std::scoped_lock(m);` without a name | locks nothing: it makes a new variable called `m` |
