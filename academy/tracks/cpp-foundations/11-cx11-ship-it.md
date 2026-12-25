---
title: "CX11: Ship it"
group: "Part 3: Files, threads and strangers"
summary: Turn your tools into a project other people can build and trust, with CMake, static analysis, hardening, CI and releases that can be verified.
---
## What you'll build

`toolbox`: `pngpeek` and `hashhunt` in one project, where one command builds, tests and checks everything. And a server does the same for every change, before anyone gets a release. This is the end of that command's output:

```text
$ scripts/check-hardening.sh build/release/pngpeek
build/release/pngpeek
  ok       loads at a random address (PIE)
  ok       stack is not executable
  ok       function table is read-only (RELRO)
  ok       all functions looked up at the start (NOW)
  ok       stack protector
  ok       standard library checks
```

The other tools from this track fit in the same way.

## What you'll learn

- **CMake**, with targets and presets
- Hardening flags, and how to check that a **finished program** really has them
- `clang-tidy`, which reads your code and knows hundreds of mistakes
- Libraries from others: fixed versions, checksums, and what to do when one has a hole
- **CI**: a server that builds and tests every change
- Releases that people can verify
- What C++26 changes

You need CMake 3.25 or newer, Ninja and `clang-tidy`: `sudo apt install cmake ninja-build clang-tidy` on Ubuntu, or `brew install cmake ninja llvm` on a Mac.

## Step 1: the careless release

A small program for a shop, and next to the prices, something that's nobody's business:

```cpp
// prices.cpp - what does this item cost?
#include <array>
#include <cstdlib>
#include <print>

struct Shop {
    std::array<int, 3> prices = {250, 400, 120};
    int safe_code = 7319;
};

int main(int argc, char** argv) {
    const Shop shop;
    const std::size_t item = argc > 1 ? std::strtoul(argv[1], nullptr, 10) : 0;
    std::println("{} cents", shop.prices[item]);
}
```

**CMake** is the usual tool for building C++ projects. You describe the project in `CMakeLists.txt`, and CMake works out the commands for each system. The shortest version that works:

```cmake
cmake_minimum_required(VERSION 3.25)
project(prices LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 23)
add_executable(prices prices.cpp)
```

```text
$ c1/build/prices 1
400 cents
$ c1/build/prices 3
7319 cents
```

There's no item 3. The program printed the code of the safe, because that's what comes after the prices in memory. No crash and no warning.

You'd have found this at once with `cxdev`. But `cxdev` was **your** command, on **your** computer, and it isn't in this file. The program that people get was built without any of the nets you tested with. What's more, CMake builds without optimization if you don't ask for it, and doesn't mention it.

**The flags belong to the project, not to your shell.**

## Step 2: a project with targets

This is how the toolbox is laid out:

```text
toolbox/
  CMakeLists.txt        how to build it
  CMakePresets.json     for work, for release...
  .clang-tidy           which mistakes to look for
  apps/                 pngpeek.cpp, hashhunt.cpp
  src/                  png, reader, hunt, workers
  tests/                test_png.cpp, test_hunt.cpp
  fuzz/                 fuzz_png.cpp
  scripts/              check.sh, check-hardening.sh
  .github/workflows/    ci.yml
```

The files in `apps`, `src`, `tests` and `fuzz` are the ones from [CX9](/tracks/cpp-foundations/cx09-pngpeek) and [CX10](/tracks/cpp-foundations/cx10-hashhunt), without a change. And here's how they're built:

```cmake
cmake_minimum_required(VERSION 3.25)
project(toolbox VERSION 1.0.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 23)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
set(CMAKE_POSITION_INDEPENDENT_CODE ON)

# Without a kind of build, CMake would build without optimization and say nothing.
if(NOT CMAKE_BUILD_TYPE)
  message(FATAL_ERROR "Choose a preset, such as: cmake --preset release")
endif()

set(TOOLBOX_SANITIZE "" CACHE STRING "Sanitizers for test builds, such as address,undefined")
option(TOOLBOX_FUZZ "Build the fuzzer (needs Clang)" OFF)

# What every part of the project is built with
add_library(toolbox_flags INTERFACE)
target_compile_options(toolbox_flags INTERFACE -Wall -Wextra -Wpedantic -Wshadow -Wconversion)
target_compile_definitions(toolbox_flags INTERFACE
  _GLIBCXX_ASSERTIONS
  _LIBCPP_HARDENING_MODE=_LIBCPP_HARDENING_MODE_FAST)
find_package(Threads REQUIRED)
target_link_libraries(toolbox_flags INTERFACE Threads::Threads)

if(TOOLBOX_SANITIZE)
  target_compile_options(toolbox_flags INTERFACE -fsanitize=${TOOLBOX_SANITIZE} -fno-sanitize-recover=all)
  target_link_options(toolbox_flags INTERFACE -fsanitize=${TOOLBOX_SANITIZE})
else()
  target_compile_options(toolbox_flags INTERFACE
    -U_FORTIFY_SOURCE -D_FORTIFY_SOURCE=3
    -fstack-protector-strong
    -ftrivial-auto-var-init=zero)
  if(CMAKE_SYSTEM_NAME STREQUAL "Linux")
    target_compile_options(toolbox_flags INTERFACE -fstack-clash-protection)
    target_link_options(toolbox_flags INTERFACE -pie -Wl,-z,relro -Wl,-z,now -Wl,-z,noexecstack)
  endif()
endif()

add_library(toolbox_core STATIC src/png.cpp src/hunt.cpp)
target_include_directories(toolbox_core PUBLIC src)
target_link_libraries(toolbox_core PUBLIC toolbox_flags)

foreach(app pngpeek hashhunt)
  add_executable(${app} apps/${app}.cpp)
  target_link_libraries(${app} PRIVATE toolbox_core)
endforeach()
install(TARGETS pngpeek hashhunt)

enable_testing()
foreach(name test_png test_hunt)
  add_executable(${name} tests/${name}.cpp)
  target_link_libraries(${name} PRIVATE toolbox_core)
  add_test(NAME ${name} COMMAND ${name})
endforeach()

if(TOOLBOX_FUZZ)
  add_executable(fuzz_png fuzz/fuzz_png.cpp src/png.cpp)
  target_include_directories(fuzz_png PRIVATE src)
  target_link_libraries(fuzz_png PRIVATE toolbox_flags)
  target_compile_options(fuzz_png PRIVATE -fsanitize=fuzzer)
  target_link_options(fuzz_png PRIVATE -fsanitize=fuzzer)
endif()
```

A **target** is something that gets built, and it carries its own settings. `toolbox_flags` builds nothing. It only holds flags, and everyone who links to it gets them. `PUBLIC` means "for me and for those who use me", and `PRIVATE` means "only for me".

Two things in there are worth copying into every project:

- **No kind of build chosen? Then stop.** A quiet default is how step 1 happened.
- **The flags are in one place.** A new tool that links to `toolbox_core` has them all. Nobody has to remember anything.

## Step 3: presets instead of notes

A **preset** gives a name to a set of choices, so nobody has to type them:

```json
{
  "version": 6,
  "configurePresets": [
    {
      "name": "base",
      "hidden": true,
      "generator": "Ninja",
      "binaryDir": "${sourceDir}/build/${presetName}"
    },
    {
      "name": "dev",
      "inherits": "base",
      "cacheVariables": { "CMAKE_BUILD_TYPE": "Debug", "TOOLBOX_SANITIZE": "address,undefined" }
    },
    {
      "name": "race",
      "inherits": "base",
      "cacheVariables": { "CMAKE_BUILD_TYPE": "RelWithDebInfo", "TOOLBOX_SANITIZE": "thread" }
    },
    {
      "name": "fuzz",
      "inherits": "dev",
      "cacheVariables": { "CMAKE_BUILD_TYPE": "RelWithDebInfo", "TOOLBOX_FUZZ": "ON" }
    },
    {
      "name": "tidy",
      "inherits": "base",
      "cacheVariables": { "CMAKE_BUILD_TYPE": "Debug", "CMAKE_CXX_CLANG_TIDY": "clang-tidy" }
    },
    {
      "name": "release",
      "inherits": "base",
      "cacheVariables": { "CMAKE_BUILD_TYPE": "Release" }
    }
  ],
  "buildPresets": [
    { "name": "dev", "configurePreset": "dev" },
    { "name": "race", "configurePreset": "race" },
    { "name": "fuzz", "configurePreset": "fuzz" },
    { "name": "tidy", "configurePreset": "tidy" },
    { "name": "release", "configurePreset": "release" }
  ],
  "testPresets": [
    { "name": "dev", "configurePreset": "dev", "output": { "outputOnFailure": true } },
    { "name": "race", "configurePreset": "race", "output": { "outputOnFailure": true } },
    { "name": "release", "configurePreset": "release", "output": { "outputOnFailure": true } }
  ]
}
```

```text
$ cmake --preset dev
...
-- Build files have been written to: /home/ada/cx11/toolbox/build/dev
$ cmake --build --preset dev
...
[9/11] Linking CXX executable test_hunt
...
$ ctest --preset dev
...
100% tests passed, 0 tests failed out of 2
...
```

`dev` is for your work and has the sanitizers on. `race` looks for data races. `release` is what you give away. Each one has its own folder under `build`, so they never get mixed up.

## Step 4: what each protection does

| Flag | What it does when something goes wrong |
|---|---|
| `_GLIBCXX_ASSERTIONS`, `_LIBCPP_HARDENING_MODE` | the library checks indexes and empty containers, and stops |
| `-D_FORTIFY_SOURCE=3` | old C functions such as `memcpy` check the size where it's known |
| `-fstack-protector-strong` | notices when something wrote past the end of a local array |
| `-fstack-clash-protection` | keeps a huge local array from jumping over the stack's fence |
| `-ftrivial-auto-var-init=zero` | a forgotten variable is 0, not an old secret |
| `-pie` | the program is at a different address each time, which makes attacks much harder |
| `-z relro`, `-z now` | the table of library functions can't be changed |
| `-z noexecstack` | data on the stack can't be run as code |

Only the first line finds the bug itself. The others make a bug that's left **harder to use**. That's called *defense in depth*: every layer assumes that the one before it failed. The [OpenSSF guide](https://best.openssf.org/Compiler-Hardening-Guides/Compiler-Options-Hardening-Guide-for-C-and-C++) explains many more and is kept up to date.

> [!PITFALL]
> `-ftrivial-auto-var-init=zero` doesn't make it fine to forget a value. 0 can be the wrong value too, as `gatelist` showed. Keep the warnings on, and set every variable where you declare it.

A flag in a file is only a wish. A typing mistake, a setting that comes later, or another way to build it, and it's gone. So look at the **finished program**:

```bash
#!/usr/bin/env bash
# check-hardening.sh PROGRAM... - does the finished program have its protections? (Linux, GCC)
set -euo pipefail

failed=0
check() {                       # check NAME TEXT PATTERN
    if grep -Eq "$3" <<< "$2"; then
        echo "  ok       $1"
    else
        echo "  MISSING  $1"
        failed=1
    fi
}

for program in "$@"; do
    echo "$program"
    header=$(readelf -hW "$program")
    parts=$(readelf -lW "$program")
    dynamic=$(readelf -dW "$program")
    symbols=$(readelf -sW --dyn-syms "$program" | c++filt)
    check "loads at a random address (PIE)" "$header" 'Type: +DYN'
    check "stack is not executable" "$parts" 'GNU_STACK.* RW '
    check "function table is read-only (RELRO)" "$parts" 'GNU_RELRO'
    check "all functions looked up at the start (NOW)" "$dynamic" 'BIND_NOW|Flags:.*NOW'
    check "stack protector" "$symbols" '__stack_chk_fail'
    check "standard library checks" "$symbols" '__glibcxx_assert_fail'
done
exit "$failed"
```

`readelf` shows what's inside a program on Linux. Compare the careless release with yours:

```text
$ toolbox/scripts/check-hardening.sh c1/build/prices
c1/build/prices
  ok       loads at a random address (PIE)
  ok       stack is not executable
  ok       function table is read-only (RELRO)
  ok       all functions looked up at the start (NOW)
  ok       stack protector
  MISSING  standard library checks
$ toolbox/scripts/check-hardening.sh toolbox/build/release/hashhunt
toolbox/build/release/hashhunt
  ok       loads at a random address (PIE)
  ok       stack is not executable
  ok       function table is read-only (RELRO)
  ok       all functions looked up at the start (NOW)
  ok       stack protector
  ok       standard library checks
```

The careless one has most of them, because Ubuntu's compiler switches them on by itself. Other systems do less, so don't rely on it. The one that's missing is the one that would have saved the safe. With it, `prices 3` stops:

```text
$ ./prices 3
/usr/include/c++/14/array:217: constexpr const std::array<_Tp, _Nm>::value_type& std::array<_Tp, _Nm>::operator[](size_type) const [with _Tp = int; long unsigned int _Nm = 3; const_reference = const int&; size_type = long unsigned int]: Assertion '__n < this->size()' failed.
```

The script looks for things that GCC leaves in a program. Clang's library ends the program in a different way, so there the last check doesn't fit. `check.sh` runs it for the GCC build, which is the one that gets released.

## Step 5: a reader who never gets tired

The compiler warns about what's nearly always wrong. `clang-tidy` looks further. What's wrong here?

```cpp
// tidy.cpp - how many bytes are that?
#include <cstddef>
#include <print>

std::size_t bytes_in(int gigabytes) {
    return gigabytes * 1024 * 1024 * 1024;
}

int main() {
    std::println("{}", bytes_in(4));
}
```

```text
$ g++-14 -std=c++23 -Wall -Wextra -Wpedantic -Wshadow -Wconversion tidy.cpp -o tidy
$ ./tidy
0
$ clang-tidy --quiet --checks='-*,bugprone-*,-bugprone-exception-escape' tidy.cpp -- -std=c++23 -stdlib=libc++ 2>/dev/null
/home/ada/cx11/tidy.cpp:6:12: warning: performing an implicit widening conversion to type 'std::size_t' (aka 'unsigned long') of a multiplication performed in type 'int' [bugprone-implicit-widening-of-multiplication-result]
...
```

0 bytes. The multiplication is done with `int`, overflows, and only then does the result become a `std::size_t`. GCC says nothing. `clang-tidy` names the line and the reason. Write `std::size_t{1024} * 1024 * 1024 * static_cast<std::size_t>(gigabytes)`, and check first that the number isn't negative.

This file says which checks you want:

```yaml
# Checks that find mistakes, not matters of taste
Checks: >
  -*,
  bugprone-*,
  -bugprone-easily-swappable-parameters,
  -bugprone-exception-escape,
  cert-*,
  clang-analyzer-*,
  concurrency-*,
  cppcoreguidelines-init-variables,
  cppcoreguidelines-pro-type-cstyle-cast,
  cppcoreguidelines-pro-type-member-init,
  cppcoreguidelines-slicing,
  misc-const-correctness,
  modernize-use-nullptr,
  performance-*
WarningsAsErrors: '*'
HeaderFilterRegex: '/src/'
```

Two of them are off. One warns about every function with two parameters of the same type, the other about every `main` that could throw. Both are right now and then, and mostly noise. **A tool that cries all day is a tool nobody listens to**, so choose, and then treat everything that's left as an error.

Sometimes the tool is wrong. In `hunt.cpp` it fears that `std::ranges::sort` compares an item it has already moved away. It doesn't. So the line is excused, for this one check only, and **with the reason next to it**. A bare `NOLINT` is a riddle for the next reader.

## Step 6: code that isn't yours

Sooner or later you'll use a library. From that day on, its bugs are your bugs, and whoever can change it can change your program. Before you add one, ask: Do I need it? Is it looked after? How would I hear about a hole in it?

If the answer is yes, pin down exactly what you get:

```cmake
cmake_minimum_required(VERSION 3.25)
project(colors LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 23)

include(FetchContent)
FetchContent_Declare(fmt
  URL      https://github.com/fmtlib/fmt/releases/download/12.2.0/fmt-12.2.0.zip
  URL_HASH SHA256=a2f4a8d51178f954e4c339007f77edd76ba0cb2e36f87a48e5a5403d9be5878f
  SYSTEM)
FetchContent_MakeAvailable(fmt)

add_executable(colors colors.cpp)
target_link_libraries(colors PRIVATE fmt::fmt)
```

It names one version and the SHA-256 of the file. Get that number with `sha256sum` from a copy you've looked at, and compare it with the one the project publishes, if it does. What if someone replaces the file on the server? Here one digit of the expected number is different, which has the same effect:

```text
$ cmake -B build 2>&1 | grep -m1 -A2 'does not match'
  does not match expected value
    expected: 'a2f4a8d51178f954e4c339007f77edd76ba0cb2e36f87a48e5a5403d9be58780'
      actual: 'a2f4a8d51178f954e4c339007f77edd76ba0cb2e36f87a48e5a5403d9be5878f'
```

CMake refuses to go on. Without the line `URL_HASH`, it would have built whatever was there. A name such as `main` or `latest` in this place means "whatever somebody uploads next".

And when a library has a hole? Someone will find one. Prepare for that day:

1. **Know what you use.** Keep the libraries and their versions in one place, such as this file.
2. **Hear about it.** Watch the project's releases, and switch on the security alerts of the site that hosts your code.
3. **Be quick.** Change the version and the number, run `check.sh`, and release. If that takes ten minutes, you'll do it. If it takes a day, you'll put it off.
4. **Tell your users** what was wrong, which versions are affected, and what to do.

## Step 7: one script for you and the server

```bash
#!/usr/bin/env bash
# check.sh - everything that must pass before a release. You and the CI server run the same file.
set -euo pipefail
cd "$(dirname "$0")/.."

run() {                         # run PRESET: configure, build, test
    cmake --preset "$1"
    cmake --build --preset "$1"
    ctest --preset "$1"
}

case "${1:-}" in
    gcc)
        run dev
        run race
        run release
        scripts/check-hardening.sh build/release/pngpeek build/release/hashhunt
        ;;
    clang)
        cmake --preset tidy
        cmake --build --preset tidy
        CXXFLAGS='' cmake --preset fuzz          # libFuzzer brings its own idea of the library
        cmake --build --preset fuzz --target fuzz_png
        mkdir -p build/corpus
        build/fuzz/fuzz_png -max_total_time="${FUZZ_SECONDS:-60}" build/corpus
        ;;
    mac)
        run dev
        run release
        ;;
    *)
        echo "usage: check.sh gcc|clang|mac" >&2
        exit 2
        ;;
esac
```

**CI** stands for *continuous integration*: a server that builds and tests every change. With GitHub Actions, you describe it in a file:

```yaml
name: CI
on:
  push:
    branches: [main]
    tags: ['v*']
  pull_request:

permissions:
  contents: read                # a job gets more only where it needs it

jobs:
  gcc:
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@v7
      - run: sudo apt-get update && sudo apt-get install -y g++-14 ninja-build
      - run: scripts/check.sh gcc
        env: { CXX: g++-14 }
      - run: tar -C build/release -czf toolbox-linux.tar.gz pngpeek hashhunt
      - uses: actions/upload-artifact@v7
        with: { name: toolbox-linux, path: toolbox-linux.tar.gz }

  clang:
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@v7
      - run: sudo apt-get update && sudo apt-get install -y clang-18 clang-tidy-18 libc++-18-dev libc++abi-18-dev ninja-build
      - run: scripts/check.sh clang
        env: { CXX: clang++-18, CXXFLAGS: -stdlib=libc++ }

  mac:
    runs-on: macos-latest
    steps:
      - uses: actions/checkout@v7
      - run: brew install ninja
      - run: scripts/check.sh mac

  release:
    if: startsWith(github.ref, 'refs/tags/v')
    needs: [gcc, clang, mac]
    runs-on: ubuntu-24.04
    permissions:
      contents: write           # to create the release
      id-token: write           # to prove which workflow built it
      attestations: write
    steps:
      - uses: actions/download-artifact@v8
        with: { name: toolbox-linux }
      - run: sha256sum toolbox-linux.tar.gz > SHA256SUMS
      - uses: actions/attest@v4
        with: { subject-path: toolbox-linux.tar.gz }
      - run: gh release create "$GITHUB_REF_NAME" --repo "$GITHUB_REPOSITORY" --generate-notes toolbox-linux.tar.gz SHA256SUMS
        env: { GH_TOKEN: '${{ github.token }}' }
```

The server runs the same `check.sh` as you do. So "it works on my computer" and "it works on the server" mean the same thing, and when it fails there, you can repeat it here.

Look at it once more as an attacker. This server can publish releases in your name:

- **`permissions: contents: read`** at the top. Jobs may read, and nothing else. Only `release` gets more, and it runs only for a version tag.
- **`release` runs no code from the project.** It takes the finished file and publishes it. The jobs that run tests, and whatever they download, never hold the keys.
- **`needs: [gcc, clang, mac]`**. No release without every check.
- **`uses: actions/checkout@v7`** is a library too, and `v7` can be moved to other code. For a project that matters, write the full commit number there, `actions/checkout@<40 characters> # v7`, and let a tool such as Dependabot suggest updates.

> [!NOTE]
> Every command in `check.sh gcc` and `check.sh clang` was run for this lesson on Ubuntu 24.04. The Mac job and the release job need GitHub's servers and weren't, so expect to adjust a detail there.

## Step 8: a release that people can verify

To publish version 1.0.0, set the tag and push it:

```bash
git tag -a v1.0.0 -m "toolbox 1.0.0"
git push origin v1.0.0
```

The server builds, checks, and publishes two files. One is the archive. The other, `SHA256SUMS`, holds its checksum, and shows whether the download arrived complete:

```bash
sha256sum -c SHA256SUMS
```

But whoever can replace the archive can replace the checksum beside it. For that there's the **attestation**: a signed statement by GitHub that this file was built by this workflow, from this commit. Your users check it with:

```bash
gh attestation verify toolbox-linux.tar.gz --repo YOUR-NAME/toolbox
```

Put both lines into your README. A check nobody knows about protects nobody. Add a `SECURITY.md` as well, which says how to report a hole to you in private.

## Step 9: what C++26 changes

The next version of the language takes up several habits from this track:

- **A checked standard library.** What you switched on with `_GLIBCXX_ASSERTIONS` becomes part of the standard, as the *hardened* library.
- **Variables without a value.** Reading one is no longer undefined behavior. It's still a mistake, but one that can't turn into anything at all.
- **Contracts.** `pre` and `post` write the promises of a function into its first line, where the compiler can check them.
- **Reflection.** A program can look at its own types while it's compiled, and for example write out every member of a struct by itself.

At the end of 2026 the text is finished, but not published yet: contracts were so disputed that the first vote failed, and a second one is on its way. Compilers support parts of it. So use C++23 for real work today, and try C++26 with `-std=c++26` out of curiosity.

## Practice

**1.** You add a third tool, `ringlog`, to the project. Which lines of `CMakeLists.txt` change, and which flags do you have to add?

:::answer
Put `ringlog.cpp` in `apps`, `ring.hpp` in `src`, and add the name to the `foreach` line and to `install`. For the test, add `test_ring` to the second `foreach`. No flags: they come with `toolbox_core`.
:::

**2.** Somebody sends you a change that makes the fuzzer job fail. They suggest removing the job "until it's fixed". What do you do?

:::answer
Keep the job, and take the file that the fuzzer saved. Repeat the crash with it, fix the bug, and make the file a test. The job did what it's there for. If you switch off a check when it finds something, you only have checks that find nothing.
:::

**3.** Your program uses a library in version 2.1. A hole in 2.1 is made public, and it's fixed in 2.2. You don't use the function that has the hole. Do you do anything?

:::answer
Update anyway, but without panic. You may be wrong about not using it, since another function can call it inside. The next change to your program may start using it. And your users see a version with a known hole and can't tell that it's harmless.
:::

## Project solution

> [!PROJECT]
> Turn two or more of your tools into one project:
> 1. `cmake --preset release` builds it with all protections, and without a preset it refuses;
> 2. the tests pass with `dev` and with `race`;
> 3. `check-hardening.sh` finds every protection in the finished programs;
> 4. `clang-tidy` has nothing left to say, and every exception has a reason next to it;
> 5. `check.sh` runs all of it, on your computer and on the server;
> 6. a version tag creates a release with a checksum and an attestation.

:::solution Project solution
You've seen every new file of this project in full: `CMakeLists.txt` and `CMakePresets.json` in steps 2 and 3, `check-hardening.sh` in step 4, `.clang-tidy` in step 5, and `check.sh` and `ci.yml` in step 7. The others come from CX9 and CX10. Make both scripts executable with `chmod +x scripts/*.sh`, and add a `.gitignore` with the line `build/`.

Then run everything:

```text
$ CXX=g++-14 scripts/check.sh gcc
...
100% tests passed, 0 tests failed out of 2
...
100% tests passed, 0 tests failed out of 2
...
100% tests passed, 0 tests failed out of 2
...
build/release/pngpeek
  ok       loads at a random address (PIE)
  ok       stack is not executable
  ok       function table is read-only (RELRO)
  ok       all functions looked up at the start (NOW)
  ok       stack protector
  ok       standard library checks
build/release/hashhunt
  ok       loads at a random address (PIE)
  ok       stack is not executable
  ok       function table is read-only (RELRO)
  ok       all functions looked up at the start (NOW)
  ok       stack protector
  ok       standard library checks
$ CXX=clang++-18 CXXFLAGS=-stdlib=libc++ FUZZ_SECONDS=20 scripts/check.sh clang
...
Done 1208997 runs in 21 second(s)
```
:::

> [!CHALLENGE]
> Add the other tools of this track, `passcheck` to `ringlog`, each with its test. Give them all one `--version` option that prints the version from `CMakeLists.txt`, so that it's written in only one place. Look up `configure_file`.

## Quick reference

| Need | Write |
|---|---|
| Configure, build, test | `cmake --preset dev`, `cmake --build --preset dev`, `ctest --preset dev` |
| Flags for everyone who uses it | `target_compile_options(x INTERFACE ...)` |
| A library, pinned | `FetchContent_Declare` with `URL` and `URL_HASH` |
| Read the code for mistakes | `clang-tidy file.cpp -- -std=c++23` |
| Excuse one line | `// NOLINTNEXTLINE(name-of-check)`, with the reason |
| Look into a program | `readelf -hW`, `-lW`, `-dW`, `-sW` |
| Verify a release | `sha256sum -c SHA256SUMS`, `gh attestation verify` |

## The habits so far

These are the habits of the whole track, on one page:

1. **Check every read and limit every input.** A size from outside is a claim.
2. **Make wrong objects impossible**, and let defaults be harmless.
3. **Everything has exactly one owner**: memory, files, locks and threads.
4. **Prepare first, then switch.** Know what is left when something fails.
5. **Compare, don't add. Count forward, don't subtract.**
6. **Don't share. If you must, lock.**
7. **Clean text for the place it goes to.**
8. **Test the failures**, and let a machine invent more of them.
9. **Put the protections into the project, and check the finished program.**
10. **Know whose code you ship.**

## Self-check

**Q1.** The tests all passed. Why did the careless release still give away the code of the safe?

:::answer
The tests ran on a program that was built with checks, and the release was built without them. They were two different programs.
:::

**Q2.** What does an attestation tell you that a checksum doesn't?

:::answer
Where the file comes from. A checksum only shows that it's the same file as the one the number was made from. The attestation is signed, and says which workflow built it from which commit.
:::

**Q3.** Why does the release job not run any code from the project?

:::answer
It holds the permission to publish. If a test or a library were hostile, it could use that permission. So the job that has the keys does as little as possible.
:::

## Checkpoint

That's the whole track. You started with a compiler and a program that was right by accident. Now you can write tools in modern C++ that hold up against bad input, bad luck and attackers, and you can prove it to the people who use them.

Where to go from here: take one of your tools and give it to somebody. Nothing teaches as much as the first bug report. And when you want something bigger, [C++ full scale](/tracks/cpp-full-scale) begins with a scanner that searches whole computers.
