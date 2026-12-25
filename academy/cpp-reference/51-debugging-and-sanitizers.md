---
title: Debugging and sanitizers
group: Tools and safety
summary: Which tool finds which bug, how to read a sanitizer report, the debugger commands you need, clang-tidy, and fuzzing.
---
## Which tool?

| Symptom | Tool |
|---|---|
| crash, strange values | AddressSanitizer and UBSan: `-fsanitize=address,undefined` |
| a different result now and then | ThreadSanitizer: `-fsanitize=thread` |
| depends on a variable nobody set | MemorySanitizer, `-fsanitize=memory` (Clang on Linux; the libraries need it too), or Valgrind |
| memory grows and grows | LeakSanitizer, part of AddressSanitizer on Linux |
| hangs | the debugger: stop it, and look where it is |
| slow | a profiler: `perf` on Linux, Instruments on a Mac |
| wrong result, no crash | a small test, then the debugger |

AddressSanitizer and ThreadSanitizer can't be in the same build. Both make the program slower and need more memory, so use them for tests and not for a release.

## Read a report

This program keeps a reference into a vector that then grows:

```cpp
#include <print>
#include <vector>

int main() {
    std::vector<int> list = {1};
    const int& first = list.front();
    list.push_back(2);
    std::println("{}", first);
}
```

```text
==2251==ERROR: AddressSanitizer: heap-use-after-free on address 0x502000000010 ...
READ of size 4 at 0x502000000010 thread T0
    #7 0x558ed2bb5f6e in main /home/ada/list.cpp:8
0x502000000010 is located 0 bytes inside of 4-byte region ...
freed by thread T0 here:
    #8 0x558ed2bb5f32 in main /home/ada/list.cpp:7
previously allocated by thread T0 here:
    #7 0x558ed2bb5e2a in main /home/ada/list.cpp:5
```

The lines from inside the library are left out here. Read three things: **what** happened, on line 1. **Where**: the first line that names a file of yours. And **how it came to that**: `freed by` shows who gave the memory back: the `push_back` in line 7.

| It says | It means |
|---|---|
| `heap-buffer-overflow` | outside of a vector, string or `new` |
| `stack-buffer-overflow` | outside of a local array |
| `heap-use-after-free` | used after it was given back, often a reference into a vector that grew |
| `stack-use-after-return`, `stack-use-after-scope` | a reference or view of a local variable that has ended |
| `attempting double free` | two owners |
| `alloc-dealloc-mismatch` | `new[]` with `delete`, or `malloc` with `delete` |
| `detected memory leaks` | nobody gave it back |

Add `-fno-sanitize-recover=all`, so that UBSan stops the program too, and your test fails and doesn't just print a line.

## The debugger

Build with `-g -O0`. On Linux it's usually `gdb`, on a Mac `lldb`.

| Do | gdb | lldb |
|---|---|---|
| start | `gdb --args ./app file` | `lldb -- ./app file` |
| stop at a line | `break app.cpp:42` | `b app.cpp:42` |
| only if | `break 42 if n == 7` | `b app.cpp:42 -c 'n == 7'` |
| stop when something is thrown | `catch throw` | `b -E c++` |
| run, go on | `run`, `continue` | same |
| next line, into the function | `next`, `step` | same |
| show a value | `print name` | `p name` |
| who called me? | `backtrace` | `bt` |
| stop when a value changes | `watch total` | `watchpoint set variable total` |

A program that hangs: `gdb -p NUMBER`, then `thread apply all backtrace`. If two threads both wait for a lock, you've found a deadlock.

## clang-tidy

```bash
clang-tidy --checks='-*,bugprone-*,performance-*' app.cpp -- -std=c++23
```

It reads the code without running it, and finds things like using an object after moving it, a multiplication that overflows before it's stored in a bigger type, and copies nobody needs. Start with a few groups of checks and treat the rest as errors. If it's wrong, excuse that one line with `// NOLINTNEXTLINE(name)` and write the reason next to it.

## Fuzzing

For every function that reads something from outside:

```cpp
extern "C" int LLVMFuzzerTestOneInput(const std::uint8_t* data, std::size_t size) {
    parse(std::string_view(reinterpret_cast<const char*>(data), size));
    return 0;
}
```

```bash
clang++ -std=c++23 -g -O1 -fsanitize=fuzzer,address,undefined fuzz.cpp parse.cpp -o fuzz
./fuzz -max_total_time=60 corpus/
```

It writes every input that crashes into a file. Make each one a test. The lesson [pngpeek](/tracks/cpp-foundations/cx09-pngpeek) shows it step by step.
