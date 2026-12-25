---
title: "F3.3: A computer in software"
group: "Level 3: Engine (cinderbox)"
summary: Run programs - an interpreter with its own stack and its own memory, arithmetic exactly as the specification wants it, one check that keeps everything inside, and 18,000 official tests.
decks: [cpp]
tags: [cpp, webassembly, interpreters, secure-coding]
---
## What you'll build

Today the box opens for business:

```text
$ cinderbox run numbers.wasm fib 20
6765
$ cinderbox run numbers.wasm gcd 1071 462
21
$ cinderbox run numbers.wasm divide 1 0
stopped: division by zero
```

The last line is a **trap**: the program did something that it can't go on from. Only the program stops. Ours prints a message and lives.

At the end of this lesson, your computer in software passes 18,644 tests that the makers of WebAssembly wrote.

## What you'll learn

- An interpreter that doesn't call itself
- Arithmetic without undefined behavior
- The one check that holds the whole box together
- To use somebody else's tests

## Break it: a sum with 32 bits

A program in the box has one piece of memory, and its addresses begin at 0. A load gets an address from the stack, and an offset that's written in the instruction. The place is the sum of both. Here is a check of that sum:

```cpp
// wrap.cpp - checks every place, but with 32 bits
#include <cstdint>
#include <cstring>
#include <print>
#include <vector>

std::vector<std::uint8_t> memory(65'536);

std::uint32_t load(std::uint32_t base, std::uint32_t offset) {
    if (base + offset + 4 > memory.size()) {
        std::println(stderr, "load {} + {}: outside", base, offset);
        return 0;
    }
    std::uint32_t value = 0;
    std::memcpy(&value, memory.data() + base + offset, sizeof value);
    std::println(stderr, "load {} + {}: {}", base, offset, value);
    return value;
}

int main() {
    load(8, 0);
    load(65'533, 0);
    load(4'000'000'000, 0);
    load(4'000'000'000, 294'967'296);
}
```

It looks right, and it works for the first three. The fourth asks for 4,000,000,000 + 294,967,296:

```text
$ ./wrap
load 8 + 0: 0
load 65533 + 0: outside
load 4000000000 + 0: outside
Segmentation fault (core dumped)
```

The sum is 2³² exactly. In 32 bits, that's 0. Then 0 + 4 is less than 65,536, and the check says yes. But the pointer in the next line is calculated with 64 bits, and points four gigabytes behind the memory. Here nothing was there, and our program crashed. With a bit of patience, an attacker finds an offset where something **is** there.

`-Wconversion` said nothing, and no sanitizer finds it as long as nobody tries such a number. Address plus offset is a number with 33 bits, so it needs a type with more than 32:

```cpp
// The place is a number of 32 bits plus an offset of 32 bits. Together they need 33, so this calculates with 64.
inline std::uint8_t* cell(std::vector<std::uint8_t>& memory, Value base, std::uint64_t offset, std::size_t size) {
    const std::uint64_t place = std::uint64_t{static_cast<std::uint32_t>(base)} + offset;
    if (place + size > memory.size()) throw Trap("this place is outside of the memory");
    return memory.data() + place;
}
```

Every access to the memory goes through this function. There are 23 instructions that load and store, and none of them calculates a pointer itself. **If one check has to hold everything, there may only be one of it.**

`std::memcpy` in `load` and `store` isn't slow, by the way. The compiler makes one instruction out of it. A `reinterpret_cast` to an `int*` would be undefined behavior if the place isn't divisible by four, and a stranger chooses the place.

## Step 1: numbers

A `Value` is 64 bits, whatever the type is. The check has already made sure that nobody reads a `float` as an `int`, so the interpreter doesn't store types at all.

`compute` has one line for each of the 128 instructions that calculate:

```cpp
case 0x6a: return bits(as<u32>(a) + as<u32>(b));
case 0x6b: return bits(as<u32>(a) - as<u32>(b));
case 0x6c: return bits(as<u32>(a) * as<u32>(b));
case 0x6d: return bits(divide(as<i32>(a), as<i32>(b)));
case 0x6e: return bits(divide(as<u32>(a), as<u32>(b)));
case 0x6f: return bits(rest(as<i32>(a), as<i32>(b)));
case 0x70: return bits(rest(as<u32>(a), as<u32>(b)));
```

In WebAssembly, an `i32` that overflows starts again at the other end. In C++, that's undefined for `int`, but defined for `unsigned`. So everything is calculated without a sign, and only comparisons, divisions and shifts to the right look at it.

Three more places where C++ and WebAssembly don't agree:

- `1 << 33` is undefined in C++. WebAssembly only looks at the lowest five bits, so we write `b & 31`.
- `INT_MIN / -1` is one too large for an `int`. On most computers, the processor raises an error and **your whole program is gone**. For WebAssembly it's a trap, and we have to throw it before it happens.
- `INT_MIN % -1` is 0 in WebAssembly. In C++ it ends like the division, because the processor does both in one instruction.

```cpp
template <typename T>
T divide(T a, T b) {
    if (b == 0) throw Trap("division by zero");
    if constexpr (std::signed_integral<T>) {
        if (a == std::numeric_limits<T>::min() && b == -1) throw Trap("the result of this division is too large");
    }
    return a / b;
}

template <typename T>
T rest(T a, T b) {
    if (b == 0) throw Trap("division by zero");
    if constexpr (std::signed_integral<T>) {
        if (b == -1) return 0;                               // or the processor would divide, and that's too large again
    }
    return a % b;
}
```

And a `float` that doesn't fit into an integer is undefined in C++, too. `whole` in the same file compares first.

## Step 2: a table made by the compiler

`compute` is a template, and the instruction is its parameter. For each number from 0 to 255, the compiler makes a function in which only one line is left. This puts all of them into a table:

```cpp
// A table with one function per instruction. The compiler makes all of them from the one template.
template <std::size_t... Ops>
constexpr std::array<Compute, sizeof...(Ops)> compute_table(std::index_sequence<Ops...>) {
    return {&calc::compute<static_cast<std::uint8_t>(Ops)>...};
}
constexpr auto computes = compute_table(std::make_index_sequence<256>());
```

`Ops...` is the list 0, 1, 2 up to 255, and `&calc::compute<Ops>...` writes down one function for each. No macro, and nothing to forget.

## Step 3: a loop, and no recursion

The obvious interpreter calls itself when the program calls a function. Then a program that calls itself 100,000 times fills **your** stack, and your process dies. So we keep our own list of functions we're in:

```cpp
struct Box::Frame {                  // a function that we're in
    const Function* function = nullptr;
    const Checked* checked = nullptr;
    Reader code;
    std::size_t base = 0;            // its first local variable on the stack. The parameters are the first ones.
    std::size_t labels = 0;          // how many there were before
};
```

A call puts a frame on the list. The end of a function takes it off. The interpreter itself is one loop that never gets deeper:

```cpp
const auto begin = [&](std::uint32_t index) {
    if (index < program_->imported()) {
        call_out(index, top);
        return;
    }
    const Function& next = module.functions[index - program_->imported()];
    const Checked& checked = program_->checked(index - program_->imported());
    // The checker knows how much this function needs at most. So we ask once, and never again while it runs.
    if (depth_ + frames.size() >= limits_.depth) throw Trap("too many calls inside of calls");
    const std::uint32_t locals = count_of(next.locals);
    if (locals + checked.highest + 1 > stack_.size() - top) throw Trap("the stack is full");
    frames.push_back({&next, &checked, Reader(next.code, next.place), top - checked.signature->takes.size(), labels.size()});
    std::fill_n(stack_.begin() + static_cast<std::ptrdiff_t>(top), locals, 0);
    top += locals;
    labels.push_back({&checked.blocks.front(), false, top});
};
```

Look at the two lines with `throw`. How deep may calls go, and is there room for all values that this function will ever have on the stack? `highest` comes from the check in F3.2. That's why no `push` in the whole loop has to ask.

The parameters of a call are already on the stack, because the caller has put them there. They become the first local variables of the new function without being moved. And its result goes to the same place.

## Step 4: jumps

A jump goes to the end of a block, or to the start of a loop. Where that is, the checker saw when it went past. It now writes it down, for every block:

```cpp
struct Block {                       // where a block, a loop or an if goes on. All places count from the start of the code.
    std::size_t begin = 0;           // behind the instruction
    std::size_t other = 0;           // behind the `else`, or 0
    std::size_t end = 0;             // behind the `end`
    std::uint32_t gives = 0;         // values
};
```

`jump` then does three things: it leaves all inner blocks, moves the result down to where the block began, and goes on reading at the new place.

There's one more list that can grow, the open blocks. A function with 100,000 blocks inside of each other that calls itself 10,000 times would need a billion entries, about 24 GB, and each limit on its own would be fine with that. It's the seven bytes from F3.1 again. So this list has a limit, too:

```cpp
const auto enter_block = [&](const Block* block, bool loop) {
    // Blocks inside of blocks inside of calls: a small file can ask for a lot of these
    if (labels.size() >= limits_.stack) throw Trap("too many blocks inside of blocks");
    labels.push_back({block, loop, top});
};
```

## Step 5: put the box together

`Box` holds everything that belongs to one running program: its memory, its table of functions, its globals and its stack. Its constructor only takes a `Program`, and it checks all places for data **before** it writes the first byte:

```cpp
// First check all places, and only then write. A program that doesn't fit leaves nothing behind.
for (const Elements& elements : module.elements) {
    if (as<std::uint32_t>(value_of(elements.place)) + std::uint64_t{elements.functions.size()} > table_.size()) throw NotLinked("the elements don't fit into the table");
}
for (const Data& data : module.data) {
    if (as<std::uint32_t>(value_of(data.place)) + std::uint64_t{data.bytes.size()} > memory_.size()) throw NotLinked("the data doesn't fit into the memory");
}
```

`Limits` is a parameter as well. How much memory a program gets isn't its own decision. A program that asks for more with `memory.grow` gets -1, as the specification says, and has to live with it.

## Step 6: 18,000 tests by somebody else

The makers of WebAssembly have written down what every runtime has to do, as tests. Your own tests only find what you've thought of. These come from people who think of `-0`, of numbers that aren't numbers, and of loops without a body.

`tools/spec.py` turns them into lines that a small test program can read:

```bash
git clone --depth 1 --branch wg-1.0 https://github.com/WebAssembly/spec
python3 tools/spec.py spec/test/core build/spec
cmake -B build -DSPEC=$PWD/build/spec
cmake --build build && build/test_spec build/spec/all.txt
```

```text
$ build/test_spec build/spec/all.txt
18644 passed, 0 failed, 186 left out
all tests passed
```

**Left out** is honest, and it's a number that you should always print. These 186 are about programs that share a memory or a table with another program, which our box doesn't offer. And 430 tests are about the text form, which we never read. If a test is skipped quietly, everybody believes it has passed.

When you type this lesson, you'll get some failures at first. That's normal, and the names of the files tell you where to look. Start with `i32.wast`.

```text
$ ctest --test-dir build
1/4 Test #1: test_module ......................   Passed    0.20 sec
2/4 Test #2: test_check .......................   Passed    1.02 sec
3/4 Test #3: test_box .........................   Passed    0.85 sec
4/4 Test #4: test_spec ........................   Passed    2.29 sec
100% tests passed, 0 tests failed out of 4
```

## Practice

**1.** Take a number. If it's even, halve it. If it's odd, multiply it by 3 and add 1. How many steps does it take to get to 1? Write it in the text form, and run it for 27.

:::hint
Two things around each other: `block $done` to get out, and in it `loop $again` to go on. `br_if $done` leaves, and `br $again` at the end starts again. You can copy the shape of `gcd`.
:::

:::solution
```wat
(module
  (func (export "steps") (param $n i64) (result i32)
    (local $steps i32)
    (block $done
      (loop $again
        (br_if $done (i64.le_u (local.get $n) (i64.const 1)))
        (if (i64.eqz (i64.and (local.get $n) (i64.const 1)))
          (then (local.set $n (i64.shr_u (local.get $n) (i64.const 1))))
          (else (local.set $n (i64.add (i64.mul (local.get $n) (i64.const 3)) (i64.const 1)))))
        (local.set $steps (i32.add (local.get $steps) (i32.const 1)))
        (br $again)))
    (local.get $steps)))
```

```text
$ cinderbox run collatz.wasm steps 27
111
```
:::

**2.** `run` for `INT_MIN / -1` prints a message. What would happen if `divide` didn't check for it?

:::answer
In C++ it's undefined. On a PC, the processor raises an error, the system ends the process with `SIGFPE`, and all other boxes in this process end with it. On a Mac with an M processor, the result is simply `INT_MIN`, and nothing happens. So the tests pass on the Mac, and the server falls over. The official tests contain this case.
:::

**3.** Why does the constructor of `Box` check all places before it writes any data?

:::answer
If the third piece of data doesn't fit, the first two would already be in the memory. In our box that's harmless, since the constructor throws and the box is gone. As soon as programs can share a memory, a program that fails to start would have changed the memory of another one. First check everything, and then change something: that's worth a habit.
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

add_library(box STATIC box/reader.cpp box/module.cpp box/check.cpp box/box.cpp box/careful.cpp)
target_include_directories(box PUBLIC ${CMAKE_SOURCE_DIR})
target_link_libraries(box PUBLIC flags)

add_executable(cinderbox app/main.cpp)
target_link_libraries(cinderbox PRIVATE box)

enable_testing()
function(add_box_test name)
  add_executable(${name} tests/${name}.cpp)
  target_link_libraries(${name} PRIVATE box)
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
```
:::

:::solution box/box.hpp and box/box.cpp
```cpp
// box.hpp - a program that runs, and can't get out
#ifndef BOX_BOX_HPP
#define BOX_BOX_HPP

#include <cstddef>
#include <cstdint>
#include <functional>
#include <map>
#include <memory>
#include <optional>
#include <span>
#include <stdexcept>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

#include "box/calc.hpp"
#include "box/check.hpp"

// The program needs something that it doesn't get.
struct NotLinked : std::runtime_error {
    using std::runtime_error::runtime_error;
};

struct Limits {
    std::uint32_t pages = 1024;                              // of memory, 64 KB each
    std::uint32_t table = 100'000;                           // entries
    std::size_t stack = 1'000'000;                           // values
    std::size_t depth = 10'000;                              // calls inside of calls
};

class Box;

// What the world outside offers to the program
struct Offer {
    struct Function {
        Signature signature;
        std::function<std::optional<Value>(Box&, std::span<const Value>)> run;
    };
    std::map<std::pair<std::string, std::string>, Function> functions;
    std::map<std::pair<std::string, std::string>, std::pair<Type, Value>> globals;             // they never change
};

class Box {
public:
    // Throws NotLinked or Trap. Runs the program's start function, if it has one.
    Box(std::shared_ptr<const Program> program, const Offer& offer, Limits limits = {});
    Box(const Box&) = delete;
    Box& operator=(const Box&) = delete;

    const Signature* find(std::string_view function) const;                      // nullptr if nothing with this name is exported
    std::optional<Value> call(std::string_view function, std::span<const Value> values);       // throws Trap
    std::pair<Type, Value> global(std::string_view name) const;

    // For functions from outside. Throws Trap if the place isn't in the memory: the program chose it.
    std::span<std::uint8_t> memory(std::uint32_t place, std::uint32_t size);

private:
    struct Frame;

    std::optional<Value> enter(std::uint32_t function, std::span<const Value> values);
    void run(std::uint32_t function);
    void call_out(std::uint32_t function, std::size_t& top);
    std::uint32_t target(std::uint32_t signature, std::uint32_t entry) const;
    std::uint32_t grow(std::uint32_t pages);
    void copy(std::uint32_t to, std::uint32_t from, std::uint32_t size);
    void fill(std::uint32_t to, std::uint8_t byte, std::uint32_t size);
    Value value_of(const Start& start) const;

    std::shared_ptr<const Program> program_;
    std::vector<Offer::Function> outside_;                   // the imported functions, in order
    Limits limits_;
    std::vector<std::uint8_t> memory_;
    std::uint32_t most_pages_ = 0;
    std::vector<std::int64_t> table_;                        // numbers of functions, or -1
    std::vector<Value> globals_;
    std::vector<Value> stack_;                               // never moves
    std::size_t top_ = 0;                                    // where the free part begins, for calls from outside
    std::size_t depth_ = 0;
};

#endif
```

```cpp
// box.cpp - everything except the instructions themselves
#include "box/box.hpp"

#include <algorithm>
#include <format>
#include <limits>

namespace {

constexpr std::uint32_t page = 65'536;

}  // namespace

Box::Box(std::shared_ptr<const Program> program, const Offer& offer, Limits limits)
    : program_(std::move(program)), limits_(limits), stack_(limits.stack) {
    const Module& module = program_->module();
    for (const Import& import : module.imports) {
        const std::pair name(import.from, import.name);
        const std::string message = std::format("the program wants {} from {}", import.name, import.from);
        if (import.kind == Kind::function) {
            const auto it = offer.functions.find(name);
            if (it == offer.functions.end()) throw NotLinked(message + ", and we don't have that");
            if (it->second.signature != module.signatures[import.signature]) throw NotLinked(message + ", but in another form");
            outside_.push_back(it->second);
        } else if (import.kind == Kind::global) {
            const auto it = offer.globals.find(name);
            if (it == offer.globals.end()) throw NotLinked(message + ", and we don't have that");
            if (it->second.first != import.global.type || import.global.changes) throw NotLinked(message + ", but in another form");
            globals_.push_back(it->second.second);
        } else {
            throw NotLinked(message + ", and memories and tables always belong to one program here");
        }
    }
    for (const Global& global : module.globals) globals_.push_back(value_of(global.start));
    if (!module.memories.empty()) {
        const Range& range = module.memories.front();
        most_pages_ = std::min(range.most.value_or(65'536), limits.pages);
        if (range.least > most_pages_) throw NotLinked(std::format("the program wants {} pages of memory, and gets at most {}", range.least, limits.pages));
        memory_.resize(std::size_t{range.least} * page);
    }
    if (!module.tables.empty()) {
        if (module.tables.front().least > limits.table) throw NotLinked("the program wants a table that's too large");
        table_.assign(module.tables.front().least, -1);
    }

    // First check all places, and only then write. A program that doesn't fit leaves nothing behind.
    for (const Elements& elements : module.elements) {
        if (as<std::uint32_t>(value_of(elements.place)) + std::uint64_t{elements.functions.size()} > table_.size()) throw NotLinked("the elements don't fit into the table");
    }
    for (const Data& data : module.data) {
        if (as<std::uint32_t>(value_of(data.place)) + std::uint64_t{data.bytes.size()} > memory_.size()) throw NotLinked("the data doesn't fit into the memory");
    }
    for (const Elements& elements : module.elements) std::ranges::copy(elements.functions, table_.begin() + as<std::uint32_t>(value_of(elements.place)));
    for (const Data& data : module.data) std::ranges::copy(data.bytes, memory_.begin() + as<std::uint32_t>(value_of(data.place)));
    if (module.start) enter(*module.start, {});
}

Value Box::value_of(const Start& start) const { return start.instruction == 0x23 ? globals_[start.value] : start.value; }

const Signature* Box::find(std::string_view function) const {
    for (const Export& exported : program_->module().exports) {
        if (exported.kind == Kind::function && exported.name == function) return &program_->signature(exported.index);
    }
    return nullptr;
}

std::optional<Value> Box::call(std::string_view function, std::span<const Value> values) {
    for (const Export& exported : program_->module().exports) {
        if (exported.kind == Kind::function && exported.name == function) return enter(exported.index, values);
    }
    throw std::invalid_argument(std::format("the program has no function {}", function));
}

std::pair<Type, Value> Box::global(std::string_view name) const {
    for (const Export& exported : program_->module().exports) {
        if (exported.kind != Kind::global || exported.name != name) continue;
        const Module& module = program_->module();
        std::uint32_t index = exported.index;
        for (const Import& import : module.imports) {
            if (import.kind == Kind::global && index-- == 0) return {import.global.type, globals_[exported.index]};
        }
        return {module.globals[index].type.type, globals_[exported.index]};
    }
    throw std::invalid_argument(std::format("the program has no global {}", name));
}

std::optional<Value> Box::enter(std::uint32_t function, std::span<const Value> values) {
    const Signature& signature = program_->signature(function);
    if (values.size() != signature.takes.size()) throw std::invalid_argument("the function takes another number of values");
    // A call from outside can happen while another one is running. Whatever happens in this one, the other finds its place again.
    struct Place {
        Box& box;
        std::size_t top = box.top_;
        std::size_t depth = box.depth_;
        ~Place() {
            box.top_ = top;
            box.depth_ = depth;
        }
    } const place{*this};
    if (values.size() + 1 > stack_.size() - top_) throw Trap("the stack is full");
    std::ranges::copy(values, stack_.begin() + static_cast<std::ptrdiff_t>(top_));
    std::size_t top = top_ + values.size();
    if (function < program_->imported()) call_out(function, top);
    else run(function);
    if (signature.gives.empty()) return std::nullopt;
    return stack_[place.top];
}

// Calls a function from outside. Its values are at the end of the stack, and the result takes their place.
void Box::call_out(std::uint32_t function, std::size_t& top) {
    const Offer::Function& outside = outside_[function];
    const std::size_t count = outside.signature.takes.size();
    const std::size_t before = std::exchange(top_, top);     // should it call back into the box, that begins behind our values
    const std::optional<Value> result = outside.run(*this, std::span(stack_).subspan(top - count, count));
    top_ = before;
    top -= count;
    if (result.has_value() != !outside.signature.gives.empty()) throw std::logic_error("a function from outside broke its promise");
    if (result) stack_.at(top++) = *result;
}

std::uint32_t Box::target(std::uint32_t signature, std::uint32_t entry) const {
    if (entry >= table_.size()) throw Trap("there is no such entry in the table");
    if (table_[entry] < 0) throw Trap("this entry in the table is empty");
    const auto function = static_cast<std::uint32_t>(table_[entry]);
    if (program_->signature(function) != program_->module().signatures[signature]) throw Trap("this function has another signature");
    return function;
}

std::uint32_t Box::grow(std::uint32_t pages) {
    const auto before = static_cast<std::uint32_t>(memory_.size() / page);
    if (pages > most_pages_ - before) return std::numeric_limits<std::uint32_t>::max();        // the program hears "no"
    memory_.resize((std::size_t{before} + pages) * page);
    return before;
}

std::span<std::uint8_t> Box::memory(std::uint32_t place, std::uint32_t size) {
    if (place > memory_.size() || size > memory_.size() - place) throw Trap("this place is outside of the memory");
    return std::span(memory_).subspan(place, size);
}

void Box::copy(std::uint32_t to, std::uint32_t from, std::uint32_t size) {
    const auto source = memory(from, size);
    const auto target = memory(to, size);
    if (to <= from) std::ranges::copy(source, target.begin());
    else std::ranges::copy_backward(source, target.end());   // they may overlap
}

void Box::fill(std::uint32_t to, std::uint8_t byte, std::uint32_t size) { std::ranges::fill(memory(to, size), byte); }
```
:::

:::solution box/calc.hpp
```cpp
// calc.hpp - the instructions that only calculate, exactly as the specification wants them
#ifndef BOX_CALC_HPP
#define BOX_CALC_HPP

#include <bit>
#include <cmath>
#include <concepts>
#include <cstdint>
#include <limits>
#include <stdexcept>

// The program did something that it can't go on from. Only the box stops, and not the program around it.
struct Trap : std::runtime_error {
    using std::runtime_error::runtime_error;
};

using Value = std::uint64_t;                                 // the bits of a value of any type. Smaller ones have zeros on top.

static_assert(std::numeric_limits<float>::is_iec559 && std::numeric_limits<double>::is_iec559);

template <typename T>
constexpr T as(Value value) {
    if constexpr (std::same_as<T, float>) return std::bit_cast<float>(static_cast<std::uint32_t>(value));
    else if constexpr (std::same_as<T, double>) return std::bit_cast<double>(value);
    else return static_cast<T>(value);
}

template <typename T>
constexpr Value bits(T value) {
    if constexpr (std::same_as<T, float>) return std::bit_cast<std::uint32_t>(value);
    else if constexpr (std::same_as<T, double>) return std::bit_cast<std::uint64_t>(value);
    else if constexpr (sizeof(T) == 8) return static_cast<Value>(value);
    else return static_cast<std::uint32_t>(value);
}

namespace calc {

using i32 = std::int32_t;
using i64 = std::int64_t;
using u32 = std::uint32_t;
using u64 = std::uint64_t;

template <typename T>
T divide(T a, T b) {
    if (b == 0) throw Trap("division by zero");
    if constexpr (std::signed_integral<T>) {
        if (a == std::numeric_limits<T>::min() && b == -1) throw Trap("the result of this division is too large");
    }
    return a / b;
}

template <typename T>
T rest(T a, T b) {
    if (b == 0) throw Trap("division by zero");
    if constexpr (std::signed_integral<T>) {
        if (b == -1) return 0;                               // or the processor would divide, and that's too large again
    }
    return a % b;
}

template <typename T>
T smaller(T a, T b) {
    if (std::isnan(a) || std::isnan(b)) return a + b;        // not a number, whichever of the two it was
    if (a == b) return std::signbit(a) ? a : b;              // -0 is smaller than 0
    return a < b ? a : b;
}

template <typename T>
T larger(T a, T b) {
    if (std::isnan(a) || std::isnan(b)) return a + b;
    if (a == b) return std::signbit(a) ? b : a;
    return a > b ? a : b;
}

// A number with a fraction becomes a whole one. Every float fits into a double without a change.
template <typename T, bool Saturate>
T whole(double value) {
    constexpr double low = std::signed_integral<T> ? -static_cast<double>(u64{1} << (sizeof(T) * 8 - 1)) : 0.0;
    constexpr double high = std::signed_integral<T> ? -low : (sizeof(T) == 8 ? 18446744073709551616.0 : 4294967296.0);
    const double cut = std::trunc(value);
    if (cut >= low && cut < high) return static_cast<T>(cut);
    if constexpr (Saturate) {
        if (std::isnan(value)) return 0;
        return value < 0 ? std::numeric_limits<T>::min() : std::numeric_limits<T>::max();
    }
    throw Trap(std::isnan(value) ? "this isn't a number" : "this number is too large for an integer");
}

template <typename T, typename F>
T rounded(T value, F round) {
    return std::isnan(value) ? value + value : round(value);
}

// Op is known when this is compiled, so only one line of it is left in the end.
template <std::uint8_t Op>
Value compute([[maybe_unused]] Value a, [[maybe_unused]] Value b) {
    constexpr Value sign32 = 0x8000'0000;
    constexpr Value sign64 = 0x8000'0000'0000'0000;
    switch (Op) {
        // i32 and i64: comparisons
        case 0x45: return as<u32>(a) == 0;
        case 0x46: return as<u32>(a) == as<u32>(b);
        case 0x47: return as<u32>(a) != as<u32>(b);
        case 0x48: return as<i32>(a) < as<i32>(b);
        case 0x49: return as<u32>(a) < as<u32>(b);
        case 0x4a: return as<i32>(a) > as<i32>(b);
        case 0x4b: return as<u32>(a) > as<u32>(b);
        case 0x4c: return as<i32>(a) <= as<i32>(b);
        case 0x4d: return as<u32>(a) <= as<u32>(b);
        case 0x4e: return as<i32>(a) >= as<i32>(b);
        case 0x4f: return as<u32>(a) >= as<u32>(b);
        case 0x50: return a == 0;
        case 0x51: return a == b;
        case 0x52: return a != b;
        case 0x53: return as<i64>(a) < as<i64>(b);
        case 0x54: return a < b;
        case 0x55: return as<i64>(a) > as<i64>(b);
        case 0x56: return a > b;
        case 0x57: return as<i64>(a) <= as<i64>(b);
        case 0x58: return a <= b;
        case 0x59: return as<i64>(a) >= as<i64>(b);
        case 0x5a: return a >= b;
        // f32 and f64: comparisons
        case 0x5b: return as<float>(a) == as<float>(b);
        case 0x5c: return as<float>(a) != as<float>(b);
        case 0x5d: return as<float>(a) < as<float>(b);
        case 0x5e: return as<float>(a) > as<float>(b);
        case 0x5f: return as<float>(a) <= as<float>(b);
        case 0x60: return as<float>(a) >= as<float>(b);
        case 0x61: return as<double>(a) == as<double>(b);
        case 0x62: return as<double>(a) != as<double>(b);
        case 0x63: return as<double>(a) < as<double>(b);
        case 0x64: return as<double>(a) > as<double>(b);
        case 0x65: return as<double>(a) <= as<double>(b);
        case 0x66: return as<double>(a) >= as<double>(b);
        // i32: arithmetic. Without a sign, because there an overflow is defined.
        case 0x67: return bits(std::countl_zero(as<u32>(a)));
        case 0x68: return bits(std::countr_zero(as<u32>(a)));
        case 0x69: return bits(std::popcount(as<u32>(a)));
        case 0x6a: return bits(as<u32>(a) + as<u32>(b));
        case 0x6b: return bits(as<u32>(a) - as<u32>(b));
        case 0x6c: return bits(as<u32>(a) * as<u32>(b));
        case 0x6d: return bits(divide(as<i32>(a), as<i32>(b)));
        case 0x6e: return bits(divide(as<u32>(a), as<u32>(b)));
        case 0x6f: return bits(rest(as<i32>(a), as<i32>(b)));
        case 0x70: return bits(rest(as<u32>(a), as<u32>(b)));
        case 0x71: return a & b;
        case 0x72: return a | b;
        case 0x73: return a ^ b;
        case 0x74: return bits(as<u32>(a) << (b & 31));
        case 0x75: return bits(as<i32>(a) >> (b & 31));
        case 0x76: return bits(as<u32>(a) >> (b & 31));
        case 0x77: return bits(std::rotl(as<u32>(a), static_cast<int>(b & 31)));
        case 0x78: return bits(std::rotr(as<u32>(a), static_cast<int>(b & 31)));
        // i64: arithmetic
        case 0x79: return bits(std::countl_zero(a));
        case 0x7a: return bits(std::countr_zero(a));
        case 0x7b: return bits(std::popcount(a));
        case 0x7c: return a + b;
        case 0x7d: return a - b;
        case 0x7e: return a * b;
        case 0x7f: return bits(divide(as<i64>(a), as<i64>(b)));
        case 0x80: return divide(a, b);
        case 0x81: return bits(rest(as<i64>(a), as<i64>(b)));
        case 0x82: return rest(a, b);
        case 0x83: return a & b;
        case 0x84: return a | b;
        case 0x85: return a ^ b;
        case 0x86: return a << (b & 63);
        case 0x87: return bits(as<i64>(a) >> (b & 63));
        case 0x88: return a >> (b & 63);
        case 0x89: return std::rotl(a, static_cast<int>(b & 63));
        case 0x8a: return std::rotr(a, static_cast<int>(b & 63));
        // f32: arithmetic. The first two and copysign only touch the sign, also of something that isn't a number.
        case 0x8b: return a & ~sign32;
        case 0x8c: return a ^ sign32;
        case 0x8d: return bits(rounded(as<float>(a), [](float x) { return std::ceil(x); }));
        case 0x8e: return bits(rounded(as<float>(a), [](float x) { return std::floor(x); }));
        case 0x8f: return bits(rounded(as<float>(a), [](float x) { return std::trunc(x); }));
        case 0x90: return bits(rounded(as<float>(a), [](float x) { return std::nearbyint(x); }));
        case 0x91: return bits(std::sqrt(as<float>(a)));
        case 0x92: return bits(as<float>(a) + as<float>(b));
        case 0x93: return bits(as<float>(a) - as<float>(b));
        case 0x94: return bits(as<float>(a) * as<float>(b));
        case 0x95: return bits(as<float>(a) / as<float>(b));
        case 0x96: return bits(smaller(as<float>(a), as<float>(b)));
        case 0x97: return bits(larger(as<float>(a), as<float>(b)));
        case 0x98: return (a & ~sign32) | (b & sign32);
        // f64: arithmetic
        case 0x99: return a & ~sign64;
        case 0x9a: return a ^ sign64;
        case 0x9b: return bits(rounded(as<double>(a), [](double x) { return std::ceil(x); }));
        case 0x9c: return bits(rounded(as<double>(a), [](double x) { return std::floor(x); }));
        case 0x9d: return bits(rounded(as<double>(a), [](double x) { return std::trunc(x); }));
        case 0x9e: return bits(rounded(as<double>(a), [](double x) { return std::nearbyint(x); }));
        case 0x9f: return bits(std::sqrt(as<double>(a)));
        case 0xa0: return bits(as<double>(a) + as<double>(b));
        case 0xa1: return bits(as<double>(a) - as<double>(b));
        case 0xa2: return bits(as<double>(a) * as<double>(b));
        case 0xa3: return bits(as<double>(a) / as<double>(b));
        case 0xa4: return bits(smaller(as<double>(a), as<double>(b)));
        case 0xa5: return bits(larger(as<double>(a), as<double>(b)));
        case 0xa6: return (a & ~sign64) | (b & sign64);
        // From one type to another
        case 0xa7: return as<u32>(a);
        case 0xa8: return bits(whole<i32, false>(as<float>(a)));
        case 0xa9: return bits(whole<u32, false>(as<float>(a)));
        case 0xaa: return bits(whole<i32, false>(as<double>(a)));
        case 0xab: return bits(whole<u32, false>(as<double>(a)));
        case 0xac: return bits(i64{as<i32>(a)});
        case 0xad: return as<u32>(a);
        case 0xae: return bits(whole<i64, false>(as<float>(a)));
        case 0xaf: return bits(whole<u64, false>(as<float>(a)));
        case 0xb0: return bits(whole<i64, false>(as<double>(a)));
        case 0xb1: return bits(whole<u64, false>(as<double>(a)));
        case 0xb2: return bits(static_cast<float>(as<i32>(a)));
        case 0xb3: return bits(static_cast<float>(as<u32>(a)));
        case 0xb4: return bits(static_cast<float>(as<i64>(a)));
        case 0xb5: return bits(static_cast<float>(a));
        case 0xb6: return bits(static_cast<float>(as<double>(a)));
        case 0xb7: return bits(static_cast<double>(as<i32>(a)));
        case 0xb8: return bits(static_cast<double>(as<u32>(a)));
        case 0xb9: return bits(static_cast<double>(as<i64>(a)));
        case 0xba: return bits(static_cast<double>(a));
        case 0xbb: return bits(static_cast<double>(as<float>(a)));
        case 0xbc: case 0xbd: case 0xbe: case 0xbf: return a;        // the same bits with another name
        case 0xc0: return bits(i32{as<std::int8_t>(a)});
        case 0xc1: return bits(i32{as<std::int16_t>(a)});
        case 0xc2: return bits(i64{as<std::int8_t>(a)});
        case 0xc3: return bits(i64{as<std::int16_t>(a)});
        case 0xc4: return bits(i64{as<i32>(a)});
        default: return 0;
    }
}

// The eight instructions 0xfc 0 to 7: like 0xa8 and so on, but they give the nearest possible number and never trap
inline Value saturate(std::uint32_t which, Value a) {
    const double value = which % 4 < 2 ? as<float>(a) : as<double>(a);
    if (which < 4) return which % 2 == 0 ? bits(whole<i32, true>(value)) : bits(whole<u32, true>(value));
    return which % 2 == 0 ? bits(whole<i64, true>(value)) : bits(whole<u64, true>(value));
}

}  // namespace calc

#endif
```
:::

:::solution box/careful.cpp
```cpp
// careful.cpp - runs the instructions one by one, as they are in the file
#include <algorithm>
#include <array>
#include <utility>

#include "box/box.hpp"
#include "box/cell.hpp"
#include "box/ops.hpp"

namespace {

using Compute = Value (*)(Value, Value);

// A table with one function per instruction. The compiler makes all of them from the one template.
template <std::size_t... Ops>
constexpr std::array<Compute, sizeof...(Ops)> compute_table(std::index_sequence<Ops...>) {
    return {&calc::compute<static_cast<std::uint8_t>(Ops)>...};
}
constexpr auto computes = compute_table(std::make_index_sequence<256>());

struct Label {                       // a block that we're in
    const Block* block = nullptr;
    bool loop = false;
    std::size_t height = 0;          // of the stack when it began
};

}  // namespace

struct Box::Frame {                  // a function that we're in
    const Function* function = nullptr;
    const Checked* checked = nullptr;
    Reader code;
    std::size_t base = 0;            // its first local variable on the stack. The parameters are the first ones.
    std::size_t labels = 0;          // how many there were before
};

// The parameters are on the stack already, from top_ on. That's also where the result goes.
void Box::run(std::uint32_t function) {
    const Module& module = program_->module();
    std::vector<Frame> frames;
    std::vector<Label> labels;
    std::size_t top = top_ + program_->signature(function).takes.size();

    const auto begin = [&](std::uint32_t index) {
        if (index < program_->imported()) {
            call_out(index, top);
            return;
        }
        const Function& next = module.functions[index - program_->imported()];
        const Checked& checked = program_->checked(index - program_->imported());
        // The checker knows how much this function needs at most. So we ask once, and never again while it runs.
        if (depth_ + frames.size() >= limits_.depth) throw Trap("too many calls inside of calls");
        const std::uint32_t locals = count_of(next.locals);
        if (locals + checked.highest + 1 > stack_.size() - top) throw Trap("the stack is full");
        frames.push_back({&next, &checked, Reader(next.code, next.place), top - checked.signature->takes.size(), labels.size()});
        std::fill_n(stack_.begin() + static_cast<std::ptrdiff_t>(top), locals, 0);
        top += locals;
        labels.push_back({&checked.blocks.front(), false, top});
    };
    const auto finish = [&] {                                // the function: its result takes the place of the parameters
        const Frame& frame = frames.back();
        const std::size_t gives = frame.checked->signature->gives.size();
        if (gives == 1) stack_[frame.base] = stack_[top - 1];
        top = frame.base + gives;
        labels.resize(frame.labels);
        frames.pop_back();
    };
    const auto enter_block = [&](const Block* block, bool loop) {
        // Blocks inside of blocks inside of calls: a small file can ask for a lot of these
        if (labels.size() >= limits_.stack) throw Trap("too many blocks inside of blocks");
        labels.push_back({block, loop, top});
    };
    const auto go_to = [&](std::size_t place) {
        const Function& here = *frames.back().function;
        frames.back().code = Reader(here.code, here.place);
        frames.back().code.take(place);
    };
    const auto jump = [&](std::uint32_t depth) {
        labels.resize(labels.size() - depth);                // out of all blocks inside of the target
        const Label label = labels.back();
        const std::size_t keeps = label.loop ? 0 : label.block->gives;
        if (labels.size() - 1 == frames.back().labels) {     // the outermost block is the function itself
            finish();
            return;
        }
        if (keeps == 1) stack_[label.height] = stack_[top - 1];
        top = label.height + keeps;
        if (!label.loop) labels.pop_back();
        go_to(label.loop ? label.block->begin : label.block->end);
    };
    const auto block_here = [&] {                            // the checker has noted all blocks in the order of their places
        const std::vector<Block>& blocks = frames.back().checked->blocks;
        return &*std::ranges::lower_bound(blocks, frames.back().code.at(), {}, &Block::begin);
    };
    const auto push = [&](Value value) { stack_[top++] = value; };
    const auto pop = [&] { return stack_[--top]; };

    depth_++;
    begin(function);
    while (!frames.empty()) {
        Reader& code = frames.back().code;
        const std::uint8_t op = code.byte();
        if (const auto shape = simple(op)) {
            const Value b = shape->count == 2 ? pop() : 0;
            const Value a = pop();
            push(computes[op](a, b));
            continue;
        }
        if (const auto how = access(op)) {
            code.u32();
            const std::uint32_t offset = code.u32();
            if (how->store) {
                const Value value = pop();
                const Value base = pop();
                switch (how->size) {
                    case 1: store<std::uint8_t>(memory_, base, offset, value); break;
                    case 2: store<std::uint16_t>(memory_, base, offset, value); break;
                    case 4: store<std::uint32_t>(memory_, base, offset, value); break;
                    default: store<std::uint64_t>(memory_, base, offset, value); break;
                }
            } else {
                push(load_any(memory_, op, pop(), offset));
            }
            continue;
        }
        switch (op) {
            case 0x00: throw Trap("the program gave up");    // unreachable
            case 0x01: break;                                // nop
            case 0x02:                                       // block
            case 0x03:                                       // loop
                code.byte();
                enter_block(block_here(), op == 0x03);
                break;
            case 0x04: {                                     // if
                code.byte();
                const bool yes = as<std::uint32_t>(pop()) != 0;
                const Block* const block = block_here();
                if (yes || block->other != 0) enter_block(block, false);
                if (!yes) go_to(block->other != 0 ? block->other : block->end);
                break;
            }
            case 0x05: jump(0); break;                       // else, at the end of the first half
            case 0x0b:                                       // end
                if (labels.size() - 1 == frames.back().labels) finish();
                else labels.pop_back();
                break;
            case 0x0c: jump(code.u32()); break;              // br
            case 0x0d: {                                     // br_if
                const std::uint32_t depth = code.u32();
                if (as<std::uint32_t>(pop()) != 0) jump(depth);
                break;
            }
            case 0x0e: {                                     // br_table
                const std::uint32_t count = code.u32();
                const std::uint32_t which = std::min(as<std::uint32_t>(pop()), count);
                for (std::uint32_t i = 0; i < which; i++) code.u32();
                jump(code.u32());
                break;
            }
            case 0x0f: finish(); break;                      // return
            case 0x10: begin(code.u32()); break;             // call
            case 0x11: {                                     // call_indirect
                const std::uint32_t signature = code.u32();
                code.byte();
                begin(target(signature, as<std::uint32_t>(pop())));
                break;
            }
            case 0x1a: pop(); break;                         // drop
            case 0x1b: {                                     // select
                const bool first = as<std::uint32_t>(pop()) != 0;
                const Value b = pop();
                if (!first) stack_[top - 1] = b;
                break;
            }
            case 0x20: push(stack_[frames.back().base + code.u32()]); break;                   // local.get
            case 0x21: {                                     // local.set
                const std::size_t place = frames.back().base + code.u32();
                stack_[place] = pop();
                break;
            }
            case 0x22: stack_[frames.back().base + code.u32()] = stack_[top - 1]; break;       // local.tee
            case 0x23: push(globals_[code.u32()]); break;    // global.get
            case 0x24: globals_[code.u32()] = pop(); break;  // global.set
            case 0x3f: code.byte(); push(memory_.size() / 65'536); break;                      // memory.size
            case 0x40: code.byte(); push(grow(as<std::uint32_t>(pop()))); break;               // memory.grow
            case 0x41: push(bits(code.s32())); break;
            case 0x42: push(bits(code.s64())); break;
            case 0x43: push(code.f32()); break;
            case 0x44: push(code.f64()); break;
            default: {                                       // 0xfc: the checker lets nothing else through
                const std::uint32_t more = code.u32();
                if (more < 8) {
                    push(calc::saturate(more, pop()));
                    break;
                }
                const auto size = as<std::uint32_t>(pop());
                const Value second = pop();
                const auto to = as<std::uint32_t>(pop());
                code.take(more == 10 ? 2 : 1);
                if (more == 10) copy(to, as<std::uint32_t>(second), size);
                else fill(to, as<std::uint8_t>(second), size);
            }
        }
    }
}
```
:::

:::solution box/cell.hpp
```cpp
// cell.hpp - numbers in the memory of a box, lowest byte first
#ifndef BOX_CELL_HPP
#define BOX_CELL_HPP

#include <bit>
#include <cstdint>
#include <cstring>
#include <vector>

#include "box/calc.hpp"

static_assert(std::endian::native == std::endian::little, "a computer that stores numbers the other way round needs a std::byteswap here");

// The place is a number of 32 bits plus an offset of 32 bits. Together they need 33, so this calculates with 64.
inline std::uint8_t* cell(std::vector<std::uint8_t>& memory, Value base, std::uint64_t offset, std::size_t size) {
    const std::uint64_t place = std::uint64_t{static_cast<std::uint32_t>(base)} + offset;
    if (place + size > memory.size()) throw Trap("this place is outside of the memory");
    return memory.data() + place;
}

// Reads a Small and makes a Large of it. If Small has a sign, the Large one gets the same.
template <typename Large, typename Small = Large>
Value load(std::vector<std::uint8_t>& memory, Value base, std::uint64_t offset) {
    Small small;
    std::memcpy(&small, cell(memory, base, offset, sizeof small), sizeof small);
    return bits(static_cast<Large>(small));
}

template <typename Small>
void store(std::vector<std::uint8_t>& memory, Value base, std::uint64_t offset, Value value) {
    const Small small = static_cast<Small>(value);           // the lower bytes
    std::memcpy(cell(memory, base, offset, sizeof small), &small, sizeof small);
}

// The instructions 0x28 to 0x35
inline Value load_any(std::vector<std::uint8_t>& memory, std::uint8_t op, Value base, std::uint64_t offset) {
    using namespace calc;
    switch (op) {
        case 0x28: case 0x2a: return load<u32>(memory, base, offset);
        case 0x29: case 0x2b: return load<u64>(memory, base, offset);
        case 0x2c: return load<i32, std::int8_t>(memory, base, offset);
        case 0x2d: case 0x31: return load<u64, std::uint8_t>(memory, base, offset);
        case 0x2e: return load<i32, std::int16_t>(memory, base, offset);
        case 0x2f: case 0x33: return load<u64, std::uint16_t>(memory, base, offset);
        case 0x30: return load<i64, std::int8_t>(memory, base, offset);
        case 0x32: return load<i64, std::int16_t>(memory, base, offset);
        case 0x34: return load<i64, std::int32_t>(memory, base, offset);
        default: return load<u64, std::uint32_t>(memory, base, offset);          // 0x35
    }
}

#endif
```
:::

:::solution box/check.hpp and box/check.cpp
```cpp
// check.hpp - is it safe to run this program?
#ifndef BOX_CHECK_HPP
#define BOX_CHECK_HPP

#include <cstddef>
#include <cstdint>
#include <stdexcept>
#include <vector>

#include "box/module.hpp"

// It's a WebAssembly module, but it breaks the rules.
struct Invalid : std::runtime_error {
    using std::runtime_error::runtime_error;
};

struct Block {                       // where a block, a loop or an if goes on. All places count from the start of the code.
    std::size_t begin = 0;           // behind the instruction
    std::size_t other = 0;           // behind the `else`, or 0
    std::size_t end = 0;             // behind the `end`
    std::uint32_t gives = 0;         // values
};

struct Checked {                     // what we know about a function after checking it
    const Signature* signature = nullptr;
    std::size_t highest = 0;         // it never has more values on the stack
    std::vector<Block> blocks;       // in the order in which they begin
};

// A module that has passed. There's no other way to get one, so nobody can run a module without checking it.
class Program {
public:
    const Module& module() const { return module_; }
    const Signature& signature(std::uint32_t function) const { return *signatures_[function]; }                  // imported ones come first
    const Checked& checked(std::size_t own_function) const { return checked_[own_function]; }
    std::uint32_t imported() const { return static_cast<std::uint32_t>(signatures_.size() - module_.functions.size()); }     // functions
    std::size_t functions() const { return signatures_.size(); }

private:
    friend Program check(Module module);
    Program() = default;
    Module module_;
    std::vector<const Signature*> signatures_;
    std::vector<Checked> checked_;
};

// Throws Invalid, or Malformed if the code of a function can't be read.
Program check(Module module);

#endif
```

```cpp
// check.cpp - the rules from the appendix "Validation Algorithm" of the specification
#include "box/check.hpp"

#include <algorithm>
#include <format>
#include <optional>
#include <set>
#include <utility>

#include "box/ops.hpp"

namespace {

constexpr std::uint32_t max_pages = 65'536;                  // 4 GB

struct Known {                                               // all that functions may refer to, imported things first
    const Module& module;
    std::vector<const Signature*> functions;
    std::vector<GlobalType> globals;
    std::size_t imported_globals = 0;
    std::vector<Range> tables;
    std::vector<Range> memories;
};

class FunctionChecker {
public:
    FunctionChecker(const Known& known, const Function& function, const Signature& signature)
        : known_(known), signature_(signature), in_(function.code, function.place), locals_(function.locals) {}

    Checked run() {
        Checked result;
        result.signature = &signature_;
        open(0, signature_.gives);
        while (!open_.empty()) one();
        if (!in_.empty()) in_.fail("there's something behind the end of this function");
        result.highest = highest_;
        result.blocks = std::move(blocks_);
        return result;
    }

private:
    using MaybeType = std::optional<Type>;                   // nothing: code that's never reached may use any type

    struct Open {                                            // a block that hasn't ended yet
        std::uint8_t op = 0;
        std::vector<Type> gives;
        std::size_t height = 0;                              // of the stack when it began
        bool unreachable = false;                            // the rest of it is never run
        std::size_t number = 0;                              // in blocks_
    };

    [[noreturn]] void fail(const std::string& what) const { throw Invalid(std::format("byte {}: {}", in_.place(), what)); }

    void push(MaybeType type) {
        stack_.push_back(type);
        highest_ = std::max(highest_, stack_.size());
    }

    MaybeType pop() {
        const Open& block = open_.back();
        if (stack_.size() == block.height) {
            if (block.unreachable) return std::nullopt;
            fail("this instruction needs a value, and there is none");
        }
        const MaybeType type = stack_.back();
        stack_.pop_back();
        return type;
    }

    void pop(Type expected) {
        const MaybeType type = pop();
        if (type && *type != expected) fail(std::format("expected {}, found {}", name_of(expected), name_of(*type)));
    }

    void pop(const std::vector<Type>& types) {
        for (std::size_t i = types.size(); i > 0; i--) {
            // Nothing left, and that's fine here. Without this line, a few bytes can ask for a thousand pops that do nothing.
            if (open_.back().unreachable && stack_.size() == open_.back().height) return;
            pop(types[i - 1]);
        }
    }

    void push(const std::vector<Type>& types) {
        for (const Type type : types) push(type);
    }

    void open(std::uint8_t op, std::vector<Type> gives) {
        blocks_.push_back({in_.at(), 0, 0, static_cast<std::uint32_t>(gives.size())});
        open_.push_back({op, std::move(gives), stack_.size(), false, blocks_.size() - 1});
    }

    Open close() {
        pop(open_.back().gives);
        if (stack_.size() != open_.back().height) fail("this block leaves too many values behind");
        Open block = std::move(open_.back());
        open_.pop_back();
        return block;
    }

    void never_goes_on() {
        stack_.resize(open_.back().height);
        open_.back().unreachable = true;
    }

    // The values that a jump to this block takes along. A jump to a loop goes to its start, which needs none.
    std::vector<Type> target(std::uint32_t depth) const {
        if (depth >= open_.size()) fail("this jump leads out of the function");
        const Open& block = open_[open_.size() - 1 - depth];
        return block.op == 0x03 ? std::vector<Type>{} : block.gives;
    }

    std::vector<Type> block_type() {
        const std::uint8_t byte = in_.byte();
        if (byte == 0x40) return {};
        if (byte < 0x7c || byte > 0x7f) in_.fail("this isn't the type of a block");
        return {static_cast<Type>(byte)};
    }

    void need_memory() const {
        if (known_.memories.empty()) fail("this module has no memory");
    }

    Type local(std::uint32_t index) const {
        if (index < signature_.takes.size()) return signature_.takes[index];
        const auto own = static_cast<std::uint32_t>(index - signature_.takes.size());
        const auto group = std::ranges::upper_bound(locals_, own, {}, &Locals::end);
        if (group == locals_.end()) fail("there is no such local variable");
        return group->type;
    }

    const GlobalType& global(std::uint32_t index) const {
        if (index >= known_.globals.size()) fail("there is no such global");
        return known_.globals[index];
    }

    void one();

    const Known& known_;
    const Signature& signature_;
    Reader in_;
    const std::vector<Locals>& locals_;
    std::vector<MaybeType> stack_;
    std::vector<Open> open_;
    std::size_t highest_ = 0;
    std::vector<Block> blocks_;
};

void FunctionChecker::one() {
    using enum Type;
    const std::uint8_t op = in_.byte();
    if (const auto shape = simple(op)) {
        for (int i = 0; i < shape->count; i++) pop(shape->takes);
        push(shape->gives);
        return;
    }
    if (const auto how = access(op)) {
        need_memory();
        const std::uint32_t alignment = in_.u32();           // only a hint for speed, but it may not promise too much
        in_.u32();                                           // the offset can be anything
        if (alignment > 3 || 1u << alignment > how->size) fail("this alignment is larger than the value");
        if (how->store) pop(how->type);
        pop(i32);
        if (!how->store) push(how->type);
        return;
    }
    switch (op) {
        case 0x00:                                           // unreachable
            never_goes_on();
            break;
        case 0x01: break;                                    // nop
        case 0x02:                                           // block
        case 0x03: open(op, block_type()); break;            // loop
        case 0x04: {                                         // if
            std::vector<Type> gives = block_type();
            pop(i32);
            open(op, std::move(gives));
            break;
        }
        case 0x05: {                                         // else
            if (open_.back().op != 0x04) fail("this else belongs to no if");
            Open block = close();
            blocks_[block.number].other = in_.at();
            block.op = op;
            block.unreachable = false;
            open_.push_back(std::move(block));
            break;
        }
        case 0x0b: {                                         // end
            const Open block = close();
            if (block.op == 0x04 && !block.gives.empty()) fail("an if without else can't give a value");
            blocks_[block.number].end = in_.at();
            push(block.gives);
            break;
        }
        case 0x0c:                                           // br
            pop(target(in_.u32()));
            never_goes_on();
            break;
        case 0x0d: {                                         // br_if
            const std::vector<Type> values = target(in_.u32());
            pop(i32);
            pop(values);
            push(values);
            break;
        }
        case 0x0e: {                                         // br_table
            const std::uint32_t count = in_.count();
            std::vector<std::uint32_t> depths(std::size_t{count} + 1);
            for (std::uint32_t& depth : depths) depth = in_.u32();
            const std::vector<Type> values = target(depths.back());
            for (const std::uint32_t depth : depths) {
                if (target(depth) != values) fail("the ways out of this table don't take the same values");
            }
            pop(i32);
            pop(values);
            never_goes_on();
            break;
        }
        case 0x0f:                                           // return
            pop(signature_.gives);
            never_goes_on();
            break;
        case 0x10: {                                         // call
            const std::uint32_t index = in_.u32();
            if (index >= known_.functions.size()) fail("there is no such function");
            pop(known_.functions[index]->takes);
            push(known_.functions[index]->gives);
            break;
        }
        case 0x11: {                                         // call_indirect
            const std::uint32_t index = in_.u32();
            if (in_.byte() != 0) in_.fail("this byte has to be 0");
            if (known_.tables.empty()) fail("this module has no table");
            if (index >= known_.module.signatures.size()) fail("there is no such signature");
            pop(i32);
            pop(known_.module.signatures[index].takes);
            push(known_.module.signatures[index].gives);
            break;
        }
        case 0x1a: pop(); break;                             // drop
        case 0x1b: {                                         // select
            pop(i32);
            const MaybeType a = pop();
            const MaybeType b = pop();
            if (a && b && *a != *b) fail("select needs two values of the same type");
            push(a ? a : b);
            break;
        }
        case 0x20: push(local(in_.u32())); break;            // local.get
        case 0x21: pop(local(in_.u32())); break;             // local.set
        case 0x22: {                                         // local.tee
            const Type type = local(in_.u32());
            pop(type);
            push(type);
            break;
        }
        case 0x23: push(global(in_.u32()).type); break;      // global.get
        case 0x24: {                                         // global.set
            const GlobalType& type = global(in_.u32());
            if (!type.changes) fail("this global can't be changed");
            pop(type.type);
            break;
        }
        case 0x3f:                                           // memory.size
        case 0x40:                                           // memory.grow
            if (in_.byte() != 0) in_.fail("this byte has to be 0");
            need_memory();
            if (op == 0x40) pop(i32);
            push(i32);
            break;
        case 0x41: in_.s32(); push(i32); break;
        case 0x42: in_.s64(); push(i64); break;
        case 0x43: in_.f32(); push(f32); break;
        case 0x44: in_.f64(); push(f64); break;
        case 0xfc: {                                         // instructions that were added later
            const std::uint32_t more = in_.u32();
            if (more < 8) {                                  // trunc_sat
                pop(more % 4 < 2 ? f32 : f64);
                push(more < 4 ? i32 : i64);
            } else if (more == 10 || more == 11) {           // memory.copy and memory.fill
                if (in_.byte() != 0 || (more == 10 && in_.byte() != 0)) in_.fail("this byte has to be 0");
                need_memory();
                pop({i32, i32, i32});
            } else {
                in_.fail(std::format("unknown instruction 0xfc {}", more));
            }
            break;
        }
        default: in_.fail(std::format("unknown instruction 0x{:02x}", op));
    }
}

void check_range(const Range& range, std::uint32_t limit) {
    if (range.least > limit || range.most.value_or(0) > limit) throw Invalid("a memory can't be larger than 4 GB");
    if (range.most && *range.most < range.least) throw Invalid("a range ends before it begins");
}

void check_start(const Known& known, const Start& start, Type expected) {
    Type type = Type::i32;
    switch (start.instruction) {
        case 0x23:
            if (start.value >= known.imported_globals) throw Invalid("only an imported global can stand here");
            if (known.globals[start.value].changes) throw Invalid("only a global that doesn't change can stand here");
            type = known.globals[start.value].type;
            break;
        case 0x42: type = Type::i64; break;
        case 0x43: type = Type::f32; break;
        case 0x44: type = Type::f64; break;
        default: break;
    }
    if (type != expected) throw Invalid(std::format("expected {}, found {}", name_of(expected), name_of(type)));
}

const Signature* signature_of(const Module& module, std::uint32_t index) {
    if (index >= module.signatures.size()) throw Invalid("there is no such signature");
    return &module.signatures[index];
}

Known collect(const Module& module) {
    Known known{.module = module, .functions = {}, .globals = {}, .tables = module.tables, .memories = module.memories};
    for (const Import& import : module.imports) {
        switch (import.kind) {
            case Kind::function: known.functions.push_back(signature_of(module, import.signature)); break;
            case Kind::table: known.tables.push_back(import.range); break;
            case Kind::memory: known.memories.push_back(import.range); break;
            case Kind::global: known.globals.push_back(import.global); break;
        }
    }
    known.imported_globals = known.globals.size();
    for (const Function& function : module.functions) known.functions.push_back(signature_of(module, function.signature));
    for (const Global& global : module.globals) known.globals.push_back(global.type);
    return known;
}

void check_exports(const Known& known) {
    std::set<std::string> names;
    for (const Export& exported : known.module.exports) {
        std::size_t count = 0;
        switch (exported.kind) {
            case Kind::function: count = known.functions.size(); break;
            case Kind::table: count = known.tables.size(); break;
            case Kind::memory: count = known.memories.size(); break;
            case Kind::global: count = known.globals.size(); break;
        }
        if (exported.index >= count) throw Invalid("something is exported that doesn't exist");
        if (!names.insert(exported.name).second) throw Invalid("two exports have the same name");
    }
}

}  // namespace

Program check(Module module) {
    Program program;
    program.module_ = std::move(module);
    const Module& here = program.module_;                    // from now on, it stays where it is
    for (const Signature& signature : here.signatures) {
        if (signature.gives.size() > 1) throw Invalid("a function can only give one value");
    }
    Known known = collect(here);
    if (known.tables.size() > 1) throw Invalid("there can be only one table");
    if (known.memories.size() > 1) throw Invalid("there can be only one memory");
    for (const Range& range : known.tables) check_range(range, UINT32_MAX);
    for (const Range& range : known.memories) check_range(range, max_pages);
    for (const Global& global : here.globals) check_start(known, global.start, global.type.type);
    for (const Elements& elements : here.elements) {
        if (elements.table >= known.tables.size()) throw Invalid("there is no such table");
        check_start(known, elements.place, Type::i32);
        for (const std::uint32_t function : elements.functions) {
            if (function >= known.functions.size()) throw Invalid("there is no such function");
        }
    }
    for (const Data& data : here.data) {
        if (data.memory >= known.memories.size()) throw Invalid("there is no such memory");
        check_start(known, data.place, Type::i32);
    }
    check_exports(known);
    if (here.start) {
        if (*here.start >= known.functions.size()) throw Invalid("there is no such function");
        if (*known.functions[*here.start] != Signature{}) throw Invalid("the first function can't take or give anything");
    }
    for (const Function& function : here.functions) {
        program.checked_.push_back(FunctionChecker(known, function, here.signatures[function.signature]).run());
    }
    program.signatures_ = std::move(known.functions);
    return program;
}
```
:::

:::solution app/main.cpp
```cpp
// main.cpp - cinderbox, the program
#include <charconv>
#include <cstdio>
#include <cstdlib>
#include <algorithm>
#include <exception>
#include <filesystem>
#include <format>
#include <fstream>
#include <memory>
#include <print>
#include <span>
#include <stdexcept>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

#include "box/box.hpp"

namespace {

constexpr std::uintmax_t max_file = 16 * 1024 * 1024;

std::vector<std::uint8_t> load(const std::string& path) {
    std::error_code problem;
    const std::uintmax_t size = std::filesystem::file_size(path, problem);
    if (problem) throw std::runtime_error(std::format("{}: {}", path, problem.message()));
    if (size > max_file) throw std::runtime_error(std::format("{}: larger than 16 MB", path));
    std::vector<std::uint8_t> bytes(static_cast<std::size_t>(size));
    std::ifstream in(path, std::ios::binary);
    in.read(reinterpret_cast<char*>(bytes.data()), static_cast<std::streamsize>(bytes.size()));
    if (!in) throw std::runtime_error(std::format("{}: can't be read", path));
    return bytes;
}

// Names and texts come from a stranger. A terminal obeys control characters, so none of them get there.
std::string harmless(std::string_view text) {
    std::string result;
    for (const char c : text) {
        const auto byte = static_cast<unsigned char>(c);
        result += (byte < 0x20 && c != '\n' && c != '\t') || byte == 0x7f ? '?' : c;
    }
    return result;
}

std::string text_of(const Range& range, std::string_view unit) {
    return std::format("{} {}, {}", range.least, unit, range.most ? std::format("at most {}", *range.most) : "no limit");
}

// Nothing in here is checked yet: a number may point to something that doesn't exist.
std::string signature_text(const Module& module, std::uint32_t signature) {
    return signature < module.signatures.size() ? text_of(module.signatures[signature]) : "(no such signature)";
}

int inspect(const std::string& path) {
    const Module module = read_module(load(path));
    std::vector<std::uint32_t> functions;                    // their signatures, the imported ones first
    std::println("{} bytes, {} functions", module.file.size(), module.functions.size());
    for (const Import& import : module.imports) {
        const std::string name = harmless(import.from + "." + import.name);
        switch (import.kind) {
            case Kind::function:
                functions.push_back(import.signature);
                std::println("needs   {} {}", name, signature_text(module, import.signature));
                break;
            case Kind::table: std::println("needs   {}, a table: {}", name, text_of(import.range, "entries")); break;
            case Kind::memory: std::println("needs   {}, a memory: {}", name, text_of(import.range, "pages")); break;
            case Kind::global: std::println("needs   {}, a global: {}", name, name_of(import.global.type)); break;
        }
    }
    for (const Function& function : module.functions) functions.push_back(function.signature);
    for (const Range& range : module.memories) std::println("memory  {}", text_of(range, "pages"));
    for (const Range& range : module.tables) std::println("table   {}", text_of(range, "entries"));
    for (const Export& exported : module.exports) {
        const std::string name = harmless(exported.name);
        switch (exported.kind) {
            case Kind::function: std::println("offers  {} {}", name, exported.index < functions.size() ? signature_text(module, functions[exported.index]) : "(no such function)"); break;
            case Kind::table: std::println("offers  {}, a table", name); break;
            case Kind::memory: std::println("offers  {}, a memory", name); break;
            case Kind::global: std::println("offers  {}, a global", name); break;
        }
    }
    return 0;
}

int check_file(const std::string& path) {
    const Program program = check(read_module(load(path)));
    std::size_t highest = 0;
    for (std::size_t i = 0; i < program.module().functions.size(); i++) highest = std::max(highest, program.checked(i).highest);
    std::println("{} functions are fine, and none of them needs more than {} values", program.module().functions.size(), highest);
    return 0;
}

template <typename T>
T number_from(const std::string& text) {
    T number{};
    const char* const end = text.data() + text.size();
    const auto result = std::from_chars(text.data(), end, number);
    if (result.ec != std::errc() || result.ptr != end) throw std::invalid_argument(std::format("{} doesn't fit here", harmless(text)));
    return number;
}

double fraction_from(const std::string& text) {
    char* end = nullptr;
    const double number = std::strtod(text.c_str(), &end);
    if (text.empty() || end != text.c_str() + text.size()) throw std::invalid_argument(std::format("{} is not a number", harmless(text)));
    return number;
}

Value value_from(const std::string& text, Type type) {
    switch (type) {
        case Type::i32: return bits(number_from<std::int32_t>(text));
        case Type::i64: return bits(number_from<std::int64_t>(text));
        case Type::f32: return bits(static_cast<float>(fraction_from(text)));
        case Type::f64: return bits(fraction_from(text));
    }
    return 0;
}

std::string text_of(Value value, Type type) {
    switch (type) {
        case Type::i32: return std::format("{}", as<std::int32_t>(value));
        case Type::i64: return std::format("{}", as<std::int64_t>(value));
        case Type::f32: return std::format("{}", as<float>(value));
        case Type::f64: return std::format("{}", as<double>(value));
    }
    return "?";
}

int run(const std::string& path, const std::string& name, std::span<const std::string> texts) {
    Box box(std::make_shared<Program>(check(read_module(load(path)))), Offer{});
    const Signature* const signature = box.find(name);
    if (signature == nullptr) throw std::invalid_argument(std::format("the program offers no function {}", harmless(name)));
    if (signature->takes.size() != texts.size()) throw std::invalid_argument(std::format("{} is {}", harmless(name), text_of(*signature)));
    std::vector<Value> values;
    for (std::size_t i = 0; i < texts.size(); i++) values.push_back(value_from(texts[i], signature->takes[i]));
    const std::optional<Value> result = box.call(name, values);
    if (result) std::println("{}", text_of(*result, signature->gives.front()));
    return 0;
}

constexpr std::string_view usage = R"(cinderbox inspect FILE                      what's in this program?
cinderbox check FILE                        is it safe to run?
cinderbox run FILE FUNCTION [VALUES]        run one of its functions
)";

int start(std::vector<std::string> words) {
    if (words.size() == 2 && words[0] == "inspect") return inspect(words[1]);
    if (words.size() == 2 && words[0] == "check") return check_file(words[1]);
    if (words.size() >= 3 && words[0] == "run") return run(words[1], words[2], std::span(words).subspan(3));
    std::print(stderr, "{}", usage);
    return 2;
}

}  // namespace

int main(int argc, char** argv) {
    int code = 2;
    try {
        code = start({argv + 1, argv + argc});
    } catch (const Malformed& problem) {
        std::println(stderr, "not a program: {}", harmless(problem.what()));
    } catch (const Invalid& problem) {
        std::println(stderr, "refused: {}", harmless(problem.what()));
    } catch (const NotLinked& problem) {
        std::println(stderr, "can't start: {}", harmless(problem.what()));
    } catch (const Trap& problem) {
        std::println(stderr, "stopped: {}", harmless(problem.what()));
        code = 1;
    } catch (const std::exception& problem) {
        std::println(stderr, "cinderbox: {}", harmless(problem.what()));
    }
    if (std::fflush(stdout) != 0) return 2;                  // a full disk
    return code;
}
```
:::

:::solution tests/test_box.cpp
```cpp
// test_box.cpp
#include <memory>
#include <string>

#include "box/box.hpp"
#include "tests/build.hpp"
#include "tests/check.hpp"

namespace {

std::shared_ptr<const Program> program(const Code& code) { return std::make_shared<Program>(check(read_module(code))); }

std::string run(const Code& instructions, std::int32_t value, const Limits& limits = {}, const Code& locals = {0}) {
    try {
        Box box(program(small(instructions, locals)), Offer{}, limits);
        const Value values[] = {bits(value)};
        return std::to_string(as<std::int32_t>(box.call("run", values).value()));
    } catch (const Trap& trap) {
        return trap.what();
    }
}

void test_numbers() {
    check(run({0x20, 0, 0x41, 1, 0x6a}, INT32_MAX) == std::to_string(INT32_MIN));        // an overflow is fine in here
    check(run({0x41, 7, 0x20, 0, 0x6d}, 0) == "division by zero");
    check(run({0x20, 0, 0x41, 0x7f, 0x6d}, INT32_MIN).contains("too large"));
    check(run({0x20, 0, 0x41, 0x7f, 0x6f}, INT32_MIN) == "0");                           // the rest of the same division
    check(run({0x41, 1, 0x20, 0, 0x74}, 33) == "2");         // only the lowest 5 bits count
}

void test_blocks() {
    // loop: a = a - 1, and again if it isn't 0
    check(run({0x03, 0x40, 0x20, 0, 0x41, 1, 0x6b, 0x22, 0, 0x0d, 0, 0x0b, 0x20, 0}, 100'000) == "0");
    const Code choose = {0x20, 0, 0x04, i32, 0x41, 1, 0x05, 0x41, 2, 0x0b};
    check(run(choose, 5) == "1" && run(choose, 0) == "2");
    // three blocks and a table: 0 -> 10, 1 -> 20, all others -> 30
    const Code table = {0x02, 0x40, 0x02, 0x40, 0x02, 0x40, 0x20, 0, 0x0e, 2, 0, 1, 2, 0x0b, 0x41, 10, 0x0f, 0x0b, 0x41, 20, 0x0f, 0x0b, 0x41, 30};
    check(run(table, 0) == "10" && run(table, 1) == "20" && run(table, 2) == "30" && run(table, -1) == "30");
}

void test_memory() {
    const Code store_and_load = {0x20, 0, 0x41, 5, 0x36, 2, 0, 0x20, 0, 0x28, 2, 0};
    check(run(store_and_load, 65'532) == "5");               // the last place in a page
    check(run(store_and_load, 65'533).contains("outside"));
    check(run(store_and_load, -1).contains("outside"));
    // The place and the offset together are 2^32 + 4. In 32 bits that would be 4.
    check(run(Code{0x20, 0, 0x28, 2} + leb(0xffff'fffc), 8).contains("outside"));
    check(run({0x20, 0, 0x40, 0, 0x1a, 0x3f, 0}, 3) == "4");
    check(run({0x20, 0, 0x40, 0}, 4) == "-1");               // the module says at most 4 pages
    check(run({0x20, 0, 0x40, 0}, -1) == "-1");
    check(run({0x20, 0, 0x40, 0}, 1, {.pages = 1}) == "-1"); // and we say 1
    // memory.fill and memory.copy, one beyond the end
    check(run({0x41, 1, 0x41, 0, 0x20, 0, 0xfc, 11, 0, 0x41, 1}, 65'535) == "1");
    check(run({0x41, 1, 0x41, 0, 0x20, 0, 0xfc, 11, 0, 0x41, 1}, 65'536).contains("outside"));
    check(run({0x41, 0, 0x41, 1, 0x20, 0, 0xfc, 10, 0, 0, 0x41, 1}, -1).contains("outside"));
}

void test_depth() {
    const Code itself = {0x20, 0, 0x10, 0};                  // calls itself, for ever
    check(run(itself, 1).contains("too many calls"));
    check(run(itself, 1, {}, list({leb(50'000) + Code{i64}})) == "the stack is full");
    // 1,000 blocks inside of each other in every call
    Code nested;
    for (int i = 0; i < 1000; i++) nested = nested + Code{0x02, 0x40};
    nested = nested + itself + Code{0x1a} + Code(1000, 0x0b) + Code{0x41, 0};
    check(run(nested, 1).contains("too many"));
}

Offer things() {
    using enum Type;
    Offer offer;
    offer.functions[{"test", "double"}] = {{{i32}, {i32}}, [](Box&, std::span<const Value> values) -> std::optional<Value> {
        return bits(as<std::uint32_t>(values[0]) * 2);
    }};
    offer.functions[{"test", "back"}] = {{{i32}, {i32}}, [](Box& box, std::span<const Value> values) { return box.call("run", values); }};
    return offer;
}

// imports one function (i32) -> i32, and has two: "run" and "other"
Code importing(std::string_view name, const Code& run, const Code& other) {
    return file({section(1, list({{0x60, 1, ::i32, 1, ::i32}})), section(2, list({text("test") + text(name) + Code{0, 0}})), section(3, list({{0}, {0}})),
                 section(7, list({text("run") + Code{0, 1}, text("other") + Code{0, 2}})), section(10, list({body({0}, run), body({0}, other)}))});
}

void test_outside() {
    const Value seven[] = {7};
    Box doubles(program(importing("double", {0x20, 0, 0x10, 0, 0x41, 1, 0x6a}, {0x20, 0})), things());
    check(doubles.call("run", seven) == 15);
    // From outside to other, to a function from outside, and back in to run. All values stay where they are.
    Box back(program(importing("back", {0x20, 0, 0x41, 3, 0x6c}, {0x41, 40, 0x20, 0, 0x10, 0, 0x6a})), things());
    check(back.call("other", seven) == 61);
    // For ever, through the world outside
    Box ever(program(importing("back", {0x20, 0, 0x10, 0}, {0x20, 0})), things(), {.depth = 200});
    try {
        ever.call("run", seven);
        check(false);
    } catch (const Trap& trap) {
        check(std::string(trap.what()).contains("too many calls"));
    }
    check(ever.call("other", seven) == 7);                   // and the box still works
    try {
        Box box(program(importing("nothing", {0x20, 0}, {0x20, 0})), things());
        check(false);
    } catch (const NotLinked& problem) {
        check(std::string(problem.what()).contains("wants nothing from test"));
    }
}

}  // namespace

int main() {
    test_numbers();
    test_blocks();
    test_memory();
    test_depth();
    test_outside();
    return result();
}
```
:::

:::solution tests/test_check.cpp
```cpp
// test_check.cpp
#include <chrono>
#include <string>

#include "box/check.hpp"
#include "tests/build.hpp"
#include "tests/check.hpp"

namespace {

std::string problem_in(const Code& code) {
    try {
        check(read_module(code));
        return "none";
    } catch (const Invalid& problem) {
        return problem.what();
    } catch (const Malformed& problem) {
        return problem.what();
    }
}

bool fine(const Code& instructions) { return check(problem_in(small(instructions)) == "none"); }
bool says(const Code& instructions, std::string_view word) { return problem_in(small(instructions)).contains(word); }

void test_values() {
    fine({0x20, 0});                                         // local.get 0
    check(says({}, "needs a value"));
    check(says({0x20, 0, 0x20, 0}, "too many values"));
    check(says({0x20, 0, 0x6a}, "needs a value"));           // i32.add with one number
    check(says({0x42, 1}, "expected i32, found i64"));
    check(says({0x20, 1}, "no such local"));
    check(says({0x20, 0, 0x20, 0, 0x42, 1, 0x1b}, "expected i32, found i64"));           // select
}

void test_blocks() {
    fine({0x02, i32, 0x20, 0, 0x0c, 0, 0x0b});               // block (result i32) ... br 0 end
    fine({0x03, 0x40, 0x20, 0, 0x0d, 0, 0x0b, 0x20, 0});     // loop ... br_if 0 end
    fine({0x20, 0, 0x04, i32, 0x41, 1, 0x05, 0x41, 2, 0x0b});
    check(says({0x20, 0, 0x04, i32, 0x41, 1, 0x0b}, "without else"));
    check(says({0x05}, "belongs to no if"));
    check(says({0x20, 0, 0x0c, 5}, "out of the function"));
    check(says({0x20, 0, 0x02, 0x40, 0x1a, 0x0b}, "needs a value"));                     // a block can't take from outside
    check(says({0x02, 0x40, 0x20, 0}, "too many values"));   // the block has no end
    check(says({0x20, 0, 0x0b, 0x01}, "behind the end"));
}

// Code behind a jump is never run, and still has to make sense
void test_unreachable() {
    fine({0x00});
    fine({0x00, 0x6a});                                      // unreachable, i32.add
    fine({0x20, 0, 0x0f, 0x1a, 0x1a, 0x00});
    check(says({0x00, 0x42, 1}, "expected i32, found i64"));
    check(says({0x00, 0x41, 1, 0x41, 1}, "too many values"));
}

void test_world() {
    check(says({0x20, 0, 0x28, 3, 0}, "alignment"));
    check(says({0x20, 0, 0x10, 1}, "no such function"));
    check(says({0x23, 0}, "no such global"));
    check(says({0x20, 0, 0x11, 0, 0}, "no table"));
    check(says({0xff}, "unknown instruction"));
    check(problem_in(file({section(7, list({text("a") + Code{0, 0}}))})).contains("doesn't exist"));
    check(problem_in(file({section(5, list({{0, 1}})), section(7, list({text("a") + Code{2, 0}, text("a") + Code{2, 0}}))})).contains("same name"));
    check(problem_in(file({section(5, list({Code{0} + leb(65'537)}))})).contains("4 GB"));
    check(problem_in(file({section(5, list({{1, 5, 2}}))})).contains("ends before"));
}

void test_highest() {
    const Program program = check(read_module(small({0x20, 0, 0x20, 0, 0x20, 0, 0x6a, 0x6a})));
    check(program.checked(0).highest == 3);
    const Program blocks = check(read_module(small({0x20, 0, 0x04, i32, 0x41, 1, 0x05, 0x41, 2, 0x0b})));
    check(blocks.checked(0).blocks.size() == 2);             // the function itself is the first one
    check(blocks.checked(0).blocks[1].begin == 4);
    check(blocks.checked(0).blocks[1].other == 7);
    check(blocks.checked(0).blocks[1].end == 10);
}

// Files of 1 MB that try to keep the checker busy
void test_greed() {
    const auto time_of = [](const Code& code) {
        const auto begin = std::chrono::steady_clock::now();
        problem_in(code);
        return std::chrono::steady_clock::now() - begin;
    };
    const auto repeat = [](const Code& what, std::size_t times) {
        Code code;
        for (std::size_t i = 0; i < times; i++) code.insert(code.end(), what.begin(), what.end());
        return code;
    };
    // Function 0 takes 1,000 values. Function 1 calls it 500,000 times, in a place that's never reached.
    const Code calls = file({section(1, list({Code{0x60} + leb(1000) + Code(1000, i32) + Code{0}, {0x60, 0, 0}})), section(3, list({{0}, {1}})),
                             section(10, list({body({0}, {}), body({0}, Code{0x00} + repeat({0x10, 0}, 500'000))}))});
    check(problem_in(calls) == "none");
    check(time_of(calls) < std::chrono::seconds(5));
    check(time_of(small(repeat({0x02, 0x40}, 500'000))) < std::chrono::seconds(5));     // blocks inside of blocks
}

}  // namespace

int main() {
    test_values();
    test_blocks();
    test_unreachable();
    test_world();
    test_highest();
    test_greed();
    return result();
}
```
:::

:::solution tests/test_spec.cpp
```cpp
// test_spec.cpp - the official tests. tools/spec.py explains the lines.
#include <fstream>
#include <iterator>
#include <map>
#include <memory>
#include <sstream>
#include <string>
#include <string_view>

#include "box/box.hpp"
#include "tests/check.hpp"

namespace {

std::vector<std::uint8_t> load(const std::string& path) {
    std::ifstream in(path, std::ios::binary);
    if (!in) throw std::runtime_error("no file " + path);
    return {std::istreambuf_iterator<char>(in), std::istreambuf_iterator<char>()};
}

// The small world that the official tests expect
Offer spectest() {
    using enum Type;
    Offer offer;
    const auto nothing = [](Box&, std::span<const Value>) { return std::optional<Value>(); };
    offer.functions[{"spectest", "print"}] = {{}, nothing};
    offer.functions[{"spectest", "print_i32"}] = {{{i32}, {}}, nothing};
    offer.functions[{"spectest", "print_f32"}] = {{{f32}, {}}, nothing};
    offer.functions[{"spectest", "print_f64"}] = {{{f64}, {}}, nothing};
    offer.functions[{"spectest", "print_i32_f32"}] = {{{i32, f32}, {}}, nothing};
    offer.functions[{"spectest", "print_f64_f64"}] = {{{f64, f64}, {}}, nothing};
    offer.globals[{"spectest", "global_i32"}] = {i32, 666};
    offer.globals[{"spectest", "global_f32"}] = {f32, bits(666.0f)};
    offer.globals[{"spectest", "global_f64"}] = {f64, bits(666.0)};
    return offer;
}

std::string name_from(std::string_view hex) {
    std::string name;
    if (hex == "-") return name;
    for (std::size_t i = 0; i < hex.size(); i += 2) name += static_cast<char>(std::stoi(std::string(hex.substr(i, 2)), nullptr, 16));
    return name;
}

Value value_from(const std::string& text) { return std::stoull(text.substr(4), nullptr, 16); }

bool right(std::optional<Value> value, Type type, const std::string& wanted) {
    if (wanted.empty()) return !value;
    if (!value) return false;
    if (wanted == "nan") return type == Type::f32 ? std::isnan(as<float>(*value)) : std::isnan(as<double>(*value));
    return *value == value_from(wanted);
}

class Tests {
public:
    void one(const std::string& line);
    int passed = 0;
    int left_out = 0;
    int failed = 0;

private:
    std::shared_ptr<Box> open(const std::string& path) {
        return std::make_shared<Box>(std::make_shared<Program>(check(read_module(load(path)))), spectest(), Limits{.stack = 100'000});
    }
    void refuse(const std::string& why, const std::string& path);
    bool act(const std::string& word, Box& box, const std::string& name, std::istream& words);

    std::map<int, std::shared_ptr<Box>> boxes_;
};

void Tests::refuse(const std::string& why, const std::string& path) {
    std::string found = "nothing";
    try {
        open(path);
    } catch (const Malformed&) {
        found = "malformed";
    } catch (const Invalid&) {
        found = "invalid";
    } catch (const NotLinked&) {
        found = "unlinkable";
    } catch (const Trap&) {
        found = "uninstantiable";
    }
    const auto unreadable = [](const std::string& word) { return word == "malformed" || word == "invalid"; };
    if (found == why || (unreadable(found) && unreadable(why))) {       // we notice some mistakes earlier than others do
        passed++;
    } else if (found == "unlinkable") {
        left_out++;                                          // it needs a memory or a table from another program
    } else {
        failed++;
        std::println(stderr, "{} should be {}, and we found {}", path, why, found);
    }
}

bool Tests::act(const std::string& word, Box& box, const std::string& name, std::istream& words) {
    if (word == "get") {
        std::string equals;
        std::string wanted;
        words >> equals >> wanted;
        const auto [type, value] = box.global(name);
        return right(value, type, wanted);
    }
    std::vector<Value> values;
    std::string next;
    while (words >> next && next != "=") values.push_back(value_from(next));
    try {
        const std::optional<Value> value = box.call(name, values);
        std::string wanted;
        words >> wanted;
        const Signature* const signature = box.find(name);
        return word == "call" && right(value, value ? signature->gives.front() : Type::i32, wanted);
    } catch (const Trap&) {
        return word == "trap";
    }
}

void Tests::one(const std::string& line) {
    std::istringstream words(line);
    std::string word;
    words >> word;
    if (word == "file") {
        boxes_.clear();                                      // no line uses a program from another file
        return;
    }
    if (word == "refuse") {
        std::string why;
        std::string path;
        words >> why >> path;
        refuse(why, path);
        return;
    }
    int number = 0;
    std::string rest;
    words >> number >> rest;
    if (word == "share") {
        boxes_.erase(number);
        return;
    }
    if (word == "module") {
        try {
            boxes_[number] = open(rest);
            passed++;
        } catch (const NotLinked&) {
            left_out++;
        }
        return;
    }
    const auto it = boxes_.find(number);
    if (it == boxes_.end()) {
        left_out++;                                          // all questions to a program that we couldn't start
    } else if (act(word, *it->second, name_from(rest), words)) {
        passed++;
    } else {
        failed++;
        std::println(stderr, "failed: {}", line);
    }
}

}  // namespace

int main(int argc, char** argv) {
    if (argc != 2) return 2;
    Tests tests;
    std::ifstream in(argv[1]);
    for (std::string line; std::getline(in, line);) tests.one(line);
    std::println("{} passed, {} failed, {} left out", tests.passed, tests.failed, tests.left_out);
    check(tests.failed == 0 && tests.passed > 17'000);
    return result();
}
```
:::

:::solution tools/spec.py
```python
#!/usr/bin/env python3
"""Turns the official tests of WebAssembly into lines that test_spec can read.

    git clone --depth 1 --branch wg-1.0 https://github.com/WebAssembly/spec
    python3 tools/spec.py spec/test/core build/spec

It needs wast2json from the package wabt. A line is a command with words behind it:

    module 3 FILE                  this program loads, and gets the number 3
    call 3 NAME i32:7 = i32:31     this call gives this result (names and bits are hexadecimal)
    get 3 NAME = f32:0             an exported global
    call 3 NAME f32:0 = nan        the result is no number
    trap 3 NAME i32:7              this call ends with a trap
    share 3                        other programs may use this one, which our box doesn't offer
    refuse malformed FILE          or invalid, unlinkable, uninstantiable
"""
import json
import pathlib
import re
import subprocess
import sys

NEWER = ["bulk-memory", "multi-value", "reference-types", "simd", "sign-extension", "saturating-float-to-int"]

def value(item: dict) -> str:
    return f"{item['type']}:{int(item['value']):x}"

def main() -> None:
    source, target = map(pathlib.Path, sys.argv[1:3])
    target.mkdir(parents=True, exist_ok=True)
    lines, number, words = [], 0, 0
    for wast in sorted(source.glob("*.wast")):
        out = target / f"{wast.stem}.json"
        # An older way to say "the result is no number", which today's wast2json doesn't know any more
        text = re.sub(r"\(assert_return_(canonical|arithmetic)_nan (\(invoke .*\))\)", r"(assert_return \2 (f32.const nan:\1))", wast.read_text(encoding="utf-8"))
        copy = target / wast.name
        copy.write_text(text, encoding="utf-8")
        subprocess.run(["wast2json", "--no-check", *(f"--disable-{name}" for name in NEWER), copy, "-o", out], check=True)
        names, last = {}, 0
        lines.append(f"file {wast.name}")
        for command in json.loads(out.read_text(encoding="utf-8"))["commands"]:
            kind = command["type"]
            if kind == "module":
                number += 1
                last = names[command.get("name")] = number
                lines.append(f"module {number} {target / command['filename']}")
            elif kind == "register":          # from here on, other programs change this one's memory or table
                lines.append(f"share {names[command['name']] if 'name' in command else last}")
            elif "action" in command:
                action = command["action"]
                which = names[action["module"]] if "module" in action else last
                name = action["field"].encode().hex() or "-"
                if kind in ("assert_trap", "assert_exhaustion"):
                    word = "trap"
                else:
                    word = "call" if action["type"] == "invoke" else "get"
                line = [word, str(which), name, *map(value, action.get("args", []))]
                if kind.startswith("assert_return"):
                    given = command["expected"]
                    line += ["=", *("nan" if item["value"].startswith("nan") else value(item) for item in given)]
                lines.append(" ".join(line))
            elif command["module_type"] == "binary":
                lines.append(f"refuse {kind.removeprefix('assert_')} {target / command['filename']}")
            else:
                words += 1                    # a mistake in the text form, which we never read
    (target / "all.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(lines)} lines, and {words} tests of the text form left out")

if __name__ == "__main__":
    main()
```
:::

## Self-check

> [!CHECK]
> - Why does address plus offset need more than 32 bits?
> - What happens to your process if the interpreter calls itself for each call in the program?
> - Which question does `highest` answer, and when is it asked?
> - Why does the test program print how many tests it left out?

## Checkpoint

You've built a computer. It runs programs, and nothing gets out. But a program that can't get out also can't do anything useful, not even print a word. In F3.4 you open a few small doors, and invite the first strangers.
