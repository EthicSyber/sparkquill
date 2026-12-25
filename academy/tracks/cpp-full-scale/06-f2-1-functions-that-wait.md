---
title: "F2.1: Functions that wait"
group: "Level 2: Running (emberlure)"
summary: Start a decoy server that talks to thousands of visitors in one thread - with coroutines, a loop that wakes them, and a network that only exists in the tests.
decks: [cpp]
labs: [linux-networking]
tags: [cpp, networking, concurrency, secure-coding]
---
## What you'll build

Every computer on the internet gets visitors who try the door. Programs go from address to address, day and night, and try `root` with `123456`, `admin` with `admin`. If they get in, they install something.

A **honeypot** is a decoy for them: a server that looks weak and has nothing in it. Nobody has a good reason to talk to it, so everybody who does is worth a look. Companies put them into their own networks. When someone tries passwords there, they know that somebody is inside who shouldn't be.

In this level you build one. **emberlure** pretends to be an old camera, and writes down what its visitors do. Today it asks for a name and a password:

```text
$ emberlure 127.0.0.1 2323
waiting for visitors
{"time":"2026-12-25T21:43:58Z","visit":1,"event":"came","address":"127.0.0.1"}
{"time":"2026-12-25T21:43:58Z","visit":1,"event":"password","name":"root","password":"123456"}
{"time":"2026-12-25T21:44:04Z","visit":1,"event":"left"}
```

To be a visitor yourself, open a second terminal:

```text
$ nc 127.0.0.1 2323
cam-gw-02 login: root
Password: 123456
```

> [!PITFALL]
> `127.0.0.1` is your own computer, and all lessons stay there. A decoy that's open to others belongs in a network that's yours, or where you have permission in writing. It attracts people who mean harm. F2.4 shows how to lock it up first.

## What you'll learn

- Why waiting is the main problem of a server
- **Coroutines**: functions that can stop in the middle and go on later
- What `co_await` really does, with a `Task` of your own
- Testing a server without a network and without a clock

A few words that you need: a **socket** is a connection as the program sees it, a number to read from and write to. A **listener** is a socket that gives you new connections.

## Break it: one visitor at a time

The obvious server takes a visitor, talks to them, and takes the next one:

```cpp
#include <arpa/inet.h>
#include <cstdio>
#include <print>
#include <string>
#include <sys/socket.h>
#include <unistd.h>

std::string line(int visitor) {
    std::string text;
    for (char c = 0; read(visitor, &c, 1) == 1 && c != '\n';) text += c;
    return text;
}

int main() {
    const int door = socket(AF_INET, SOCK_STREAM, 0);
    sockaddr_in here{};
    here.sin_family = AF_INET;
    here.sin_port = htons(2323);
    inet_pton(AF_INET, "127.0.0.1", &here.sin_addr);
    if (bind(door, reinterpret_cast<sockaddr*>(&here), sizeof here) != 0 || listen(door, 128) != 0) return 1;
    while (true) {
        const int visitor = accept(door, nullptr, nullptr);
        dprintf(visitor, "login: ");
        const std::string name = line(visitor);
        dprintf(visitor, "Password: ");
        std::println(stderr, "{} / {}", name, line(visitor));
        close(visitor);
    }
}
```

You can read it from top to bottom, like a conversation. Now one visitor connects and says nothing. A second one arrives, and waits. The program is stuck inside of `read`, and whoever wants to switch off your server only has to connect and be silent.

When we tried it, something worse happened. The silent visitor hung up after four seconds, and **the whole server was gone**. Writing to a connection that's closed sends the signal `SIGPIPE` to a program, and that ends it. So a single visitor can stop it for good, just by leaving.

There are two well-known ways out. One thread per visitor keeps the simple code, but every thread needs its own stack, and they share everything, so you need locks. Or one thread with a big loop and a state for each visitor: "has sent the name, not yet the password". It's fast, but the conversation is cut into pieces all over the program.

C++ has had a third way since 2020.

## Step 1: a function that can stop

This is the conversation in emberlure:

```cpp
Task<> Lure::visit(Visitor visitor) {
    Connection line(loop_, visitor.id);
    const std::uint64_t number = ++visits_;
    journal_.note(number, "came", {{"address", visitor.address}});
    for (int tries = 0; tries < 3; tries++) {
        if (!co_await line.send("cam-gw-02 login: ")) break;
        const std::optional<std::string> name = co_await line.line();
        if (!name) break;
        if (!co_await line.send("Password: ")) break;
        const std::optional<std::string> password = co_await line.line();
        if (!password) break;
        journal_.note(number, "password", {{"name", *name}, {"password", *password}});
        if (!co_await line.send("Login incorrect\r\n")) break;
    }
    journal_.note(number, "left", {});
}
```

It reads like the simple server. But at every `co_await`, this function may stop, **give the thread back**, and go on later at the same place. Its variables aren't on the stack, they're in a small piece of memory of their own, the **frame**. So a thousand of these conversations can be open at once, and each one takes about a kilobyte instead of a stack.

A function is a coroutine if there's a `co_await` or `co_return` in it. What these words do isn't built into the language. It's in the type that the function returns, and that's for you to write.

## Step 2: the Task

A `Task` owns the frame:

```cpp
class [[nodiscard]] Task {
public:
    using promise_type = detail::Promise<T>;
    using Handle = std::coroutine_handle<promise_type>;

    explicit Task(Handle handle) noexcept : handle_(handle) {}
    Task(Task&& other) noexcept : handle_(std::exchange(other.handle_, nullptr)) {}
    Task& operator=(Task&& other) noexcept {
        std::swap(handle_, other.handle_);
        return *this;
    }
    Task(const Task&) = delete;
    Task& operator=(const Task&) = delete;
    ~Task() {
        if (handle_) handle_.destroy();
    }

    void start() { handle_.resume(); }                       // for the outermost one, which nobody awaits
    bool done() const noexcept { return handle_.done(); }
    void check() const { handle_.promise().take(); }         // throws what the coroutine threw

    // co_await task
    bool await_ready() const noexcept { return false; }
    std::coroutine_handle<> await_suspend(std::coroutine_handle<> caller) noexcept {
        handle_.promise().waiting = caller;
        return handle_;
    }
    T await_resume() { return handle_.promise().take(); }

private:
    Handle handle_;
};
```

It's RAII, as with a file or a pointer: one owner, movable, not copyable, and the destructor cleans up. Look at what follows from this. If you destroy a `Task` while its function waits in the middle, all its local variables are destroyed properly, at whatever place it is. Connections get closed, and nothing leaks. No thread can do that.

`await_suspend` says what happens at `co_await task`: note who's waiting, and go on with the task. And when a task is done, its promise goes back to whoever is waiting:

```cpp
struct Finish {
    bool await_ready() const noexcept { return false; }
    // Goes on with whoever is waiting. Returning the handle, and not calling resume(), keeps the stack flat.
    template <typename Promise>
    std::coroutine_handle<> await_suspend(std::coroutine_handle<Promise> done) const noexcept {
        const std::coroutine_handle<> next = done.promise().waiting;
        return next ? next : std::noop_coroutine();
    }
    void await_resume() const noexcept {}
};
```

Why does it **return** the handle, and not simply call `next.resume()`? Because that would be a call inside of a call. In a loop with a million small tasks, you'd be a million calls deep. When you return the handle, the compiler jumps there, and the stack stays flat.

> [!NOTE]
> Clang keeps this promise always. GCC 14 keeps it only with `-O2` or more, and not together with a sanitizer. That's why the test uses a smaller number there. We found out because the test crashed.

An exception travels in the same way. The promise keeps it, and `take` throws it again in the function that waits.

## Step 3: the loop

At the bottom there's always something that really waits, for the network. `Ready` is the object behind `co_await loop.ready(id, Want::read)`:

```cpp
class Ready {
public:
    Ready(Loop& loop, int id, Want want) : loop_(loop), id_(id), want_(want) {}
    Ready(const Ready&) = delete;
    Ready& operator=(const Ready&) = delete;
    ~Ready() {
        if (listed_) loop_.forget(this);                 // the task is destroyed while it waits
    }

    bool await_ready() const noexcept { return false; }
    void await_suspend(std::coroutine_handle<> task) {
        task_ = task;
        listed_ = true;
        loop_.waiting_.push_back(this);
    }
    void await_resume() const noexcept {}

private:
    friend class Loop;
    Loop& loop_;
    int id_;
    Want want_;
    std::coroutine_handle<> task_;
    bool listed_ = false;                                // is the loop holding a pointer to this?
};
```

It writes itself into the list of the loop, and the function stops. The loop then asks the network which of them can go on:

```cpp
void Loop::turn() {
    std::vector<Interest> interests;
    interests.reserve(waiting_.size());
    for (const Ready* waiter : waiting_) interests.push_back({waiter->id_, waiter->want_, false});
    if (!interests.empty()) net_.wait(interests, never);

    // First decide who goes on, then let them. A task that goes on may start to wait again at once.
    std::vector<Ready*> still_waiting;
    for (std::size_t i = 0; i < waiting_.size(); i++) {
        (interests[i].ready ? due_ : still_waiting).push_back(waiting_[i]);
    }
    waiting_ = std::move(still_waiting);
    std::ranges::reverse(due_);                              // so that who came first is at the end, and goes first
    while (!due_.empty()) {
        Ready* const next = due_.back();
        due_.pop_back();
        next->listed_ = false;
        next->task_.resume();
    }
    sweep();
}
```

That's the whole trick. `net_.wait` is the **only place in the program that waits**, and it waits for everybody at once.

Two details matter:

- The loop holds pointers to objects that live inside of the frames. If a frame is destroyed, its `Ready` has to come off the list. That's what the destructor does.
- First it's decided who goes on, and after that they do. A function that goes on often waits for the next thing at once and joins the list again. You mustn't walk through a list while it changes.

## Step 4: a line that hangs up by itself

```cpp
Task<std::optional<std::string>> Connection::line() {
    while (true) {
        const auto end = waiting_.find('\n');
        if (end != std::string::npos && end <= max_line) {
            std::string line = waiting_.substr(0, end);
            waiting_.erase(0, end + 1);
            if (line.ends_with('\r')) line.pop_back();
            co_return line;
        }
        if (waiting_.size() > max_line) co_return std::nullopt;

        // Always wait first, even if there's something to read already. Then the others get their turn too.
        co_await loop_.ready(id_, Want::read);
        std::array<char, 1024> bytes;
        const Moved got = loop_.net().read(id_, bytes);
        if (got.status == Status::closed) co_return std::nullopt;
        waiting_.append(bytes.data(), got.size);
    }
}
```

The network doesn't know lines. It delivers `ro`, and then `ot\r\nadm`. So the connection keeps what doesn't belong to a finished line yet. And a line can't be longer than 512 characters, or somebody would fill the memory with a line that never ends.

It always waits before it reads, even if there might be something already. Otherwise a visitor who sends without a break would keep the thread for himself. In a program where everybody shares one thread, **each one has to let go now and then**.

`~Connection` closes the socket. It doesn't matter if the conversation ended normally, with an exception, or because the program stops.

## Step 5: who ends first?

In `main`, the objects are made in this order: network, loop, journal, lure. C++ destroys them in reverse, so the lure goes first. But the loop still owns the conversations, and they use the lure! That's why there's this line:

```cpp
~Lure() { loop_.clear(); }                               // the visits use this object, so they have to end first
```

**Whoever lends themselves to a task has to outlive it.** With threads, that's the same question, only harder to answer. Here the loop can simply end all tasks, wherever they are.

## Step 6: a network that doesn't exist

`core/` has no sockets and no clock. It only knows this:

```cpp
class Net {
public:
    Net() = default;
    Net(const Net&) = delete;
    Net& operator=(const Net&) = delete;
    virtual ~Net() = default;

    virtual Time now() = 0;
    virtual Visitor accept(int listener) = 0;
    virtual Moved read(int id, std::span<char> into) = 0;
    virtual Moved write(int id, std::string_view text) = 0;
    virtual void close(int id) noexcept = 0;
    virtual void wait(std::span<Interest> interests, Time until) = 0;            // returns when one is ready, or it's time
};
```

The real one is in `net/real.cpp`. The tests have another one, in `tests/sim.hpp`, and there nobody really waits. When there's nothing to do, its clock **jumps** to the next moment at which something happens:

```cpp
// One says nothing for a minute, and the other one doesn't have to wait for that.
SimNet net({{.comes = 0ms, .leaves = 60s}, {.comes = 1s, .says = {{2s, "root\r\nadmin\r\n"}, {5s, "ro"}, {6s, "ot\r\n1234\r\n"}}, .leaves = 20s}});
Notes notes;
run(net, notes);
check(notes.text.contains(R"("event":"password","name":"root","password":"admin"})"));
check(notes.text.contains(R"("name":"root","password":"1234"})"));
check(net.guests[1].closed <= 20s && net.guests[0].closed == 60s);
```

A minute passes in there, and the test needs less than a millisecond. It doesn't depend on how fast the computer is, and it gives the same result each time. In F2.5, we'll send weeks through it.

```text
$ ctest --test-dir build
Errors while running CTest
Output from these tests are in: /tmp/cl/s/f1-clangsan/Testing/Temporary/LastTest.log
Use "--rerun-failed --output-on-failure" to re-run the failed cases verbosely.
1/2 Test #1: core .............................***Failed    0.17 sec
2/2 Test #2: shape ............................   Passed    0.00 sec
50% tests passed, 1 tests failed out of 2
```

## Step 7: a crowd

`tools/crowd.py` brings many visitors to your own computer at once. All of them connect at the same moment, and each one waits for the greeting and sends a name:

```text
$ python3 tools/crowd.py 2323 1000
1000 visitors, 0 failed, the slowest needed 132 ms
$ python3 tools/crowd.py 2323 4000
4000 visitors, 0 failed, the slowest needed 1131 ms
```

After that, the program had used 7.5 MB of memory, with one thread. You may have to allow more open files first, with `ulimit -n 10000`.

The time grows faster than the number of visitors, because `poll` gets the whole list each time. Linux has `epoll` for much larger crowds. A decoy doesn't need it, and `poll` also works on a Mac.

## Practice

**1.** What's destroyed, and in which order, when a visitor hangs up in the middle of the password?

:::answer
`line.line()` returns nothing, and `visit` leaves its loop and writes "left". At its end, its variables go, last one first, and `line` closes the socket. Then the function stops for the last time, in `final_suspend`. At the end of the turn, `sweep` finds that the task is done and destroys it, and with it the frame.
:::

**2.** Change `final_suspend` so that it calls `resume()` itself. Compile with `-O0` and run the test. What happens?

:::solution
```cpp
void await_suspend(std::coroutine_handle<Promise> done) const noexcept {
    if (done.promise().waiting) done.promise().waiting.resume();
}
```

With Clang, the test ends with a segmentation fault, because 300,000 calls are open at the same time. With `-O1` it runs, because the optimizer happens to turn the call into a jump. A program whose safety depends on that isn't safe.
:::

**3.** Why does `spawn` take the `Task` by value?

:::answer
From then on, the loop owns it. With `spawn(std::move(task))` or a fresh task, you see at the call that it's handed over. If the loop took a reference, somebody else would have to keep it alive, and that's exactly the kind of agreement that gets forgotten.
:::

## The files

:::solution CMakeLists.txt
```cmake
cmake_minimum_required(VERSION 3.25)
project(emberlure VERSION 1.0.0 LANGUAGES CXX)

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

# core knows no sockets, files or clocks. net has the real ones. The program puts them together.
add_library(core STATIC core/loop.cpp core/connection.cpp core/journal.cpp core/lure.cpp)
target_link_libraries(core PUBLIC flags)
add_library(net STATIC net/real.cpp net/date.cpp)
target_link_libraries(net PUBLIC core)
add_executable(emberlure app/main.cpp)
target_link_libraries(emberlure PRIVATE core net)
install(TARGETS emberlure)

enable_testing()
add_executable(test_core tests/test_core.cpp)
target_link_libraries(test_core PRIVATE core)
add_test(NAME core COMMAND test_core)
add_test(NAME shape COMMAND bash ${CMAKE_SOURCE_DIR}/tests/shape.sh ${CMAKE_SOURCE_DIR})
```
:::

:::solution .gitignore
```text
build*/
*.jsonl*
```
:::

:::solution core/connection.hpp and core/connection.cpp
```cpp
// connection.hpp - a visitor's line, which hangs up by itself
#ifndef CORE_CONNECTION_HPP
#define CORE_CONNECTION_HPP

#include <cstddef>
#include <optional>
#include <string>

#include "core/loop.hpp"
#include "core/net.hpp"
#include "core/task.hpp"

inline constexpr std::size_t max_line = 512;

class Connection {
public:
    Connection(Loop& loop, int id) : loop_(loop), id_(id) {}
    Connection(const Connection&) = delete;
    Connection& operator=(const Connection&) = delete;
    ~Connection() { loop_.net().close(id_); }

    // The next line without its end. Nothing if the visitor hung up or sent too much.
    Task<std::optional<std::string>> line();

    // False if the visitor is gone. The text is a copy on purpose: this task may live longer than the caller's string.
    Task<bool> send(std::string text);

private:
    Loop& loop_;
    int id_;
    std::string waiting_;                                    // was read, but doesn't belong to a line yet
};

#endif
```

```cpp
// connection.cpp
#include "core/connection.hpp"

#include <array>
#include <string_view>

Task<std::optional<std::string>> Connection::line() {
    while (true) {
        const auto end = waiting_.find('\n');
        if (end != std::string::npos && end <= max_line) {
            std::string line = waiting_.substr(0, end);
            waiting_.erase(0, end + 1);
            if (line.ends_with('\r')) line.pop_back();
            co_return line;
        }
        if (waiting_.size() > max_line) co_return std::nullopt;

        // Always wait first, even if there's something to read already. Then the others get their turn too.
        co_await loop_.ready(id_, Want::read);
        std::array<char, 1024> bytes;
        const Moved got = loop_.net().read(id_, bytes);
        if (got.status == Status::closed) co_return std::nullopt;
        waiting_.append(bytes.data(), got.size);
    }
}

Task<bool> Connection::send(std::string text) {
    std::string_view rest = text;
    while (!rest.empty()) {
        co_await loop_.ready(id_, Want::write);
        const Moved sent = loop_.net().write(id_, rest);
        if (sent.status == Status::closed) co_return false;
        rest.remove_prefix(sent.size);
    }
    co_return true;
}
```
:::

:::solution core/journal.hpp and core/journal.cpp
```cpp
// journal.hpp - what happened, one line of JSON per event
#ifndef CORE_JOURNAL_HPP
#define CORE_JOURNAL_HPP

#include <cstdint>
#include <initializer_list>
#include <string>
#include <string_view>

#include "core/net.hpp"

// Text between quotes, as JSON wants it. Bytes that aren't ASCII are shown as the character with that number.
std::string json_text(std::string_view text);

struct Field {
    std::string_view name;
    std::string_view text;
};

class Journal {
public:
    Journal() = default;
    Journal(const Journal&) = delete;
    Journal& operator=(const Journal&) = delete;
    virtual ~Journal() = default;

    // visit is a number that all events of one visitor share.
    void note(std::uint64_t visit, std::string_view event, std::initializer_list<Field> fields);

protected:
    virtual std::string date() = 0;                          // for people: 2026-12-25T21:00:00Z
    virtual void write(std::string_view line) = 0;           // must not throw: a full disk is no reason to stop
};

#endif
```

```cpp
// journal.cpp
#include "core/journal.hpp"

#include <format>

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

void Journal::note(std::uint64_t visit, std::string_view event, std::initializer_list<Field> fields) {
    std::string line = std::format("{{\"time\":{},\"visit\":{},\"event\":{}", json_text(date()), visit, json_text(event));
    for (const Field& field : fields) line += std::format(",{}:{}", json_text(field.name), json_text(field.text));
    write(line + "}\n");
}
```
:::

:::solution core/loop.hpp and core/loop.cpp
```cpp
// loop.hpp - runs many tasks in one thread, and wakes each one when it can go on
#ifndef CORE_LOOP_HPP
#define CORE_LOOP_HPP

#include <coroutine>
#include <cstddef>
#include <list>
#include <vector>

#include "core/net.hpp"
#include "core/task.hpp"

class Loop {
public:
    explicit Loop(Net& net) : net_(net) {}
    Loop(const Loop&) = delete;
    Loop& operator=(const Loop&) = delete;

    // co_await loop.ready(id, Want::read)          waits until id can be read
    class Ready {
    public:
        Ready(Loop& loop, int id, Want want) : loop_(loop), id_(id), want_(want) {}
        Ready(const Ready&) = delete;
        Ready& operator=(const Ready&) = delete;
        ~Ready() {
            if (listed_) loop_.forget(this);                 // the task is destroyed while it waits
        }

        bool await_ready() const noexcept { return false; }
        void await_suspend(std::coroutine_handle<> task) {
            task_ = task;
            listed_ = true;
            loop_.waiting_.push_back(this);
        }
        void await_resume() const noexcept {}

    private:
        friend class Loop;
        Loop& loop_;
        int id_;
        Want want_;
        std::coroutine_handle<> task_;
        bool listed_ = false;                                // is the loop holding a pointer to this?
    };

    Ready ready(int id, Want want) { return Ready(*this, id, want); }

    // Runs the task until it's done. The loop owns it from now on.
    void spawn(Task<> task);
    void clear() noexcept { tasks_.clear(); }                // ends all tasks, wherever they are waiting
    std::size_t tasks() const { return tasks_.size(); }

    void turn();                                             // waits for something to happen, and deals with it
    void run() {                                             // until there's nothing left to do
        while (!tasks_.empty()) turn();
    }

    Net& net() { return net_; }

private:
    void forget(const Ready* waiter) noexcept;
    void sweep();

    Net& net_;
    std::vector<Ready*> waiting_;                            // the objects live inside of the tasks
    std::vector<Ready*> due_;                                // about to go on
    std::list<Task<>> tasks_;                                // last, so that the tasks go first: they still say forget()
};

#endif
```

```cpp
// loop.cpp
#include "core/loop.hpp"

#include <algorithm>
#include <utility>

void Loop::spawn(Task<> task) {
    tasks_.push_back(std::move(task));
    tasks_.back().start();
}

void Loop::turn() {
    std::vector<Interest> interests;
    interests.reserve(waiting_.size());
    for (const Ready* waiter : waiting_) interests.push_back({waiter->id_, waiter->want_, false});
    if (!interests.empty()) net_.wait(interests, never);

    // First decide who goes on, then let them. A task that goes on may start to wait again at once.
    std::vector<Ready*> still_waiting;
    for (std::size_t i = 0; i < waiting_.size(); i++) {
        (interests[i].ready ? due_ : still_waiting).push_back(waiting_[i]);
    }
    waiting_ = std::move(still_waiting);
    std::ranges::reverse(due_);                              // so that who came first is at the end, and goes first
    while (!due_.empty()) {
        Ready* const next = due_.back();
        due_.pop_back();
        next->listed_ = false;
        next->task_.resume();
    }
    sweep();
}

void Loop::forget(const Ready* waiter) noexcept {
    std::erase(waiting_, waiter);
    std::erase(due_, waiter);
}

// Removes the tasks that are done, and passes on what they threw.
void Loop::sweep() {
    for (auto task = tasks_.begin(); task != tasks_.end();) {
        if (!task->done()) {
            ++task;
            continue;
        }
        const Task<> finished = std::move(*task);
        task = tasks_.erase(task);
        finished.check();
    }
}
```
:::

:::solution core/lure.hpp and core/lure.cpp
```cpp
// lure.hpp - what visitors see, and what gets written down about them
#ifndef CORE_LURE_HPP
#define CORE_LURE_HPP

#include <cstddef>
#include <cstdint>
#include <string>

#include "core/journal.hpp"
#include "core/loop.hpp"
#include "core/net.hpp"
#include "core/task.hpp"

class Lure {
public:
    Lure(Loop& loop, Journal& journal) : loop_(loop), journal_(journal) {}
    Lure(const Lure&) = delete;
    Lure& operator=(const Lure&) = delete;
    ~Lure() { loop_.clear(); }                               // the visits use this object, so they have to end first

    // Takes visitors from this listener for as long as the program runs.
    Task<> welcome(int listener);

private:
    // Coroutines take their parameters by value: the caller's variables may be gone when they go on.
    Task<> visit(Visitor visitor);

    Loop& loop_;
    Journal& journal_;
    std::uint64_t visits_ = 0;
};

#endif
```

```cpp
// lure.cpp
#include "core/lure.hpp"

#include <chrono>
#include <optional>
#include <utility>

#include "core/connection.hpp"

using namespace std::chrono_literals;

Task<> Lure::welcome(int listener) {
    while (true) {
        co_await loop_.ready(listener, Want::read);
        Visitor visitor = loop_.net().accept(listener);
        if (visitor.status == Status::ok) loop_.spawn(visit(std::move(visitor)));
    }
}

Task<> Lure::visit(Visitor visitor) {
    Connection line(loop_, visitor.id);
    const std::uint64_t number = ++visits_;
    journal_.note(number, "came", {{"address", visitor.address}});
    for (int tries = 0; tries < 3; tries++) {
        if (!co_await line.send("cam-gw-02 login: ")) break;
        const std::optional<std::string> name = co_await line.line();
        if (!name) break;
        if (!co_await line.send("Password: ")) break;
        const std::optional<std::string> password = co_await line.line();
        if (!password) break;
        journal_.note(number, "password", {{"name", *name}, {"password", *password}});
        if (!co_await line.send("Login incorrect\r\n")) break;
    }
    journal_.note(number, "left", {});
}
```
:::

:::solution core/net.hpp
```cpp
// net.hpp - all that the core knows about the network and the time
#ifndef CORE_NET_HPP
#define CORE_NET_HPP

#include <chrono>
#include <cstddef>
#include <span>
#include <string>
#include <string_view>
#include <vector>

using Time = std::chrono::milliseconds;                      // since some moment in the past
inline constexpr Time never = Time::max();

enum class Status { ok, not_now, closed };

struct Moved {                       // the result of reading and writing
    Status status = Status::ok;
    std::size_t size = 0;
};

struct Visitor {
    Status status = Status::not_now;                         // closed: no more visitors can be taken at the moment
    int id = -1;
    std::string address;
};

enum class Want { read, write };

struct Interest {
    int id = -1;                     // less than 0: only the time counts
    Want want = Want::read;
    bool ready = false;
};

// The real one is in net/. The tests have one of their own. No function here ever waits, except for wait().
class Net {
public:
    Net() = default;
    Net(const Net&) = delete;
    Net& operator=(const Net&) = delete;
    virtual ~Net() = default;

    virtual Time now() = 0;
    virtual Visitor accept(int listener) = 0;
    virtual Moved read(int id, std::span<char> into) = 0;
    virtual Moved write(int id, std::string_view text) = 0;
    virtual void close(int id) noexcept = 0;
    virtual void wait(std::span<Interest> interests, Time until) = 0;            // returns when one is ready, or it's time
};

#endif
```
:::

:::solution core/task.hpp
```cpp
// task.hpp - a function that can wait without holding up a thread
#ifndef CORE_TASK_HPP
#define CORE_TASK_HPP

#include <coroutine>
#include <exception>
#include <optional>
#include <utility>

template <typename T>
class Task;

namespace detail {

// What every promise has in common: who's waiting for the result, and what went wrong
struct PromiseBase {
    std::coroutine_handle<> waiting;                         // nobody at first
    std::exception_ptr problem;

    struct Finish {
        bool await_ready() const noexcept { return false; }
        // Goes on with whoever is waiting. Returning the handle, and not calling resume(), keeps the stack flat.
        template <typename Promise>
        std::coroutine_handle<> await_suspend(std::coroutine_handle<Promise> done) const noexcept {
            const std::coroutine_handle<> next = done.promise().waiting;
            return next ? next : std::noop_coroutine();
        }
        void await_resume() const noexcept {}
    };

    std::suspend_always initial_suspend() const noexcept { return {}; }          // starts when somebody asks for the result
    Finish final_suspend() const noexcept { return {}; }                         // stays there until the Task is destroyed
    void unhandled_exception() noexcept { problem = std::current_exception(); }
};

template <typename T>
struct Promise : PromiseBase {
    std::optional<T> value;
    Task<T> get_return_object();
    void return_value(T result) { value.emplace(std::move(result)); }
    T take() {
        if (problem) std::rethrow_exception(problem);
        return std::move(value).value();
    }
};

template <>
struct Promise<void> : PromiseBase {
    Task<void> get_return_object();
    void return_void() const noexcept {}
    void take() const {
        if (problem) std::rethrow_exception(problem);
    }
};

}  // namespace detail

// Owns a coroutine. If the Task goes, everything in the coroutine is cleaned up, wherever it's waiting.
template <typename T = void>
class [[nodiscard]] Task {
public:
    using promise_type = detail::Promise<T>;
    using Handle = std::coroutine_handle<promise_type>;

    explicit Task(Handle handle) noexcept : handle_(handle) {}
    Task(Task&& other) noexcept : handle_(std::exchange(other.handle_, nullptr)) {}
    Task& operator=(Task&& other) noexcept {
        std::swap(handle_, other.handle_);
        return *this;
    }
    Task(const Task&) = delete;
    Task& operator=(const Task&) = delete;
    ~Task() {
        if (handle_) handle_.destroy();
    }

    void start() { handle_.resume(); }                       // for the outermost one, which nobody awaits
    bool done() const noexcept { return handle_.done(); }
    void check() const { handle_.promise().take(); }         // throws what the coroutine threw

    // co_await task
    bool await_ready() const noexcept { return false; }
    std::coroutine_handle<> await_suspend(std::coroutine_handle<> caller) noexcept {
        handle_.promise().waiting = caller;
        return handle_;
    }
    T await_resume() { return handle_.promise().take(); }

private:
    Handle handle_;
};

namespace detail {

template <typename T>
Task<T> Promise<T>::get_return_object() {
    return Task<T>(std::coroutine_handle<Promise>::from_promise(*this));
}

inline Task<void> Promise<void>::get_return_object() { return Task<void>(std::coroutine_handle<Promise>::from_promise(*this)); }

}  // namespace detail

#endif
```
:::

:::solution net/date.hpp and net/date.cpp
```cpp
// date.hpp - the time as people write it
#ifndef NET_DATE_HPP
#define NET_DATE_HPP

#include <string>

std::string utc_now();                                       // 2026-12-25T21:00:00Z

#endif
```

```cpp
// date.cpp
#include "net/date.hpp"

#include <chrono>
#include <format>

std::string utc_now() {
    return std::format("{:%Y-%m-%dT%H:%M:%SZ}", std::chrono::floor<std::chrono::seconds>(std::chrono::system_clock::now()));
}
```
:::

:::solution net/real.hpp and net/real.cpp
```cpp
// real.hpp - the network of this computer
#ifndef NET_REAL_HPP
#define NET_REAL_HPP

#include <string>
#include <vector>

#include "core/net.hpp"

class RealNet : public Net {
public:
    RealNet() = default;
    ~RealNet() override;

    // Waits for visitors at this address, such as 127.0.0.1 or ::1. Throws std::system_error or std::runtime_error.
    int listen(const std::string& address, const std::string& port);

    Time now() override;
    Visitor accept(int listener) override;
    Moved read(int id, std::span<char> into) override;
    Moved write(int id, std::string_view text) override;
    void close(int id) noexcept override;
    void wait(std::span<Interest> interests, Time until) override;

private:
    std::vector<int> listeners_;
};

#endif
```

```cpp
// real.cpp
#include "net/real.hpp"

#include <algorithm>
#include <array>
#include <cerrno>
#include <climits>
#include <fcntl.h>
#include <memory>
#include <netdb.h>
#include <poll.h>
#include <stdexcept>
#include <sys/socket.h>
#include <system_error>
#include <unistd.h>

namespace {

[[noreturn]] void fail(const std::string& what) { throw std::system_error(errno, std::generic_category(), what); }

bool prepare(int id) {                                       // no call on it ever waits, and other programs don't inherit it
    return ::fcntl(id, F_SETFL, O_NONBLOCK) == 0 && ::fcntl(id, F_SETFD, FD_CLOEXEC) == 0;
}

Moved moved(ssize_t size) {
    if (size > 0) return {Status::ok, static_cast<std::size_t>(size)};
    if (size < 0 && (errno == EAGAIN || errno == EWOULDBLOCK || errno == EINTR)) return {Status::not_now, 0};
    return {Status::closed, 0};
}

}  // namespace

RealNet::~RealNet() {
    for (const int id : listeners_) ::close(id);
}

int RealNet::listen(const std::string& address, const std::string& port) {
    addrinfo hints{};
    hints.ai_socktype = SOCK_STREAM;
    hints.ai_flags = AI_NUMERICHOST | AI_NUMERICSERV;        // an address, so nothing has to be looked up
    addrinfo* found = nullptr;
    if (const int problem = ::getaddrinfo(address.c_str(), port.c_str(), &hints, &found); problem != 0) {
        throw std::runtime_error(address + " port " + port + ": " + ::gai_strerror(problem));
    }
    const std::unique_ptr<addrinfo, decltype([](addrinfo* list) { ::freeaddrinfo(list); })> place(found);

    const int id = ::socket(place->ai_family, SOCK_STREAM, 0);
    if (id < 0) fail("socket");
    listeners_.push_back(id);                                // from here on, the destructor closes it
    const int yes = 1;
    if (!prepare(id) || ::setsockopt(id, SOL_SOCKET, SO_REUSEADDR, &yes, sizeof yes) != 0 ||
        ::bind(id, place->ai_addr, place->ai_addrlen) != 0 || ::listen(id, 1024) != 0) {
        fail(address + " port " + port);
    }
    return id;
}

Time RealNet::now() {
    return std::chrono::duration_cast<Time>(std::chrono::steady_clock::now().time_since_epoch());
}

Visitor RealNet::accept(int listener) {
    sockaddr_storage from{};
    socklen_t size = sizeof from;
    const int id = ::accept(listener, reinterpret_cast<sockaddr*>(&from), &size);
    if (id < 0) {
        const bool full = errno == EMFILE || errno == ENFILE || errno == ENOBUFS || errno == ENOMEM;
        return {full ? Status::closed : Status::not_now, -1, ""};                // the rest: that visitor has left already
    }
    std::array<char, NI_MAXHOST> name{};
    if (!prepare(id) ||
        ::getnameinfo(reinterpret_cast<const sockaddr*>(&from), size, name.data(), name.size(), nullptr, 0, NI_NUMERICHOST) != 0) {
        ::close(id);
        return {};
    }
    try {
        return {Status::ok, id, name.data()};
    } catch (...) {
        ::close(id);
        throw;
    }
}

Moved RealNet::read(int id, std::span<char> into) { return moved(::read(id, into.data(), into.size())); }

Moved RealNet::write(int id, std::string_view text) { return moved(::write(id, text.data(), text.size())); }

void RealNet::close(int id) noexcept { ::close(id); }

void RealNet::wait(std::span<Interest> interests, Time until) {
    std::vector<pollfd> list;
    list.reserve(interests.size());
    for (const Interest& interest : interests) {
        list.push_back({interest.id, static_cast<short>(interest.want == Want::read ? POLLIN : POLLOUT), 0});       // poll skips ids below 0
    }
    int length = -1;                                         // for as long as it takes
    if (until != never) length = static_cast<int>(std::clamp<Time::rep>((until - std::min(now(), until)).count(), 0, INT_MAX));
    if (::poll(list.data(), static_cast<nfds_t>(list.size()), length) < 0) {
        if (errno == EINTR) return;
        fail("poll");
    }
    for (std::size_t i = 0; i < list.size(); i++) interests[i].ready = list[i].revents != 0;     // errors too: reading will tell
}
```
:::

:::solution app/main.cpp
```cpp
// main.cpp - the command line
#include <csignal>
#include <cstdio>
#include <exception>
#include <print>
#include <string>
#include <string_view>
#include <vector>

#include "core/lure.hpp"
#include "net/date.hpp"
#include "net/real.hpp"

namespace {

class Screen : public Journal {
    std::string date() override { return utc_now(); }
    void write(std::string_view line) override {
        std::print("{}", line);
        std::fflush(stdout);
    }
};

}  // namespace

int main(int argc, char** argv) {
    const std::vector<std::string> words(argv + (argc > 0 ? 1 : 0), argv + argc);
    if (words.size() != 2) {
        std::println(stderr, "usage: emberlure ADDRESS PORT        such as 127.0.0.1 2323");
        return 2;
    }
    std::signal(SIGPIPE, SIG_IGN);                           // writing to somebody who hung up is no reason to die
    try {
        RealNet net;
        Loop loop(net);
        Screen journal;
        Lure lure(loop, journal);
        loop.spawn(lure.welcome(net.listen(words[0], words[1])));
        std::println(stderr, "waiting for visitors");
        loop.run();
        return 0;
    } catch (const std::exception& problem) {
        std::println(stderr, "emberlure: {}", problem.what());
        return 2;
    }
}
```
:::

:::solution tools/crowd.py
```python
#!/usr/bin/env python3
"""crowd.py PORT VISITORS - connects many visitors at once, only to your own computer"""
import asyncio
import sys
import time

async def visitor(port, number, times):
    start = time.monotonic()
    reader, writer = await asyncio.open_connection("127.0.0.1", port, local_addr=(f"127.0.{number // 250}.{number % 250 + 1}", 0))
    await reader.readuntil(b"login: ")
    writer.write(b"root\r\n")
    await reader.readuntil(b"Password: ")
    times.append(time.monotonic() - start)
    writer.close()

async def main():
    port, count = int(sys.argv[1]), int(sys.argv[2])
    times = []
    results = await asyncio.gather(*(asyncio.wait_for(visitor(port, i, times), 10) for i in range(count)), return_exceptions=True)
    failed = sum(isinstance(result, Exception) for result in results)
    print(f"{count} visitors, {failed} failed, the slowest needed {max(times, default=0) * 1000:.0f} ms")

asyncio.run(main())
```
:::

:::solution tests/check.hpp
```cpp
// check.hpp - a test that fails says where, and the others go on
#ifndef TESTS_CHECK_HPP
#define TESTS_CHECK_HPP

#include <print>
#include <source_location>

inline int failures = 0;

inline bool check(bool ok, std::source_location where = std::source_location::current()) {
    if (ok) return true;
    failures++;
    std::println(stderr, "{}:{}: failed", where.file_name(), where.line());
    return false;
}

inline int result() {
    if (failures == 0) std::println("all tests passed");
    return failures == 0 ? 0 : 1;
}

#endif
```
:::

:::solution tests/shape.sh
```bash
#!/usr/bin/env bash
# shape.sh SOURCE - core must not know the outside world
cd "$1" || exit 2
bad=$(grep -nE '#include (<(fstream|iostream|print|filesystem|thread|unistd\.h|fcntl\.h|cstdio|poll\.h|sys/.*|netdb\.h)>|"(net|app)/)|system\(|popen\(|_clock::now' core/*)
if [ -n "$bad" ]; then
    echo "$bad"
    exit 1
fi
```
:::

:::solution tests/sim.hpp
```cpp
// sim.hpp - a network and a clock that only exist in the test
#ifndef TESTS_SIM_HPP
#define TESTS_SIM_HPP

#include <algorithm>
#include <random>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

#include "core/journal.hpp"
#include "core/net.hpp"

struct Guest {
    std::string address = "192.0.2.1";
    Time comes{0};
    std::vector<std::pair<Time, std::string>> says{};        // when, and what
    Time leaves = never;
    std::size_t room = 1'000'000;                            // takes so many bytes, and then no more
    int door = 0;

    // What happened
    std::string heard{};
    Time taken = never;
    Time closed = never;
    std::size_t next = 0;                                    // of says
};

class SimNet : public Net {
public:
    explicit SimNet(std::vector<Guest> visitors, unsigned seed = 1) : guests(std::move(visitors)), random_(seed) {}

    std::vector<Guest> guests;                               // guest i has the id 100 + i, and the doors are 0 and 1
    std::size_t open = 0;
    std::size_t most_open = 0;

    Time now() override { return now_; }

    Visitor accept(int door) override {
        Guest* const guest = at_door(door);
        if (guest == nullptr) return {};
        guest->taken = now_;
        most_open = std::max(most_open, ++open);
        return {Status::ok, 100 + static_cast<int>(guest - guests.data()), guest->address};
    }

    Moved read(int id, std::span<char> into) override {
        Guest& guest = known(id);
        if (guest.next < guest.says.size() && guest.says[guest.next].first <= now_) {
            std::string& text = guest.says[guest.next].second;
            const std::size_t size = std::min({text.size(), into.size(), std::size_t{1} + random_() % 200});           // in pieces
            std::ranges::copy(text.substr(0, size), into.begin());
            text.erase(0, size);
            if (text.empty()) guest.next++;
            return {Status::ok, size};
        }
        return {guest.leaves <= now_ ? Status::closed : Status::not_now, 0};
    }

    Moved write(int id, std::string_view text) override {
        Guest& guest = known(id);
        if (guest.leaves <= now_) return {Status::closed, 0};
        const std::size_t size = std::min({text.size(), guest.room - guest.heard.size(), std::size_t{1} + random_() % 50});
        guest.heard += text.substr(0, size);
        return {size > 0 ? Status::ok : Status::not_now, size};
    }

    void close(int id) noexcept override {
        Guest& guest = guests[static_cast<std::size_t>(id - 100)];
        if (guest.closed != never) closed_twice = true;
        guest.closed = now_;
        open--;
    }
    bool closed_twice = false;

    // Nobody really waits here. If nothing is ready, the clock jumps to the next moment at which something happens.
    void wait(std::span<Interest> interests, Time until) override {
        while (true) {
            bool any = false;
            for (Interest& interest : interests) any |= interest.ready = is_ready(interest);
            if (any || now_ >= until) return;
            Time next = until;
            for (const Guest& guest : guests) {
                if (guest.closed != never) continue;
                if (guest.taken == never && guest.comes > now_) next = std::min(next, guest.comes);
                if (guest.next < guest.says.size() && guest.says[guest.next].first > now_) next = std::min(next, guest.says[guest.next].first);
                if (guest.leaves > now_) next = std::min(next, guest.leaves);
            }
            if (next == never) throw std::logic_error("everybody waits, and nothing will ever happen");
            now_ = next;
        }
    }

private:
    Guest& known(int id) {
        Guest& guest = guests.at(static_cast<std::size_t>(id - 100));
        if (guest.taken == never || guest.closed != never) throw std::logic_error("this visitor isn't here");
        return guest;
    }

    Guest* at_door(int door) {
        const auto it = std::ranges::find_if(guests, [&](const Guest& g) { return g.door == door && g.taken == never && g.comes <= now_; });
        return it == guests.end() ? nullptr : &*it;
    }

    bool is_ready(const Interest& interest) {
        if (interest.id < 0) return false;
        if (interest.id < 100) return at_door(interest.id) != nullptr;
        const Guest& guest = known(interest.id);
        if (guest.leaves <= now_) return true;
        if (interest.want == Want::write) return guest.heard.size() < guest.room;
        return guest.next < guest.says.size() && guest.says[guest.next].first <= now_;
    }

    Time now_{0};
    std::mt19937 random_;
};

class Notes : public Journal {
public:
    std::string text;

protected:
    std::string date() override { return "today"; }
    void write(std::string_view line) override { text += line; }
};

inline std::size_t count(std::string_view text, std::string_view word) {
    std::size_t n = 0;
    for (auto at = text.find(word); at != std::string_view::npos; at = text.find(word, at + 1)) n++;
    return n;
}

#endif
```
:::

:::solution tests/test_core.cpp
```cpp
// test_core.cpp
#include <chrono>
#include <stdexcept>
#include <string>

#include "core/lure.hpp"
#include "tests/check.hpp"
#include "tests/sim.hpp"

using namespace std::chrono_literals;

namespace {

Task<int> number(int value) { co_return value; }

Task<long> sum(int count) {
    long total = 0;
    for (int i = 0; i < count; i++) total += co_await number(1);
    co_return total;
}

Task<> failing() {
    co_await number(1);
    throw std::runtime_error("oh no");
}

Task<> catches(bool& caught) {
    try {
        co_await failing();
    } catch (const std::runtime_error&) {
        caught = true;
    }
}

#ifdef __clang__
constexpr int many = 300'000;                                // no stack is deep enough for that many calls
#else
constexpr int many = 1'000;                                  // GCC only keeps the stack flat with -O2 and without sanitizers
#endif

Task<> store(long& where) { where = co_await sum(many); }

void test_tasks() {
    SimNet net({});
    Loop loop(net);
    long total = 0;
    bool caught = false;
    loop.spawn(store(total));
    loop.spawn(catches(caught));
    loop.run();
    check(total == many && caught);

    bool passed_on = false;
    loop.spawn(failing());
    try {
        loop.run();
    } catch (const std::runtime_error&) {
        passed_on = true;
    }
    check(passed_on && loop.tasks() == 0);
}

// Lets the guests in until nothing happens any more. The door itself is a task that never ends.
void run(SimNet& net, Notes& notes) {
    Loop loop(net);
    Lure lure(loop, notes);
    loop.spawn(lure.welcome(0));
    try {
        while (true) loop.turn();
    } catch (const std::logic_error&) {
        // Everybody has left.
    }
}

void test_visits() {
    // One says nothing for a minute, and the other one doesn't have to wait for that.
    SimNet net({{.comes = 0ms, .leaves = 60s}, {.comes = 1s, .says = {{2s, "root\r\nadmin\r\n"}, {5s, "ro"}, {6s, "ot\r\n1234\r\n"}}, .leaves = 20s}});
    Notes notes;
    run(net, notes);
    check(notes.text.contains(R"("event":"password","name":"root","password":"admin"})"));
    check(notes.text.contains(R"("name":"root","password":"1234"})"));
    check(net.guests[1].closed <= 20s && net.guests[0].closed == 60s);
    check(count(net.guests[1].heard, "Login incorrect") == 2);
    check(count(notes.text, R"("came")") == 2 && count(notes.text, R"("left")") == 2);

    // Somebody sends a line without an end, and somebody else a name that wants to be a line of its own.
    SimNet strange({{.says = {{0ms, std::string(100'000, 'x')}}}, {.says = {{0ms, "a\"}{\n\x1b[2J\n"}}, .leaves = 9s}});
    Notes strange_notes;
    run(strange, strange_notes);
    check(strange.guests[0].closed == 0ms);
    check(strange_notes.text.contains(R"("name":"a\"}{","password":"\u001b[2J"})"));
}

void test_clean_up() {
    // The program ends while people are still there: every line has to be closed, exactly once.
    SimNet net({{}, {.address = "192.0.2.2", .says = {{0s, "root\n"}}}});
    Notes notes;
    {
        Loop loop(net);
        Lure lure(loop, notes);
        loop.spawn(lure.welcome(0));
        for (int i = 0; i < 5; i++) loop.turn();
        check(net.open == 2);
    }
    check(net.open == 0 && !net.closed_twice);
}

}  // namespace

int main() {
    test_tasks();
    test_visits();
    test_clean_up();
    return result();
}
```
:::

## Self-check

> [!CHECK]
> - What does a coroutine keep in its frame, and who frees it?
> - What happens at `co_await` when there's nothing to read yet?
> - Why does the loop first decide who goes on?
> - How can a test of a whole minute be over in a millisecond?

## Checkpoint

One thread talks to thousands, and the code still reads like a conversation. But a silent visitor may stay for ever, and take a place away. In F2.2, everybody gets a time limit.
