---
title: "CX4: probewatch, who is trying the doors?"
group: "Part 1: First tools"
summary: Read the log of a web server and find the visitors who are looking for a way in, and learn structs, maps, string_view and its trap, sorting by several things, and printing text that an attacker wrote.
labs: [bash-basics, linux-pipes-and-text]
---
## What you'll build

Every web server on the internet is probed all day by programs looking for forgotten files and old holes. `probewatch` reads the server's log and shows who does it:

```text
$ ./probewatch access.log
client               requests  refused  probes  first probe
203.0.113.9                 3        3       3  /.env
198.51.100.7                1        1       1  /files?name=../../../../etc/passwd
192.0.2.10                  3        1       0
192.0.2.44                  2        0       0
lines skipped: 1 (not in the format of an access log)
```

## What you'll learn

- A `struct`, to keep things together that belong together
- `std::map`, to find something by its name
- `std::string_view`: fast, and dangerous when you keep it
- Taking a line apart, step by step, when any step can fail
- Sorting by several things at once
- Why printing a log can be an attack on you

## Step 1: know your input

Save this as `access.log`:

```text
192.0.2.10 - - [25/Dec/2026:10:14:02 +0000] "GET / HTTP/1.1" 200 5120 "-" "Mozilla/5.0"
192.0.2.10 - - [25/Dec/2026:10:14:03 +0000] "GET /style.css HTTP/1.1" 200 1804 "-" "Mozilla/5.0"
203.0.113.9 - - [25/Dec/2026:10:14:20 +0000] "GET /.env HTTP/1.1" 404 153 "-" "curl/8.5.0"
203.0.113.9 - - [25/Dec/2026:10:14:20 +0000] "GET /.git/config HTTP/1.1" 404 153 "-" "curl/8.5.0"
192.0.2.44 - - [25/Dec/2026:10:15:41 +0000] "GET /about HTTP/1.1" 200 2210 "-" "Mozilla/5.0"
203.0.113.9 - - [25/Dec/2026:10:15:42 +0000] "GET /wp-login.php HTTP/1.1" 404 153 "-" "curl/8.5.0"
198.51.100.7 - - [25/Dec/2026:10:16:08 +0000] "GET /files?name=../../../../etc/passwd HTTP/1.1" 400 150 "-" "python-requests/2.32"
198.51.100.7 - - [25/Dec/2026:10:16:09 +0000] "\x16\x03\x01" 400 150 "-" "-"
192.0.2.10 - - [25/Dec/2026:10:17:30 +0000] "GET /missing.png HTTP/1.1" 404 153 "-" "Mozilla/5.0"
192.0.2.44 - - [25/Dec/2026:10:18:02 +0000] "POST /contact HTTP/1.1" 200 88 "-" "Mozilla/5.0"
```

This is the *combined* format that nginx and Apache write. The parts of a line are:

| Part | Example |
|---|---|
| address of the client | `203.0.113.9` |
| two names, mostly unused | `- -` |
| time | `[25/Dec/2026:10:14:20 +0000]` |
| the request: method, path, version | `"GET /.env HTTP/1.1"` |
| the answer's status | `404` |
| its size in bytes | `153` |
| the page they came from, and their program | `"-" "curl/8.5.0"` |

A status of 200 means it worked, and 400 to 499 means the request was refused.

Now look at it the way you learned to in the last lessons, and ask **who wrote this**. The server wrote the time and the status. The path and the name of the program were written by the visitor. An attacker decides what's in them. The strange line with `\x16\x03\x01` isn't even a request: someone tried to speak HTTPS to a port that only knows HTTP.

## Step 2: keep things together

One request has an address, a path and a status. A `struct` makes one type out of them:

```cpp
// access_log.hpp (excerpt)
// One request. It owns its text, so it stays good after the line is gone.
struct Request {
    std::string client;
    std::string path;
    int status = 0;
};

struct Client {
    std::string address;
    int requests = 0;
    int refused = 0;              // answers from 400 to 499
    int probes = 0;
    std::string first_probe;
};
```

Each part has a name: `request.path`, `client.probes`. The `= 0` matters. **A plain number that isn't given a value holds whatever was in memory before.** In C++23, reading it is undefined behavior. C++26 makes it a plain error, but the number is still wrong. So give every number in a struct a value where you declare it. `std::string` starts empty by itself.

## Step 3: count by address, the tempting way

A `std::map` finds a value by a key: `counts["192.0.2.10"]++` adds one to the count of that address, and starts at 0 if it's new.

And there is `std::string_view`, which you met in [CX1](/tracks/cpp-foundations/cx01-passcheck). It looks at a piece of text without copying it, so it's fast. Put the two together:

```cpp
// naive.cpp - counts clients, and loses them
#include <fstream>
#include <map>
#include <print>
#include <string>
#include <string_view>

int main() {
    std::ifstream file("access.log");
    std::map<std::string_view, int> counts;
    std::string line;
    while (std::getline(file, line)) {
        const std::string_view view = line;
        counts[view.substr(0, view.find(' '))]++;   // bug: the map keeps a view of line
    }
    for (const auto& [client, n] : counts) std::println("{} {}", client, n);
}
```

In the log, `192.0.2.10` made three requests, `203.0.113.9` three, `198.51.100.7` two and `192.0.2.44` two. Without the safety nets, the program says:

```text
$ ./naive_plain | cat -v
^@92.0.2.44 4
^@92.0.2.44  3
^@92.0.2.44 - 2
M-=arY^E^@^@^@M-B\ 1
```

Garbage, and different garbage on another computer. A `string_view` is only a **place and a length**. All of these point into `line`, and `line` gets new contents with every round of the loop. The keys change under the map's hands.

```text
$ ./naive
...
==25581==ERROR: AddressSanitizer: heap-use-after-free on address 0x508000000020 at pc 0x7f99b56c9eaa bp 0x7ffe14d92340 sp 0x7ffe14d91ae8
...
    #11 0x55ed4484c093 in main /home/ada/cx4/naive.cpp:14
...
```

> [!PITFALL]
> **A `string_view` is for looking, not for keeping.** Taking one as a parameter is good, because the text outlives the call. Storing one in a map, a vector or a struct is a bug waiting to happen, unless the text is part of the program itself, like the list of signs below. When you keep something, keep a `std::string`.

That's why `Request` and `Client` hold `std::string`. The rule has a name, **ownership**: whoever keeps a thing must own it. Part 2 of this track is about that.

## Step 4: take the line apart

A small helper does one step: find a mark, return what's before it, and move on to what's behind it:

```cpp
// access_log.cpp (excerpt)
// Cuts text at the first mark: returns what came before it and leaves the rest in text.
std::optional<std::string_view> take_until(std::string_view& text, std::string_view mark) {
    const std::size_t at = text.find(mark);
    if (at == std::string_view::npos) return std::nullopt;
    const std::string_view taken = text.substr(0, at);
    text.remove_prefix(at + mark.size());
    return taken;
}
```

Here `string_view` is right: everything stays inside this one line, while the line is there. `std::string_view& text` is a reference without `const`, so the function can change the caller's view. `remove_prefix` moves its beginning and doesn't touch the text.

```cpp
// access_log.cpp (excerpt)
std::optional<Request> parse_line(std::string_view line) {
    // 203.0.113.9 - - [25/Dec/2026:10:14:02 +0000] "GET /index.html HTTP/1.1" 200 5120
    const auto client = take_until(line, " ");
    if (!client || client->empty()) return std::nullopt;
    if (!take_until(line, "] \"")) return std::nullopt;                 // names and time: not needed
    if (!take_until(line, " ")) return std::nullopt;                    // GET, POST and so on
    const auto path = take_until(line, " HTTP/");
    if (!path || path->empty()) return std::nullopt;
    if (!take_until(line, "\" ")) return std::nullopt;

    const std::string_view code = line.substr(0, line.find(' '));
    int status = 0;
    const char* end = code.data() + code.size();
    const auto [stopped, error] = std::from_chars(code.data(), end, status);
    if (error != std::errc{} || stopped != end || status < 100 || status > 599) return std::nullopt;

    return Request{std::string(*client), std::string(*path), status};
}
```

Every step can fail, and each failure ends the function with "nothing". There is no place where the program goes on with half a line. Only at the end, when everything has been checked, are the pieces copied into a `Request` that owns them.

Why not split the line at every space? Because the attacker writes the path and the program's name, and both may hold spaces. A program that counts spaces can be led to read a part of the path as the status.

## Step 5: what is a probe?

```cpp
// access_log.cpp (excerpt)
constexpr std::array<std::string_view, 9> signs = {
    "../", "%2e%2e", "/.env", "/.git", "/etc/passwd", "wp-login", "phpmyadmin", "<script", "%3cscript",
};
```

`../` tries to climb out of the website's folder. `/.env` and `/.git` hold passwords and source code when someone forgets to protect them. `%2e%2e` is `..` written in another way, to slip past simple filters.

```cpp
// access_log.cpp (excerpt)
bool is_probe(std::string_view path) {
    std::string small(path);
    for (char& c : small) c = static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
    return std::ranges::any_of(signs, [&small](std::string_view sign) { return small.contains(sign); });
}
```

The part `[&small](std::string_view sign) { ... }` is a **lambda**, a function without a name, written right where it's needed. `[&small]` lets it use the variable `small`. `any_of` calls it for each sign until one says yes.

> [!NOTE]
> This is a list of what's bad, and the last lesson said such lists always miss something. That's true here too. For a report it's acceptable, because a missed probe is a missing line in a table. As the thing that **protects** your server, it would be the wrong tool.

## Step 6: add it up, within limits

```cpp
// access_log.cpp (excerpt)
Report read_log(std::istream& in) {
    Report report;
    std::map<std::string, Client> by_address;
    std::string line;
    while (std::getline(in, line)) {
        const auto request = line.size() <= max_line ? parse_line(line) : std::nullopt;
        if (!request) {
            report.skipped++;
            continue;
        }
```

The rest of the loop counts:

```cpp
// access_log.cpp (excerpt)
        Client& client = by_address[request->client];
        client.requests++;
        if (request->status >= 400 && request->status < 500) client.refused++;
        if (is_probe(request->path)) {
            if (client.probes == 0) client.first_probe = request->path;
            client.probes++;
        }
```

`Client& client = by_address[...]` is a reference into the map. Unlike a vector, a `std::map` doesn't move its items when it grows, so the reference would stay good even then.

There are two limits. A line longer than 8,192 bytes is skipped. And after 100,000 different addresses, new ones are counted but not stored, because an attacker with many addresses could otherwise fill your memory **through your own log**. Neither happens silently: both are counted and reported. If a tool leaves something out, it has to say so.

To sort, tell `std::ranges::sort` when one client comes before another:

```cpp
// access_log.cpp (excerpt)
    std::ranges::sort(report.clients, [](const Client& a, const Client& b) {
        if (a.probes != b.probes) return a.probes > b.probes;
        if (a.requests != b.requests) return a.requests > b.requests;
        return a.address < b.address;
    });
```

Most probes first, then most requests, then by address. The last line looks superfluous, but without it two equal clients could appear in any order, and comparing today's report with yesterday's would show changes that aren't there.

> [!PITFALL]
> The comparison must say **no** when two things are equal, so use `<` or `>` and never `<=`. With `<=`, the sort can run past the end of the list. That's undefined behavior again.

## Step 7: don't let the log talk to your terminal

Terminals understand hidden commands in the text they show. They start with the character ESC, and they set colors, move the cursor and clear the screen. So what if an attacker puts such a command in a path, and you print that path?

They could erase the line that shows them. In some terminals, worse has been possible. nginx writes such characters as `\x1b`, but not every program that writes logs is so careful. So clean the text **where you print it**:

```cpp
// access_log.cpp (excerpt)
std::string printable(std::string_view text, std::size_t limit) {
    std::string result;
    for (const char c : text.substr(0, limit)) {
        const auto byte = static_cast<unsigned char>(c);
        if (byte >= 0x20 && byte < 0x7f) {
            result += c;
        } else {
            result += std::format("\\x{:02x}", byte);
        }
    }
    if (text.size() > limit) result += "...";
    return result;
}
```

Letters, digits and signs that you can see pass through. Everything else is written as a number. A test shows it with a real command, the one that clears the screen:

```cpp
// test_log.cpp (excerpt)
assert(printable("a\x1b[2Jb", 60) == "a\\x1b[2Jb");
```

This is a general rule. **Text is harmless or dangerous depending on where it goes.** A `<script>` does nothing in a terminal and a lot in a web page. A quote does nothing in a log and a lot in a database query. So you clean text on its way out, for the place it's going to.

## Step 8: test every broken line

```cpp
// test_log.cpp (excerpt)
    // Every shorter version of a good line is either read or refused, and never crashes
    for (std::size_t n = 0; n < good.size(); n++) {
        const std::string cut = good.substr(0, n);
        const auto result = parse_line(cut);
        assert(!result || result->client == "203.0.113.9");
    }
```

The first loop takes a good line and cuts it off after 0 characters, 1 character, 2 characters and so on. Nobody would write these 91 tests by hand, and each one is a line that a full disk or a crash could leave behind. With the sanitizers on, a single wrong step in any of them stops the test. In CX9 you'll let a program invent millions of broken inputs.

```text
$ make test
...
all tests passed
```

`probewatch` returns 1 when it found a probe, 0 when it found none, and 2 when it couldn't read the log. So another program can call it every hour and send you a message.

## Practice

**1.** Is this right?

```cpp
// (excerpt)
std::string_view name_of(const std::string& path) {
    std::string name = path.substr(path.rfind('/') + 1);
    return name;
}
```

:::answer
No. `name` is gone when the function ends, and the `string_view` it returns points to it. Return a `std::string`. Or take a `std::string_view` as the parameter and return `path.substr(...)` of that: then the result points into the caller's text, which is still there.
:::

**2.** Add a column with the number of **different** paths that each client asked for. An ordinary visitor sees a few pages, and a scanner tries hundreds.

:::hint
`std::set<std::string>` keeps every value once. Add one with `insert`, and count them with `size()`.
:::

:::solution
In `struct Client`, with `#include <set>` at the top:

```cpp
// access_log.hpp (excerpt)
    std::set<std::string> paths;  // at most max_paths of them
```

In `read_log`, after `client.requests++`:

```cpp
// access_log.cpp (excerpt)
        if (client.paths.size() < max_paths) client.paths.insert(request->path);
```

Set `max_paths` to something like 1,000. Did you think of a limit? The paths are written by the attacker, so without one, they decide how much memory you use.
:::

**3.** `203.0.113.9` is at the top of the report. Is that the person who attacks you?

:::answer
You only know that the requests came from that address. It can be a rented server, somebody's hacked camera, or the exit of a VPN that a thousand people use. If your server sits behind a proxy, all requests may even seem to come from the proxy. The report tells you where to look. It doesn't prove who did it.
:::

## Project solution

> [!PROJECT]
> Build `probewatch ACCESS_LOG`:
> 1. it reads the common and the combined format, and skips and counts lines that are neither;
> 2. it shows the ten clients with the most probes, with their requests, refused requests and first probe;
> 3. it stores at most 100,000 clients, and says when it left something out;
> 4. nothing from the log reaches the terminal uncleaned;
> 5. it returns 1 for probes, 0 for none, and 2 when it couldn't read the log;
> 6. `make test` passes.

:::solution Project solution
`access_log.hpp`:

```cpp
// access_log.hpp - reads the access log of a web server and adds up who did what
#ifndef ACCESS_LOG_HPP
#define ACCESS_LOG_HPP

#include <cstddef>
#include <istream>
#include <map>
#include <optional>
#include <string>
#include <string_view>
#include <vector>

inline constexpr std::size_t max_line = 8192;
inline constexpr std::size_t max_clients = 100'000;

// One request. It owns its text, so it stays good after the line is gone.
struct Request {
    std::string client;
    std::string path;
    int status = 0;
};

struct Client {
    std::string address;
    int requests = 0;
    int refused = 0;              // answers from 400 to 499
    int probes = 0;
    std::string first_probe;
};

struct Report {
    std::vector<Client> clients;  // most probes first, then most requests, then by address
    int skipped = 0;              // lines that made no sense
    int ignored = 0;              // requests from new clients after max_clients
};

// Reads one line in the common or combined format, or nothing if it isn't one.
std::optional<Request> parse_line(std::string_view line);

// Whether a path looks like someone trying doors.
bool is_probe(std::string_view path);

// The text with everything a terminal could act on written out, cut to at most limit bytes of input.
std::string printable(std::string_view text, std::size_t limit);

Report read_log(std::istream& in);

#endif
```

`access_log.cpp`:

```cpp
// access_log.cpp
#include "access_log.hpp"

#include <algorithm>
#include <array>
#include <cctype>
#include <charconv>
#include <format>
#include <system_error>
#include <utility>

namespace {

constexpr std::array<std::string_view, 9> signs = {
    "../", "%2e%2e", "/.env", "/.git", "/etc/passwd", "wp-login", "phpmyadmin", "<script", "%3cscript",
};

// Cuts text at the first mark: returns what came before it and leaves the rest in text.
std::optional<std::string_view> take_until(std::string_view& text, std::string_view mark) {
    const std::size_t at = text.find(mark);
    if (at == std::string_view::npos) return std::nullopt;
    const std::string_view taken = text.substr(0, at);
    text.remove_prefix(at + mark.size());
    return taken;
}

}  // namespace

std::optional<Request> parse_line(std::string_view line) {
    // 203.0.113.9 - - [25/Dec/2026:10:14:02 +0000] "GET /index.html HTTP/1.1" 200 5120
    const auto client = take_until(line, " ");
    if (!client || client->empty()) return std::nullopt;
    if (!take_until(line, "] \"")) return std::nullopt;                 // names and time: not needed
    if (!take_until(line, " ")) return std::nullopt;                    // GET, POST and so on
    const auto path = take_until(line, " HTTP/");
    if (!path || path->empty()) return std::nullopt;
    if (!take_until(line, "\" ")) return std::nullopt;

    const std::string_view code = line.substr(0, line.find(' '));
    int status = 0;
    const char* end = code.data() + code.size();
    const auto [stopped, error] = std::from_chars(code.data(), end, status);
    if (error != std::errc{} || stopped != end || status < 100 || status > 599) return std::nullopt;

    return Request{std::string(*client), std::string(*path), status};
}

bool is_probe(std::string_view path) {
    std::string small(path);
    for (char& c : small) c = static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
    return std::ranges::any_of(signs, [&small](std::string_view sign) { return small.contains(sign); });
}

std::string printable(std::string_view text, std::size_t limit) {
    std::string result;
    for (const char c : text.substr(0, limit)) {
        const auto byte = static_cast<unsigned char>(c);
        if (byte >= 0x20 && byte < 0x7f) {
            result += c;
        } else {
            result += std::format("\\x{:02x}", byte);
        }
    }
    if (text.size() > limit) result += "...";
    return result;
}

Report read_log(std::istream& in) {
    Report report;
    std::map<std::string, Client> by_address;
    std::string line;
    while (std::getline(in, line)) {
        const auto request = line.size() <= max_line ? parse_line(line) : std::nullopt;
        if (!request) {
            report.skipped++;
            continue;
        }
        if (by_address.size() >= max_clients && !by_address.contains(request->client)) {
            report.ignored++;
            continue;
        }
        Client& client = by_address[request->client];
        client.requests++;
        if (request->status >= 400 && request->status < 500) client.refused++;
        if (is_probe(request->path)) {
            if (client.probes == 0) client.first_probe = request->path;
            client.probes++;
        }
    }

    for (auto& [address, client] : by_address) {
        client.address = address;
        report.clients.push_back(std::move(client));
    }
    std::ranges::sort(report.clients, [](const Client& a, const Client& b) {
        if (a.probes != b.probes) return a.probes > b.probes;
        if (a.requests != b.requests) return a.requests > b.requests;
        return a.address < b.address;
    });
    return report;
}
```

`probewatch.cpp`:

```cpp
// probewatch.cpp - who is trying the doors of this web server?
#include <fstream>
#include <print>

#include "access_log.hpp"

constexpr std::size_t shown = 10;

int main(int argc, char** argv) {
    if (argc != 2) {
        std::println(stderr, "usage: probewatch ACCESS_LOG");
        return 2;
    }
    std::ifstream file(argv[1]);
    if (!file) {
        std::println(stderr, "probewatch: can't open {}", argv[1]);
        return 2;
    }
    const Report report = read_log(file);
    if (file.bad()) {
        std::println(stderr, "probewatch: reading {} failed", argv[1]);
        return 2;
    }

    bool found = false;
    std::println("{:<20} {:>8} {:>8} {:>7}  {}", "client", "requests", "refused", "probes", "first probe");
    for (std::size_t i = 0; i < report.clients.size() && i < shown; i++) {
        const Client& c = report.clients[i];
        std::println("{:<20} {:>8} {:>8} {:>7}  {}", printable(c.address, 45), c.requests, c.refused, c.probes,
                     printable(c.first_probe, 60));
        if (c.probes > 0) found = true;
    }
    if (report.clients.size() > shown) std::println("... and {} more clients", report.clients.size() - shown);
    if (report.skipped > 0) std::println(stderr, "lines skipped: {} (not in the format of an access log)", report.skipped);
    if (report.ignored > 0) std::println(stderr, "requests ignored: {} (too many different clients)", report.ignored);
    return found ? 1 : 0;
}
```

`test_log.cpp`:

```cpp
// test_log.cpp
#undef NDEBUG
#include <cassert>
#include <print>
#include <sstream>

#include "access_log.hpp"

int main() {
    const std::string good = R"(203.0.113.9 - - [25/Dec/2026:10:14:02 +0000] "GET /a?b=c HTTP/1.1" 404 153 "-" "curl/8.5.0")";
    const auto request = parse_line(good);
    assert(request && request->client == "203.0.113.9" && request->path == "/a?b=c" && request->status == 404);

    // Every shorter version of a good line is either read or refused, and never crashes
    for (std::size_t n = 0; n < good.size(); n++) {
        const std::string cut = good.substr(0, n);
        const auto result = parse_line(cut);
        assert(!result || result->client == "203.0.113.9");
    }
    for (const char* bad : {"", " ", "hello", "1.2.3.4 - - [x] \"GET / HTTP/1.1\" 99 1", "1.2.3.4 - - [x] \"GET / HTTP/1.1\" 20x 1",
                            "1.2.3.4 - - [x] \"\\x16\\x03\\x01\" 400 226"}) {
        assert(!parse_line(bad));
    }

    assert(is_probe("/static/../../etc/hosts"));
    assert(is_probe("/WP-Login.php"));
    assert(is_probe("/%2E%2E/secret"));
    assert(!is_probe("/environment"));

    assert(printable("/plain", 60) == "/plain");
    assert(printable("a\x1b[2Jb", 60) == "a\\x1b[2Jb");
    assert(printable("abcdef", 3) == "abc...");

    std::istringstream log(good + "\n" + good + "\nnonsense\n" + std::string(max_line + 1, 'x') + "\n"
                           + "198.51.100.7 - - [x] \"GET /.env HTTP/1.1\" 404 1\n");
    const Report report = read_log(log);
    assert(report.skipped == 2 && report.clients.size() == 2);
    assert(report.clients[0].address == "198.51.100.7" && report.clients[0].probes == 1);
    assert(report.clients[0].first_probe == "/.env");
    assert(report.clients[1].requests == 2 && report.clients[1].refused == 2);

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

all: probewatch

probewatch: probewatch.cpp access_log.cpp access_log.hpp
	$(CXX) $(SHIP) probewatch.cpp access_log.cpp -o $@

test: test_log.cpp access_log.cpp access_log.hpp
	$(CXX) $(DEV) test_log.cpp access_log.cpp -o test_log
	./test_log

clean:
	rm -f probewatch test_log
```
:::

> [!CHALLENGE]
> A long line is skipped, but `std::getline` still reads all of it into memory first. Someone who can write one line of 10 gigabytes can stop your program. Write a `read_line` that reads at most 8,192 bytes and throws away the rest of the line. How do you test it without a 10-gigabyte file?

## Quick reference

| Need | Write |
|---|---|
| Keep values together | `struct Client { std::string address; int requests = 0; };` |
| Find by a key | `std::map<std::string, Client> by_address;` |
| Is the key there? | `by_address.contains(key)` |
| Look at a text for a moment | `std::string_view` as a parameter |
| Keep a text | `std::string` |
| Is any of them ...? | `std::ranges::any_of(list, [](const auto& x) { return ...; })` |
| Sort by your own rule | `std::ranges::sort(list, [](const T& a, const T& b) { return a.n > b.n; })` |

## The habits so far

1. Check every read, limit every input, parse completely or refuse.
2. **Ask who wrote each part of the input.**
3. **Look with `string_view`, keep with `string`.**
4. **Give every number a value** where you declare it.
5. **Clean text for the place it goes to.**
6. **Say what you left out.**

## Self-check

**Q1.** Why did the map with `string_view` keys fall apart?

:::answer
A `string_view` holds only a place and a length. All keys pointed into the variable `line`, and each new line replaced its contents, so the keys changed or pointed to memory that was given back.
:::

**Q2.** Why does `printable` belong where the text is printed, and not where the line is read?

:::answer
What counts as dangerous depends on the place the text goes to: a terminal, a web page and a database each have their own. If you clean it while reading, you clean it for the wrong place, and you lose what was really in the log.
:::

**Q3.** The log is on your own server. Why does the program need limits?

:::answer
Because strangers decide what's in it. Everyone who can send a request can write to the log, choose the path, and use many addresses. Without limits they decide how much memory your program uses.
:::

## Checkpoint

That's Part 1. You've written four tools that take input from people, files, and attackers, and none of them trusts it. In Part 2 you build your own types, and make the compiler enforce the rules that you've kept in your head so far.
