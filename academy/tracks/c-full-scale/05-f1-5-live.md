---
title: "F1.5: While it happens"
group: "Level 1: Solid (sparkscope)"
summary: Watch live traffic through a pipe, throw hundreds of thousands of damaged packets at the program, guard its shape with a test, and ship it.
decks: [c-lang]
labs: [linux-networking, linux-pipes-and-text]
tags: [c, networking, secure-coding, hardening]
---
## What you'll build

```text
$ sparkscope watch < demo.pcap
08:03:15  scan    10.20.0.99      tried 105 ports on 1 machine, and 2 answered
08:03:51  beacon  10.20.0.23      calls 198.51.100.66 port 443 (cdn-sync.example) every 30 s, 8 times so far
08:07:10  tunnel  10.20.0.22      asked for 21 different names in example.net, 39 characters long on average
sparkscope: left out: 10 not IP, 0 cut off, 0 damaged
```

Compare that with F1.4. The scan is reported five seconds after it began, while it's still going on, and the beacon after its eighth call. Here it watches real traffic, with somebody trying 60 ports on the same computer. The last line came **after** Ctrl+C, and you'll see why that isn't obvious:

```text
$ sudo tcpdump -i lo -U -w - | sparkscope watch
tcpdump: listening on lo, link-type EN10MB (Ethernet), snapshot length 262144 bytes
^C120 packets captured
240 packets received by filter
0 packets dropped by kernel
09:28:52  scan    127.0.0.1       tried 60 ports on 1 machine, and 0 answered
```

## What you'll learn

- Programs that work together through a pipe, and why that's also safer
- Results that arrive now, and not 4096 bytes later
- Mutation tests and fuzzing: input that nobody would think of
- Approved output for a whole program
- A test that guards the architecture, and a test that couldn't fail

## Step 1: let somebody else do the dangerous part

To see all packets on a network card, a program needs the rights of the administrator. If sparkscope had them, every mistake in its decoder would be a way to take over the whole computer.

So it doesn't get them. `tcpdump` captures, and writes the same file format to its standard output. sparkscope reads from the pipe as an ordinary user, and can do nothing but calculate and print. If someone finds a hole in it, they've won very little.

It took one line in F1.1 to make this possible: `strcmp(path, "-") == 0 ? stdin : fopen(path, "rb")`. And no line in the core, because it never knew where the bytes came from.

> [!PITFALL]
> `-U` tells tcpdump to pass on every packet at once. Without it, packets are collected until a few thousand bytes have come together, and on a quiet network your "live" view is minutes behind. On a Mac, name the interface with `-i en0`, since without `-i` it may choose one that isn't Ethernet. sparkscope says so if that happens.

## Step 2: check again and again, report once

```c
/* A file is checked once, at its end. A pipe never seems to end, so it's checked all the time. */
static int check(const char *path, bool json, bool live) {
    struct analysis *a = start_analysis();
    if (!a) return EXIT_PROBLEM;
    struct output out = { .json = json };
    struct reporter to = { print_new, &out };
    struct input in;
    int64_t next = 0;
    bool ok = input_open(&in, path);
    while (ok && input_next(&in)) {
        out.now = in.record.time;
        ok = analysis_frame(a, view_of(in.bytes, in.record.kept), out.now);
        if (ok && live && out.now >= next) {
            ok = analysis_check(a, to);
            next = out.now + CHECK_EVERY;
        }
        if (!ok) snprintf(in.error, sizeof in.error, "no memory");
    }
    if (ok && !analysis_check(a, to)) snprintf(in.error, sizeof in.error, "no memory");
    print_left_out(a);
    analysis_free(a);
    return finish(&in, path, out.count > 0 ? EXIT_FOUND : EXIT_CLEAN);
}

static void print_new(void *context, const struct finding *f) {
    struct output *out = context;
    if (!seen_first_time(&out->seen, f)) return;
    out->count++;
    (out->json ? print_finding_json : print_finding)(f, out->now);
    fflush(stdout);                         /* now, and not when 4096 bytes have come together */
}
```

The rules run every ten seconds. They always look at everything that's there, so the scan would be reported again each time, with a higher number. `seen` prevents that:

```c
bool seen_first_time(struct seen *s, const struct finding *f) {
    static const uint8_t no_secret[16];
    char who[ADDRESS_TEXT], text[256];
    int n = snprintf(text, sizeof text, "%s|%s|%s", f->rule, address_text(&f->who, who), f->subject);
    uint64_t mark = siphash(no_secret, text, (size_t)n);
    for (size_t i = 0; i < s->count; i++)
        if (s->marks[i] == mark) return false;
    if (s->count == MAX_SEEN) s->count = 0;     /* full: rather say something twice than not at all */
    s->marks[s->count++] = mark;
    return true;
}
```

It remembers the rule, the address and the subject, and leaves out the text, because that changes. For each finding it keeps only 8 bytes, a hash. And when its 1,024 places are full, it starts from the beginning. An attacker who makes up thousands of addresses can cause that. Then something is reported **twice**, and nothing is lost. When there's a limit, decide on which side the mistake falls.

Two more details:

**`fflush` after each finding.** When the output goes to a terminal, C sends every line at once. When it goes into a pipe or a file, C collects 4096 bytes first. `sparkscope watch | tee log.txt` would stay silent for hours.

**The clock is the time of the packets**, not of the computer. So a test can play ten minutes in a few milliseconds, and the result is the same each time. It has a price: if the network falls completely silent, the check waits for the next packet. Most networks are never quiet for ten seconds. In level 2 you'll build a program that handles time properly.

### Ctrl+C

When you press Ctrl+C, the terminal sends the signal `SIGINT` to **every** program in the pipe. `tcpdump` then writes its last packets and ends. If sparkscope ended at the same moment, these packets would be lost, and the last findings with them. So `watch` ignores the signal. It ends when the pipe does, which is a moment later, after everything has been read.

## Step 3: one line, one object

`--json` is for other programs:

```text
$ sparkscope check --json demo.pcap 2>/dev/null | head -n 1
{"time":"2026-12-21T08:09:45Z","rule":"scan","who":"10.20.0.99","subject":"","text":"tried 200 ports on 1 machine, and 2 answered"}
```

There's one object on each line, and no list around it. A list only becomes valid JSON with the last `]`, and a program that watches never gets there. With lines, a reader can start with the first.

```c
static void print_json_string(const char *s) {
    putchar('"');
    for (; *s; s++) {
        unsigned char c = (unsigned char)*s;
        if (c == '"' || c == '\\') printf("\\%c", c);
        else if (c < 0x20 || c >= 0x7f) printf("\\u%04x", c);
        else putchar(c);
    }
    putchar('"');
}
```

Names were already cleaned in `dns.c`, and they still go through here. The two places protect against different things. There it was the terminal, and here it's quotes and backslashes.

## Step 4: two hundred thousand damaged packets

You've tested the lies you thought of. Now for the others:

```c
int main(void) {
    uint8_t m[512];
    struct frame good[4];
    good[0] = build_tcp("10.0.0.1", 40000, "10.0.0.2", 443, (struct tcp){ .flags = "S" });
    good[1] = build_udp("2001:db8::1", 40000, "2001:db8::2", 5000, "0123456789", 10);
    size_t n = build_dns(m, "www.example.com", "203.0.113.10");
    good[2] = build_udp("10.0.0.2", 53, "10.0.0.1", 40000, m, n);
    good[3] = build_udp("2001:db8::2", 53, "2001:db8::1", 40000, m, n);

    static const uint8_t secret[16];
    struct analysis *a = analysis_new(secret, (struct flow_limits){ .most = 500, .keep = 1000000 });
    if (!a) return 1;
    for (int i = 0; i < 200000; i++) {
        struct frame f = good[below(4)];
        for (uint32_t changes = below(4); changes > 0; changes--) f.bytes[below((uint32_t)f.size)] = (uint8_t)below(256);
        if (below(4) == 0) f.size = below((uint32_t)f.size + 1);
        uint8_t *exact = malloc(f.size + (f.size == 0));    /* not one byte more, so that the sanitizer sees it */
        if (!exact) return 1;
        memcpy(exact, f.bytes, f.size);
        CHECK(analysis_frame(a, view_of(exact, f.size), i));
        free(exact);
```

Four good packets, and in each round one of them gets up to three wrong bytes, or is cut short. Most of the packet stays correct, and that's the point. Pure noise fails at the first field and never reaches the code behind it.

**`exact` is what makes the test sharp.** `struct frame` has 2048 bytes, so a read that goes 5 bytes too far would land in the same array, and nobody would notice. The copy has exactly the right size. AddressSanitizer guards the byte after it.

The last check is about the test itself: the damage has to reach every branch at least a thousand times. Without that, `good[0]` could be broken from the start, and 200,000 rounds would prove nothing.

```text
$ ./build-san/test_mutate
200003 checks, 0 failed
```

That takes less than half a second, so it runs with all the other tests.

## Step 5: a fuzzer goes looking

The mutation test is blind. A **fuzzer** watches which lines your code runs through. When a random change reaches a new one, it keeps that input and goes on from there. So it works its way through a decoder that it knows nothing about:

```c
int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    static const uint8_t secret[16];
    struct analysis *a = analysis_new(secret, (struct flow_limits){ .most = 20, .keep = 30 });
    if (!a) return 0;
```

The input is a **row** of frames, so that the fuzzer can also find bugs that need several packets. And the limits are tiny, 20 flows and 30 nanoseconds. That way flows are forgotten all the time, and the code for it gets used.

```text
$ CC=clang cmake -S . -B build-fuzz -DSANITIZE=ON -DFUZZ=ON && cmake --build build-fuzz
$ mkdir -p corpus && ./build-fuzz/fuzz_analysis -max_total_time=300 -max_len=4096 corpus
...
Done 1345619 runs in 301 second(s)
```

Five minutes without a crash don't prove that there's none. But compare it with the naive version in F1.4, which needed 20 bytes. (libFuzzer comes with Clang on Linux. The Clang from Apple doesn't have it. There, use `brew install llvm`, or rely on the mutation test.)

## Break it: the shape rots

In F1.1 you decided that the core never touches the outside world. Now imagine it's half a year later. You're searching for a bug, late in the evening, and put two lines into `analysis.c`:

```c
if (getenv("SPARKSCOPE_DEBUG")) puts("frame");
```

It works, all tests pass, and it stays in. The next person sees it and does the same. No single step is a disaster, and after ten of them nobody can test the core without setting something up first.

A rule that's only written in a document gets broken. So write it as a test. The compiler has already made a list of everything the core calls, and `nm` shows it:

```sh
#!/bin/sh
# The core may only call what is on this list. Usage: shape.sh libcore.a
allowed='^(malloc|calloc|free|qsort|bzero|bcmp|snprintf|inet_ntop|llabs|mem[a-z]+|str[a-z]+|_+.*_chk|_+stack_chk.*)$'
export LC_ALL=C

# nm prints what each file defines (T, D, R ...) and what it needs from others (U). A Mac adds a _ to every name.
names() { nm "$1" 2>/dev/null | awk -v want="$2" 'NF > 1 && $(NF - 1) ~ want { sub(/^_/, "", $NF); print $NF }' | sort -u; }
names "$1" '^[A-TV-Z]$' > shape.has
names "$1" '^U$' > shape.needs
extra=$(comm -13 shape.has shape.needs | grep -Ev "$allowed")
seen=$(grep -c -x malloc shape.needs)
rm -f shape.has shape.needs
if [ "$seen" != 1 ]; then
    echo "nm didn't even find malloc, so this test can't see anything"
    exit 1
fi
if [ -n "$extra" ]; then
    echo "the core calls something from outside:" $extra
    exit 1
fi
```

```text
$ ctest --test-dir build -R shape --output-on-failure
the core calls something from outside: getenv puts
```

The list says what's **allowed**, and not what's forbidden. With a list of bad functions, you'd always miss one.

### A test that couldn't fail

The first version of this script was green, and worth nothing. The `awk` line had no `NF > 1`. At the first empty line it stopped with an error, and `ctest` only shows what a test prints if the test **fails**. The script found no calls at all, so it found no wrong ones. It came out by accident: the line was corrected for another reason, and suddenly the test was red.

Two things to take from that. **See every test fail once**, on purpose, before you trust it. And let a check that searches for something bad also prove that it can see: here, `malloc` has to be on the list, or the script says that it's blind.

## Step 6: approved output

The unit tests know the core. Who tests the messages, the exit codes and the files that don't exist? A shell script runs the whole program and compares with what you once read and approved:

```sh
#!/bin/sh
# Runs the whole program and compares with what we approved. Usage: program.sh SPARKSCOPE DEMO
# With ACCEPT=1 it writes the expected files instead. Read the difference before you commit it.
program=$1
demo=$2
expected=$(dirname "$0")/expected
failed=0

# try NAME EXIT-CODE COMMAND...: the output goes to expected/NAME.txt, errors included
try() {
    name=$1 code=$2
    shift 2
    "$@" > out.txt 2>&1
    got=$?
    [ "$got" = "$code" ] || { echo "$name: exit code $got, expected $code"; failed=1; }
    if [ -n "$ACCEPT" ]; then cp out.txt "$expected/$name.txt"; fi
    diff "$expected/$name.txt" out.txt || { echo "$name: the output is different"; failed=1; }
}

head -c 280 "$demo" > cut.pcap
echo "hello" > text.pcap
: > empty.pcap

try info 0 "$program" info "$demo"
try check 1 "$program" check "$demo"
try json 1 "$program" check --json "$demo"
try watch 1 sh -c '"$1" watch < "$2"' sh "$program" "$demo"
try cut 2 "$program" packets cut.pcap
try not-a-capture 2 "$program" check text.pcap
try empty 2 "$program" check empty.pcap
try missing 2 "$program" check nowhere.pcap
try usage 2 "$program" chekc "$demo"
"$program" flows "$demo" 2>/dev/null | head -n 12 > flows.txt
try flows 0 cat flows.txt

rm -f out.txt cut.pcap text.pcap empty.pcap flows.txt
exit $failed
```

```bash
(cd build && ACCEPT=1 ctest -R program)      # writes the files in tests/expected
git diff tests/expected                      # and now read what changed!
```

This only works because the same input always gives the same output: no clock, no random order, and the flows in the order of their packets. The secret of the hash table is different in each run, and it must not be visible anywhere. That's worth a test, too, and this is it.

## Step 7: ship it

The CI runs five combinations on every push: GCC and Clang, Linux and macOS, with and without sanitizers. A sixth job fuzzes for two minutes. [Ship it](/tracks/c-foundations/c09-ship-it) in the C track explains the details, also hardening flags and releases.

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release && cmake --build build
sudo cmake --install build                   # puts sparkscope into /usr/local/bin
```

To keep an eye on a network for good, let `tcpdump` write one file per hour (`-G 3600 -w 'net-%Y%m%d-%H.pcap'`), and check each one when it's finished. The exit code tells the script what happened: 0 for nothing, 1 for findings, 2 for "I couldn't read it".

## What you have now

- about 1,050 lines of core and 340 around it, in small files with one job each
- three kinds of tests: chosen cases, damaged input, and the whole program
- a decoder that stood up to more than a million hostile inputs
- a program you can extend: a rule is a function and a line in a table

Look back at the start of F1.1. The naive version had 20 lines, and it was wrong in ways you couldn't see. This one is seventy times as long. Most of the difference isn't features. It's knowing **what it does when something's wrong**.

## Practice

**1.** Add a test to `program.sh` for a full disk. On Linux, `/dev/full` plays that part.

:::solution
```bash
if [ -c /dev/full ]; then
    try full-disk 2 sh -c '"$1" flows "$2" 2>&1 > /dev/full | grep -v "left out"; exit 2' sh "$program" "$demo"
fi
```

That version is a trap: `exit 2` makes the exit code right, whatever the program does. Test the code of the program itself:

```bash
if [ -c /dev/full ]; then
    try full-disk 2 sh -c '"$1" info "$2" > /dev/full' sh "$program" "$demo"
fi
```

```text
sparkscope: can't write the result: No space left on device
```

The `if` is there because a Mac doesn't have this file.
:::

**2.** `watch` runs all rules on all flows every ten seconds. With 200,000 flows, is that a problem?

:::answer
Measure before you change anything. Checking a capture with 479,600 packets took 0.2 seconds from start to end, with reading and rules. Even if a check took a tenth of a second, that's 1% of the time between two of them. A cleverer version that only updates what has changed would be faster, and much harder to get right.
:::

**3.** An attacker knows that sparkscope is watching. How would you get a scan past it?

:::answer
Slowly. A flow is forgotten after an hour without a packet, so 15 ports an hour never add up to 20. Or from many addresses, each with a few ports. Every limit in a detector is also a manual for getting around it. That's why such tools let you change the limits, and why the raw captures are kept: when you learn about a new trick, you can search the past for it.
:::

## The files

:::solution CMakeLists.txt
```cmake
cmake_minimum_required(VERSION 3.20)
project(sparkscope VERSION 1.0.0 LANGUAGES C)

set(CMAKE_C_STANDARD 17)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_C_EXTENSIONS OFF)
if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE RelWithDebInfo CACHE STRING "Build type" FORCE)
endif()

option(SANITIZE "Stop at the first wrong read, write or calculation" OFF)
option(WERROR "Treat warnings as errors" OFF)
option(FUZZ "Build the fuzz target (needs Clang and SANITIZE)" OFF)

add_compile_options(-Wall -Wextra -Wpedantic -Wshadow -Wconversion -Wstrict-prototypes)
if(WERROR)
  add_compile_options(-Werror)
endif()
if(SANITIZE)
  add_compile_options(-fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer)
  add_link_options(-fsanitize=address,undefined)
endif()
if(FUZZ)
  add_compile_options(-fsanitize=fuzzer-no-link)
endif()

# The core decides. It gets bytes and gives answers, and never touches a file, a clock or the screen.
add_library(core STATIC core/view.c core/capture.c core/packet.c core/siphash.c core/flow.c
            core/dns.c core/rules.c core/analysis.c core/seen.c)
target_include_directories(core PUBLIC core)

add_executable(sparkscope app/main.c app/input.c app/print.c)
target_link_libraries(sparkscope PRIVATE core)
install(TARGETS sparkscope)

# Tests and the example capture share the code that builds packets.
add_library(build STATIC tests/build.c)
target_include_directories(build PUBLIC tests)
add_executable(mkdemo tools/mkdemo.c)
target_link_libraries(mkdemo PRIVATE build)
add_custom_command(OUTPUT demo.pcap COMMAND mkdemo demo.pcap DEPENDS mkdemo)
add_custom_target(demo ALL DEPENDS demo.pcap)

enable_testing()
foreach(name view capture packet flow dns rules mutate)
  add_executable(test_${name} tests/test_${name}.c)
  target_link_libraries(test_${name} PRIVATE core build)
  add_test(NAME ${name} COMMAND test_${name})
endforeach()
add_test(NAME program COMMAND sh ${CMAKE_SOURCE_DIR}/tests/program.sh $<TARGET_FILE:sparkscope> demo.pcap)
if(NOT SANITIZE)                                        # the sanitizers add calls of their own
  add_test(NAME shape COMMAND sh ${CMAKE_SOURCE_DIR}/tests/shape.sh $<TARGET_FILE:core>)
endif()

if(FUZZ)
  add_executable(fuzz_analysis fuzz/fuzz_analysis.c)
  target_link_libraries(fuzz_analysis PRIVATE core)
  target_link_options(fuzz_analysis PRIVATE -fsanitize=fuzzer)
endif()
```
:::

:::solution core/seen.h and core/seen.c
```c
// seen.h - remembers which findings were already reported
#ifndef SEEN_H
#define SEEN_H
#include "rules.h"

enum { MAX_SEEN = 1024 };

struct seen {
    uint64_t marks[MAX_SEEN];
    size_t count;
};

/* true if this rule, address and subject weren't here before */
bool seen_first_time(struct seen *s, const struct finding *f);

#endif
```

```c
// seen.c - remembers which findings were already reported
#include "seen.h"
#include "siphash.h"
#include <stdio.h>

bool seen_first_time(struct seen *s, const struct finding *f) {
    static const uint8_t no_secret[16];
    char who[ADDRESS_TEXT], text[256];
    int n = snprintf(text, sizeof text, "%s|%s|%s", f->rule, address_text(&f->who, who), f->subject);
    uint64_t mark = siphash(no_secret, text, (size_t)n);
    for (size_t i = 0; i < s->count; i++)
        if (s->marks[i] == mark) return false;
    if (s->count == MAX_SEEN) s->count = 0;     /* full: rather say something twice than not at all */
    s->marks[s->count++] = mark;
    return true;
}
```
:::

:::solution app/main.c
```c
// main.c - the command line of sparkscope
#define _POSIX_C_SOURCE 200809L
#include "analysis.h"
#include "input.h"
#include "print.h"
#include "seen.h"
#include <signal.h>
#include <string.h>

enum { EXIT_CLEAN = 0, EXIT_FOUND = 1, EXIT_PROBLEM = 2 };

#define HOUR (3600 * (int64_t)1000000000)
#define CHECK_EVERY (10 * (int64_t)1000000000)

static const struct flow_limits LIMITS = { .most = 200000, .keep = 1 * HOUR };

/* Says why the reading stopped. "Nothing found" and "couldn't read it" must never look the same. */
static int finish(struct input *in, const char *path, int code) {
    if (fflush(stdout) != 0) {
        perror("sparkscope: can't write the result");
        code = EXIT_PROBLEM;
    }
    if (in->error[0]) {
        fprintf(stderr, "sparkscope: %s: %s\n", path, in->error);
        code = EXIT_PROBLEM;
    }
    input_close(in);
    return code;
}

static int info(const char *path) {
    struct input in;
    uint64_t bytes = 0;
    int64_t first = 0, last = 0;
    if (input_open(&in, path)) {
        while (input_next(&in)) {
            if (in.packets == 1) first = in.record.time;
            last = in.record.time;
            bytes += in.record.length;
        }
        char start[TIME_TEXT], size[SIZE_TEXT];
        printf("%llu packets, %s, %.1f s from %s UTC\n", (unsigned long long)in.packets, size_text(bytes, size),
               (double)(last - first) / 1e9, time_text(first, "%Y-%m-%d %H:%M:%S", start));
    }
    return finish(&in, path, EXIT_CLEAN);
}

static int packets(const char *path) {
    struct input in;
    bool ok = input_open(&in, path);
    while (ok && input_next(&in)) {
        struct packet p;
        char time[TIME_TEXT], from[END_TEXT], to[END_TEXT];
        printf("%6llu  %s  ", (unsigned long long)in.packets, time_text(in.record.time, "%H:%M:%S", time));
        switch (packet_read(view_of(in.bytes, in.record.kept), in.record.time, &p)) {
        case PACKET_OK:
            printf("%-5s %-22s > %-22s %5u%s%s%s%s%s\n", protocol_name(p.protocol), end_text(&p.from, p.from_port, from),
                   end_text(&p.to, p.to_port, to), p.size, p.flags ? "  " : "", p.flags & TCP_SYN ? "S" : "", p.flags & TCP_ACK ? "A" : "",
                   p.flags & TCP_FIN ? "F" : "", p.flags & TCP_RST ? "R" : "");
            break;
        case PACKET_NOT_IP: printf("not IP\n"); break;
        case PACKET_CUT: printf("cut off\n"); break;
        case PACKET_BAD: printf("damaged\n"); break;
        }
    }
    return finish(&in, path, EXIT_CLEAN);
}

/* 16 bytes that nobody can guess. */
static bool random_secret(uint8_t secret[16]) {
    FILE *f = fopen("/dev/urandom", "rb");
    if (!f) return false;
    bool ok = fread(secret, 1, 16, f) == 16;
    fclose(f);
    return ok;
}

static struct analysis *start_analysis(void) {
    uint8_t secret[16];
    struct analysis *a = random_secret(secret) ? analysis_new(secret, LIMITS) : NULL;
    if (!a) fprintf(stderr, "sparkscope: can't start: no memory or no random numbers\n");
    return a;
}

/* What the reader has to know about the packets that aren't part of the result. */
static void print_left_out(const struct analysis *a) {
    struct totals t = analysis_totals(a);
    if (t.not_ip + t.cut + t.bad > 0)
        fprintf(stderr, "sparkscope: left out: %llu not IP, %llu cut off, %llu damaged\n",
                (unsigned long long)t.not_ip, (unsigned long long)t.cut, (unsigned long long)t.bad);
    if (t.forgotten > 0)
        fprintf(stderr, "sparkscope: too many conversations at once, %llu were forgotten\n",
                (unsigned long long)t.forgotten);
}

static int flows(const char *path) {
    struct analysis *a = start_analysis();
    if (!a) return EXIT_PROBLEM;
    struct input in;
    bool ok = input_open(&in, path);
    while (ok && input_next(&in)) {
        ok = analysis_frame(a, view_of(in.bytes, in.record.kept), in.record.time);
        if (!ok) snprintf(in.error, sizeof in.error, "no memory");
    }
    for (const struct flow *f = flows_oldest(analysis_flows(a)); f; f = f->newer) print_flow(f);
    print_left_out(a);
    analysis_free(a);
    return finish(&in, path, EXIT_CLEAN);
}

struct output {
    bool json;
    int64_t now;
    struct seen seen;
    uint64_t count;
};

static void print_new(void *context, const struct finding *f) {
    struct output *out = context;
    if (!seen_first_time(&out->seen, f)) return;
    out->count++;
    (out->json ? print_finding_json : print_finding)(f, out->now);
    fflush(stdout);                         /* now, and not when 4096 bytes have come together */
}

/* A file is checked once, at its end. A pipe never seems to end, so it's checked all the time. */
static int check(const char *path, bool json, bool live) {
    struct analysis *a = start_analysis();
    if (!a) return EXIT_PROBLEM;
    struct output out = { .json = json };
    struct reporter to = { print_new, &out };
    struct input in;
    int64_t next = 0;
    bool ok = input_open(&in, path);
    while (ok && input_next(&in)) {
        out.now = in.record.time;
        ok = analysis_frame(a, view_of(in.bytes, in.record.kept), out.now);
        if (ok && live && out.now >= next) {
            ok = analysis_check(a, to);
            next = out.now + CHECK_EVERY;
        }
        if (!ok) snprintf(in.error, sizeof in.error, "no memory");
    }
    if (ok && !analysis_check(a, to)) snprintf(in.error, sizeof in.error, "no memory");
    print_left_out(a);
    analysis_free(a);
    return finish(&in, path, out.count > 0 ? EXIT_FOUND : EXIT_CLEAN);
}

static int list_rules(void) {
    for (size_t i = 0; i < nrules; i++) printf("%-7s %s\n", rules[i].name, rules[i].about);
    return EXIT_CLEAN;
}

static int usage(void) {
    fprintf(stderr, "usage: sparkscope info FILE          what's in a capture\n"
                    "       sparkscope packets FILE       every packet\n"
                    "       sparkscope flows FILE         every conversation\n"
                    "       sparkscope check [--json] FILE\n"
                    "                                     what looks suspicious\n"
                    "       tcpdump -U -w - | sparkscope watch [--json]\n"
                    "                                     the same, while it happens\n"
                    "       sparkscope rules              what it looks for\n");
    return EXIT_PROBLEM;
}

int main(int argc, char **argv) {
    const char *command = argc > 1 ? argv[1] : "";
    bool json = argc > 2 && strcmp(argv[2], "--json") == 0;
    const char *path = argc == (json ? 4 : 3) ? argv[argc - 1] : NULL;

    if (strcmp(command, "watch") == 0 && argc == (json ? 3 : 2)) {
        signal(SIGINT, SIG_IGN);            /* Ctrl+C stops tcpdump. We end when the pipe does. */
        return check("-", json, true);
    }
    if (strcmp(command, "rules") == 0 && argc == 2) return list_rules();
    if (path && strcmp(command, "check") == 0) return check(path, json, false);
    if (!path || json) return usage();
    if (strcmp(command, "info") == 0) return info(path);
    if (strcmp(command, "packets") == 0) return packets(path);
    if (strcmp(command, "flows") == 0) return flows(path);
    return usage();
}
```
:::

Add `corpus/` and `crash-*` to `.gitignore`. In `app/print.h`, add `void print_finding_json(const struct finding *f, int64_t now);`.

:::solution app/print.c
```c
// print.c - times, sizes and findings as text
#define _POSIX_C_SOURCE 200809L
#include "print.h"
#include <stdio.h>
#include <time.h>

const char *time_text(int64_t time, const char *format, char out[TIME_TEXT]) {
    time_t seconds = (time_t)(time / 1000000000);
    struct tm tm;
    if (!gmtime_r(&seconds, &tm) || strftime(out, TIME_TEXT, format, &tm) == 0) snprintf(out, TIME_TEXT, "-");
    return out;
}

const char *size_text(uint64_t bytes, char out[SIZE_TEXT]) {
    const char *units[] = { "B", "kB", "MB", "GB", "TB" };
    double n = (double)bytes;
    int u = 0;
    while (n >= 1000 && u < 4) {
        n /= 1000;
        u++;
    }
    snprintf(out, SIZE_TEXT, u == 0 ? "%.0f %s" : "%.1f %s", n, units[u]);
    return out;
}

const char *end_text(const struct address *a, uint16_t port, char out[END_TEXT]) {
    char address[ADDRESS_TEXT];
    address_text(a, address);
    if (port == 0) snprintf(out, END_TEXT, "%s", address);
    else snprintf(out, END_TEXT, a->family == 6 ? "[%s]:%u" : "%s:%u", address, port);
    return out;
}

void print_flow(const struct flow *f) {
    char start[TIME_TEXT], client[END_TEXT], server[END_TEXT], sent[SIZE_TEXT], got[SIZE_TEXT];
    const struct side *c = &f->side[CLIENT], *s = &f->side[SERVER];
    bool silent = f->protocol == PROTO_TCP && c->flags & TCP_SYN && !(s->flags & TCP_SYN);
    const char *note = !silent ? "" : s->flags & TCP_RST ? "  refused" : "  no answer";
    printf("%s  %-5s %-22s %-22s %6.1f s %9s %9s%s\n", time_text(f->first, "%H:%M:%S", start),
           protocol_name(f->protocol), end_text(&c->address, c->port, client), end_text(&s->address, s->port, server),
           (double)(f->last - f->first) / 1e9, size_text(c->bytes, sent), size_text(s->bytes, got), note);
}

void print_finding(const struct finding *f, int64_t now) {
    char time[TIME_TEXT], who[ADDRESS_TEXT];
    printf("%s  %-7s %-15s %s\n", time_text(now, "%H:%M:%S", time), f->rule, address_text(&f->who, who), f->text);
}

static void print_json_string(const char *s) {
    putchar('"');
    for (; *s; s++) {
        unsigned char c = (unsigned char)*s;
        if (c == '"' || c == '\\') printf("\\%c", c);
        else if (c < 0x20 || c >= 0x7f) printf("\\u%04x", c);
        else putchar(c);
    }
    putchar('"');
}

/* One object on each line, so that a reader can start before we finish. */
void print_finding_json(const struct finding *f, int64_t now) {
    char time[TIME_TEXT], who[ADDRESS_TEXT];
    printf("{\"time\":\"%s\",\"rule\":\"%s\",\"who\":\"%s\",\"subject\":", time_text(now, "%Y-%m-%dT%H:%M:%SZ", time),
           f->rule, address_text(&f->who, who));
    print_json_string(f->subject);
    printf(",\"text\":");
    print_json_string(f->text);
    printf("}\n");
}
```
:::

:::solution tests/test_rules.c, the new test
Include `seen.h`, and call this from `main`:

```c
static void every_finding_once(void) {
    static struct seen s;
    struct finding f = { .rule = "scan", .who = { .family = 4 } };
    CHECK(seen_first_time(&s, &f));
    snprintf(f.text, sizeof f.text, "a higher number than before");
    CHECK(!seen_first_time(&s, &f));
    f.who.bytes[3] = 1;
    CHECK(seen_first_time(&s, &f));
}
```
:::

:::solution tests/test_mutate.c
```c
// test_mutate.c - 200,000 damaged packets. Run it with the sanitizers: they notice a read that goes one byte too far.
#include "analysis.h"
#include "build.h"
#include "check.h"
#include <stdlib.h>

static uint32_t state = 1;

static uint32_t below(uint32_t n) {
    state = state * 1664525 + 1013904223;
    return (state >> 8) % n;
}

static void ignore(void *context, const struct finding *f) {
    size_t *count = context;
    *count += strlen(f->text) > 0;
}

int main(void) {
    uint8_t m[512];
    struct frame good[4];
    good[0] = build_tcp("10.0.0.1", 40000, "10.0.0.2", 443, (struct tcp){ .flags = "S" });
    good[1] = build_udp("2001:db8::1", 40000, "2001:db8::2", 5000, "0123456789", 10);
    size_t n = build_dns(m, "www.example.com", "203.0.113.10");
    good[2] = build_udp("10.0.0.2", 53, "10.0.0.1", 40000, m, n);
    good[3] = build_udp("2001:db8::2", 53, "2001:db8::1", 40000, m, n);

    static const uint8_t secret[16];
    struct analysis *a = analysis_new(secret, (struct flow_limits){ .most = 500, .keep = 1000000 });
    if (!a) return 1;
    for (int i = 0; i < 200000; i++) {
        struct frame f = good[below(4)];
        for (uint32_t changes = below(4); changes > 0; changes--) f.bytes[below((uint32_t)f.size)] = (uint8_t)below(256);
        if (below(4) == 0) f.size = below((uint32_t)f.size + 1);
        uint8_t *exact = malloc(f.size + (f.size == 0));    /* not one byte more, so that the sanitizer sees it */
        if (!exact) return 1;
        memcpy(exact, f.bytes, f.size);
        CHECK(analysis_frame(a, view_of(exact, f.size), i));
        free(exact);
    }
    size_t findings = 0;
    CHECK(analysis_check(a, (struct reporter){ ignore, &findings }));
    struct totals t = analysis_totals(a);
    CHECK_INT(t.packets, 200000);
    CHECK(t.cut > 1000 && t.bad > 1000 && t.not_ip > 1000);     /* the damage reached every branch */
    analysis_free(a);
    return check_result();
}
```
:::

:::solution fuzz/fuzz_analysis.c
```c
// fuzz_analysis.c - for libFuzzer (Clang). The input is a row of frames, each after its size in two bytes.
#include "analysis.h"

static void ignore(void *context, const struct finding *f) {
    (void)context;
    (void)f;
}

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size);

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    static const uint8_t secret[16];
    struct analysis *a = analysis_new(secret, (struct flow_limits){ .most = 20, .keep = 30 });
    if (!a) return 0;
    struct view v = view_of(data, size);
    for (int64_t time = 0; v.ok && v.left > 0; time++) {
        uint16_t n = view_be16(&v);
        struct view frame = view_take(&v, n);
        if (frame.ok) analysis_frame(a, frame, time);
    }
    analysis_check(a, (struct reporter){ ignore, NULL });
    analysis_free(a);
    return 0;
}
```
:::

:::solution .github/workflows/ci.yml
```yaml
name: CI
on: [push, pull_request]
permissions:
  contents: read

jobs:
  test:
    strategy:
      fail-fast: false
      matrix:
        include:
          - { os: ubuntu-latest, cc: gcc, sanitize: "OFF" }
          - { os: ubuntu-latest, cc: gcc, sanitize: "ON" }
          - { os: ubuntu-latest, cc: clang, sanitize: "ON" }
          - { os: macos-latest, cc: clang, sanitize: "OFF" }
          - { os: macos-latest, cc: clang, sanitize: "ON" }
    runs-on: ${{ matrix.os }}
    env:
      CC: ${{ matrix.cc }}
    steps:
      - uses: actions/checkout@v7
      - run: cmake -S . -B build -DWERROR=ON -DSANITIZE=${{ matrix.sanitize }}
      - run: cmake --build build --parallel
      - run: ctest --test-dir build --output-on-failure

  fuzz:
    runs-on: ubuntu-latest
    env:
      CC: clang
    steps:
      - uses: actions/checkout@v7
      - run: cmake -S . -B build -DSANITIZE=ON -DFUZZ=ON
      - run: cmake --build build --parallel
      - run: mkdir -p corpus && build/fuzz_analysis -max_total_time=120 -max_len=4096 corpus
```
:::

## Self-check

> [!CHECK]
> - Why does `tcpdump` capture, and not sparkscope?
> - Why does `watch` ignore Ctrl+C, and how does it end?
> - What does a fuzzer know that the mutation test doesn't?
> - How do you find out that a test can't fail?

## Checkpoint

Level 1 is finished. You can give a program of a thousand lines a shape, and you know how it behaves when its input is out to get it. In level 2, the program never ends: **torchgate** stands in front of your web servers and holds thousands of connections at the same time.
