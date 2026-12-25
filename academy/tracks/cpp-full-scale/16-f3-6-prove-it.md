---
title: "F3.6: Prove it"
group: "Level 3: Engine (cinderbox)"
summary: Compare the box with the engine of a browser, tell real bugs from allowed differences, throw two million broken files at it, and ship it as a library that others can't use the wrong way.
decks: [cpp]
tags: [cpp, webassembly, fuzzing, testing, packaging, secure-coding]
---
## What you'll build

A thousand random programs, in your box and in the engine that runs in Chrome and Node:

```text
$ build/test_both write build/programs 1000
$ node tools/compare.mjs build/programs
1000 of 1000 programs end the same way in Node v22.24.0, 420 of them with a trap
```

And a library that any program can use to run strangers' code. Here is a shop whose customers write their own rules for discounts:

```text
$ ./shop rule.wasm
500 cents: 500 with the rule
2000 cents: 1800 with the rule
10000 cents: 9000 with the rule
```

## What you'll learn

- To compare with a program that somebody else wrote
- Which differences are bugs, and which are allowed
- To fuzz something that runs programs
- To offer a library that's hard to use the wrong way

## Step 1: ask a stranger

`test_both write` writes its random programs into files, and next to them what we think of each: the result, a checksum of the memory, and the globals. `tools/compare.mjs` runs the same files in Node and compares.

Node contains V8, the engine of Chrome, which many people have worked on for many years. If V8 and cinderbox disagree, one of us has misread the specification, and we have a good idea who.

All 1000 agree now. Two pairs of eyes that never met have read the same text and understood the same.

## Break it: when both are right

That needed one precaution. Without it, the comparison looks like this:

```text
$ node tools/compare.mjs build/programs
program 39
  here: 39 0 fuel 9999900 | memory 65536 0 | a 7 b 7fffffffffffffff
  Node: 0 | memory 65536 0 | a 7 b 7ff8000000000000
program 54
  here: 54 0 fuel 9999829 | memory 65536 e94fbf5d1a7a7bff | a 7 b 0
  Node: 0 | memory 65536 b1389d510a397d8 | a 7 b 0
990 of 1000 programs end the same way in Node v22.24.0, 420 of them with a trap
```

Ten programs are different. Look at the global `b` in program 39: `7fffffffffffffff` here, and `7ff8000000000000` in Node. Both are a `NaN`, "not a number", the result of something like 0 / 0.

A `double` has not one `NaN`, but 2⁵³ - 2 of them. They all mean the same, and they have different bits. **The specification leaves open which one you get**, so that every processor may use its own. Neither of us is wrong. But a program can look at the bits, store them in memory, or use them as an integer. And then two correct runtimes give different results.

This is what makes comparing hard: some differences are allowed. You have two ways out. You can make the comparison less strict, but then a real bug may hide in what you no longer look at. Or you make the **input** better, so that no allowed difference can happen. We do the second one. The generator sends each number through a small function before its bits can be seen:

```cpp
const Code clean = {0x20, 0, 0x44, 0, 0, 0, 0, 0, 0, 0xf8, 0x7f, 0x20, 0, 0x20, 0, 0x61, 0x1b};
bodies.push_back(body({0}, clean));                  // (f64) -> f64
```

In the text form, that's `x == x ? x : nan`, because a `NaN` is the only number that isn't equal to itself.

The question isn't only for tests. If you run the same program on many computers and they have to agree, as in a blockchain or a game over the network, ten in a thousand is a disaster.

## Step 2: what the official tests never asked

This level's first version had another bug. In the translator, `memory.copy` and `memory.fill` wrote their target into the wrong field of the step. The official tests:

```text
$ build/test_spec build/spec/all.txt
18644 passed, 0 failed, 186 left out
18644 passed, 0 failed, 186 left out
all tests passed
```

They pass, because these two instructions came after version 1.0, and there's no test for them in this collection. Our own `test_memory` found it, and `test_both` finds it with program 11.

So here are two bugs, the forgotten `save` and this one, that 18,644 tests don't see. That's no argument against them. They found other things, and without them we wouldn't dare to say that the box follows the specification. Each kind of test is blind somewhere:

| Test | Finds | Doesn't see |
|---|---|---|
| written by hand | what you thought of | what you didn't |
| official | what you misread | what's special in your code |
| slow against fast | mistakes in one of the two | what both do wrong |
| against V8 | what you misread | what the generator never writes |
| fuzzer | crashes on broken files | wrong results |

## Step 3: broken files, by the million

```cpp
// fuzz_box.cpp - whatever is in the file, nothing outside of the box may break
#include <cstddef>
#include <cstdint>
#include <memory>

#include "box/box.hpp"

extern "C" int LLVMFuzzerTestOneInput(const std::uint8_t* data, std::size_t size) {
    std::shared_ptr<const Program> program;
    try {
        program = std::make_shared<Program>(check(read_module({data, data + size})));
    } catch (const Malformed&) {
        return 0;
    } catch (const Invalid&) {
        return 0;
    }
    // It has passed the check, so from here on only NotLinked and Trap may happen. All else is a bug, and stops the fuzzer.
    const Limits limits{.pages = 16, .table = 1000, .stack = 10'000, .depth = 100, .fuel = 20'000};
    for (const Box::Way way : {Box::Way::careful, Box::Way::fast}) {
        try {
            Box box(program, Offer{}, limits, way);
            for (const Export& exported : program->module().exports) {
                if (exported.kind != Kind::function) continue;
                const std::vector<Value> values(program->signature(exported.index).takes.size(), 1);
                try {
                    box.call(exported.name, values);
                } catch (const Trap&) {
                }
            }
        } catch (const NotLinked&) {
        } catch (const Trap&) {                              // in the start function
        }
    }
    return 0;
}
```

The fuzzer changes bytes in good files and watches which code runs. Most files end in `read_module` or `check`. Some pass, and they're the interesting ones: strange, but valid. They're run, with little fuel.

Look at which exceptions are caught, and where. After the check, `Malformed` and `Invalid` aren't expected any more. If one of them appears while a program runs, the check has let something through, and the fuzzer stops. **Don't catch `...` in a fuzzer.** It would hide what you're looking for.

```bash
CXX=clang++-19 cmake -B build-fuzz -DFUZZ=ON -DSANITIZE=address,undefined
cmake --build build-fuzz --target fuzz_box
build/test_both write build/programs 200
mkdir -p build/new
build-fuzz/fuzz_box -max_total_time=60 -max_len=4096 build/new build/programs
```

We let it run on three cores for 80 seconds, with random programs and 600 files of the official tests to start from. 2.35 million runs, and nothing broke. That isn't a proof. It means that the easy mistakes are gone.

## Step 4: files that are meant to hurt

A fuzzer finds crashes. It rarely finds a file that's just very expensive, so we wrote those by hand. Each one has up to 16 MB, the most that our app accepts:

| 16 MB of... | Time | Memory |
|---|---|---|
| blocks inside of blocks | 1.3 s | 843 MB |
| functions with 50,000 variables each | 0.8 s | 545 MB |
| empty `if`s | 0.8 s | 445 MB |
| one table with 16 million jumps | 0.6 s | 346 MB |
| constants that nobody uses | 0.3 s | 242 MB |

Nothing takes more than about a second, and the memory grows with the file, at most about 50 times as fast. If 800 MB is too much for your server, the size of the file is the screw to turn: accept 1 MB, and it's 50.

## Step 5: a library

So far, cinderbox is a program. Now other projects can say `find_package(cinderbox)`:

```cmake
# cmake --install build --prefix ~/.local, and other projects say find_package(cinderbox)
include(CMakePackageConfigHelpers)
install(TARGETS box EXPORT cinderboxTargets)
install(TARGETS cinderbox)
install(DIRECTORY box/ DESTINATION include/box FILES_MATCHING PATTERN "*.hpp")
install(EXPORT cinderboxTargets NAMESPACE cinderbox:: DESTINATION lib/cmake/cinderbox)
write_basic_package_version_file(cinderboxConfigVersion.cmake COMPATIBILITY SameMajorVersion)
install(FILES cmake/cinderboxConfig.cmake ${CMAKE_BINARY_DIR}/cinderboxConfigVersion.cmake DESTINATION lib/cmake/cinderbox)
```

```bash
cmake --install build --prefix ~/.local
cmake -S example -B build-example -DCMAKE_PREFIX_PATH=$HOME/.local
cmake --build build-example
```

And this is all the shop needs for running strangers' rules:

```cpp
// The price that a stranger's rule wants, or the full price if the rule misbehaves
std::int32_t price_with(const std::shared_ptr<const Program>& rule, std::int32_t cents) {
    try {
        Box box(rule, Offer{}, {.pages = 16, .stack = 10'000, .depth = 100, .fuel = 1'000'000});            // a new box for every question
        const Signature* const signature = box.find("price");
        if (signature == nullptr || *signature != Signature{{Type::i32}, {Type::i32}}) return cents;
        const Value values[] = {bits(cents)};
        const auto wanted = as<std::int32_t>(box.call("price", values).value());
        return wanted >= 0 && wanted <= cents ? wanted : cents;                                             // the answer comes from a stranger, too
    } catch (const NotLinked&) {
        return cents;
    } catch (const Trap& trap) {
        std::println(stderr, "the rule was stopped: {}", trap.what());
        return cents;
    }
}
```

Three things in it are worth copying. **Every question gets a new box**, so a rule can't remember what other customers buy. **The limits are small**: a rule for discounts doesn't need a second or a gigabyte. And **the answer is checked, too**. A rule could return -1000 cents, or a price above the real one. The box makes sure that a program can't do anything except give you an answer. Whether the answer makes sense is still your question.

What can a user of this library do wrong? They can't forget the check, because `Box` only takes a `Program`. They can't read outside of the memory, because `memory` gives them a span. They can't forget the limits, because there are some if they don't say anything. They can still offer a bad function from outside. That's why its documentation, the comment in `box.hpp`, says that the program chooses the place.

## Step 6: let a machine do all that

`.github/workflows/ci.yml` runs everything at each push: two compilers, one of them also with sanitizers, the official tests, the comparison with Node, and a minute of fuzzing.

```text
$ ctest --test-dir build
1/6 Test #1: test_module ......................   Passed    0.12 sec
2/6 Test #2: test_check .......................   Passed    0.57 sec
3/6 Test #3: test_box .........................   Passed    0.96 sec
4/6 Test #4: test_spec ........................   Passed    2.67 sec
5/6 Test #5: test_both ........................   Passed   31.48 sec
6/6 Test #6: test_guests ......................   Passed    4.36 sec
100% tests passed, 0 tests failed out of 6
```

## Practice

**1.** Write three bad rules for the shop: one that gives a price of -1, one that never ends, and one that wants 5000. What does the shop do?

:::solution
```wat
(module (func (export "price") (param i32) (result i32) (i32.const -1)))
(module (func (export "price") (param i32) (result i32) (loop $l (br $l)) (unreachable)))
(module (func (export "price") (param i32) (result i32) (i32.const 5000)))
```

```text
$ ./shop negative.wasm
500 cents: 500 with the rule
2000 cents: 2000 with the rule
10000 cents: 10000 with the rule
$ ./shop forever.wasm
the rule was stopped: out of fuel
the rule was stopped: out of fuel
the rule was stopped: out of fuel
500 cents: 500 with the rule
2000 cents: 2000 with the rule
10000 cents: 10000 with the rule
$ ./shop high.wasm
500 cents: 500 with the rule
2000 cents: 2000 with the rule
10000 cents: 5000 with the rule
```

The full price in every case, except that the last rule makes 100 euros into 50. That's a valid answer, and whether it's a good one is between the shop and the customer.
:::

**2.** `test_both` reports that program 1,234,567 differs. It has 1500 bytes of nonsense. How do you find the reason?

:::answer
Make it smaller. Try seeds until you find a shorter program that fails, or lower `budget_` and `workers` in the generator and search again. Most bugs show up in very small programs, too. Then turn it into text with `wasm2wat`, and remove one instruction after the other as long as it still differs. What's left is usually five lines, like `after` in F3.5. Put that into `test_box.cpp`, under its own name.
:::

**3.** cinderbox 1.1 gets a new field in `Limits`, in the middle. A program was built with 1.0, and gets the new library as a shared file without being compiled again. What happens?

:::answer
The program still writes its limits in the old order, and the new library reads them in the new one. The number of values for the stack may become the fuel. Nobody reports an error. In C++, a new field changes the layout of the type, so everybody has to compile again. We build a static library, and there this can't happen: the code is copied into the program when it's built. Shared libraries in C++ need a new major version for such a change, or an interface that never shows its fields.
:::

## The files

:::solution CMakeLists.txt
```cmake
cmake_minimum_required(VERSION 3.25)
project(cinderbox VERSION 1.0.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 23)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
set(CMAKE_POSITION_INDEPENDENT_CODE ON)
if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release CACHE STRING "Kind of build" FORCE)
endif()

set(SANITIZE "" CACHE STRING "Sanitizers for test builds, such as address,undefined")
option(STRICT "Treat warnings as errors" OFF)
option(FUZZ "Build the fuzzer (needs Clang 19)" OFF)
set(SPEC "" CACHE PATH "Folder with the official tests, made by tools/spec.py")

add_library(flags INTERFACE)
target_compile_options(flags INTERFACE -Wall -Wextra -Wpedantic -Wshadow -Wconversion $<$<BOOL:${STRICT}>:-Werror>)
target_compile_definitions(flags INTERFACE _GLIBCXX_ASSERTIONS _LIBCPP_HARDENING_MODE=_LIBCPP_HARDENING_MODE_FAST)
if(SANITIZE)
  target_compile_options(flags INTERFACE -fsanitize=${SANITIZE} -fno-sanitize-recover=all)
  target_link_options(flags INTERFACE -fsanitize=${SANITIZE})
else()
  target_compile_options(flags INTERFACE -U_FORTIFY_SOURCE -D_FORTIFY_SOURCE=3 -fstack-protector-strong)
endif()

add_library(box STATIC box/reader.cpp box/module.cpp box/check.cpp box/box.cpp box/careful.cpp box/translate.cpp box/fast.cpp)
target_include_directories(box PUBLIC $<BUILD_INTERFACE:${CMAKE_SOURCE_DIR}> $<INSTALL_INTERFACE:include>)
target_link_libraries(box PRIVATE $<BUILD_INTERFACE:flags>)
target_compile_features(box PUBLIC cxx_std_23)

add_executable(cinderbox app/main.cpp)
target_link_libraries(cinderbox PRIVATE box flags)

enable_testing()
function(add_box_test name)
  add_executable(${name} tests/${name}.cpp)
  target_link_libraries(${name} PRIVATE box flags)
endfunction()
add_box_test(test_module)
add_test(NAME test_module COMMAND test_module)
add_box_test(test_check)
add_test(NAME test_check COMMAND test_check)
add_box_test(test_box)
add_test(NAME test_box COMMAND test_box)
add_box_test(test_spec)
if(SPEC)
  add_test(NAME test_spec COMMAND test_spec ${SPEC}/all.txt)
endif()
add_box_test(test_both)
add_test(NAME test_both COMMAND test_both)

# The guests: programs for the box, made by Clang. Apple's Clang can't do that, the one from Homebrew's llvm can.
find_program(WASM_CLANG NAMES clang++-18 clang++-19 clang++ HINTS /opt/homebrew/opt/llvm/bin DOC "A Clang that knows wasm32")
find_program(WASM_LD NAMES wasm-ld wasm-ld-18 wasm-ld-19 HINTS /opt/homebrew/opt/lld/bin DOC "The linker for WebAssembly")
if(WASM_CLANG AND WASM_LD)
  foreach(guest words work evil)
    add_custom_command(OUTPUT ${guest}.wasm
      COMMAND ${WASM_CLANG} --target=wasm32 -mcpu=mvp -mbulk-memory -msign-ext -mnontrapping-fptoint -std=c++23 -O2
              -nostdlib -fno-exceptions -fuse-ld=${WASM_LD} -Wl,--no-entry -Wl,--stack-first -Wl,-z,stack-size=16384
              ${CMAKE_SOURCE_DIR}/guests/${guest}.cpp -o ${guest}.wasm
      DEPENDS guests/${guest}.cpp guests/box.hpp)
    list(APPEND GUESTS ${guest}.wasm)
  endforeach()
  add_custom_target(guests ALL DEPENDS ${GUESTS})
  add_box_test(test_guests)
  add_test(NAME test_guests COMMAND test_guests ${CMAKE_BINARY_DIR})
endif()

if(FUZZ)
  add_executable(fuzz_box fuzz/fuzz_box.cpp box/reader.cpp box/module.cpp box/check.cpp box/box.cpp box/careful.cpp box/translate.cpp box/fast.cpp)
  target_link_libraries(fuzz_box PRIVATE flags)
  target_include_directories(fuzz_box PRIVATE ${CMAKE_SOURCE_DIR})
  target_compile_options(fuzz_box PRIVATE -fsanitize=fuzzer)
  target_link_options(fuzz_box PRIVATE -fsanitize=fuzzer)
endif()

# cmake --install build --prefix ~/.local, and other projects say find_package(cinderbox)
include(CMakePackageConfigHelpers)
install(TARGETS box EXPORT cinderboxTargets)
install(TARGETS cinderbox)
install(DIRECTORY box/ DESTINATION include/box FILES_MATCHING PATTERN "*.hpp")
install(EXPORT cinderboxTargets NAMESPACE cinderbox:: DESTINATION lib/cmake/cinderbox)
write_basic_package_version_file(cinderboxConfigVersion.cmake COMPATIBILITY SameMajorVersion)
install(FILES cmake/cinderboxConfig.cmake ${CMAKE_BINARY_DIR}/cinderboxConfigVersion.cmake DESTINATION lib/cmake/cinderbox)
```
:::

:::solution tools/compare.mjs
```js
// compare.mjs - runs the programs from `test_both write` in Node, and compares the results
//
//     build/test_both write build/programs 1000
//     node tools/compare.mjs build/programs
import { readFileSync } from 'node:fs';

const folder = process.argv[2];
const lines = readFileSync(`${folder}/all.txt`, 'utf8').trim().split('\n');
const bits = (number) => new BigUint64Array(new Float64Array([number]).buffer)[0];
let same = 0;
let traps = 0;

for (const line of lines) {
    const [seed] = line.split(' ');
    const [result, ...ours] = line.slice(seed.length + 1).split(' | ');
    const { instance } = await WebAssembly.instantiate(readFileSync(`${folder}/${seed}.wasm`));
    const { run, memory, a, b } = instance.exports;
    let theirs = 'trap';
    try {
        theirs = String(BigInt.asUintN(64, run()));
    } catch (problem) {
        if (!(problem instanceof WebAssembly.RuntimeError)) throw problem;
        traps++;
    }
    let sum = 0n;
    for (const byte of new Uint8Array(memory.buffer)) sum = BigInt.asUintN(64, sum * 31n + BigInt(byte));
    const state = [`memory ${memory.buffer.byteLength} ${sum.toString(16)}`, `a ${a.value >>> 0} b ${bits(b.value).toString(16)}`];
    const wanted = result.includes(' fuel ') ? result.split(' ')[0] : 'trap';
    if (wanted === theirs && state.join() === ours.join()) {
        same++;
    } else {
        console.log(`program ${seed}\n  here: ${line}\n  Node: ${theirs} | ${state.join(' | ')}`);
        process.exitCode = 1;
    }
}
console.log(`${same} of ${lines.length} programs end the same way in Node ${process.version}, ${traps} of them with a trap`);
```
:::

:::solution example/CMakeLists.txt
```cmake
cmake_minimum_required(VERSION 3.25)
project(shop LANGUAGES CXX)
find_package(cinderbox 1.0 REQUIRED)
add_executable(shop main.cpp)
target_link_libraries(shop PRIVATE cinderbox::box)
```
:::

:::solution example/main.cpp
```cpp
// main.cpp - a shop whose customers write their own rules for discounts, in any language that becomes WebAssembly
#include <cstdio>
#include <fstream>
#include <iterator>
#include <memory>
#include <print>

#include "box/box.hpp"

// The price that a stranger's rule wants, or the full price if the rule misbehaves
std::int32_t price_with(const std::shared_ptr<const Program>& rule, std::int32_t cents) {
    try {
        Box box(rule, Offer{}, {.pages = 16, .stack = 10'000, .depth = 100, .fuel = 1'000'000});            // a new box for every question
        const Signature* const signature = box.find("price");
        if (signature == nullptr || *signature != Signature{{Type::i32}, {Type::i32}}) return cents;
        const Value values[] = {bits(cents)};
        const auto wanted = as<std::int32_t>(box.call("price", values).value());
        return wanted >= 0 && wanted <= cents ? wanted : cents;                                             // the answer comes from a stranger, too
    } catch (const NotLinked&) {
        return cents;
    } catch (const Trap& trap) {
        std::println(stderr, "the rule was stopped: {}", trap.what());
        return cents;
    }
}

int main(int argc, char** argv) {
    if (argc != 2) return 2;
    try {
        std::ifstream in(argv[1], std::ios::binary);
        const auto rule = std::make_shared<Program>(check(read_module({std::istreambuf_iterator<char>(in), std::istreambuf_iterator<char>()})));
        for (const std::int32_t cents : {500, 2'000, 10'000}) std::println("{} cents: {} with the rule", cents, price_with(rule, cents));
    } catch (const std::exception& problem) {                // Malformed or Invalid
        std::println(stderr, "this rule can't be used: {}", problem.what());
        return 1;
    }
}
```
:::

:::solution example/rule.wat
```wat
(module
  (func (export "price") (param $cents i32) (result i32)
    ;; 10 % off from 20 euros on
    (if (i32.lt_s (local.get $cents) (i32.const 2000)) (then (return (local.get $cents))))
    (i32.div_s (i32.mul (local.get $cents) (i32.const 90)) (i32.const 100))))
```
:::

:::solution cmake/cinderboxConfig.cmake
```cmake
include("${CMAKE_CURRENT_LIST_DIR}/cinderboxTargets.cmake")
```
:::

:::solution fuzz/fuzz_box.cpp
```cpp
// fuzz_box.cpp - whatever is in the file, nothing outside of the box may break
#include <cstddef>
#include <cstdint>
#include <memory>

#include "box/box.hpp"

extern "C" int LLVMFuzzerTestOneInput(const std::uint8_t* data, std::size_t size) {
    std::shared_ptr<const Program> program;
    try {
        program = std::make_shared<Program>(check(read_module({data, data + size})));
    } catch (const Malformed&) {
        return 0;
    } catch (const Invalid&) {
        return 0;
    }
    // It has passed the check, so from here on only NotLinked and Trap may happen. All else is a bug, and stops the fuzzer.
    const Limits limits{.pages = 16, .table = 1000, .stack = 10'000, .depth = 100, .fuel = 20'000};
    for (const Box::Way way : {Box::Way::careful, Box::Way::fast}) {
        try {
            Box box(program, Offer{}, limits, way);
            for (const Export& exported : program->module().exports) {
                if (exported.kind != Kind::function) continue;
                const std::vector<Value> values(program->signature(exported.index).takes.size(), 1);
                try {
                    box.call(exported.name, values);
                } catch (const Trap&) {
                }
            }
        } catch (const NotLinked&) {
        } catch (const Trap&) {                              // in the start function
        }
    }
    return 0;
}
```
:::

:::solution .github/workflows/ci.yml
```yaml
name: CI
on:
  push:
  pull_request:

permissions:
  contents: read

jobs:
  test:
    runs-on: ubuntu-24.04
    strategy:
      matrix:
        include:
          - { cxx: g++-14, flags: '', sanitize: '' }
          - { cxx: g++-14, flags: '', sanitize: 'address,undefined' }
          - { cxx: clang++-18, flags: '-stdlib=libc++', sanitize: '' }
    env: { CXX: '${{ matrix.cxx }}', CXXFLAGS: '${{ matrix.flags }}' }
    steps:
      - uses: actions/checkout@v7
      - run: sudo apt-get update && sudo apt-get install -y g++-14 clang-18 lld-18 libc++-18-dev libc++abi-18-dev wabt
      - run: git clone --depth 1 --branch wg-1.0 https://github.com/WebAssembly/spec /tmp/spec
      - run: python3 tools/spec.py /tmp/spec/test/core build/spec
      - run: cmake -B build -DSTRICT=ON -DSANITIZE=${{ matrix.sanitize }} -DSPEC=$PWD/build/spec
      - run: cmake --build build -j4
      - run: ctest --test-dir build --output-on-failure
      - run: build/test_both write build/programs 1000 && node tools/compare.mjs build/programs

  fuzz:
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@v7
      - run: sudo apt-get update && sudo apt-get install -y clang-19 libclang-rt-19-dev g++-14
      - run: cmake -B build -DFUZZ=ON -DSANITIZE=address,undefined
        env: { CXX: clang++-19 }
      - run: cmake --build build -j4 --target fuzz_box test_both
      - run: build/test_both write build/programs 200
      - run: mkdir build/new && build/fuzz_box -max_total_time=60 -max_len=4096 build/new build/programs
```
:::

## Self-check

> [!CHECK]
> - Why can two correct runtimes give different results?
> - Which bugs can the comparison of the slow and the fast way never find?
> - Why does the fuzzer not catch every exception?
> - Why does the shop check the answer of a program that can't break out?

## Checkpoint

Level 3 is done. You've built something that you'd normally download: an engine that follows a specification, runs what other compilers make, and holds up against people who want out. You also know why you believe that, and what you haven't tested.

There's one kind of mistake that none of these tools finds for sure. It appears once in a million runs, disappears when you look, and needs two threads. Level 4 is about that.
