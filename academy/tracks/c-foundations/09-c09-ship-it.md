---
title: "C9: Ship it"
group: "Part 4: Memory and shipping"
summary: Turn your tools into a project others can build and trust, with CMake, CI on Linux and macOS, warnings as errors, hardening flags, fuzzing in CI, a man page and tagged releases.
---
## What you'll build

Eight modules of tools live in eight folders with eight Makefiles. This module turns them into **one project** that anyone can clone and build with three commands, that tests itself on Linux and macOS on every push, and that publishes ready-to-run binaries when you push a version tag:

```text
c-toolbox/
├── CMakeLists.txt
├── .clang-format  .clang-tidy  .gitignore  LICENSE  README.md
├── .github/workflows/ci.yml  release.yml
├── lib/strbuf/  lib/arena/
├── tools/hexview/  wordfreq/  logwatch/  minish/  portcheck/  bmpfilter/
├── fuzz/fuzz_bmp.c  fuzz_logwatch.c  fuzz_minish.c
└── man/portcheck.1
```

```text
$ cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
$ cmake --build build
$ ctest --test-dir build
...
100% tests passed, 0 tests failed out of 13
```

Along the way, the stricter builds found **three real bugs** in code from earlier modules that had passed every test, sanitizer and Valgrind run, and a way the tests themselves had stopped testing anything. That's the argument for everything in this module.

## What you'll learn

- One CMake project with libraries, programs, tests and install rules
- Why tests must keep `assert` in release builds
- `compile_commands.json`, clangd, clang-tidy and clang-format
- Hardening flags, and checking them with `checksec`
- GitHub Actions: GCC and Clang on Linux, Clang on macOS, sanitizer, Valgrind, lint and fuzz jobs
- A man page, `cmake --install` with a prefix, and release archives built from a tag

## Step 1: the CMake project

The [build tools](/c-reference/build-tools) page introduces CMake. A bigger project uses the same pieces:

- **One interface library for shared settings.** `toolbox_options` carries the warning flags, sanitizers and hardening flags. Every target links it, so changing a flag is a one-line edit.
- **Each tool's logic in a small static library**, without `main`. The program, its unit tests and its fuzz target all link the same library, so they test the code you ship.
- **Options** for the variations: `TOOLBOX_SANITIZE`, `TOOLBOX_WERROR`, `TOOLBOX_HARDEN`, `TOOLBOX_FUZZ`.

```cmake
# CMakeLists.txt (excerpt)
add_library(toolbox_options INTERFACE)
target_compile_options(toolbox_options INTERFACE -Wall -Wextra -Wpedantic -Wshadow -Wstrict-prototypes)

add_library(portcheck_core STATIC tools/portcheck/ports.c tools/portcheck/scan.c)
target_include_directories(portcheck_core PUBLIC tools/portcheck)
add_executable(portcheck tools/portcheck/portcheck.c)
target_link_libraries(portcheck PRIVATE portcheck_core toolbox_options)
```

Build folders are disposable, so keep one per configuration:

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release                        # what you ship
cmake -S . -B build-san -DCMAKE_BUILD_TYPE=Debug -DTOOLBOX_SANITIZE=ON  # ASan + UBSan
CC=clang cmake -S . -B build-fuzz -DTOOLBOX_SANITIZE=ON -DTOOLBOX_FUZZ=ON
```

## Step 2: release builds delete your asserts

The first release build of the project printed a page of "unused variable" warnings in the tests, and the tests still passed. CMake's `Release` and `RelWithDebInfo` builds define `NDEBUG`, and `NDEBUG` turns every `assert` into nothing. The variables were unused because the asserts that used them were gone, and the tests passed because they no longer tested anything.

The fix is one line for every test target:

```cmake
# CMakeLists.txt (excerpt)
target_compile_options(${name} PRIVATE -UNDEBUG)   # release builds define NDEBUG: keep assert()
```

> [!PITFALL]
> Never put work with side effects inside `assert`: `assert(fclose(f) == 0)` closes the file in a debug build and does nothing in a release build. Assert on values you've already computed.

## Step 3: the bug only -O2 could see

With the asserts back, `test_ports` failed in the release build:

```text
6/13 Test  #6: test_ports .......................***Failed
::ffff:192.168.0.1 should be private
```

The same test passed under the `-O1` sanitizer build in [C6](/tracks/c-foundations/c06-portcheck). The original IPv4-mapped check built a temporary `struct sockaddr_in` and passed it back into the function as a `struct sockaddr *`:

```c
// ports.c (excerpt, the buggy version)
struct sockaddr_in v4 = {.sin_family = AF_INET};
memcpy(&v4.sin_addr, b + 12, 4);
return is_private_addr((const struct sockaddr *)&v4);   /* reads v4 as a struct sockaddr */
```

C's **strict aliasing** rule says an object may only be accessed through an lvalue of its own type (or a character type). Here `v4` is a `struct sockaddr_in`, and the recursive call reads its family as `sa->sa_family`, through a `struct sockaddr`. At `-O2`, GCC inlined the call, assumed the read couldn't see the store to `v4.sin_family`, and the check went wrong. Building with `-fno-strict-aliasing` made it pass, which confirmed the diagnosis.

The fix was to stop pretending: a helper takes the IPv4 address as a plain `uint32_t`, and the mapped case copies four bytes out with `memcpy`, which is always allowed. The C6 Makefile now runs the unit tests in an optimised build as well as the sanitizer build.

> [!NOTE]
> The sockets API itself casts between `struct sockaddr`, `sockaddr_in` and `sockaddr_storage` all the time, and that works because the structures come from the kernel or another translation unit, where the compiler can't see both sides. Building one type and reading it as another inside the same function is where it bites. [Undefined behaviour](/c-reference/undefined-behavior) covers the rule.

## Step 4: clang-tidy and clang-format

`CMAKE_EXPORT_COMPILE_COMMANDS` makes CMake write `build/compile_commands.json`: the exact compiler command for every file. Editors use it through **clangd** for completion and inline errors, and **clang-tidy** uses it to analyse the code with the right flags:

```bash
run-clang-tidy -p build -quiet
```

A `.clang-tidy` file picks the checks. The useful families for C are `bugprone-*`, `cert-*` and `clang-analyzer-*` (the Clang static analyser, which follows paths through the code). A few checks are pure noise for this code base and are switched off, with the rest made errors:

```yaml
# .clang-tidy - checks that find real bugs, without style noise
Checks: >
  -*,
  bugprone-*,
  -bugprone-easily-swappable-parameters,
  -bugprone-assignment-in-if-condition,
  -bugprone-reserved-identifier,
  -bugprone-multi-level-implicit-pointer-conversion,
  -bugprone-narrowing-conversions,
  -bugprone-sizeof-expression,
  cert-*,
  -cert-dcl37-c,
  -cert-dcl51-cpp,
  -cert-err33-c,
  clang-analyzer-*,
  -clang-analyzer-security.insecureAPI.DeprecatedOrUnsafeBufferHandling,
  -clang-analyzer-optin.performance.Padding,
  misc-redundant-expression
WarningsAsErrors: '*'
HeaderFilterRegex: '(lib|tools)/.*'
```

Its first run found two more real bugs and one fragile spot:

| Where | Finding | Fix |
|---|---|---|
| `logwatch.c` | `qsort` called with a `NULL` array when the log had no logins | `qsort(NULL, 0, ...)` is undefined behaviour; only sort when there's more than one host |
| `minish.c` | `exit abc` used `atoi`, so it silently exited with 0 | `strtol` with checks; `exit abc` now prints "numeric argument required" and stays in the shell, status 2 |
| `ports.c` | the analyser couldn't prove the port count was never 0 before `malloc(count * ...)` | not a bug today (the parser always finds at least one port), but an explicit check documents it; `malloc(0)` may return `NULL` or a pointer you can't use |

All three are changed in the earlier modules' code too. **clang-format** handles the other half, layout: `.clang-format` describes the style once, `clang-format -i` applies it, and CI rejects code that doesn't match, so nobody spends review time on spaces.

## Step 5: hardening

Compiler and linker flags can make a memory bug much harder to exploit, even when they can't prevent it:

| Flag | What it does |
|---|---|
| `-fstack-protector-strong` | puts a canary value before the return address; a stack overflow that changes it aborts the program |
| `-D_FORTIFY_SOURCE=3` | replaces `memcpy`, `sprintf` and friends with checked versions when the buffer size is known (needs optimisation) |
| `-fstack-clash-protection` | stops a huge stack allocation from jumping over the guard page |
| `-fcf-protection=full` | on x86, marks valid jump targets so hijacked returns and jumps fault (CET) |
| PIE (`-fPIE -pie`) | the program loads at a random address each run (ASLR) |
| `-Wl,-z,relro -Wl,-z,now` | makes the table of library function addresses read-only after start-up (full RELRO) |
| `-Wl,-z,noexecstack` | the stack can't hold executable code |

Not every compiler and platform accepts every flag: `-fcf-protection` is x86-only, and the `-z` options are for ELF linkers, not macOS. So the CMake file tests each one with `check_c_compiler_flag` and `check_linker_flag` and adds only the ones that work. `checksec` (`apt install checksec`) shows the result:

```text
$ checksec --file=build-rel/portcheck
RELRO           STACK CANARY      NX            PIE             RPATH      RUNPATH	Symbols		FORTIFY	Fortified	Fortifiable	FILE
Full RELRO      Canary found      NX enabled    PIE enabled     No RPATH   No RUNPATH   80 Symbols	  Yes	5		7		build-rel/portcheck
```

Ubuntu's GCC turns most of these on by default, so a build without `TOOLBOX_HARDEN` looks the same there. Clang from LLVM doesn't, and the difference shows:

```text
$ checksec --file=build-clang-nh/portcheck        # CC=clang, -DTOOLBOX_HARDEN=OFF
Partial RELRO   No canary found   NX enabled    PIE enabled     No RPATH   No RUNPATH   77 Symbols	  No	0		6		build-clang-nh/portcheck
```

That's why the project asks for the flags explicitly instead of trusting whichever compiler the user has.

> [!WARNING]
> Hardening is a seat belt, not a fix. A program with a buffer overflow and every flag on still has a bug; the flags turn some attacks into crashes. Fuzzing and sanitizers find the bugs; hardening limits the damage of the ones you miss.

## Step 6: tests in CTest

`ctest` runs every test registered with `add_test`. The unit tests are programs; the end-to-end tests are the shell scripts from each module, given the path of the program to test:

```cmake
# CMakeLists.txt (excerpt)
add_test(NAME minish_cli COMMAND sh ${CMAKE_SOURCE_DIR}/tools/minish/test.sh $<TARGET_FILE:minish>)
add_test(NAME logwatch_flags COMMAND logwatch ${CMAKE_SOURCE_DIR}/tools/logwatch/sample-auth.log)
set_tests_properties(logwatch_flags PROPERTIES WILL_FAIL ON)   # exit 3: hosts flagged
```

`$<TARGET_FILE:minish>` is a **generator expression**: CMake replaces it with the real path of the built program, whatever the build folder or platform. `WILL_FAIL` turns a non-zero exit into a pass, for a test that expects one.

Making the scripts work on macOS as well needed one change, in a test: there, `mktemp -d` returns a path under `/var`, which is a symbolic link to `/private/var`, so `cd $tmp; pwd` inside `minish` prints the resolved `/private/var/...` path, not the one the test started with. The test now expects `$(cd "$tmp" && pwd -P)`, which resolves links the same way.

## Step 7: continuous integration

GitHub Actions runs `.github/workflows/ci.yml` on every push and pull request. Each job starts on a fresh machine:

| Job | Runs on | Catches |
|---|---|---|
| build | Ubuntu with GCC and Clang, macOS with Clang | code that only compiles on your machine; warnings, as errors |
| sanitizers | Ubuntu, Clang, Debug, ASan + UBSan | memory errors and undefined behaviour in every test |
| valgrind | Ubuntu, no sanitizers | leaks and uninitialised reads, without recompiling |
| lint | Ubuntu | formatting differences and clang-tidy findings |
| fuzz | Ubuntu, Clang | crashes in the three parsers, 60 seconds each |

```yaml
# .github/workflows/ci.yml - build and test every push and pull request
name: CI
on:
  push:
  pull_request:

permissions:
  contents: read

jobs:
  build:
    name: ${{ matrix.os }} / ${{ matrix.cc }}
    strategy:
      fail-fast: false
      matrix:
        include:
          - { os: ubuntu-24.04, cc: gcc }
          - { os: ubuntu-24.04, cc: clang }
          - { os: macos-latest, cc: clang }
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v7
      - name: Configure (release build, hardened, warnings are errors)
        run: cmake -S . -B build -DCMAKE_BUILD_TYPE=RelWithDebInfo -DTOOLBOX_WERROR=ON
        env:
          CC: ${{ matrix.cc }}
      - run: cmake --build build --parallel
      - run: ctest --test-dir build --output-on-failure

  sanitizers:
    name: ASan + UBSan
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@v7
      - run: cmake -S . -B build -DCMAKE_BUILD_TYPE=Debug -DTOOLBOX_SANITIZE=ON -DTOOLBOX_WERROR=ON
        env:
          CC: clang
      - run: cmake --build build --parallel
      - run: ctest --test-dir build --output-on-failure

  valgrind:
    name: Valgrind
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@v7
      - run: sudo apt-get update && sudo apt-get install -y valgrind
      - run: cmake -S . -B build -DCMAKE_BUILD_TYPE=Debug -DTOOLBOX_HARDEN=OFF
      - run: cmake --build build --parallel
      - name: Unit tests under Valgrind
        run: |
          for t in build/test_*; do
            valgrind --quiet --error-exitcode=1 --leak-check=full --track-fds=yes "$t"
          done

  lint:
    name: clang-format and clang-tidy
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@v7
      - run: sudo apt-get update && sudo apt-get install -y clang-format clang-tidy
      - name: Formatting
        run: clang-format --dry-run --Werror $(git ls-files '*.c' '*.h')
      - run: cmake -S . -B build -DCMAKE_BUILD_TYPE=Debug
      - name: clang-tidy (uses build/compile_commands.json)
        run: run-clang-tidy -p build -quiet

  fuzz:
    name: Fuzz each parser for 60 seconds
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@v7
      - run: sudo apt-get update && sudo apt-get install -y "libclang-rt-$(clang -dumpversion | cut -d. -f1)-dev"
      - run: cmake -S . -B build -DCMAKE_BUILD_TYPE=RelWithDebInfo -DTOOLBOX_SANITIZE=ON -DTOOLBOX_FUZZ=ON
        env:
          CC: clang
      - run: cmake --build build --parallel
      - name: Seed corpora
        run: |
          mkdir -p corpus/bmp corpus/logwatch corpus/minish
          build/test_bmp corpus/bmp
          split -l 1 tools/logwatch/sample-auth.log corpus/logwatch/line-
          printf 'ls -l /tmp' > corpus/minish/1
          printf "grep 'two words' < in.txt | sort -r >> out.txt" > corpus/minish/2
          printf 'echo "$HOME" $? x\\ y' > corpus/minish/3
      - name: Fuzz
        run: |
          for t in bmp logwatch minish; do
            echo "::group::fuzz_$t"
            build/fuzz_$t -max_total_time=60 -max_len=4096 -artifact_prefix="crash-$t-" corpus/$t
            echo "::endgroup::"
          done
      - name: Keep crashing inputs
        if: failure()
        uses: actions/upload-artifact@v7
        with:
          name: fuzz-crashes
          path: crash-*
```

`fail-fast: false` lets every platform finish even if one fails, so one push shows you all the breakage at once. The fuzz job seeds each corpus (as [C7](/tracks/c-foundations/c07-bmpfilter) showed, seeds make a big difference), and if a fuzzer crashes, it uploads the input as an artifact so you can download it and reproduce the crash locally.

## Step 8: a man page and installing

Unix tools document themselves in man pages, written in the `man` macro language. The project includes one for `portcheck`:

```text
.\" portcheck.1 - manual page for portcheck
.TH PORTCHECK 1 2026-12-21 "c-toolbox 1.0.0" "User Commands"
.SH NAME
portcheck \- check which TCP ports are open on a host you own
.SH SYNOPSIS
.B portcheck
.RB [ \-a ]
.RB [ \-b ]
.RB [ \-t
.IR ms ]
.RB [ \-c
.IR n ]
.RB [ \-4 | \-6 ]
.RB [ \-\-i\-own\-this ]
.I host ports
.SH DESCRIPTION
.B portcheck
connects to each TCP port in
.I ports
on
.I host
and reports which ones accept a connection.
.I ports
is a comma-separated list of ports and ranges, such as
.BR 22,80,8000\-8100 .
Connections are made in parallel from one thread, with non-blocking sockets and
.BR poll (2).
.PP
A port is
.B open
if the connection succeeds,
.B closed
if the host refuses it, and
.B filtered
if nothing answers before the timeout.
.SH OPTIONS
.TP
.B \-a
List closed and filtered ports as well as open ones.
.TP
.B \-b
After connecting, wait for the service to send a banner (SSH, SMTP and FTP do)
and show its first line, with non-printable characters replaced by
.BR ? .
.TP
.BI \-t " ms"
Timeout for each connection, and for each banner, in milliseconds
(1\-60000, default 1000).
.TP
.BI \-c " n"
Connections in flight at once (1\-1024, default 64).
.TP
.BR \-4 ", " \-6
Use only IPv4 or only IPv6 addresses for
.IR host .
.TP
.B \-\-i\-own\-this
Allow an address that is not loopback, private or link-local.
.SH EXIT STATUS
.TP
.B 0
Every port listed is open.
.TP
.B 1
At least one port is closed or filtered.
.TP
.B 2
Bad arguments, an unknown host, or a public address without
.BR \-\-i\-own\-this .
.SH EXAMPLES
Check that a web server is up:
.PP
.RS
.nf
portcheck web1.lan 22,443 || echo "web1 needs attention"
.fi
.RE
.PP
See everything listening on this machine, with banners:
.PP
.RS
.nf
portcheck \-b 127.0.0.1 1\-10000
.fi
.RE
.SH NOTES
Only scan machines you own or have written permission to test.
.SH SEE ALSO
.BR nc (1),
.BR ss (8),
.BR nmap (1)
```

`.TH` is the title line, `.SH` a section, `.TP` a tagged paragraph (an option and its description), `.B` and `.I` bold and italic. Check it with `mandoc -T lint man/portcheck.1` and read it with `man ./man/portcheck.1`. The install rules put programs in `bin/` and man pages in `share/man/man1/` under any prefix:

```bash
cmake --install build --prefix ~/.local    # then ~/.local/bin should be on your PATH
man portcheck                              # works if ~/.local/share/man is on MANPATH
```

## Step 9: releases from a tag

`release.yml` runs when you push a tag like `v1.0.0`. It checks that the tag matches the version in `CMakeLists.txt`, builds and tests a release on three platforms, packages each with `cmake --install --strip`, and publishes them with checksums as a GitHub release:

```yaml
# .github/workflows/release.yml - push a tag like v1.0.0 to publish binaries
name: Release
on:
  push:
    tags: ["v*"]

permissions:
  contents: read

jobs:
  build:
    name: Build ${{ matrix.target }}
    strategy:
      matrix:
        include:
          - { os: ubuntu-24.04, target: linux-x86_64 }
          - { os: ubuntu-24.04-arm, target: linux-arm64 }
          - { os: macos-latest, target: macos-arm64 }
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v7
      - name: Tag must match the version in CMakeLists.txt
        run: |
          version=$(sed -n 's/^project(c_toolbox VERSION \([0-9.]*\).*/\1/p' CMakeLists.txt)
          test "v$version" = "$GITHUB_REF_NAME" || { echo "tag $GITHUB_REF_NAME but CMakeLists.txt says $version"; exit 1; }
      - run: cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DTOOLBOX_WERROR=ON
      - run: cmake --build build --parallel
      - run: ctest --test-dir build --output-on-failure
      - name: Package
        run: |
          name="c-toolbox-${GITHUB_REF_NAME#v}-${{ matrix.target }}"
          cmake --install build --prefix "$name" --strip
          cp LICENSE README.md "$name"/
          tar czf "$name.tar.gz" "$name"
      - uses: actions/upload-artifact@v7
        with:
          name: ${{ matrix.target }}
          path: "*.tar.gz"

  publish:
    needs: build
    runs-on: ubuntu-24.04
    permissions:
      contents: write                    # to create the release
    steps:
      - uses: actions/download-artifact@v8
        with:
          path: dist
          merge-multiple: true
      - name: Checksums
        run: cd dist && sha256sum *.tar.gz > SHA256SUMS
      - name: Create the GitHub release
        run: gh release create "$GITHUB_REF_NAME" dist/* --repo "$GITHUB_REPOSITORY" --title "$GITHUB_REF_NAME" --generate-notes
        env:
          GH_TOKEN: ${{ github.token }}
```

```bash
# bump VERSION in CMakeLists.txt, commit, then:
git tag v1.0.0
git push origin main v1.0.0
```

The workflow only gets permission to write to the repository in the job that needs it (`contents: write` on `publish`); everything else runs read-only. Checksums in `SHA256SUMS` let users check their download with `sha256sum -c SHA256SUMS --ignore-missing`.

> [!TIP]
> The macOS binaries aren't signed or notarised, so macOS will refuse to open them from a browser download until the user allows it (or runs `xattr -d com.apple.quarantine` on them). Signing needs an Apple developer account; for tools people build from source or install with a package manager, it's often skipped.

## Practice

**1.** Why do the unit tests compile with `-UNDEBUG`, and what goes wrong without it?

:::answer
CMake's release build types define `NDEBUG`, which removes every `assert`. Without `-UNDEBUG` the tests compile to programs that check nothing and always pass, which is worse than no tests because they look green.
:::

**2.** Why does the CMake file test each hardening flag before using it, instead of adding them all?

:::answer
Not every compiler or platform supports every flag: `-fcf-protection` only exists for x86, and `-Wl,-z,relro` is for ELF linkers, so Apple's linker rejects it. Adding an unsupported flag breaks the build. `check_c_compiler_flag` and `check_linker_flag` try each one and keep only those that work.
:::

**3.** Write a man page for `bmpfilter` with NAME, SYNOPSIS, DESCRIPTION, OPTIONS (including every filter), EXIT STATUS and EXAMPLES. Check it with `mandoc -T lint`.

:::hint
Copy `portcheck.1` and change it. List the filters under DESCRIPTION or a FILTERS section with `.TP` entries such as `.B grey`, and remember that a literal `-` in man pages is written `\-`.
:::

**4.** Add a CI job that builds with `-std=c23` and GCC 14 to see whether the code is ready for the next standard.

:::solution
Add a job that installs GCC 14 and overrides the standard:

```yaml
  c23:
    name: C23 with GCC 14
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@v7
      - run: sudo apt-get update && sudo apt-get install -y gcc-14
      - run: cmake -S . -B build -DCMAKE_C_STANDARD=23 -DTOOLBOX_WERROR=ON
        env:
          CC: gcc-14
      - run: cmake --build build --parallel
      - run: ctest --test-dir build --output-on-failure
```

There's a catch: `-DCMAKE_C_STANDARD=23` sets a cache variable, and the plain `set(CMAKE_C_STANDARD 17)` in `CMakeLists.txt` creates a normal variable that hides it, so the build would quietly stay on C17. That is why the project wraps it in `if(NOT DEFINED CMAKE_C_STANDARD)`, so a value from the command line wins. In C23, `bool`, `true`, `false`, `alignof` and `static_assert` are keywords, so including `<stdbool.h>` or `<stdalign.h>` is harmless but no longer needed.
:::

## Project solution

> [!PROJECT]
> Build **c-toolbox**:
> 1. one CMake project with `strbuf` and `arena` as libraries, each tool's logic as a library, and the six programs: `hexview`, `wordfreq`, `logwatch`, `minish`, `portcheck` and `bmpfilter`;
> 2. options for sanitizers, warnings as errors, hardening (on by default) and fuzz targets;
> 3. every unit test and command-line test registered with CTest, passing in debug, sanitizer and release builds;
> 4. `.clang-format` and `.clang-tidy`, both clean;
> 5. CI on Linux (GCC and Clang) and macOS, with sanitizer, Valgrind, lint and fuzz jobs;
> 6. a man page, install rules, and a release workflow that publishes tested archives for Linux and macOS from a version tag.

:::hint
Copy the sources from C1 to C8 into the layout above, get `cmake --build` working with no options first, then add tests, then options one at a time. Push to a GitHub repository early: CI on a second operating system is where the surprises come from.
:::

:::solution Project solution
The sources are the files from C1 to C8 (with the fixes from Steps 3, 4 and 6), formatted with `clang-format`. The new files:

`CMakeLists.txt`:

```cmake
# CMakeLists.txt - every tool from the C track in one project
cmake_minimum_required(VERSION 3.20)
project(c_toolbox VERSION 1.0.0 DESCRIPTION "Small, careful command-line tools in C" LANGUAGES C)

if(NOT DEFINED CMAKE_C_STANDARD)
  set(CMAKE_C_STANDARD 17)                      # -DCMAKE_C_STANDARD=23 on the command line wins
endif()
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_C_EXTENSIONS OFF)                     # -std=c17, not gnu17
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)           # build/compile_commands.json for clangd and clang-tidy
if(NOT CMAKE_BUILD_TYPE AND NOT CMAKE_CONFIGURATION_TYPES)
  set(CMAKE_BUILD_TYPE RelWithDebInfo CACHE STRING "Build type" FORCE)
endif()

option(TOOLBOX_WERROR   "Treat warnings as errors" OFF)
option(TOOLBOX_SANITIZE "Build with AddressSanitizer and UBSan" OFF)
option(TOOLBOX_HARDEN   "Add hardening flags (stack protector, FORTIFY, PIE, RELRO)" ON)
option(TOOLBOX_FUZZ     "Build libFuzzer targets (needs Clang)" OFF)

include(CheckCCompilerFlag)
include(CheckLinkerFlag)
include(CheckPIESupported)
include(GNUInstallDirs)

# Settings shared by every target, collected on an interface library.
add_library(toolbox_options INTERFACE)
target_compile_options(toolbox_options INTERFACE -Wall -Wextra -Wpedantic -Wshadow -Wstrict-prototypes)
if(TOOLBOX_WERROR)
  target_compile_options(toolbox_options INTERFACE -Werror)
endif()

if(TOOLBOX_SANITIZE)
  target_compile_options(toolbox_options INTERFACE
    -fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer)
  target_link_options(toolbox_options INTERFACE -fsanitize=address,undefined)
elseif(TOOLBOX_HARDEN)
  check_pie_supported()
  set(CMAKE_POSITION_INDEPENDENT_CODE ON)       # PIE: the program loads at a random address
  # Add each flag only if this compiler and platform accept it.
  foreach(flag -fstack-protector-strong -fstack-clash-protection -fcf-protection=full)
    string(MAKE_C_IDENTIFIER "HAS${flag}" var)
    check_c_compiler_flag(${flag} ${var})
    if(${var})
      target_compile_options(toolbox_options INTERFACE ${flag})
    endif()
  endforeach()
  # FORTIFY needs optimisation; replace any default level with 3.
  target_compile_options(toolbox_options INTERFACE
    $<$<NOT:$<CONFIG:Debug>>:-U_FORTIFY_SOURCE -D_FORTIFY_SOURCE=3>)
  foreach(flag -Wl,-z,relro -Wl,-z,now -Wl,-z,noexecstack)
    string(MAKE_C_IDENTIFIER "HAS${flag}" var)
    check_linker_flag(C ${flag} ${var})
    if(${var})
      target_link_options(toolbox_options INTERFACE ${flag})
    endif()
  endforeach()
endif()

if(TOOLBOX_FUZZ)
  if(NOT CMAKE_C_COMPILER_ID MATCHES "Clang" OR NOT TOOLBOX_SANITIZE)
    message(FATAL_ERROR "TOOLBOX_FUZZ needs Clang and TOOLBOX_SANITIZE=ON")
  endif()
  # Coverage instrumentation for all code, so the fuzzer sees inside the libraries too.
  target_compile_options(toolbox_options INTERFACE -fsanitize=fuzzer-no-link)
endif()

# Libraries
add_library(strbuf STATIC lib/strbuf/strbuf.c)
target_include_directories(strbuf PUBLIC lib/strbuf)
target_link_libraries(strbuf PRIVATE toolbox_options)

add_library(arena STATIC lib/arena/arena.c)
target_include_directories(arena PUBLIC lib/arena)
target_link_libraries(arena PRIVATE toolbox_options)

# Each tool's code minus main() goes in a small library, shared by the program, its tests
# and its fuzz target.
add_library(wordfreq_core STATIC tools/wordfreq/table.c)
add_library(logwatch_core STATIC tools/logwatch/parse.c)
add_library(minish_core STATIC tools/minish/parse.c)
add_library(portcheck_core STATIC tools/portcheck/ports.c tools/portcheck/scan.c)
add_library(bmpfilter_core STATIC tools/bmpfilter/bmp.c tools/bmpfilter/filters.c)
foreach(tool wordfreq logwatch minish portcheck bmpfilter)
  target_include_directories(${tool}_core PUBLIC tools/${tool})
  target_link_libraries(${tool}_core PRIVATE toolbox_options)
endforeach()
target_link_libraries(minish_core PUBLIC strbuf)

# Programs
set(TOOLS hexview wordfreq logwatch minish portcheck bmpfilter)
add_executable(hexview tools/hexview/hexview.c)
foreach(tool ${TOOLS})
  if(NOT tool STREQUAL "hexview")
    add_executable(${tool} tools/${tool}/${tool}.c)
    target_link_libraries(${tool} PRIVATE ${tool}_core)
  endif()
  target_link_libraries(${tool} PRIVATE toolbox_options)
endforeach()

add_executable(arena_bench lib/arena/bench.c)
target_link_libraries(arena_bench PRIVATE arena toolbox_options)

# Tests: unit tests are programs; the end-to-end tests are the shell scripts from each module.
enable_testing()
function(toolbox_unit_test name source)
  add_executable(${name} ${source})
  target_link_libraries(${name} PRIVATE ${ARGN} toolbox_options)
  target_compile_options(${name} PRIVATE -UNDEBUG)   # release builds define NDEBUG: keep assert()
  add_test(NAME ${name} COMMAND ${name})
endfunction()
toolbox_unit_test(test_strbuf    lib/strbuf/test_strbuf.c       strbuf)
toolbox_unit_test(test_arena     lib/arena/test_arena.c         arena)
toolbox_unit_test(test_table     tools/wordfreq/test_table.c    wordfreq_core)
toolbox_unit_test(test_logwatch  tools/logwatch/test_parse.c    logwatch_core)
toolbox_unit_test(test_minish    tools/minish/test_parse.c      minish_core)
toolbox_unit_test(test_ports     tools/portcheck/test_ports.c   portcheck_core)
toolbox_unit_test(test_bmp       tools/bmpfilter/test_bmp.c     bmpfilter_core)

add_test(NAME hexview_cli COMMAND sh ${CMAKE_SOURCE_DIR}/tools/hexview/test.sh $<TARGET_FILE:hexview>)
add_test(NAME minish_cli COMMAND sh ${CMAKE_SOURCE_DIR}/tools/minish/test.sh $<TARGET_FILE:minish>)
add_test(NAME portcheck_cli COMMAND sh test.sh $<TARGET_FILE:portcheck>
         WORKING_DIRECTORY ${CMAKE_SOURCE_DIR}/tools/portcheck)
add_test(NAME logwatch_flags COMMAND logwatch ${CMAKE_SOURCE_DIR}/tools/logwatch/sample-auth.log)
set_tests_properties(logwatch_flags PROPERTIES WILL_FAIL ON)   # exit 3: hosts flagged
add_test(NAME wordfreq_story COMMAND wordfreq -n 3 ${CMAKE_SOURCE_DIR}/tools/wordfreq/story.txt)
add_test(NAME bmpfilter_roundtrip COMMAND sh -c
  "'$<TARGET_FILE:bmpfilter>' -d demo.bmp && '$<TARGET_FILE:bmpfilter>' -f grey,blur demo.bmp out.bmp && '$<TARGET_FILE:bmpfilter>' -i out.bmp")

# Fuzz targets: CC=clang cmake -DTOOLBOX_SANITIZE=ON -DTOOLBOX_FUZZ=ON, then run each one.
if(TOOLBOX_FUZZ)
  foreach(target bmp logwatch minish)
    add_executable(fuzz_${target} fuzz/fuzz_${target}.c)
    target_compile_options(fuzz_${target} PRIVATE -fsanitize=fuzzer)
    target_link_options(fuzz_${target} PRIVATE -fsanitize=fuzzer)
    target_link_libraries(fuzz_${target} PRIVATE toolbox_options)
  endforeach()
  target_link_libraries(fuzz_bmp PRIVATE bmpfilter_core)
  target_link_libraries(fuzz_logwatch PRIVATE logwatch_core)
  target_link_libraries(fuzz_minish PRIVATE minish_core)
endif()

# Install: programs to bin/, man pages to share/man/man1/
install(TARGETS ${TOOLS} RUNTIME DESTINATION ${CMAKE_INSTALL_BINDIR})
install(DIRECTORY man/ DESTINATION ${CMAKE_INSTALL_MANDIR}/man1 FILES_MATCHING PATTERN "*.1")
```

`fuzz/fuzz_logwatch.c` (`fuzz_minish.c` is the same with `parse_line(line, 0, &p, err, sizeof err)` and `pipeline_free`; `fuzz_bmp.c` is from C7):

```c
// fuzz_logwatch.c - libFuzzer harness for the logwatch line parser
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include "parse.h"

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    char *line = malloc(size + 1); /* parse_line wants a C string */
    if (!line) return 0;
    memcpy(line, data, size);
    line[size] = '\0';
    struct event ev;
    parse_line(line, &ev);
    free(line);
    return 0;
}
```

`.clang-format`:

```yaml
# .clang-format - the style used across the C track
BasedOnStyle: LLVM
IndentWidth: 4
ColumnLimit: 110
PointerAlignment: Right
AllowShortIfStatementsOnASingleLine: AllIfsAndElse
AllowShortBlocksOnASingleLine: Always
AllowShortFunctionsOnASingleLine: All
AllowShortLoopsOnASingleLine: true
AllowShortCaseLabelsOnASingleLine: true
AlignTrailingComments: true
AlignConsecutiveMacros: true
IndentCaseLabels: false
SortIncludes: Never
SpacesBeforeTrailingComments: 1
```

`.gitignore`:

```text
# .gitignore
build*/
corpus/
crash-*
*.bmp
/c-toolbox-*
```

```text
$ cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DTOOLBOX_WERROR=ON && cmake --build build
$ ctest --test-dir build
...
100% tests passed, 0 tests failed out of 13
$ cmake --install build --prefix c-toolbox-1.0.0-linux-x86_64 --strip
$ find c-toolbox-1.0.0-linux-x86_64 -type f
c-toolbox-1.0.0-linux-x86_64/bin/hexview
c-toolbox-1.0.0-linux-x86_64/bin/portcheck
c-toolbox-1.0.0-linux-x86_64/bin/minish
c-toolbox-1.0.0-linux-x86_64/bin/logwatch
c-toolbox-1.0.0-linux-x86_64/bin/wordfreq
c-toolbox-1.0.0-linux-x86_64/bin/bmpfilter
c-toolbox-1.0.0-linux-x86_64/share/man/man1/portcheck.1
```
:::

> [!CHALLENGE]
> Package the toolbox for others: write a Homebrew formula (a small Ruby file pointing at your release archive and its SHA-256) in your own tap, so macOS users can `brew install you/tap/c-toolbox`, or a Debian package with `cpack -G DEB`. Then add your fuzz targets to a long-running fuzzing service, or run them overnight on your own machine, and see whether ten hours finds what one minute didn't.

## Quick reference

| Need | Use |
|---|---|
| Configure and build | `cmake -S . -B build -DCMAKE_BUILD_TYPE=Release`, `cmake --build build` |
| Run the tests | `ctest --test-dir build --output-on-failure` |
| Shared flags | an `INTERFACE` library that every target links |
| Path of a built program | `$<TARGET_FILE:name>` |
| Test expects a non-zero exit | `set_tests_properties(t PROPERTIES WILL_FAIL ON)` |
| Keep asserts in tests | `target_compile_options(test PRIVATE -UNDEBUG)` |
| Only flags that work | `check_c_compiler_flag`, `check_linker_flag` |
| Editor and lint support | `CMAKE_EXPORT_COMPILE_COMMANDS ON`, clangd, `run-clang-tidy -p build` |
| Format everything | `clang-format -i $(git ls-files '*.c' '*.h')` |
| Check hardening | `checksec --file=build/tool` |
| Install somewhere | `cmake --install build --prefix DIR [--strip]` |
| Lint a man page | `mandoc -T lint tool.1` |

## Self-check

**Q1.** A test suite is green in the debug build and green in the release build. The release build prints "unused variable" warnings for the tests. What's going on?

:::answer
The release build defines `NDEBUG`, so every `assert` vanished: the variables they checked are now unused, and the tests can't fail. Build the tests with `-UNDEBUG` (or a test macro that doesn't depend on `NDEBUG`).
:::

**Q2.** Why might a test pass at `-O1` and fail at `-O2`?

:::answer
The code has undefined behaviour that the optimiser exploits only at the higher level, such as a strict-aliasing violation, a signed overflow, or reading an uninitialised variable. The program was always wrong; `-O2` made it visible. Running the tests in both builds (and under UBSan) catches it.
:::

**Q3.** What does full RELRO protect against?

:::answer
Dynamically linked programs call library functions through a table of addresses (the GOT). If an attacker can write to memory, overwriting an entry redirects the next call to their code. Full RELRO (`-z relro -z now`) resolves every entry at start-up and then makes the table read-only.
:::

**Q4.** Why run the fuzzers in CI for only a minute each?

:::answer
CI time is shared and every push waits for it. A minute per parser catches regressions in the code you just changed, which is what CI is for. Finding deep bugs takes hours or days of fuzzing, which belongs on a separate schedule or a dedicated fuzzing service, with the corpus kept between runs.
:::
