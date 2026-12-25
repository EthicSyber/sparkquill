---
title: "F2.2: Whoever stays too long"
group: "Level 2: Running (emberlure)"
summary: Give every visit an end - time limits that nobody can stretch, places that are given back by themselves, and the trap that every coroutine sets for its parameters.
decks: [cpp]
labs: [linux-networking]
tags: [cpp, networking, concurrency, secure-coding]
---
## What you'll build

emberlure gets limits. Each visit lasts three minutes at most, one address gets five places, and all together get 500. This is 1000 visitors at once:

```text
$ python3 tools/crowd.py 2323 1000
1000 visitors, 500 failed, the slowest needed 104 ms
```

That's half a failure, on purpose. The first 500 are served as quickly as before, and the rest is turned away at the door. Without a limit, the program would take everybody until it breaks, and then it would serve nobody.

## What you'll learn

- Time as something that you can `co_await`
- Why a time limit per message isn't one
- RAII for things that aren't memory
- The most common bug with coroutines, and a rule against it

## Break it: the visitor whose name is gone

First a trap that has nothing to do with the network. This program greets two visitors, waits a moment, and says goodbye:

```cpp
#include <chrono>
#include <print>
#include <string>

#include "core/loop.hpp"
#include "net/real.hpp"

using namespace std::chrono_literals;

Task<> visit(Loop& loop, const std::string& address) {
    std::println("{} came", address);
    co_await loop.sleep(100ms);
    std::println("{} left", address);
}

int main() {
    RealNet net;
    Loop loop(net);
    for (int i = 1; i <= 2; i++) {
        const std::string address = "the visitor from 192.0.2." + std::to_string(i);
        loop.spawn(visit(loop, address));
    }
    loop.run();
}
```

```text
$ ./goodbye | cat -v
the visitor from 192.0.2.1 came
the visitor from 192.0.2.2 came
M-mbM-\M-aM-)U^@^@M-,M-I8M-^]h0Z; 192.0.2.2 left
M-mbM-\M-aM-)U^@^@M-,M-I8M-^]h0Z; 192.0.2.2 left
```

`const std::string&` is how you've always passed a string, and for a normal function it's right: the caller waits until it's done. But a coroutine comes back at its first `co_await`, **before** it's done. The caller goes on, and `address` is destroyed at the end of the loop. When the visitor's function continues, its reference points to memory that belongs to somebody else. Here we see garbage. It could also be the password of the next visitor.

The compiler doesn't warn. AddressSanitizer finds it:

```text
ERROR: AddressSanitizer: stack-use-after-scope on address 0x7f3e28900150
    #2 0x560339e0ad49 in visit goodbye.cpp:13
    #4 0x560339e46525 in Loop::turn() core/loop.cpp:36
```

The rule: **a coroutine that's handed to the loop takes its parameters by value.** They're then copied into the frame and live as long as it does. A reference is fine only for something that's sure to live longer, such as the loop itself, or if the caller waits with `co_await` at once.

Lambdas have the same trap in a different place. What a lambda has captured is stored in the lambda, and not in the frame. So `loop.spawn([&]() -> Task<> { ... }())` works with a lambda that's gone after this line. In our tests, everything is passed as a parameter.

## Step 1: time, for a coroutine

`Ready` gets a time as well. Whoever waits goes on when there's something to read, **or** when the time has run out, and `co_await` says which it was:

```cpp
Time first = never;
for (const Ready* waiter : waiting_) {
    interests.push_back({waiter->id_, waiter->want_, false});
    first = std::min(first, waiter->until_);
}
if (!interests.empty()) net_.wait(interests, first);
const Time now = net_.now();

// First decide who goes on, then let them. A task that goes on may start to wait again at once.
std::vector<Ready*> still_waiting;
for (std::size_t i = 0; i < waiting_.size(); i++) {
    const bool late = waiting_[i]->until_ <= now;        // counts even if there would be something to read
    waiting_[i]->ready_ = interests[i].ready && !late;
    (interests[i].ready || late ? due_ : still_waiting).push_back(waiting_[i]);
}
```

The loop waits until the earliest of all these times. Sleeping is the same thing without a socket: an id below 0 is never ready.

Look at `late`. If the time is up **and** there's something to read, the time wins. The other way round, a visitor who always has something to say would never be too late.

## Step 2: a limit that can't be stretched

Many servers have a limit such as "30 seconds without a message". Now send one letter every 29 seconds. You're never late, and you stay for ever. This attack is known as **Slowloris**, and with a few hundred connections it has switched off large web servers.

So we set the limit for the **whole visit**, at the start, and nothing moves it:

```cpp
Connection line(loop_, visitor.id, loop_.net().now() + limits_.visit);
```

The connection passes this one moment on to everything that waits: `line`, `send` and `pause`. You can't forget it in one place, because there's no way to wait without it:

```cpp
// co_await line.pause(2s), but never longer than the visit may last
Loop::Ready pause(Time length) { return loop_.ready(-1, Want::read, std::min(loop_.net().now() + length, until_)); }
```

The pause of two seconds after a wrong password makes the decoy more credible, since real systems do that too. It costs nothing, as only this one function waits.

## Step 3: a place that gives itself back

```cpp
Lure::Seat::Seat(Lure& lure, std::string address) : lure_(lure), address_(std::move(address)) {
    if (lure_.seats_ >= lure_.limits_.visitors) return;
    std::size_t& open = lure_.open_[address_];
    if (open >= lure_.limits_.per_address) return;
    open++;
    lure_.seats_++;
    granted_ = true;
}

Lure::Seat::~Seat() {
    if (!granted_) return;
    lure_.seats_--;
    const auto it = lure_.open_.find(address_);
    if (--it->second == 0) lure_.open_.erase(it);            // or the map would remember everybody who was ever here
}
```

A `Seat` is RAII for a number. It's counted when it's made and given back in the destructor, whether the visitor leaves, runs out of time, or the program stops. With `count++` at the start and `count--` at the end, there would be one `co_return` in between that forgets it. After a few weeks, all places would be taken by nobody.

Look at the last line. An address that has no more visitors is removed from the map. Otherwise the map would grow with every address that ever came, and an attacker can have a lot of them. **Everything that grows with strangers needs a rule for how it shrinks.**

Somebody who's turned away gets no line in the journal. Otherwise ten thousand attempts per second would be ten thousand lines per second, and the disk would be full in the morning.

## Step 4: test the nasty ones

```cpp
void test_limits() {
    // One byte per second for ever, a flood without a break, and somebody who never reads the answers
    std::vector<std::pair<Time, std::string>> drops;
    for (int i = 0; i < 1000; i++) drops.emplace_back(i * 1s, "x");
    std::string flood;
    for (int i = 0; i < 100'000; i++) flood += "a\n";
    SimNet net({{.address = "192.0.2.1", .says = drops}, {.address = "192.0.2.2", .says = {{0s, flood}}}, {.address = "192.0.2.3", .room = 3}});
    Notes notes;
    run(net, notes);
    for (const Guest& guest : net.guests) check(guest.closed <= 180s);

    std::vector<Guest> crowd(50);                            // all from one address
    crowd[49].address = "192.0.2.9";
    SimNet busy(crowd);
    Notes busy_notes;
    run(busy, busy_notes);
    check(count(busy_notes.text, "\"came\"") == 6 && busy_notes.text.contains("192.0.2.9"));
    for (const Guest& guest : busy.guests) check(guest.closed <= 180s);
}
```

One sends a letter per second for 1000 seconds. One sends 100,000 lines at once. And one never reads the answers, so that `send` has to wait. All three have to be gone after 180 seconds. In real time, this test would take three minutes. Here it takes a moment.

```text
$ ctest --test-dir build
1/2 Test #1: core .............................   Passed    0.03 sec
2/2 Test #2: shape ............................   Passed    0.00 sec
100% tests passed, 0 tests failed out of 2
```

## Practice

**1.** Why is this wrong, and how do you fix it?

```cpp
Task<> greet(Loop& loop, std::string_view name);

void welcome(Loop& loop) {
    const std::string name = "visitor " + std::to_string(7);
    loop.spawn(greet(loop, name));
}
```

:::answer
The `string_view` is taken by value, but it's only a pointer and a length. The text behind it belongs to `welcome`, and is gone when `greet` continues. "By value" has to mean the thing itself: `std::string name`. The same goes for `std::span` and for iterators.
:::

**2.** An attacker with IPv6 usually has 18 billion billion addresses, a whole network that starts with the same 64 bits. What does that mean for `per_address`?

:::answer
Each connection can come from a new address, so the limit never applies. For IPv6, you'd count the first 64 bits, because that's what one customer gets. `2001:db8:1:2::/64` is then one visitor. The limit for all together still holds, but one person can take all the places.
:::

**3.** The limit of 500 is reached, and all places belong to one attacker with many addresses. Real visitors are turned away. Is that a problem here?

:::answer
For a shop it would be. For a decoy, it isn't a big one: its visitors **are** the attackers, and this one gets written down. After three minutes at most, the places are free again. Always ask what a limit protects. Here it's the computer that the decoy runs on.
:::

## The files

:::solution core/connection.hpp and core/connection.cpp
```cpp
// connection.hpp - a visitor's line, which hangs up by itself
#ifndef CORE_CONNECTION_HPP
#define CORE_CONNECTION_HPP

#include <algorithm>
#include <cstddef>
#include <optional>
#include <string>

#include "core/loop.hpp"
#include "core/net.hpp"
#include "core/task.hpp"

inline constexpr std::size_t max_line = 512;

class Connection {
public:
    Connection(Loop& loop, int id, Time until) : loop_(loop), id_(id), until_(until) {}
    Connection(const Connection&) = delete;
    Connection& operator=(const Connection&) = delete;
    ~Connection() { loop_.net().close(id_); }

    // The next line without its end. Nothing if the visitor hung up, sent too much, or took too long.
    Task<std::optional<std::string>> line();

    // False if the visitor is gone. The text is a copy on purpose: this task may live longer than the caller's string.
    Task<bool> send(std::string text);

    // co_await line.pause(2s), but never longer than the visit may last
    Loop::Ready pause(Time length) { return loop_.ready(-1, Want::read, std::min(loop_.net().now() + length, until_)); }

private:
    Loop& loop_;
    int id_;
    Time until_;                                             // for the whole visit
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
        if (!co_await loop_.ready(id_, Want::read, until_)) co_return std::nullopt;
        std::array<char, 1024> bytes;
        const Moved got = loop_.net().read(id_, bytes);
        if (got.status == Status::closed) co_return std::nullopt;
        waiting_.append(bytes.data(), got.size);
    }
}

Task<bool> Connection::send(std::string text) {
    std::string_view rest = text;
    while (!rest.empty()) {
        if (!co_await loop_.ready(id_, Want::write, until_)) co_return false;
        const Moved sent = loop_.net().write(id_, rest);
        if (sent.status == Status::closed) co_return false;
        rest.remove_prefix(sent.size);
    }
    co_return true;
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
    // co_await loop.ready(id, Want::read, until)   the same, but false if the time runs out first
    class Ready {
    public:
        Ready(Loop& loop, int id, Want want, Time until) : loop_(loop), id_(id), want_(want), until_(until) {}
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
        bool await_resume() const noexcept { return ready_; }

    private:
        friend class Loop;
        Loop& loop_;
        int id_;
        Want want_;
        Time until_;
        bool ready_ = false;
        std::coroutine_handle<> task_;
        bool listed_ = false;                                // is the loop holding a pointer to this?
    };

    Ready ready(int id, Want want, Time until = never) { return Ready(*this, id, want, until); }
    Ready sleep(Time length) { return Ready(*this, -1, Want::read, net_.now() + length); }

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
    Time first = never;
    for (const Ready* waiter : waiting_) {
        interests.push_back({waiter->id_, waiter->want_, false});
        first = std::min(first, waiter->until_);
    }
    if (!interests.empty()) net_.wait(interests, first);
    const Time now = net_.now();

    // First decide who goes on, then let them. A task that goes on may start to wait again at once.
    std::vector<Ready*> still_waiting;
    for (std::size_t i = 0; i < waiting_.size(); i++) {
        const bool late = waiting_[i]->until_ <= now;        // counts even if there would be something to read
        waiting_[i]->ready_ = interests[i].ready && !late;
        (interests[i].ready || late ? due_ : still_waiting).push_back(waiting_[i]);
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
#include <map>
#include <string>

#include "core/journal.hpp"
#include "core/loop.hpp"
#include "core/net.hpp"
#include "core/task.hpp"

struct Limits {
    Time visit = std::chrono::minutes(3);                    // for a whole visit, however busy it is
    std::size_t visitors = 500;                              // at the same time
    std::size_t per_address = 5;
};

class Lure {
public:
    Lure(Loop& loop, Journal& journal, Limits limits) : loop_(loop), journal_(journal), limits_(limits) {}
    Lure(const Lure&) = delete;
    Lure& operator=(const Lure&) = delete;
    ~Lure() { loop_.clear(); }                               // the visits use this object, so they have to end first

    // Takes visitors from this listener for as long as the program runs.
    Task<> welcome(int listener);

private:
    // One visitor's place. Gives it back when the visit ends, in whatever way.
    class Seat {
    public:
        Seat(Lure& lure, std::string address);
        Seat(const Seat&) = delete;
        Seat& operator=(const Seat&) = delete;
        ~Seat();
        bool granted() const { return granted_; }

    private:
        Lure& lure_;
        std::string address_;
        bool granted_ = false;
    };

    // Coroutines take their parameters by value: the caller's variables may be gone when they go on.
    Task<> visit(Visitor visitor);

    Loop& loop_;
    Journal& journal_;
    Limits limits_;
    std::map<std::string, std::size_t> open_;                // visitors per address
    std::size_t seats_ = 0;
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

Lure::Seat::Seat(Lure& lure, std::string address) : lure_(lure), address_(std::move(address)) {
    if (lure_.seats_ >= lure_.limits_.visitors) return;
    std::size_t& open = lure_.open_[address_];
    if (open >= lure_.limits_.per_address) return;
    open++;
    lure_.seats_++;
    granted_ = true;
}

Lure::Seat::~Seat() {
    if (!granted_) return;
    lure_.seats_--;
    const auto it = lure_.open_.find(address_);
    if (--it->second == 0) lure_.open_.erase(it);            // or the map would remember everybody who was ever here
}

Task<> Lure::welcome(int listener) {
    while (true) {
        co_await loop_.ready(listener, Want::read);
        Visitor visitor = loop_.net().accept(listener);
        if (visitor.status == Status::ok) loop_.spawn(visit(std::move(visitor)));
    }
}

Task<> Lure::visit(Visitor visitor) {
    Connection line(loop_, visitor.id, loop_.net().now() + limits_.visit);
    const Seat seat(*this, visitor.address);
    if (!seat.granted()) co_return;                          // without a word in the journal, or a flood would fill the disk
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
        co_await line.pause(2s);                             // as a real one does, to slow down people who guess
        if (!co_await line.send("Login incorrect\r\n")) break;
    }
    journal_.note(number, "left", {});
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
        Lure lure(loop, journal, Limits{});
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
    Lure lure(loop, notes, Limits{});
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

void test_limits() {
    // One byte per second for ever, a flood without a break, and somebody who never reads the answers
    std::vector<std::pair<Time, std::string>> drops;
    for (int i = 0; i < 1000; i++) drops.emplace_back(i * 1s, "x");
    std::string flood;
    for (int i = 0; i < 100'000; i++) flood += "a\n";
    SimNet net({{.address = "192.0.2.1", .says = drops}, {.address = "192.0.2.2", .says = {{0s, flood}}}, {.address = "192.0.2.3", .room = 3}});
    Notes notes;
    run(net, notes);
    for (const Guest& guest : net.guests) check(guest.closed <= 180s);

    std::vector<Guest> crowd(50);                            // all from one address
    crowd[49].address = "192.0.2.9";
    SimNet busy(crowd);
    Notes busy_notes;
    run(busy, busy_notes);
    check(count(busy_notes.text, "\"came\"") == 6 && busy_notes.text.contains("192.0.2.9"));
    for (const Guest& guest : busy.guests) check(guest.closed <= 180s);
}

void test_clean_up() {
    // The program ends while people are still there: every line has to be closed, exactly once.
    SimNet net({{}, {.address = "192.0.2.2", .says = {{0s, "root\n"}}}});
    Notes notes;
    {
        Loop loop(net);
        Lure lure(loop, notes, Limits{});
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
    test_limits();
    test_clean_up();
    return result();
}
```
:::

## Self-check

> [!CHECK]
> - Why must a coroutine take its parameters by value?
> - What's wrong with a time limit that starts again with every message?
> - What does `Seat` guarantee that `count--` doesn't?
> - Why is nothing written down about visitors who are turned away?

## Checkpoint

Nobody can stay for ever, or take all the places alone. But so far, emberlure is boring: every password is wrong. In F2.3 it lets people in, to a computer that doesn't exist.
