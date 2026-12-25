---
title: "CX10: hashhunt, find duplicate files"
group: "Part 3: Files, threads and strangers"
summary: Search a whole folder with many threads, and learn threads, mutexes, atomics, stopping cleanly and ThreadSanitizer.
---
## What you'll build

`hashhunt` finds files with the same contents, whatever their names are, and tells you how much space they waste:

```text
$ ./hashhunt photos
3 files with the same 48213 bytes:
  photos/2026/beach/sea.jpg
  photos/backup/old-sea.jpg
  photos/sea-copy.jpg
6 files. Groups of duplicates: 1. Could be saved: 96426 bytes.
```

It uses all the processor cores you have, and Ctrl+C stops it cleanly. It never deletes anything. That decision is yours.

## What you'll learn

- Threads: several parts of your program running at the same time
- **Data races**, the bug that shows up only sometimes, and ThreadSanitizer, which sees it even when the result looks right
- `std::atomic` and `std::mutex`, and when to use which
- Spreading work so that there's hardly anything to lock
- Stopping cleanly, and errors inside a thread
- Walking through folders with links, loops, and files that vanish

## Step 1: a second pair of hands

Your computer has several processor cores, and so far your programs have used one. A **thread** is a part of your program that runs on its own, at the same time as the others. All threads of a program see the same memory. That's what makes them fast, and what makes them dangerous.

```cpp
#include <print>
#include <thread>

int main() {
    std::thread helper([] { std::println("hello from the helper"); });
    helper.join();
}
```

`join` waits until the thread is done. Every thread must be joined before its object goes away, or the program is ended on the spot. You know this kind of rule from [CX6](/tracks/cpp-foundations/cx06-safetemp): something you have to give back, on every way out. So it gets an owner.

## Step 2: the careless version

Four threads count to 250,000 each. Together that's a million:

```cpp
// naive.cpp - four threads count together
#include <print>
#include <thread>
#include <vector>

int main() {
    int counted = 0;
    std::vector<std::thread> threads;
    for (int t = 0; t < 4; t++) {
        threads.emplace_back([&counted] {
            for (int i = 0; i < 250'000; i++) counted++;
        });
    }
    for (std::thread& thread : threads) thread.join();
    std::println("{}", counted);
}
```

```text
$ ./naive
559196
$ ./naive
541418
$ ./naive
548726
```

It should be 1,000,000, and every run says something else. Now and then a run even gets it right, and that's the worst part: test it once at the right moment, and you'll ship it.

`counted++` is really three steps: read the number, add one, write it back. If two threads read 41 at the same time, both write 42, and one of the counts is lost.

This is a **data race**: two threads use the same variable at the same time, and at least one of them writes. In C++ it's undefined behavior. The result isn't just "a bit off". The compiler assumes that it never happens, and anything can follow. In a map or a vector, a data race destroys the container.

The nets from [CX0](/tracks/cpp-foundations/cx00-setup) don't see it. There's another one that does, **ThreadSanitizer**:

```text
$ g++-14 -std=c++23 -g -fsanitize=thread naive.cpp -o naive
$ ./naive
...
WARNING: ThreadSanitizer: data race (pid=14208)
  Read of size 4 at 0x7fff7f094818 by thread T2:
    #0 operator() /home/ada/cx10/naive.cpp:11 (naive+0x4ac8) (BuildId: a6b20a736ef290f14ea6c65f08b9fcde4b3e2b7b)
...
  Previous write of size 4 at 0x7fff7f094818 by thread T1:
    #0 operator() /home/ada/cx10/naive.cpp:11 (naive+0x4ad6) (BuildId: a6b20a736ef290f14ea6c65f08b9fcde4b3e2b7b)
...
SUMMARY: ThreadSanitizer: data race /home/ada/cx10/naive.cpp:11 in operator()
...
WARNING: ThreadSanitizer: data race (pid=14208)
  Write of size 4 at 0x7fff7f094818 by thread T3:
    #0 operator() /home/ada/cx10/naive.cpp:11 (naive+0x4ad6) (BuildId: a6b20a736ef290f14ea6c65f08b9fcde4b3e2b7b)
...
  Previous write of size 4 at 0x7fff7f094818 by thread T2:
    #0 operator() /home/ada/cx10/naive.cpp:11 (naive+0x4ad6) (BuildId: a6b20a736ef290f14ea6c65f08b9fcde4b3e2b7b)
...
SUMMARY: ThreadSanitizer: data race /home/ada/cx10/naive.cpp:11 in operator()
...
```

It names both threads and both lines. It reports the race even in a run where the total happens to be right, because it watches **who touched what without agreeing on it**, not the result. It only sees code that really ran, so your tests have to run it. And it can't be combined with AddressSanitizer, so you build your tests twice.

> [!NOTE]
> If a program built with it stops with "unexpected memory mapping", an older ThreadSanitizer is quarreling with a newer Linux. Start it with `setarch -R ./program`.

## Step 3: three ways to share

**Atomic.** For a single number or a flag, `std::atomic<int>` does the reading, adding and writing in one step that nobody can interrupt:

```cpp
// (excerpt)
std::atomic<int> counted = 0;
counted++;                         // safe from any number of threads
```

It protects exactly one step. `if (counted < 10) counted++;` is **two** steps, and another thread can get in between. You've met that gap before: in CX6 it was the gap between "is this name free?" and creating the file.

**Mutex.** When several things have to change together, use a lock. Only one thread at a time can hold a `std::mutex`, and the others wait. `std::scoped_lock` takes it and gives it back at the end of the block, also when an exception flies past.

But a mutex next to a variable protects nothing by itself. Everybody has to remember to lock it. So put both into one class, and make forgetting impossible:

```cpp
// workers.hpp (excerpt)
// A value that can only be reached while its lock is held.
template <typename T>
class Guarded {
public:
    template <typename Use>
    auto with(Use use) {
        const std::scoped_lock lock(mutex_);
        return use(value_);
    }

private:
    std::mutex mutex_;
    T value_{};
};
```

The value is private, and the only way to it is through `with`, which holds the lock. You hand in a function, and it gets the value:

```cpp
// (excerpt)
Guarded<std::vector<std::string>> problems;
problems.with([&](auto& list) { list.push_back("can't read cat.jpg"); });
```

> [!PITFALL]
> Don't let a pointer or a reference to the value out of the function. The lock ends there, and what you took out is unprotected again.

**Don't share.** The best way of all. If every thread works on its own data, there's no race and no waiting. `hashhunt` does most of its work like this.

## Step 4: two locks, and nobody moves

A lock brings its own bug. This program works. For now:

```cpp
// deadlock.cpp - two locks, taken in a different order
#include <mutex>
#include <print>
#include <thread>

std::mutex files;
std::mutex totals;

void add() {
    const std::scoped_lock first(files);
    const std::scoped_lock second(totals);
}

void report() {
    const std::scoped_lock first(totals);
    const std::scoped_lock second(files);
}

int main() {
    std::thread a(add);
    a.join();
    std::thread b(report);
    b.join();
    std::println("done");
}
```

`add` takes `files` and then `totals`. `report` takes `totals` and then `files`. If both run at the same moment, each holds one lock and waits for the other one, forever. That's a **deadlock**. Here the threads run one after the other, so nothing happens. ThreadSanitizer sees it anyway:

```text
$ g++-14 -std=c++23 -g -fsanitize=thread deadlock.cpp -o deadlock
$ ./deadlock
...
WARNING: ThreadSanitizer: lock-order-inversion (potential deadlock) (pid=14231)
  Cycle in lock order graph: M0 (0x55ef2b868040) => M1 (0x55ef2b868080) => M0
...
done
...
```

Take both in one step, `const std::scoped_lock both(files, totals);`, and the library finds an order that works. Better still, hold only one lock at a time and hold it briefly. And never call a function that somebody else handed you while you hold a lock, unless you know what it does. `Guarded` breaks that rule on purpose, so keep the functions you give it short.

## Step 5: spread the work

Now the tool. The slow part is reading every file. That's a list of jobs: file 0, file 1, file 2. Each thread takes the next number until there are none left:

```cpp
// workers.hpp (excerpt)
template <typename Job>
void for_each_job(std::size_t count, unsigned threads, const std::atomic<bool>& stop, Job job) {
    std::atomic<std::size_t> next = 0;
    std::atomic<bool> failed = false;
    Guarded<std::exception_ptr> problem;

    const auto work = [&]() noexcept {
        while (!stop && !failed) {
            const std::size_t mine = next++;                 // each number goes to exactly one thread
            if (mine >= count) return;
            try {
                job(mine);
            } catch (...) {
                failed = true;
                problem.with([](std::exception_ptr& first) { if (!first) first = std::current_exception(); });
            }
        }
    };

    {
        Crew crew;
        try {
            for (unsigned i = 1; i < threads; i++) crew.add(work);
        } catch (...) {                                      // no more threads to be had
            failed = true;
            throw;
        }
        work();                                              // this thread helps too
    }                                                        // here all of them are joined

    const std::exception_ptr first = problem.with([](const std::exception_ptr& p) { return p; });
    if (first) std::rethrow_exception(first);
}
```

- **`next++` on an atomic** hands every number to exactly one thread. A thread that gets a small file comes back sooner and takes more. Nobody has to plan it.
- **`Crew` owns the threads** and joins them in its destructor. Even if the system refuses to start the fifth thread, the first four are waited for.
- **An exception must not leave a thread.** If it does, the whole program ends. So it's caught, kept in a `std::exception_ptr`, and thrown again in the thread that called.
- **`stop` is looked at before every job.** You can't kill a thread from outside, and that's good, since it might be holding a lock. You can only ask, and the thread has to listen.

And here's how the hashes are made without a single lock:

```cpp
// hunt.cpp (excerpt)
    std::vector<std::optional<std::uint64_t>> hashes(files.size());
    for_each_job(files.size(), threads, stop, [&](std::size_t i) { hashes[i] = hash(files[i].path); });
```

The vector gets its full size **before** the threads start. Each job writes only to its own place. Different places in a vector are different variables, so there's no race. (`std::vector<bool>` is the exception: it packs eight of them into one byte.)

> [!NOTE]
> C++20 has `std::jthread`, which joins by itself, and `std::stop_token` for asking it to stop. GCC has both. In Clang's library they were switched off by default for years, also on the Mac, so this lesson uses `std::thread` and builds the two small things it needs. If your compiler has `jthread`, use it.

## Step 6: "maybe" isn't "yes"

Comparing every file with every other one would take forever. `hashhunt` narrows it down in three steps:

1. **Size.** Files of different sizes can't be equal. That sorts out most of them, without reading a single byte.
2. **Hash.** A hash boils the contents of a file down to one number. Equal files always have equal hashes.
3. **Compare.** But different files **can** have equal hashes too. So whatever is still together is compared byte by byte.

The third step is easy to leave out. By accident, two files hardly ever share a 64-bit hash. On purpose, with a simple hash like this one, it can be arranged. Someone who can put a file into your folder could make it look like a copy of an important one, and you'd delete the wrong one. **A fast check may say no. Only a real one may say yes.**

The test proves it with the worst hash there is, one that says 7 for every file. `hashhunt` gets slow with it, but the answer is still right:

```cpp
// test_hunt.cpp (excerpt)
    // The same answer with one thread and with many, and even with the worst possible hash
    const Hash worst = [](const fs::path&) { return std::optional<std::uint64_t>(7); };
    for (const unsigned threads : {1u, 4u, 16u}) {
        for (const Hash& hash : {Hash(hash_file), worst}) {
            const Result result = find_duplicates(found.files, threads, go_on, hash);
            assert(result.complete && result.problems.empty() && result.groups.size() == 2);
            assert(result.groups[0].size() == 2 && result.groups[0][0].path.filename() == "a.txt");
            assert(result.groups[1].size() == 2 && result.groups[1][0].path.filename() == "big2");
        }
    }
```

It also runs with 1, 4 and 16 threads and expects the same answer each time. Threads finish in a different order in every run, so the results are sorted at the end. **A program with threads should give the same answer as one without.**

## Step 7: a folder is a wild place

```cpp
// hunt.cpp (excerpt)
Survey survey(const fs::path& folder, const std::atomic<bool>& stop) {
    Survey found;
    std::vector<fs::path> todo = {folder};
    while (!todo.empty() && !stop) {
        const fs::path here = std::move(todo.back());
        todo.pop_back();
        std::error_code error;
        fs::directory_iterator entry(here, error);
        while (!error && entry != fs::directory_iterator()) {
            std::error_code gone;                            // files may vanish while we look
            const fs::file_status status = entry->symlink_status(gone);
            if (!gone && fs::is_directory(status)) {
                todo.push_back(entry->path());
            } else if (!gone && fs::is_regular_file(status)) {
                const std::uintmax_t size = entry->file_size(gone);
                if (!gone) found.files.push_back(File{entry->path(), size});
```

- **Links aren't followed.** A link can point back to a folder above it, and the search would go in circles. It can also point out of the folder you were asked to search.
- **Only normal files.** Some names in a folder aren't files at all. Opening a *pipe* waits until somebody writes into it, maybe forever.
- **Files vanish.** Between seeing a name and asking for its size, anyone can delete the file. So every question can fail, and the `std::error_code` keeps one missing file from ending the whole search.
- **No function that calls itself.** The folders still to visit are kept in a list. Someone can nest folders a hundred thousand deep, and a function that calls itself for each one would run out of stack.

What couldn't be read is **reported**. "No duplicates found" and "I wasn't allowed to look" are different answers.

## Step 8: Ctrl+C

When you press Ctrl+C, the system sends the program a **signal** and interrupts it wherever it is, maybe in the middle of a `push_back`. The function that handles a signal may do almost nothing: no printing, no memory, no locks. Setting an atomic flag is allowed:

```cpp
// hashhunt.cpp (excerpt)
std::atomic<bool> stop = false;
static_assert(std::atomic<bool>::is_always_lock_free);       // only then may a signal handler use it

extern "C" void on_signal(int) { stop = true; }
```

The threads see the flag, finish the file they're reading, and stop taking new ones. Then `main` says that this isn't everything, and returns 130, the usual number for "ended by Ctrl+C". An answer that's incomplete must say so.

## Step 9: test it twice

```text
$ make test
...
all tests passed
$ make race
...
all tests passed
```

The first run has AddressSanitizer on, the second one ThreadSanitizer. A test for threads should have many threads, many small jobs, and an error and a stop in the middle, because that's where races hide.

## Practice

**1.** This is supposed to let in no more than 100 visitors. What's wrong, and how do you fix it with an atomic?

```cpp
// (excerpt)
std::atomic<int> inside = 0;

bool enter() {
    if (inside >= 100) return false;
    inside++;
    return true;
}
```

:::solution
Two threads can both see 99 and both go in. Checking and counting must be one step:

```cpp
// (excerpt)
bool enter() {
    if (++inside <= 100) return true;    // the new number belongs to this thread alone
    inside--;
    return false;
}
```

Every thread gets a number of its own from `++inside`, so only 100 of them can get one up to 100. For a moment the counter may show more than are really inside. Where that matters, use a lock.
:::

**2.** Why does `find_duplicates` compare the files outside of `shared.with`, and take the lock only at the end?

:::answer
Comparing means reading files, which is slow. If it happened under the lock, all the other threads would wait, and you'd have many threads that work one after the other. Do the slow part with your own data, and take the lock only to hand over the result.
:::

**3.** A colleague fixes a race by adding `std::this_thread::sleep_for(100ms)` so that "the other thread is surely done". What do you say?

:::answer
That it hides the race and doesn't remove it. On a busy computer, 100 milliseconds aren't enough. Wait for the event itself: `join` the thread, or use a lock. ThreadSanitizer would still report the race.
:::

## Project solution

> [!PROJECT]
> Build `hashhunt FOLDER`:
> 1. it finds all groups of files with the same contents and compares them byte by byte before it says so;
> 2. the answer is the same with any number of threads;
> 3. links aren't followed, and only normal files are opened;
> 4. files that can't be read are reported and don't stop the search;
> 5. Ctrl+C stops it cleanly, and it says that the answer is incomplete;
> 6. it changes nothing, and the tests pass with AddressSanitizer and with ThreadSanitizer.

:::solution Project solution
`workers.hpp`:

```cpp
// workers.hpp - many threads for one list of jobs
#ifndef WORKERS_HPP
#define WORKERS_HPP

#include <algorithm>
#include <atomic>
#include <cstddef>
#include <exception>
#include <mutex>
#include <thread>
#include <utility>
#include <vector>

// A value that can only be reached while its lock is held.
template <typename T>
class Guarded {
public:
    template <typename Use>
    auto with(Use use) {
        const std::scoped_lock lock(mutex_);
        return use(value_);
    }

private:
    std::mutex mutex_;
    T value_{};
};

// Threads that are always joined, also when an exception flies past.
class Crew {
public:
    Crew() = default;
    Crew(const Crew&) = delete;
    Crew& operator=(const Crew&) = delete;
    ~Crew() { join(); }

    template <typename Work>
    void add(Work work) { threads_.emplace_back(std::move(work)); }

    void join() {
        for (std::thread& thread : threads_) thread.join();
        threads_.clear();
    }

private:
    std::vector<std::thread> threads_;
};

// Calls job(0), job(1) ... job(count - 1), spread over the threads, and returns when all are done.
// When stop turns true, no new job starts. The first exception of a job stops the others and is thrown here.
template <typename Job>
void for_each_job(std::size_t count, unsigned threads, const std::atomic<bool>& stop, Job job) {
    std::atomic<std::size_t> next = 0;
    std::atomic<bool> failed = false;
    Guarded<std::exception_ptr> problem;

    const auto work = [&]() noexcept {
        while (!stop && !failed) {
            const std::size_t mine = next++;                 // each number goes to exactly one thread
            if (mine >= count) return;
            try {
                job(mine);
            } catch (...) {
                failed = true;
                problem.with([](std::exception_ptr& first) { if (!first) first = std::current_exception(); });
            }
        }
    };

    {
        Crew crew;
        try {
            for (unsigned i = 1; i < threads; i++) crew.add(work);
        } catch (...) {                                      // no more threads to be had
            failed = true;
            throw;
        }
        work();                                              // this thread helps too
    }                                                        // here all of them are joined

    const std::exception_ptr first = problem.with([](const std::exception_ptr& p) { return p; });
    if (first) std::rethrow_exception(first);
}

#endif
```

`hunt.hpp`:

```cpp
// hunt.hpp - find files with the same contents
#ifndef HUNT_HPP
#define HUNT_HPP

#include <atomic>
#include <cstdint>
#include <filesystem>
#include <functional>
#include <optional>
#include <string>
#include <vector>

struct File {
    std::filesystem::path path;
    std::uintmax_t size = 0;
};

struct Survey {
    std::vector<File> files;
    std::vector<std::string> problems;       // what couldn't be read
};

struct Result {
    std::vector<std::vector<File>> groups;   // files in one group have the same contents
    std::vector<std::string> problems;
    bool complete = true;                    // false when it was stopped
};

using Hash = std::function<std::optional<std::uint64_t>(const std::filesystem::path&)>;

// All normal files below folder. Links are not followed.
Survey survey(const std::filesystem::path& folder, const std::atomic<bool>& stop);

// A short number for the contents. Equal files have equal numbers, but not the other way round.
std::optional<std::uint64_t> hash_file(const std::filesystem::path& path);

// Compares two files byte by byte. Nothing if one of them can't be read.
std::optional<bool> same_contents(const std::filesystem::path& a, const std::filesystem::path& b);

Result find_duplicates(std::vector<File> files, unsigned threads, const std::atomic<bool>& stop, const Hash& hash = hash_file);

std::string printable(const std::filesystem::path& path);

#endif
```

`hunt.cpp`:

```cpp
// hunt.cpp
#include "hunt.hpp"

#include <algorithm>
#include <array>
#include <format>
#include <fstream>
#include <iterator>
#include <map>
#include <span>
#include <system_error>
#include <utility>

#include "workers.hpp"

namespace fs = std::filesystem;

namespace {

using Buffer = std::array<char, 65536>;

// The next piece of the file, or nothing if reading failed. Empty at the end.
std::optional<std::span<const char>> next_piece(std::ifstream& file, Buffer& buffer) {
    file.read(buffer.data(), std::ssize(buffer));
    if (file.bad()) return std::nullopt;
    return std::span<const char>(buffer.data(), static_cast<std::size_t>(file.gcount()));
}

// Splits files that share a size and a hash into groups that are really equal.
std::vector<std::vector<File>> split(const std::vector<File>& files, const std::atomic<bool>& stop, std::vector<std::string>& problems) {
    std::vector<std::vector<File>> groups;
    for (const File& file : files) {
        bool placed = false;
        for (std::vector<File>& group : groups) {
            if (stop) return {};
            const std::optional<bool> same = same_contents(group.front().path, file.path);
            if (!same) {
                problems.push_back(std::format("can't compare {}", printable(file.path)));
                placed = true;                               // unknown is not equal: leave it out
                break;
            }
            if (*same) {
                group.push_back(file);
                placed = true;
                break;
            }
        }
        if (!placed) groups.push_back({file});
    }
    std::erase_if(groups, [](const auto& group) { return group.size() < 2; });
    return groups;
}

}  // namespace

std::string printable(const fs::path& path) {
    std::string result;
    for (const char c : path.string()) {
        const auto byte = static_cast<unsigned char>(c);
        if (byte < 0x20 || byte == 0x7f) {
            result += std::format("\\x{:02x}", byte);
        } else {
            result += c;
        }
    }
    return result;
}

Survey survey(const fs::path& folder, const std::atomic<bool>& stop) {
    Survey found;
    std::vector<fs::path> todo = {folder};
    while (!todo.empty() && !stop) {
        const fs::path here = std::move(todo.back());
        todo.pop_back();
        std::error_code error;
        fs::directory_iterator entry(here, error);
        while (!error && entry != fs::directory_iterator()) {
            std::error_code gone;                            // files may vanish while we look
            const fs::file_status status = entry->symlink_status(gone);
            if (!gone && fs::is_directory(status)) {
                todo.push_back(entry->path());
            } else if (!gone && fs::is_regular_file(status)) {
                const std::uintmax_t size = entry->file_size(gone);
                if (!gone) found.files.push_back(File{entry->path(), size});
            }
            if (gone) found.problems.push_back(std::format("{}: {}", printable(entry->path()), gone.message()));
            entry.increment(error);
        }
        if (error) found.problems.push_back(std::format("{}: {}", printable(here), error.message()));
    }
    return found;
}

std::optional<std::uint64_t> hash_file(const fs::path& path) {
    std::ifstream file(path, std::ios::binary);
    if (!file) return std::nullopt;
    Buffer buffer;
    std::uint64_t hash = 0xcbf29ce484222325;                 // FNV-1a
    while (true) {
        const auto piece = next_piece(file, buffer);
        if (!piece) return std::nullopt;
        if (piece->empty()) return hash;
        for (const char c : *piece) hash = (hash ^ static_cast<unsigned char>(c)) * 0x100000001b3;
    }
}

std::optional<bool> same_contents(const fs::path& a, const fs::path& b) {
    std::ifstream file_a(a, std::ios::binary);
    std::ifstream file_b(b, std::ios::binary);
    if (!file_a || !file_b) return std::nullopt;
    Buffer buffer_a;
    Buffer buffer_b;
    while (true) {
        const auto piece_a = next_piece(file_a, buffer_a);
        const auto piece_b = next_piece(file_b, buffer_b);
        if (!piece_a || !piece_b) return std::nullopt;
        if (!std::ranges::equal(*piece_a, *piece_b)) return false;
        if (piece_a->empty()) return true;
    }
}

Result find_duplicates(std::vector<File> files, unsigned threads, const std::atomic<bool>& stop, const Hash& hash) {
    Result result;

    // 1. Only files of the same size can be equal. Empty files are left out.
    std::map<std::uintmax_t, std::size_t> sizes;
    for (const File& file : files) sizes[file.size]++;
    std::erase_if(files, [&](const File& file) { return file.size == 0 || sizes[file.size] < 2; });

    // 2. Hash those. Every thread writes only to the places of its own jobs, so there is nothing to lock.
    std::vector<std::optional<std::uint64_t>> hashes(files.size());
    for_each_job(files.size(), threads, stop, [&](std::size_t i) { hashes[i] = hash(files[i].path); });
    if (stop) {
        result.complete = false;
        return result;
    }

    std::map<std::pair<std::uintmax_t, std::uint64_t>, std::vector<File>> alike;
    for (std::size_t i = 0; i < files.size(); i++) {
        if (hashes[i]) {
            alike[{files[i].size, *hashes[i]}].push_back(files[i]);
        } else {
            result.problems.push_back(std::format("can't read {}", printable(files[i].path)));
        }
    }

    // 3. A hash only says "maybe". Compare byte by byte before calling them equal.
    std::vector<std::vector<File>> candidates;
    for (auto& [key, group] : alike) {
        if (group.size() > 1) candidates.push_back(std::move(group));
    }
    Guarded<Result> shared;
    for_each_job(candidates.size(), threads, stop, [&](std::size_t i) {
        std::vector<std::string> problems;
        std::vector<std::vector<File>> groups = split(candidates[i], stop, problems);       // slow, so without the lock
        shared.with([&](Result& all) {
            std::ranges::move(groups, std::back_inserter(all.groups));
            std::ranges::move(problems, std::back_inserter(all.problems));
        });
    });
    shared.with([&](Result& all) {
        result.groups = std::move(all.groups);
        std::ranges::move(all.problems, std::back_inserter(result.problems));
    });
    result.complete = !stop;

    // The threads finish in any order. Sort, so that the same files always give the same answer.
    for (auto& group : result.groups) std::ranges::sort(group, {}, &File::path);
    // clang-tidy fears that sort looks at a group it has moved away. The standard rules that out.
    // NOLINTNEXTLINE(clang-analyzer-cplusplus.Move)
    std::ranges::sort(result.groups, {}, [](const auto& group) { return group.front().path; });
    std::ranges::sort(result.problems);
    return result;
}
```

`hashhunt.cpp`:

```cpp
// hashhunt.cpp - which files are here more than once?
#include <algorithm>
#include <atomic>
#include <csignal>
#include <exception>
#include <print>
#include <thread>
#include <utility>

#include "hunt.hpp"

namespace {

std::atomic<bool> stop = false;
static_assert(std::atomic<bool>::is_always_lock_free);       // only then may a signal handler use it

extern "C" void on_signal(int) { stop = true; }

}  // namespace

int main(int argc, char** argv) {
    if (argc != 2) {
        std::println(stderr, "usage: hashhunt FOLDER");
        return 2;
    }
    if (std::signal(SIGINT, on_signal) == SIG_ERR || std::signal(SIGTERM, on_signal) == SIG_ERR) {
        std::println(stderr, "hashhunt: Ctrl+C won't stop this cleanly");
    }
    try {
        const unsigned threads = std::clamp(std::thread::hardware_concurrency(), 1u, 16u);
        Survey found = survey(argv[1], stop);
        const std::size_t count = found.files.size();
        const Result result = find_duplicates(std::move(found.files), threads, stop);

        std::uintmax_t wasted = 0;
        for (const auto& group : result.groups) {
            std::println("{} files with the same {} bytes:", group.size(), group.front().size);
            for (const File& file : group) std::println("  {}", printable(file.path));
            wasted += group.front().size * (group.size() - 1);
        }
        for (const std::string& problem : found.problems) std::println(stderr, "! {}", problem);
        for (const std::string& problem : result.problems) std::println(stderr, "! {}", problem);
        std::println("{} files. Groups of duplicates: {}. Could be saved: {} bytes.", count, result.groups.size(), wasted);
        if (!result.complete) {
            std::println(stderr, "hashhunt: stopped early, so this is not everything");
            return 130;
        }
        return found.problems.empty() && result.problems.empty() ? 0 : 1;
    } catch (const std::exception& problem) {
        std::println(stderr, "hashhunt: {}", problem.what());
        return 2;
    }
}
```

`test_hunt.cpp`:

```cpp
// test_hunt.cpp
#undef NDEBUG
#include <cassert>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <print>
#include <stdexcept>
#include <string>

#include <sys/stat.h>

#include "hunt.hpp"
#include "workers.hpp"

namespace fs = std::filesystem;

class Folder {
public:
    Folder() {
        std::string name = (fs::temp_directory_path() / "hunt-XXXXXX").string();
        assert(mkdtemp(name.data()) != nullptr);
        path_ = name;
    }
    Folder(const Folder&) = delete;
    Folder& operator=(const Folder&) = delete;
    ~Folder() {
        std::error_code ignored;
        fs::remove_all(path_, ignored);
    }
    fs::path write(const std::string& name, const std::string& contents) const {
        const fs::path path = path_ / name;
        fs::create_directories(path.parent_path());
        std::ofstream(path, std::ios::binary) << contents;
        return path;
    }
    const fs::path& path() const { return path_; }

private:
    fs::path path_;
};

int main() {
    const std::atomic<bool> go_on = false;   // nobody stops these

    // Every job runs exactly once, with any number of threads
    for (const unsigned threads : {1u, 2u, 3u, 8u}) {
        for (const std::size_t count : {0uz, 1uz, 2uz, 1000uz}) {
            std::vector<int> runs(count);
            for_each_job(count, threads, go_on, [&](std::size_t i) { runs[i]++; });
            for (const int n : runs) assert(n == 1);
        }
    }

    // A counter behind a lock loses nothing
    Guarded<int> total;
    for_each_job(10'000, 8, go_on, [&](std::size_t) { total.with([](int& n) { n++; }); });
    assert(total.with([](int n) { return n; }) == 10'000);

    // An exception in a thread arrives here
    bool caught = false;
    try {
        for_each_job(1000, 4, go_on, [](std::size_t i) { if (i == 500) throw std::runtime_error("job 500"); });
    } catch (const std::runtime_error& problem) {
        caught = std::string(problem.what()) == "job 500";
    }
    assert(caught);

    // After stop, no job starts
    std::atomic<bool> stop = false;
    std::atomic<int> done = 0;
    for_each_job(1'000'000, 4, stop, [&](std::size_t) { if (++done == 100) stop = true; });
    assert(done >= 100 && done < 1000);

    // Real files
    const Folder folder;
    const std::string big(200'000, 'x');
    folder.write("a.txt", "same");
    folder.write("deep/er/b.txt", "same");
    folder.write("c.txt", "diff");
    folder.write("empty1", "");
    folder.write("empty2", "");
    folder.write("big1", big + "1");
    folder.write("big2", big + "2");
    folder.write("big3", big + "2");
    fs::create_symlink(folder.path() / "a.txt", folder.path() / "link");
    fs::create_directory_symlink(folder.path(), folder.path() / "loop");
    assert(mkfifo((folder.path() / "pipe").c_str(), 0600) == 0);         // opening this would wait forever

    const Survey found = survey(folder.path(), go_on);
    assert(found.files.size() == 8 && found.problems.empty());
    assert(!survey(folder.path() / "missing", go_on).problems.empty());

    // The same answer with one thread and with many, and even with the worst possible hash
    const Hash worst = [](const fs::path&) { return std::optional<std::uint64_t>(7); };
    for (const unsigned threads : {1u, 4u, 16u}) {
        for (const Hash& hash : {Hash(hash_file), worst}) {
            const Result result = find_duplicates(found.files, threads, go_on, hash);
            assert(result.complete && result.problems.empty() && result.groups.size() == 2);
            assert(result.groups[0].size() == 2 && result.groups[0][0].path.filename() == "a.txt");
            assert(result.groups[1].size() == 2 && result.groups[1][0].path.filename() == "big2");
        }
    }

    // A file that is gone when its turn comes
    const std::vector<File> files = found.files;
    fs::remove(folder.path() / "c.txt");
    assert(find_duplicates(files, 4, go_on).problems.size() == 1);

    // Stopped before the start
    stop = true;
    assert(!find_duplicates(files, 4, stop).complete);

    assert(printable("a\nb\x1b[2J") == "a\\x0ab\\x1b[2J");
    std::println("all tests passed");
}
```

`Makefile`:

```makefile
# Makefile
CXX      ?= c++
WARN     := -std=c++23 -Wall -Wextra -Wpedantic -Wshadow -Wconversion -pthread
CHECKED  := -D_GLIBCXX_ASSERTIONS -D_LIBCPP_HARDENING_MODE=_LIBCPP_HARDENING_MODE_FAST
DEV      := $(WARN) $(CHECKED) -g -fsanitize=address,undefined -fno-sanitize-recover=all
RACE     := $(WARN) -O1 -g -fsanitize=thread
SHIP     := $(WARN) $(CHECKED) -O2 -U_FORTIFY_SOURCE -D_FORTIFY_SOURCE=3 -fstack-protector-strong

.PHONY: all test race clean

all: hashhunt

hashhunt: hashhunt.cpp hunt.cpp hunt.hpp workers.hpp
	$(CXX) $(SHIP) hashhunt.cpp hunt.cpp -o $@

test: test_hunt.cpp hunt.cpp hunt.hpp workers.hpp
	$(CXX) $(DEV) test_hunt.cpp hunt.cpp -o test_hunt
	./test_hunt

race: test_hunt.cpp hunt.cpp hunt.hpp workers.hpp
	$(CXX) $(RACE) test_hunt.cpp hunt.cpp -o test_race
	./test_race

clean:
	rm -f hashhunt test_hunt test_race
```

The line with `NOLINTNEXTLINE` is for a tool you'll meet in [CX11](/tracks/cpp-foundations/cx11-ship-it).
:::

> [!CHALLENGE]
> Two names can belong to one and the same file, which is called a *hard link*. `hashhunt` calls them duplicates, but deleting one of them saves nothing. Find out with `std::filesystem::equivalent`, and show them apart from real copies.

## Quick reference

| Need | Write |
|---|---|
| Start a thread, wait for it | `std::thread t(work);` `t.join();` |
| One shared number or flag | `std::atomic<int>`, `std::atomic<bool>` |
| Several things that change together | `std::mutex` and `std::scoped_lock` |
| Two locks | `std::scoped_lock both(a, b);` |
| Keep an exception for later | `std::current_exception()`, `std::rethrow_exception(p)` |
| How many cores? | `std::thread::hardware_concurrency()`, which may say 0 |
| Find data races | `-fsanitize=thread` |
| Link or file? | `symlink_status()`, which doesn't follow links |

## The habits so far

1. Everything has exactly one owner, threads included.
2. A size from outside is a claim. Every loop and every list needs an upper limit.
3. **Don't share. If you must, lock, and make forgetting impossible.**
4. **One step, or it can be interrupted.** Check and act belong together.
5. **A fast check may say no. Only a real one may say yes.**
6. **Ask threads to stop, and say when an answer is incomplete.**
7. **Test threads with ThreadSanitizer**, since a right result proves nothing.

## Self-check

**Q1.** The careless counter sometimes gives the right total. Is it right in those runs?

:::answer
No. The race is there in every run. In some, the threads just didn't get in each other's way. It's undefined behavior all the same.
:::

**Q2.** Why can all the threads write into the vector `hashes` without a lock?

:::answer
Every job writes to a place of its own, and the vector doesn't change its size while the threads run. Two threads never use the same variable.
:::

**Q3.** Why does a signal handler only set a flag?

:::answer
The signal can interrupt the program anywhere, also while it holds a lock or is changing the memory lists. Printing or using memory at that moment could wait forever or do damage. The normal code looks at the flag and does the work.
:::

## Checkpoint

Your programs can use the whole computer and still give one right answer. One step is left: [CX11](/tracks/cpp-foundations/cx11-ship-it), where you turn your tools into a project that other people can build, check and trust.
