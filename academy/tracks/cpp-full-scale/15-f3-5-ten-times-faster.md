---
title: "F3.5: Ten times faster"
group: "Level 3: Engine (cinderbox)"
summary: Translate the program once into steps that waste nothing, measure what each trick brings, and catch a bug that 18,644 official tests don't see.
decks: [cpp]
tags: [cpp, webassembly, performance, compilers, testing]
---
## What you'll build

The same program, the same result, and the same fuel:

```text
$ time cinderbox run --slow --fuel 1000000000 work.wasm sort 100000
fuel: 97217591
2143152579
real    0m0.729s

$ time cinderbox run --fuel 1000000000 work.wasm sort 100000
fuel: 97217591
2143152579
real    0m0.084s
```

That's more than a billion instructions per second, without a single line of machine code. The careful interpreter from F3.3 stays, as `--slow`. It gets a new job, and it's an important one.

## What you'll learn

- Where an interpreter really loses its time
- To turn a stack machine into a machine with registers
- To measure each trick on its own
- To find mistakes with programs that nobody has written

## Where the time goes

`x = x + 1` is four instructions for the stack:

```text
local.get x     read x, write stack
i32.const 1     write stack
i32.add         read 2, write stack
local.set x     read stack, write x
```

Four times, the interpreter reads an instruction, decodes its numbers and finds the right code for it. It moves numbers from one place to another, and only one of the four steps calculates anything. A processor would do all that in one step: add 1 to x.

In F3.2 you saw that the height of the stack is known at each place in the code. So each position on the stack can have a **fixed slot**, right behind the local variables. Then the stack doesn't have to exist at all while the program runs. Each step says from which slots it reads and to which one it writes:

```cpp
struct Step {
    std::uint16_t op = 0;
    std::uint32_t to = 0;            // slots
    std::uint32_t a = 0;
    std::uint32_t b = 0;             // or the lower half of a number
    std::uint32_t c = 0;             // or its upper half
    std::uint64_t number() const { return b | std::uint64_t{c} << 32; }
};
```

And `x = x + 1` becomes one step: `i32.add to: x, a: x, number: 1`.

## Step 1: a stack that only exists while translating

The translator goes through the code once, like the checker. It has a stack too, but it notes **where** each value is, and not the value itself:

```cpp
struct Operand {                 // a value on the stack that may not be in its own slot yet
    enum class Where : std::uint8_t { home, local, number } where = Where::home;
    std::uint32_t local = 0;
    std::uint32_t before = none; // the next lower operand that waits in the same local variable
    Value number = 0;
};
```

`local.get x` then doesn't produce a step. It only notes: this value is in x. A constant is noted, too. Only when `i32.add` comes, there's something to do, and the step reads right from x.

`local.set x` looks at the step before. Did that one just calculate the value we want to store? Then it can write to x itself, and there's no need to move anything:

```cpp
void set_local(std::uint32_t local) {
    const bool redirect = fresh();
    const Operand operand = pop();
    const std::uint32_t slot = operand.where == Operand::Where::local ? operand.local : home(stack_.size());
    save(local);
    if (operand.where == Operand::Where::number) {
        emit_number(local, operand.number);
    } else if (redirect && result_ + 1 == here()) {
        out_.steps.back().to = local;                    // the step before writes to the variable itself
    } else if (slot != local) {
        emit(step::move, local, slot);
    }
    result_ = none;
}
```

## Step 2: jumps meet in one place

At the end of an `if`, two ways come together. On one of them, a value may still be in x. On the other one, it may be in its slot. The code behind can't know which way the program came. So before each block, and at each end, `settle_all` puts every value into its own slot.

That's the price for one pass and simple rules. A compiler that knows both ways can do better, and needs a lot more code for it.

A comparison and the jump behind it become one step as well, "jump if a < b". Loops do that in each round.

## Step 3: a function for each step

All steps are functions with the same form, and each of them returns the next step:

```cpp
const Value b = (Op & step::with_number) != 0 ? step->number() : slots[step->b];
const Value result = compute<instruction>(slots[step->a], b);
if constexpr (Op >= step::jump_unless) {
    return result == 0 ? go_to(step->to) : step + 1;
} else if constexpr (Op >= step::jump_if) {
    return result != 0 ? go_to(step->to) : step + 1;
} else {
    slots[step->to] = result;
}
```

It's `compute` from F3.3 again. The compiler makes six versions of each comparison, with a slot or a number, with a jump or without. The loop that runs them is one line:

```cpp
while (step != nullptr) step = Fast::table[step->op](fast, step);
```

Fuel is counted for a whole piece of code between two jumps, with one step at its beginning. In the end, both ways burn exactly the same.

## Step 4: measure each trick

Which of these tricks is worth its code? We switched each one off, and measured in milliseconds:

| | primes | sort | mandel |
|---|---|---|---|
| careful interpreter | 351 | 729 | 561 |
| translated, all tricks | **40** | **84** | **49** |
| without numbers in steps | 46 | 106 | 56 |
| without comparing and jumping in one | 44 | 87 | 54 |
| without writing to variables directly | 52 | 96 | 64 |
| without leaving values in variables | 80 | 153 | 104 |
| compiled for the processor by GCC | 3 | 10 | 6 |

Most of it comes from translating at all, and then from leaving values where they are. Comparing and jumping in one step brings the least. If the code were a burden, that one could go. Without the table, we'd have guessed something else.

The last line shows what's left. A browser gets close to it, because it makes real machine code while the program runs. Then the program needs memory that can be written **and** run, which is exactly what attackers wish for. Many systems, such as iOS, forbid it. An interpreter like ours needs nothing of the kind.

## Break it: the value that changed its mind

"This value is in x" is a promise, and it's only good until x changes. In C++, `x++` returns the old value and changes x. In WebAssembly:

```wat
(func (export "after") (param $x i32) (result i32)
  (local.get $x)
  (local.set $x (i32.add (local.get $x) (i32.const 1))))
```

The first `local.get` waits on the stack while x gets one more. Now take the line `save(local)` out of `set_local`:

```text
$ cinderbox run --slow after.wasm after 5
5
$ cinderbox run after.wasm after 5
6
```

5 is right. The fast version says 6. No crash, no message, just a wrong number, in the most common line of any C program. And now the frightening part, the official tests with this bug:

```text
$ build/test_spec build/spec/all.txt
18644 passed, 0 failed, 186 left out
18644 passed, 0 failed, 186 left out
all tests passed
```

**All 18,644 pass**, for both ways. The tests were written for the specification, and they check each instruction. Nobody who wrote them could know that our translator is lazy in this particular place.

`save` gives the old value to everybody who still waits for it, before x changes:

```cpp
// This variable is about to change. Whoever still waits for its old value gets it now.
void save(std::uint32_t local) {
    for (std::uint32_t position = std::exchange(waiting_[local], none); position != none;) {
        const std::uint32_t next = stack_[position].before;
        settle(position);
        position = next;
    }
}
```

The values that wait in the same variable form a chain, so `save` only touches those. The simple way would be to look through the whole stack at each `local.set`. A file with a million values on the stack and a million times `local.set` would then need a million times a million looks. Even here, a stranger chooses the input.

## Step 5: let the slow one judge the fast one

How do you find such a bug if the tests don't? You have **two** programs that should always do the same. All you need is input, a lot of it.

`tests/random_program.hpp` writes programs from a seed: expressions inside of expressions, blocks, loops, tables of jumps, calls, and loads at strange addresses. They make no sense, but they're always valid, and they always end. `test_both` runs each one both ways and compares everything that can be seen from outside: the result or the trap, the fuel, the globals, and every byte of the memory.

```cpp
int compare(std::uint64_t first, std::uint64_t count) {
    std::uint64_t traps = 0;
    for (std::uint64_t seed = first; seed < first + count; seed++) {
        const auto program = std::make_shared<Program>(check(read_module(RandomProgram(seed).make())));
        const std::string careful = story(program, Box::Way::careful);
        const std::string fast = story(program, Box::Way::fast);
        if (!careful.contains("fuel ")) traps++;
        if (!check(careful == fast)) {
            std::println("program {}\n  careful: {}\n  fast:    {}", seed, careful, fast);
            return 1;
        }
    }
    std::println("{} programs, the same result with both. {} of them ended with a trap.", count, traps);
    return 0;
}
```

With the bug from above, it takes 26 programs and a few milliseconds:

```text
$ build/test_both
tests/test_both.cpp:49: failed
program 26
  careful: this place is outside of the memory | memory 65536 b9f6d330ff3b4a
  fast:    this place is outside of the memory | memory 65536 b9f6d330ff3b4a
```

Without it:

```text
$ build/test_both
3000 programs, the same result with both. 1309 of them ended with a trap.
all tests passed
```

That's the new job of the careful interpreter. It's slow and simple, and that's its strength: it does what the specification says, one instruction after the other. **Whenever you write something clever, keep the simple version, and let it check the clever one.** You did it in cindersift with the search, and it works for sorting, for caches, and for databases.

One of the cases in the generator was written on purpose for this bug: "a value waits on the stack while variables change". Think about where your code is clever, and send the random programs there.

```text
$ ctest --test-dir build
1/6 Test #1: test_module ......................   Passed    0.22 sec
2/6 Test #2: test_check .......................   Passed    0.84 sec
3/6 Test #3: test_box .........................   Passed    1.19 sec
4/6 Test #4: test_spec ........................   Passed    2.43 sec
5/6 Test #5: test_both ........................   Passed   32.78 sec
6/6 Test #6: test_guests ......................   Passed    5.43 sec
100% tests passed, 0 tests failed out of 6
```

## Practice

**1.** Why does `set_local` compare `out_.steps.back().to` with the slot of the value, in `fresh`? The last step has just calculated something, isn't that enough?

:::hint
Think of a value that's dropped.
:::

:::answer
`calculate A, calculate B, drop, local.set x`. The last step calculated B, but the value on top is A. Without the comparison, B would go into x. We had that mistake on paper, and saw it before the first run. `test_both` would have found it as well.
:::

**2.** `local.get x`, then a block that changes x only sometimes, then the end. Who makes sure that the old value is still there?

:::answer
`settle_all` at the start of the block. After that, nobody waits in a variable any more, so it doesn't matter what happens inside. If only `save` did it, the old value would be saved on one way through the block and not on the other one, and the code behind would find it in two different places.
:::

**3.** Fuel is burned at the beginning of a piece of code. A program divides by zero in the middle of it. What's different from the careful way, and is that a problem?

:::answer
The fast way has already paid for the rest of the piece, and the careful one hasn't. So after a trap, the numbers differ a little, and `test_both` only compares fuel if the program ended normally. The limit still holds, because we pay too early and never too late. It would be a problem if somebody gets a bill for fuel. Then the contract has to say which of the two counts.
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

add_library(box STATIC box/reader.cpp box/module.cpp box/check.cpp box/box.cpp box/careful.cpp box/translate.cpp box/fast.cpp)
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
#include "box/translate.hpp"

// The program needs something that it doesn't get.
struct NotLinked : std::runtime_error {
    using std::runtime_error::runtime_error;
};

struct Limits {
    std::uint32_t pages = 1024;                              // of memory, 64 KB each
    std::uint32_t table = 100'000;                           // entries
    std::size_t stack = 1'000'000;                           // values
    std::size_t depth = 10'000;                              // calls inside of calls
    std::uint64_t fuel = 10'000'000'000;                     // instructions, more or less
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
    enum class Way { fast, careful };

    // Throws NotLinked or Trap. Runs the program's start function, if it has one.
    Box(std::shared_ptr<const Program> program, const Offer& offer, Limits limits = {}, Way way = Way::fast);
    Box(const Box&) = delete;
    Box& operator=(const Box&) = delete;

    const Signature* find(std::string_view function) const;                      // nullptr if nothing with this name is exported
    std::optional<Value> call(std::string_view function, std::span<const Value> values);       // throws Trap
    std::pair<Type, Value> global(std::string_view name) const;

    // For functions from outside. Throws Trap if the place isn't in the memory: the program chose it.
    std::span<std::uint8_t> memory(std::uint32_t place, std::uint32_t size);

    std::uint64_t fuel() const { return fuel_; }             // what's left
    void burn(std::uint64_t fuel) {                          // functions from outside pay for their work with this
        if (fuel_ < fuel) {
            fuel_ = 0;
            throw Trap("out of fuel");
        }
        fuel_ -= fuel;
    }

private:
    struct Frame;
    struct Fast;

    std::optional<Value> enter(std::uint32_t function, std::span<const Value> values);
    void run_carefully(std::uint32_t function);
    void run_fast(std::uint32_t function);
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
    std::uint64_t fuel_ = 0;
    std::vector<Translated> translated_;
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

Box::Box(std::shared_ptr<const Program> program, const Offer& offer, Limits limits, Way way)
    : program_(std::move(program)), limits_(limits), stack_(limits.stack) {
    const Module& module = program_->module();
    fuel_ = limits.fuel;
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
    if (way == Way::fast) translated_ = translate(*program_);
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
    else if (translated_.empty()) run_carefully(function);
    else run_fast(function);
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
    burn(std::uint64_t{pages} * 1024);                       // somebody has to clear all these bytes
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
void Box::run_carefully(std::uint32_t function) {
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
        burn(locals / 16);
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
        burn(1);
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
                burn(size / 64);
                if (more == 10) copy(to, as<std::uint32_t>(second), size);
                else fill(to, as<std::uint8_t>(second), size);
            }
        }
    }
}
```
:::

:::solution box/fast.cpp
```cpp
// fast.cpp - runs the steps from translate.cpp
#include <algorithm>
#include <array>
#include <utility>

#include "box/box.hpp"
#include "box/cell.hpp"
#include "box/ops.hpp"

// Every step is a function that does its work and says which step comes next. A function per number, all from one template.
struct Box::Fast {
    struct Return {
        const Translated* function;
        const Step* next;
        Value* slots;
    };

    Box& box;
    const Translated* function = nullptr;
    Value* slots = nullptr;                                  // of the function that's running now
    std::vector<Return> returns;

    const Step* start(std::uint32_t index, Value* first, const Step* next);
    const Step* finish();

    template <unsigned Op>
    static const Step* run(Fast& fast, const Step* step);

    using Run = const Step* (*)(Fast&, const Step*);
    static const std::array<Run, step::count> table;
};

const Step* Box::Fast::start(std::uint32_t index, Value* first, const Step* next) {
    if (index < box.program_->imported()) {
        auto top = static_cast<std::size_t>(first - box.stack_.data()) + box.program_->signature(index).takes.size();
        box.call_out(index, top);
        return next;
    }
    const Translated& called = box.translated_[index - box.program_->imported()];
    if (box.depth_ + returns.size() >= box.limits_.depth) throw Trap("too many calls inside of calls");
    Value* const locals = first + called.parameters;
    const auto left = static_cast<std::size_t>(box.stack_.data() + box.stack_.size() - locals);
    if (called.locals + called.highest + 1 > left) throw Trap("the stack is full");
    box.burn(called.locals / 16);
    std::fill_n(locals, called.locals, 0);
    returns.push_back({function, next, slots});
    function = &called;
    slots = first;
    return called.steps.data();
}

const Step* Box::Fast::finish() {
    const Return back = returns.back();
    returns.pop_back();
    function = back.function;
    slots = back.slots;
    return back.next;
}

template <unsigned Op>
const Step* Box::Fast::run(Fast& fast, const Step* step) {
    using namespace calc;
    Value* const slots = fast.slots;
    Box& box = fast.box;
    const auto go_to = [&](std::uint32_t place) { return fast.function->steps.data() + place; };
    constexpr auto instruction = static_cast<std::uint8_t>(Op & 0xff);

    if constexpr (Op < step::burn && simple(instruction)) {  // it calculates
        const Value b = (Op & step::with_number) != 0 ? step->number() : slots[step->b];
        const Value result = compute<instruction>(slots[step->a], b);
        if constexpr (Op >= step::jump_unless) {
            return result == 0 ? go_to(step->to) : step + 1;
        } else if constexpr (Op >= step::jump_if) {
            return result != 0 ? go_to(step->to) : step + 1;
        } else {
            slots[step->to] = result;
        }
    } else if constexpr (Op < 0x100 && access(instruction)) {
        constexpr Access how = *access(instruction);
        const Value base = slots[step->a];
        auto& memory = box.memory_;
        if constexpr (how.store) {
            const Value value = slots[step->c];
            if constexpr (how.size == 1) store<std::uint8_t>(memory, base, step->b, value);
            else if constexpr (how.size == 2) store<std::uint16_t>(memory, base, step->b, value);
            else if constexpr (how.size == 4) store<std::uint32_t>(memory, base, step->b, value);
            else store<std::uint64_t>(memory, base, step->b, value);
        } else {
            slots[step->to] = load_any(memory, instruction, base, step->b);
        }
    } else if constexpr (Op == step::burn) {
        box.burn(step->b);
    } else if constexpr (Op == step::move) {
        slots[step->to] = slots[step->a];
    } else if constexpr (Op == step::constant) {
        slots[step->to] = step->number();
    } else if constexpr (Op == step::select) {
        slots[step->to] = as<u32>(slots[step->c]) != 0 ? slots[step->a] : slots[step->b];
    } else if constexpr (Op == step::get_global) {
        slots[step->to] = box.globals_[step->a];
    } else if constexpr (Op == step::set_global) {
        box.globals_[step->b] = slots[step->a];
    } else if constexpr (Op == step::jump) {
        return go_to(step->to);
    } else if constexpr (Op == step::leave) {
        slots[step->to] = slots[step->a];
        return go_to(step->b);
    } else if constexpr (Op == step::table) {
        return step + 1 + std::min(as<u32>(slots[step->a]), step->b);
    } else if constexpr (Op == step::give) {
        slots[0] = slots[step->a];
        return fast.finish();
    } else if constexpr (Op == step::finish) {
        return fast.finish();
    } else if constexpr (Op == step::call) {
        return fast.start(step->a, slots + step->to, step + 1);
    } else if constexpr (Op == step::call_entry) {
        return fast.start(box.target(step->a, as<u32>(slots[step->b])), slots + step->to, step + 1);
    } else if constexpr (Op == step::size) {
        slots[step->to] = box.memory_.size() / 65'536;
    } else if constexpr (Op == step::grow) {
        slots[step->to] = box.grow(as<u32>(slots[step->a]));
    } else if constexpr (Op == step::copy || Op == step::fill) {
        const auto size = as<u32>(slots[step->c]);
        box.burn(size / 64);
        if constexpr (Op == step::copy) box.copy(as<u32>(slots[step->a]), as<u32>(slots[step->b]), size);
        else box.fill(as<u32>(slots[step->a]), as<std::uint8_t>(slots[step->b]), size);
    } else if constexpr (Op == step::saturate) {
        slots[step->to] = saturate(step->b, slots[step->a]);
    } else {
        throw Trap("the program gave up");                   // and numbers that the translator never uses
    }
    return step + 1;
}

constinit const std::array<Box::Fast::Run, step::count> Box::Fast::table = []<std::size_t... Ops>(std::index_sequence<Ops...>) {
    return std::array<Run, step::count>{&Fast::run<static_cast<unsigned>(Ops)>...};
}(std::make_index_sequence<step::count>());

// The parameters are on the stack already, from top_ on. That's also where the result goes.
void Box::run_fast(std::uint32_t function) {
    Fast fast{.box = *this, .returns = {}};
    depth_++;
    const Step* step = fast.start(function, stack_.data() + top_, nullptr);
    while (step != nullptr) step = Fast::table[step->op](fast, step);
}
```
:::

:::solution box/translate.hpp and box/translate.cpp
```cpp
// translate.hpp - from the instructions in the file to steps that run faster
#ifndef BOX_TRANSLATE_HPP
#define BOX_TRANSLATE_HPP

#include <cstdint>
#include <vector>

#include "box/check.hpp"

// All numbers a function works with are in slots: first the parameters, then the other local variables, then the stack.
// The numbers 0x28 to 0x3e and 0x45 to 0xc4 are the instructions from the file. The rest is ours.
struct Step {
    std::uint16_t op = 0;
    std::uint32_t to = 0;            // slots
    std::uint32_t a = 0;
    std::uint32_t b = 0;             // or the lower half of a number
    std::uint32_t c = 0;             // or its upper half
    std::uint64_t number() const { return b | std::uint64_t{c} << 32; }
};

namespace step {
inline constexpr std::uint16_t with_number = 0x100;          // plus an instruction: b isn't a slot, but the number itself
inline constexpr std::uint16_t jump_if = 0x200;              // plus a comparison, maybe with a number: go to the step `to` if it's right
inline constexpr std::uint16_t jump_unless = 0x400;
enum Own : std::uint16_t {
    burn = 0x600,                                            // b: fuel for all instructions up to the next label or jump
    move, constant, select, get_global, set_global,
    jump, leave, table, give, finish,                        // leave: move a value, then jump. give: finish with a value.
    call, call_entry,
    size, grow, copy, fill, saturate, give_up,
    count
};
}  // namespace step

struct Translated {
    std::vector<Step> steps;
    std::uint32_t parameters = 0;
    std::uint32_t locals = 0;                                // without the parameters
    std::size_t highest = 0;
};

std::vector<Translated> translate(const Program& program);

#endif
```

```cpp
// translate.cpp
#include "box/translate.hpp"

#include <algorithm>
#include <optional>
#include <utility>

#include "box/calc.hpp"
#include "box/ops.hpp"

namespace {

constexpr std::uint32_t none = UINT32_MAX;

class Translator {
public:
    Translator(const Program& program, std::size_t index, std::vector<std::uint32_t>& waiting)
        : waiting_(waiting), program_(program), function_(program.module().functions[index]), checked_(program.checked(index)), in_(function_.code, function_.place) {
        out_.parameters = static_cast<std::uint32_t>(checked_.signature->takes.size());
        out_.locals = count_of(function_.locals);
        out_.highest = checked_.highest;
        first_ = out_.parameters + out_.locals;
        if (waiting_.size() < first_) waiting_.resize(first_, none);
    }

    Translated run() {
        open(&checked_.blocks.front(), false);
        while (!open_.empty()) one();
        while (!stack_.empty()) pop();                       // leaves nothing in waiting_ for the next function
        return std::move(out_);
    }

private:
    struct Operand {                 // a value on the stack that may not be in its own slot yet
        enum class Where : std::uint8_t { home, local, number } where = Where::home;
        std::uint32_t local = 0;
        std::uint32_t before = none; // the next lower operand that waits in the same local variable
        Value number = 0;
    };

    struct Open {
        const Block* block = nullptr;
        bool loop = false;
        std::size_t height = 0;
        std::uint32_t start = 0;                             // the first step of a loop
        std::vector<std::uint32_t> jumps;                    // steps that go to the end, which we don't know yet
        std::optional<std::uint32_t> otherwise;              // the step that goes to the else
    };

    std::uint32_t here() const { return static_cast<std::uint32_t>(out_.steps.size()); }
    std::uint32_t home(std::size_t position) const { return first_ + static_cast<std::uint32_t>(position); }

    Step& emit(unsigned op, std::uint32_t to = 0, std::uint32_t a = 0, std::uint32_t b = 0, std::uint32_t c = 0) {
        out_.steps.push_back({static_cast<std::uint16_t>(op), to, a, b, c});
        return out_.steps.back();
    }

    // Steps that jump keep their target in `to`, or in `b` if `to` is used
    static std::uint32_t& target_of(Step& step) { return step.op == step::leave ? step.b : step.to; }

    // A place that jumps can go to. Fuel is counted from here on, and the step before may not be changed any more.
    std::uint32_t label() {
        burn_ = here();
        result_ = none;
        emit(step::burn);
        return burn_;
    }

    // ---- the stack ----

    void push_home() { stack_.push_back({}); }

    void push_result(unsigned op, std::uint32_t a = 0, std::uint32_t b = 0, std::uint32_t c = 0) {
        result_ = here();
        emit(op, home(stack_.size()), a, b, c);
        push_home();
    }

    Operand pop() {
        const Operand operand = stack_.back();
        stack_.pop_back();
        if (operand.where == Operand::Where::local) waiting_[operand.local] = operand.before;
        settled_ = std::min(settled_, stack_.size());
        return operand;
    }

    // Makes sure that the value at this position is in its own slot
    void settle(std::size_t position) {
        Operand& operand = stack_[position];
        if (operand.where == Operand::Where::local) emit(step::move, home(position), operand.local);
        if (operand.where == Operand::Where::number) emit_number(home(position), operand.number);
        operand.where = Operand::Where::home;
    }

    void settle_all() {
        for (std::size_t i = settled_; i < stack_.size(); i++) {
            if (stack_[i].where == Operand::Where::local) waiting_[stack_[i].local] = none;    // all of them are settled now
            settle(i);
        }
        settled_ = stack_.size();
    }

    void emit_number(std::uint32_t to, Value number) {
        emit(step::constant, to, 0, static_cast<std::uint32_t>(number), static_cast<std::uint32_t>(number >> 32));
    }

    // Takes the top value and says in which slot it is
    std::uint32_t pop_slot() {
        const Operand operand = pop();
        if (operand.where == Operand::Where::local) return operand.local;
        if (operand.where == Operand::Where::number) emit_number(home(stack_.size()), operand.number);
        return home(stack_.size());
    }

    // Did the last step calculate exactly the top value? Then we can still change where it goes.
    bool fresh() const {
        return stack_.back().where == Operand::Where::home && result_ != none && result_ + 1 == here() && out_.steps.back().to == home(stack_.size() - 1);
    }

    // This variable is about to change. Whoever still waits for its old value gets it now.
    void save(std::uint32_t local) {
        for (std::uint32_t position = std::exchange(waiting_[local], none); position != none;) {
            const std::uint32_t next = stack_[position].before;
            settle(position);
            position = next;
        }
    }

    void set_local(std::uint32_t local) {
        const bool redirect = fresh();
        const Operand operand = pop();
        const std::uint32_t slot = operand.where == Operand::Where::local ? operand.local : home(stack_.size());
        save(local);
        if (operand.where == Operand::Where::number) {
            emit_number(local, operand.number);
        } else if (redirect && result_ + 1 == here()) {
            out_.steps.back().to = local;                    // the step before writes to the variable itself
        } else if (slot != local) {
            emit(step::move, local, slot);
        }
        result_ = none;
    }

    void get_local(std::uint32_t local) {
        stack_.push_back({Operand::Where::local, local, waiting_[local], 0});
        waiting_[local] = static_cast<std::uint32_t>(stack_.size() - 1);
    }

    // ---- blocks and jumps ----

    void open(const Block* block, bool loop) {
        settle_all();
        open_.push_back({block, loop, stack_.size(), 0, {}, {}});
        open_.back().start = label();
    }

    void jump(std::uint32_t depth) {
        Open& block = open_[open_.size() - 1 - depth];
        const bool value = !block.loop && block.block->gives == 1;
        if (depth + 1 == open_.size()) {                     // out of the function
            if (value) emit(step::give, 0, pop_slot());
            else emit(step::finish);
            return;
        }
        if (value) {
            const std::uint32_t slot = pop_slot();
            emit(step::leave, home(block.height), slot);
        } else {
            emit(step::jump);
        }
        aim(here() - 1, block);
    }

    void aim(std::uint32_t step, Open& block) {
        if (block.loop) target_of(out_.steps[step]) = block.start;
        else block.jumps.push_back(step);
    }

    // Jumps if the top value is (or isn't) 0. The caller fills in the target.
    std::uint32_t branch(bool if_true) {
        const bool fuse = fresh();
        const std::uint32_t slot = pop_slot();
        const unsigned kind = if_true ? step::jump_if : step::jump_unless;
        const unsigned last = out_.steps.back().op;
        const unsigned plain = last & 0xffu;
        if (fuse && last < 0x200 && plain >= 0x45 && plain <= 0x66) {
            out_.steps.back().op = static_cast<std::uint16_t>(kind + last);                    // compare and jump in one step
        } else {
            emit(kind + step::with_number + 0x47, 0, slot);  // i32.ne with 0
        }
        result_ = none;
        return here() - 1;
    }

    void branch_to(std::uint32_t depth) {
        Open& block = open_[open_.size() - 1 - depth];
        const bool value = !block.loop && block.block->gives == 1;
        if (!value && depth + 1 != open_.size()) {
            aim(branch(true), block);
        } else {
            settle_all();                                    // the value stays on the stack, whether we jump or not
            const std::uint32_t around = branch(false);
            const Operand top = value ? stack_.back() : Operand{};
            jump(depth);
            if (value) stack_.push_back(top);
            settled_ = stack_.size();
            out_.steps[around].to = here();
        }
        label();
    }

    void branch_table() {
        const std::uint32_t count = in_.u32();
        const std::uint32_t slot = pop_slot();
        settle_all();
        emit(step::table, 0, slot, count);
        for (std::uint32_t i = 0; i <= count; i++) {
            const Operand top = stack_.empty() ? Operand{} : stack_.back();
            const std::size_t height = stack_.size();
            jump(in_.u32());                                 // one step each
            if (stack_.size() < height) stack_.push_back(top);
        }
        rest_is_unreachable();
    }

    // Goes on at the else or the end of this block. What's in between is never run.
    void rest_is_unreachable() {
        const Open& block = open_.back();
        const std::size_t place = block.otherwise && block.block->other != 0 ? block.block->other : block.block->end;
        in_ = Reader(function_.code, function_.place);
        in_.take(place - 1);                                 // before the `else` or `end`
        while (stack_.size() > block.height) pop();
        for (std::uint32_t i = 0; i < block.block->gives; i++) push_home();
        settled_ = stack_.size();
        reachable_ = false;
    }

    void otherwise() {
        Open& block = open_.back();
        settle_all();                                        // the result goes where everybody expects it
        if (reachable_) {
            emit(step::jump);
            block.jumps.push_back(here() - 1);
        }
        while (stack_.size() > block.height) pop();
        out_.steps[*std::exchange(block.otherwise, std::nullopt)].to = label();
        reachable_ = true;
    }

    void end() {
        if (open_.size() == 1) {                             // of the function
            if (reachable_) jump(0);
            open_.pop_back();
            return;
        }
        settle_all();                                        // the result goes where everybody expects it
        const Open block = std::move(open_.back());
        open_.pop_back();
        const std::uint32_t place = label();
        for (const std::uint32_t step : block.jumps) target_of(out_.steps[step]) = place;
        if (block.otherwise) out_.steps[*block.otherwise].to = place;                          // an if without else
        reachable_ = true;
    }

    const Block* block_here() const { return &*std::ranges::lower_bound(checked_.blocks, in_.at(), {}, &Block::begin); }

    void call(unsigned op, const Signature& signature, std::uint32_t what, std::uint32_t entry = 0) {
        settle_all();
        for (std::size_t i = 0; i < signature.takes.size(); i++) pop();
        emit(op, home(stack_.size()), what, entry);
        if (!signature.gives.empty()) push_home();
        result_ = none;
    }

    void one();
    void newer();

    std::vector<std::uint32_t>& waiting_;                    // for each local variable, the highest operand that's still in it
    const Program& program_;
    const Function& function_;
    const Checked& checked_;
    Reader in_;
    Translated out_;
    std::uint32_t first_ = 0;                                // slot of the stack
    std::vector<Operand> stack_;
    std::size_t settled_ = 0;                                // so many operands at the bottom are in their own slots
    std::vector<Open> open_;
    std::uint32_t burn_ = 0;                                 // the step that burns the fuel for this part
    std::uint32_t result_ = none;                            // the last step that wrote to a slot of the stack
    bool reachable_ = true;
};

void Translator::one() {
    const std::uint8_t op = in_.byte();
    if (reachable_) out_.steps[burn_].b++;
    if (const auto shape = simple(op)) {
        if (shape->count == 1) {
            push_result(op, pop_slot());
        } else if (stack_.back().where == Operand::Where::number) {
            const Value number = pop().number;
            const std::uint32_t a = pop_slot();
            push_result(step::with_number + op, a, static_cast<std::uint32_t>(number), static_cast<std::uint32_t>(number >> 32));
        } else {
            const std::uint32_t b = pop_slot();
            push_result(op, pop_slot(), b);
        }
        return;
    }
    if (const auto how = access(op)) {
        in_.u32();
        const std::uint32_t offset = in_.u32();
        if (how->store) {
            const std::uint32_t value = pop_slot();
            emit(op, 0, pop_slot(), offset, value);
        } else {
            push_result(op, pop_slot(), offset);
        }
        return;
    }
    switch (op) {
        case 0x00:                                           // unreachable
            emit(step::give_up);
            rest_is_unreachable();
            break;
        case 0x01: break;                                    // nop
        case 0x02:                                           // block
        case 0x03:                                           // loop
            in_.byte();
            open(block_here(), op == 0x03);
            break;
        case 0x04: {                                         // if
            in_.byte();
            settle_all();
            const std::uint32_t step = branch(false);
            open(block_here(), false);
            open_.back().otherwise = step;
            break;
        }
        case 0x05: otherwise(); break;                       // else
        case 0x0b: end(); break;                             // end
        case 0x0c:                                           // br
            jump(in_.u32());
            rest_is_unreachable();
            break;
        case 0x0d: branch_to(in_.u32()); break;              // br_if
        case 0x0e: branch_table(); break;                    // br_table
        case 0x0f:                                           // return
            jump(static_cast<std::uint32_t>(open_.size() - 1));
            rest_is_unreachable();
            break;
        case 0x10: {                                         // call
            const std::uint32_t index = in_.u32();
            call(step::call, program_.signature(index), index);
            break;
        }
        case 0x11: {                                         // call_indirect
            const std::uint32_t signature = in_.u32();
            in_.byte();
            const std::uint32_t entry = pop_slot();
            call(step::call_entry, program_.module().signatures[signature], signature, entry);
            break;
        }
        case 0x1a: pop(); break;                             // drop
        case 0x1b: {                                         // select
            const std::uint32_t condition = pop_slot();
            const std::uint32_t b = pop_slot();
            push_result(step::select, pop_slot(), b, condition);
            break;
        }
        case 0x20: get_local(in_.u32()); break;
        case 0x21: set_local(in_.u32()); break;
        case 0x22: {                                         // local.tee
            const std::uint32_t local = in_.u32();
            set_local(local);
            get_local(local);
            break;
        }
        case 0x23: push_result(step::get_global, in_.u32()); break;
        case 0x24: {
            const std::uint32_t index = in_.u32();
            emit(step::set_global, 0, pop_slot(), index);
            break;
        }
        case 0x3f: in_.byte(); push_result(step::size); break;
        case 0x40: in_.byte(); push_result(step::grow, pop_slot()); break;
        case 0x41: stack_.push_back({Operand::Where::number, 0, none, bits(in_.s32())}); break;
        case 0x42: stack_.push_back({Operand::Where::number, 0, none, bits(in_.s64())}); break;
        case 0x43: stack_.push_back({Operand::Where::number, 0, none, in_.f32()}); break;
        case 0x44: stack_.push_back({Operand::Where::number, 0, none, in_.f64()}); break;
        default: newer(); break;
    }
}

void Translator::newer() {
    const std::uint32_t more = in_.u32();
    if (more < 8) {
        push_result(step::saturate, pop_slot(), more);
        return;
    }
    in_.take(more == 10 ? 2 : 1);
    const std::uint32_t size = pop_slot();
    const std::uint32_t second = pop_slot();
    emit(more == 10 ? step::copy : step::fill, 0, pop_slot(), second, size);
}

}  // namespace

std::vector<Translated> translate(const Program& program) {
    std::vector<Translated> all;
    std::vector<std::uint32_t> waiting;
    all.reserve(program.module().functions.size());
    for (std::size_t i = 0; i < program.module().functions.size(); i++) all.push_back(Translator(program, i, waiting).run());
    return all;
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

// What a program in the box may do: write a text, and read what we give it. There is no file, no network and no clock.
Offer offer() {
    using enum Type;
    Offer offer;
    offer.functions[{"box", "write"}] = {{{i32, i32}, {}}, [](Box& box, std::span<const Value> values) -> std::optional<Value> {
        const auto text = box.memory(as<std::uint32_t>(values[0]), as<std::uint32_t>(values[1]));
        box.burn(text.size() * 8);                           // or a program without much fuel could still fill the disk
        std::print("{}", harmless(std::string(text.begin(), text.end())));
        return std::nullopt;
    }};
    offer.functions[{"box", "read"}] = {{{i32, i32}, {i32}}, [](Box& box, std::span<const Value> values) -> std::optional<Value> {
        const auto room = box.memory(as<std::uint32_t>(values[0]), as<std::uint32_t>(values[1]));
        box.burn(room.size() / 8);
        return std::fread(room.data(), 1, room.size(), stdin);
    }};
    return offer;
}

struct Options {
    Limits limits;
    Box::Way way = Box::Way::fast;
    bool fuel = false;                                       // tell how much it took
};

int run(const std::string& path, const std::string& name, std::span<const std::string> texts, const Options& options) {
    Box box(std::make_shared<Program>(check(read_module(load(path)))), offer(), options.limits, options.way);
    const Signature* const signature = box.find(name);
    if (signature == nullptr) throw std::invalid_argument(std::format("the program offers no function {}", harmless(name)));
    if (signature->takes.size() != texts.size()) throw std::invalid_argument(std::format("{} is {}", harmless(name), text_of(*signature)));
    std::vector<Value> values;
    for (std::size_t i = 0; i < texts.size(); i++) values.push_back(value_from(texts[i], signature->takes[i]));
    const std::optional<Value> result = box.call(name, values);
    if (result) std::println("{}", text_of(*result, signature->gives.front()));
    if (options.fuel) std::println(stderr, "fuel: {}", options.limits.fuel - box.fuel());
    return 0;
}

constexpr std::string_view usage = R"(cinderbox inspect FILE                      what's in this program?
cinderbox check FILE                        is it safe to run?
cinderbox run [OPTIONS] FILE FUNCTION [VALUES]
    --fuel N     stop after about N instructions, and say how many it took
    --pages N    at most N pages of memory with 64 KB each
    --slow       with the careful interpreter
)";

int start(std::vector<std::string> words) {
    if (words.size() == 2 && words[0] == "inspect") return inspect(words[1]);
    if (words.size() == 2 && words[0] == "check") return check_file(words[1]);
    if (!words.empty() && words[0] == "run") {
        Options options;
        std::size_t at = 1;
        for (; at < words.size() && words[at].starts_with("--"); at++) {
            if (words[at] == "--slow") {
                options.way = Box::Way::careful;
                continue;
            }
            if (at + 1 == words.size()) break;
            if (words[at] == "--fuel") {
                options.limits.fuel = number_from<std::uint64_t>(words[++at]);
                options.fuel = true;
            } else if (words[at] == "--pages") {
                options.limits.pages = number_from<std::uint32_t>(words[++at]);
            } else {
                break;
            }
        }
        if (words.size() >= at + 2 && !words[at].starts_with("--")) return run(words[at], words[at + 1], std::span(words).subspan(at + 2), options);
    }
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

:::solution tests/random_program.hpp
```cpp
// random_program.hpp - valid programs that nobody would write, made from a number
#ifndef TESTS_RANDOM_PROGRAM_HPP
#define TESTS_RANDOM_PROGRAM_HPP

#include <cstdint>
#include <iterator>
#include <random>
#include <vector>

#include "tests/build.hpp"

// Every program ends, because its loops count down and functions only call functions behind them. It may end with a trap.
// Bits of "not a number" may differ between runtimes, so `clean` makes them all the same before a program can see them.
class RandomProgram {
public:
    explicit RandomProgram(std::uint64_t seed) : random_(seed) {}

    // Offers "run": () -> i64, a memory "memory", and globals "a" (i32) and "b" (f64)
    Code make() {
        const Code type_run = {0x60, 0, 1, i64};
        const Code type_work = {0x60, 3, i32, i64, f64, 1, i32};
        std::vector<Code> bodies = {body({0}, {0x41, 5, 0x42, 0x79, 0x44, 0, 0, 0, 0, 0, 0, 4, 0x40, 0x10, 1, 0xad})};
        std::vector<Code> kinds = {{0}};
        for (function_ = 1; function_ <= workers; function_++) {
            bodies.push_back(worker());
            kinds.push_back({1});
        }
        const Code clean = {0x20, 0, 0x44, 0, 0, 0, 0, 0, 0, 0xf8, 0x7f, 0x20, 0, 0x20, 0, 0x61, 0x1b};
        bodies.push_back(body({0}, clean));                  // (f64) -> f64
        kinds.push_back({2});
        return file({
            section(1, list({type_run, type_work, {0x60, 1, f64, 1, f64}})), section(3, list(kinds)), section(4, list({{0x70, 0, workers + 1}})),
            section(5, list({{1, 1, 3}})), section(6, list({{i32, 1, 0x41, 7, 0x0b}, {f64, 1, 0x44, 0, 0, 0, 0, 0, 0, 0, 0x40, 0x0b}})),
            section(7, list({text("run") + Code{0, 0}, text("memory") + Code{2, 0}, text("a") + Code{3, 0}, text("b") + Code{3, 1}})),
            section(9, list({Code{0, 0x41, 2, 0x0b} + list({{2}, {3}, {4}})})),
            section(10, list(bodies)),
        });
    }

private:
    static constexpr std::uint8_t workers = 4;
    static constexpr std::uint8_t types[] = {i32, i64, f32, f64};

    std::uint32_t pick(std::uint32_t below) { return static_cast<std::uint32_t>(random_() % below); }
    std::uint8_t between(int first, int last) { return static_cast<std::uint8_t>(first + static_cast<int>(pick(static_cast<std::uint32_t>(last - first + 1)))); }

    // Local variables: 0-2 the parameters (i32 i64 f64), then two of every type, then counters for loops that nothing else may touch
    std::uint8_t local(std::uint8_t type) {
        const std::uint8_t own = static_cast<std::uint8_t>(3 + 2 * (i32 - type) + static_cast<int>(pick(2)));
        if (type == f32 || pick(3) != 0) return own;
        return type == i32 ? 0 : type == i64 ? 1 : 2;
    }

    template <typename... Bytes>
    void put(Bytes... bytes) { (code_.push_back(static_cast<std::uint8_t>(bytes)), ...); }
    void put(const Code& code) { code_.insert(code_.end(), code.begin(), code.end()); }

    Code worker() {
        code_.clear();
        loops_ = 0;
        budget_ = 60;
        for (std::uint32_t i = 2 + pick(5); i > 0; i--) statement(3);
        expression(i32, 4);
        const Code locals = list({{2, i32}, {2, i64}, {2, f32}, {2, f64}, {static_cast<std::uint8_t>(loops_ + 1), i32}});
        return body(locals, code_);
    }

    void constant(std::uint8_t type) {
        static constexpr std::int64_t interesting[] = {0, 1, -1, 2, 7, 31, 32, 63, 64, 127, 255, 256, 65'535, 65'536, INT32_MAX, INT32_MIN, INT64_MAX, INT64_MIN};
        const std::int64_t number = pick(3) != 0 ? interesting[pick(std::size(interesting))] : static_cast<std::int64_t>(random_());
        put(type == i32 ? 0x41 : 0x42);
        put(leb_signed(type == i32 ? static_cast<std::int32_t>(number) : number));
        if (type == f32) put(0xb4);                          // converted, so it's always a number
        if (type != f64) return;
        if (pick(4) == 0) put(0xbf, 0x10, workers + 1);      // or any bits
        else put(0xb9);
    }

    void address(int depth) {
        expression(i32, depth);
        if (pick(16) != 0) put(0x41, 0xff, 0xff, 3, 0x71);   // mostly inside of the first page
    }

    // A block with a value, from which one can jump in the middle
    void block(std::uint8_t type, int depth) {
        put(0x02, type);
        expression(type, depth);
        if (pick(2) == 0) {
            expression(i32, depth);
            put(0x0d, 0);
        }
        if (pick(2) == 0) {
            put(0x1a);
            statement(depth);
            expression(type, depth);
        }
        if (pick(4) == 0) put(0x0c, 0);
        put(0x0b);
    }

    void expression(std::uint8_t type, int depth) {
        if (depth <= 0 || budget_ <= 0) {
            if (pick(2) == 0) constant(type);
            else put(0x20, local(type));
            return;
        }
        budget_--;
        depth--;
        switch (pick(12)) {
            case 0: put(0x20, local(type)); return;
            case 1:
                expression(type, depth);
                put(0x22, local(type));                      // local.tee
                return;
            case 2: block(type, depth); return;
            case 3:
                expression(i32, depth);
                put(0x04, type);
                expression(type, depth);
                put(0x05);
                expression(type, depth);
                put(0x0b);
                return;
            case 4:
                expression(type, depth);
                expression(type, depth);
                expression(i32, depth);
                put(0x1b);
                return;
            case 5: load(type, depth); return;
            case 6:                                          // a value waits on the stack while variables change
                put(0x20, local(type));
                statement(depth);
                expression(type, depth);
                put(type == i32 ? 0x6b : type == i64 ? 0x7d : type == f32 ? 0x93 : 0xa1);
                return;
            default: break;
        }
        switch (type) {
            case i32: whole32(depth); break;
            case i64: whole64(depth); break;
            case f32: small_fraction(depth); break;
            default: fraction(depth); break;
        }
    }

    // One value of this type, or two, and an instruction between these two numbers
    void one(std::uint8_t type, int depth, int first, int last) {
        expression(type, depth);
        put(between(first, last));
    }
    void two(std::uint8_t type, int depth, int first, int last) {
        expression(type, depth);
        one(type, depth, first, last);
    }

    void small_fraction(int depth) {
        switch (pick(4)) {
            case 0: one(f32, depth, 0x8b, 0x91); break;
            case 1: one(f64, depth, 0xb6, 0xb6); break;
            case 2: one(i32, depth, 0xb2, 0xb3); break;
            default: two(f32, depth, 0x92, 0x97); break;
        }
    }

    void fraction(int depth) {
        switch (pick(6)) {
            case 0: one(f64, depth, 0x99, 0x9f); break;
            case 1: one(f32, depth, 0xbb, 0xbb); break;
            case 2: one(i32, depth, 0xb7, 0xb8); break;
            case 3: one(i64, depth, 0xb9, 0xba); break;
            case 4:
                expression(f64, depth);
                expression(f64, depth);
                put(0x10, workers + 1, 0xa6);                // copysign takes the sign of anything, so that has to be clean
                break;
            default: two(f64, depth, 0xa0, 0xa5); break;
        }
    }

    void whole32(int depth) {
        switch (pick(12)) {
            case 0: one(i32, depth, 0x45, 0x45); break;
            case 1: one(i64, depth, 0x50, 0x50); break;
            case 2: two(i64, depth, 0x51, 0x5a); break;
            case 3: two(f32, depth, 0x5b, 0x60); break;
            case 4: two(f64, depth, 0x61, 0x66); break;
            case 5: one(i32, depth, 0x67, 0x69); break;
            case 6: one(i64, depth, 0xa7, 0xa7); break;
            case 7:
                expression(f64, depth);
                if (pick(8) == 0) put(between(0xaa, 0xab));  // may trap
                else put(0xfc, between(2, 3));
                break;
            case 8:
                if (pick(2) == 0) put(0x23, 0);
                else put(0x3f, 0);
                break;
            case 9: call(depth); break;
            case 10: one(i32, depth, 0xc0, 0xc1); break;
            default:
                switch (pick(8)) {
                    case 0: two(i32, depth, 0x6d, 0x70); break;                                // divisions
                    case 1: case 2: two(i32, depth, 0x46, 0x4f); break;
                    case 3: case 4: two(i32, depth, 0x6a, 0x6c); break;
                    default: two(i32, depth, 0x71, 0x78); break;
                }
        }
    }

    void whole64(int depth) {
        switch (pick(8)) {
            case 0: one(i64, depth, 0x79, 0x7b); break;
            case 1: one(i32, depth, 0xac, 0xad); break;
            case 2:
                expression(f64, depth);
                put(0xfc, between(6, 7));
                break;
            case 3:
                expression(f64, depth);
                put(0x10, workers + 1, 0xbd);
                break;
            case 4: one(i64, depth, 0xc2, 0xc4); break;
            case 5: two(i64, depth, 0x83, 0x8a); break;
            default:
                if (pick(8) == 0) two(i64, depth, 0x7f, 0x82);
                else two(i64, depth, 0x7c, 0x7e);
        }
    }

    void call(int depth) {
        if (function_ >= workers || pick(3) != 0) {
            expression(i32, depth);
            return;
        }
        expression(i32, depth);
        expression(i64, depth);
        expression(f64, depth);
        if (function_ == 1 && pick(2) == 0) {                // through the table. Sometimes the entry is empty, or none at all.
            put(0x41, pick(8) == 0 ? between(0, 9) : between(2, 4), 0x11, 1, 0);
        } else {
            put(0x10, between(function_ + 1, workers));
        }
    }

    void load(std::uint8_t type, int depth) {
        address(depth);
        const bool whole = pick(2) == 0;
        switch (type) {
            case i32: put(whole ? 0x28 : between(0x2c, 0x2f)); break;
            case i64: put(whole ? 0x29 : between(0x30, 0x35)); break;
            default: put(type == f32 ? 0x2a : 0x2b); break;
        }
        put(0);
        put(leb(pick(300)));
    }

    void store(std::uint8_t type, int depth) {
        address(depth);
        expression(type, depth);
        const bool whole = pick(2) == 0;
        switch (type) {
            case i32: put(whole ? 0x36 : between(0x3a, 0x3b)); break;
            case i64: put(whole ? 0x37 : between(0x3c, 0x3e)); break;
            default: put(0x10, workers + 1, 0x39); break;
        }
        put(0);
        put(leb(pick(300)));
    }

    void statement(int depth) {
        if (budget_ <= 0) return;
        budget_--;
        switch (pick(9)) {
            case 0:
                expression(i32, depth);
                put(0x24, 0);
                return;
            case 1:
                expression(f64, depth);
                put(0x10, workers + 1, 0x24, 1);
                return;
            case 2: store(i32, depth); return;
            case 3: store(i64, depth); return;
            case 4: store(f64, depth); return;
            case 5: {                                        // a loop that counts down
                if (depth <= 0 || loops_ >= 6) return;
                const int counter = 11 + loops_++;
                put(0x41, between(1, 9), 0x21, counter, 0x03, 0x40);
                statement(depth - 1);
                statement(depth - 1);
                put(0x20, counter, 0x41, 1, 0x6b, 0x22, counter, 0x0d, 0, 0x0b);
                return;
            }
            case 6:                                          // a table of jumps
                put(0x02, 0x40, 0x02, 0x40, 0x02, 0x40);
                expression(i32, depth - 1);
                put(0x0e, 2, 0, 1, 2, 0x0b);
                statement(depth - 1);
                put(0x0c, between(0, 1), 0x0b);
                statement(depth - 1);
                put(0x0b);
                return;
            case 7:
                if (pick(3) != 0) break;
                if (pick(2) == 0) {
                    put(0x41, between(0, 2), 0x40, 0, 0x1a); // memory.grow
                    return;
                }
                address(0);
                address(0);
                expression(i32, 0);
                put(0x41, 0xff, 1, 0x71);                    // at most 255 bytes
                if (pick(2) == 0) put(0xfc, 10, 0, 0);
                else put(0xfc, 11, 0);
                return;
            default: break;
        }
        const std::uint8_t type = types[pick(4)];
        expression(type, depth);
        put(0x21, local(type));
    }

    std::mt19937_64 random_;
    std::uint8_t function_ = 0;
    int loops_ = 0;
    Code code_;
    int budget_ = 0;
};

#endif
```
:::

:::solution tests/test_both.cpp
```cpp
// test_both.cpp - the careful way and the fast way have to agree, on programs that nobody chose
#include <algorithm>
#include <charconv>
#include <filesystem>
#include <format>
#include <fstream>
#include <memory>
#include <string>
#include <string_view>

#include "box/box.hpp"
#include "tests/check.hpp"
#include "tests/random_program.hpp"

namespace {

// Everything that one can see from outside after the program has run
std::string story(const std::shared_ptr<const Program>& program, Box::Way way) {
    Box box(program, Offer{}, {.pages = 3, .depth = 100, .fuel = 10'000'000}, way);
    std::string result;
    try {
        result = std::to_string(box.call("run", {}).value());
        result += std::format(" fuel {}", box.fuel());
    } catch (const Trap& trap) {
        result = trap.what();
    }
    if (result == "out of fuel") return result;              // the two may stop at different places
    std::uint64_t sum = 0;
    std::uint32_t size = 0;
    for (std::uint32_t pages = 1; pages <= 3; pages++) {
        try {
            box.memory(pages * 65'536 - 1, 1);
            size = pages * 65'536;
        } catch (const Trap&) {
            break;
        }
    }
    for (const std::uint8_t byte : box.memory(0, size)) sum = sum * 31 + byte;
    return std::format("{} | memory {} {:x} | a {} b {:x}", result, size, sum, box.global("a").second, box.global("b").second);
}

int compare(std::uint64_t first, std::uint64_t count) {
    std::uint64_t traps = 0;
    for (std::uint64_t seed = first; seed < first + count; seed++) {
        const auto program = std::make_shared<Program>(check(read_module(RandomProgram(seed).make())));
        const std::string careful = story(program, Box::Way::careful);
        const std::string fast = story(program, Box::Way::fast);
        if (!careful.contains("fuel ")) traps++;
        if (!check(careful == fast)) {
            std::println("program {}\n  careful: {}\n  fast:    {}", seed, careful, fast);
            return 1;
        }
    }
    std::println("{} programs, the same result with both. {} of them ended with a trap.", count, traps);
    return 0;
}

std::uint64_t number(std::string_view text) {
    std::uint64_t value = 0;
    std::from_chars(text.data(), text.data() + text.size(), value);
    return value;
}

}  // namespace

// test_both [FIRST COUNT]            compares the two
// test_both write FOLDER COUNT       writes the programs into files, for other runtimes, and what we think of them
int main(int argc, char** argv) {
    const std::vector<std::string_view> words(argv + 1, argv + argc);
    if (words.size() == 3 && words[0] == "write") {
        const std::filesystem::path folder(words[1]);
        std::filesystem::create_directories(folder);
        std::ofstream list(folder / "all.txt");
        for (std::uint64_t seed = 0; seed < number(words[2]); seed++) {
            const Code code = RandomProgram(seed).make();
            std::ofstream out(folder / std::format("{}.wasm", seed), std::ios::binary);
            out.write(reinterpret_cast<const char*>(code.data()), static_cast<std::streamsize>(code.size()));
            std::println(list, "{} {}", seed, story(std::make_shared<Program>(check(read_module(code))), Box::Way::fast));
        }
        return list.good() ? 0 : 1;
    }
    if (words.size() == 2) return compare(number(words[0]), number(words[1]));
    compare(1, 3000);
    return result();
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

Box::Way way = Box::Way::fast;                               // main tries all tests with both

std::string run(const Code& instructions, std::int32_t value, const Limits& limits = {}, const Code& locals = {0}) {
    try {
        Box box(program(small(instructions, locals)), Offer{}, limits, way);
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

void test_fuel() {
    const Code ever = {0x03, 0x40, 0x0c, 0, 0x0b, 0x00};
    check(run(ever, 1, {.fuel = 1'000'000}) == "out of fuel");
    // Work that is one instruction for the program, and a lot for us
    const Code fills = {0x03, 0x40, 0x41, 0, 0x41, 0, 0x41, 0x80, 0x80, 0x04, 0xfc, 11, 0, 0x0c, 0, 0x0b, 0x00};
    check(run(fills, 1, {.fuel = 1'000'000}) == "out of fuel");
    Box box(program(small({0x20, 0, 0x41, 1, 0x6a})), Offer{}, {.fuel = 1000});
    const Value one[] = {1};
    box.call("run", one);
    check(box.fuel() < 1000 && box.fuel() > 990);
}

}  // namespace

int main() {
    for (const Box::Way each : {Box::Way::fast, Box::Way::careful}) {
        way = each;
        test_numbers();
        test_blocks();
        test_memory();
        test_depth();
        test_fuel();
    }
    test_outside();
    return result();
}
```
:::

:::solution tests/test_guests.cpp
```cpp
// test_guests.cpp - programs that Clang made, and strangers with bad intentions
#include <algorithm>
#include <fstream>
#include <iterator>
#include <memory>
#include <string>

#include "box/box.hpp"
#include "tests/check.hpp"

namespace {

std::string folder;
std::string input;
std::string output;

Offer offer() {
    using enum Type;
    Offer offer;
    offer.functions[{"box", "write"}] = {{{i32, i32}, {}}, [](Box& box, std::span<const Value> values) -> std::optional<Value> {
        const auto text = box.memory(as<std::uint32_t>(values[0]), as<std::uint32_t>(values[1]));
        box.burn(text.size() * 8);
        output.append(text.begin(), text.end());
        return std::nullopt;
    }};
    offer.functions[{"box", "read"}] = {{{i32, i32}, {i32}}, [](Box& box, std::span<const Value> values) -> std::optional<Value> {
        const auto room = box.memory(as<std::uint32_t>(values[0]), as<std::uint32_t>(values[1]));
        const std::size_t size = std::min(room.size(), input.size());
        std::copy_n(input.begin(), size, room.begin());
        input.erase(0, size);
        return size;
    }};
    return offer;
}

std::shared_ptr<const Program> load(const std::string& name) {
    std::ifstream in(folder + "/" + name, std::ios::binary);
    if (!in) throw std::runtime_error("no file " + name);
    return std::make_shared<Program>(check(read_module({std::istreambuf_iterator<char>(in), std::istreambuf_iterator<char>()})));
}

std::string run(const std::string& file, std::string_view function, std::vector<Value> values = {}) {
    output.clear();
    const Limits limits{.pages = 100, .fuel = 20'000'000};
    std::string result[2];
    for (const Box::Way way : {Box::Way::careful, Box::Way::fast}) {
        const std::string before = input;
        output.clear();
        std::string& here = result[way == Box::Way::fast];
        try {
            Box box(load(file), offer(), limits, way);
            const std::optional<Value> value = box.call(function, values);
            here = value ? std::to_string(*value) : "nothing";
        } catch (const Trap& trap) {
            here = trap.what();
        }
        if (way == Box::Way::careful) input = before;
    }
    check(result[0] == result[1]);
    return result[0];
}

void test_work() {
    input = "one two\nthree  four\tfive\n";
    check(run("words.wasm", "run") == "nothing" && output == "2 lines, 5 words\n");
    check(run("work.wasm", "primes", {10'000}) == "1229");
    check(run("work.wasm", "sort", {1'000}) == "2209033545");
    check(run("work.wasm", "mandel", {40}) == "412");
}

void test_evil() {
    check(run("evil.wasm", "forever") == "out of fuel");
    check(run("evil.wasm", "deeper", {0}).contains("outside"));
    check(run("evil.wasm", "eat") == "100");
    check(run("evil.wasm", "poke", {0xffff'fffe}).contains("outside"));
    check(run("evil.wasm", "leak", {0xffff'ffc0}).contains("outside") && output.empty());
    check(run("evil.wasm", "flood") == "out of fuel" && output.size() < 20'000'000 / 8);
    check(run("evil.wasm", "zero", {0}) == "division by zero");
}

}  // namespace

int main(int argc, char** argv) {
    if (argc != 2) return 2;
    folder = argv[1];
    test_work();
    test_evil();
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
    explicit Tests(Box::Way way) : way_(way) {}
    void one(const std::string& line);
    int passed = 0;
    int left_out = 0;
    int failed = 0;

private:
    std::shared_ptr<Box> open(const std::string& path) {
        return std::make_shared<Box>(std::make_shared<Program>(check(read_module(load(path)))), spectest(), Limits{.stack = 100'000}, way_);
    }
    void refuse(const std::string& why, const std::string& path);
    bool act(const std::string& word, Box& box, const std::string& name, std::istream& words);

    Box::Way way_;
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
    for (const Box::Way way : {Box::Way::careful, Box::Way::fast}) {
        Tests tests(way);
    std::ifstream in(argv[1]);
    for (std::string line; std::getline(in, line);) tests.one(line);
    std::println("{} passed, {} failed, {} left out", tests.passed, tests.failed, tests.left_out);
    check(tests.failed == 0 && tests.passed > 17'000);
    }
    return result();
}
```
:::

## Self-check

> [!CHECK]
> - Why doesn't the stack have to exist while the program runs?
> - What has to happen before a variable changes?
> - Why did 18,644 tests not find the mistake?
> - What makes the slow interpreter valuable now?

## Checkpoint

The box is fast, and the two ways agree. But both were written by you, from the same reading of the same specification. If you've misunderstood a sentence, they agree on the wrong thing. In F3.6 you ask somebody who's never seen your code.
