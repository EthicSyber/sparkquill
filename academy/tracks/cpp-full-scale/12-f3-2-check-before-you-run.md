---
title: "F3.2: Check before you run"
group: "Level 3: Engine (cinderbox)"
summary: Prove that a stranger's program is harmless without running it - follow the types through every instruction, and make it impossible to run a program that hasn't passed.
decks: [cpp]
tags: [cpp, webassembly, validation, secure-coding]
---
## What you'll build

cinderbox gets a judge. It reads the code of every function once, from front to back, and either finds a mistake or knows a lot about it:

```text
$ cinderbox check numbers.wasm
4 functions are fine, and none of them needs more than 3 values
$ cinderbox check no-value.wasm
refused: byte 27: this instruction needs a value, and there is none
$ cinderbox check wrong-type.wasm
refused: byte 35: expected i32, found i64
```

After that, the interpreter in F3.3 can leave out most questions while it runs. They're already answered, for every possible input.

## What you'll learn

- How a stack machine works
- To check a program by running it with types in place of numbers
- What to do with code that's never reached
- "Parse, don't validate": a type that proves that a check has happened

## A computer with a stack

WebAssembly has no registers. An instruction takes its values from a stack, and puts its result there. `2 + 3` is:

```text
i32.const 2     | 2
i32.const 3     | 2 3
i32.add         | 5
```

There are four types, `i32`, `i64`, `f32` and `f64`. There are blocks, and a jump can only go to the end of a block around it, or to the start of a loop around it. You can't jump to any address you like. That's what makes the check possible at all.

## Break it: an empty stack

What if a program takes a value and there is none? This machine doesn't ask:

```cpp
// trusting.cpp - runs a program without checking it first
#include <cstdint>
#include <print>
#include <vector>

struct Machine {
    std::uint64_t password = 7'265'111;                      // something of ours that happens to live next to the stack
    std::uint64_t stack[16] = {};
    std::size_t top = 0;

    std::uint64_t run(const std::vector<std::uint8_t>& code) {
        for (std::size_t at = 0; at < code.size(); at++) {
            switch (code[at]) {
                case 0x41: stack[top++] = code[++at]; break;                                   // i32.const
                case 0x6a: top--; stack[top - 1] += stack[top]; break;                         // i32.add
                case 0x1a: top--; break;                                                       // drop
                default: break;
            }
        }
        return stack[top - 1];
    }
};

int main() {
    std::println("2 + 3:  {}", Machine().run({0x41, 2, 0x41, 3, 0x6a}));
    std::println("nothing: {}", Machine().run({}));
    Machine machine;
    std::println("drop, 1: {}", machine.run({0x1a, 0x41, 1}));
    std::println("our password is now {}", machine.password);
}
```

```text
$ ./trusting
2 + 3:  5
nothing: 7265111
drop, 1: 1
our password is now 1
```

The second program is empty. It returns what's on top of the stack, there's nothing, and so it gets **what lies next to the stack in our memory**. Here that's a password. The third one goes further. It drops a value that isn't there, so the stack begins one place lower, and its next value overwrites the password.

That's a complete escape from the box: it reads and writes our memory, with three instructions. No array was too small. The program just did something that makes no sense.

You could ask before every single `pop` whether there's a value. It works, and it costs time in each of the billions of instructions that a program runs. The other way is to look at the code **once**.

## Step 1: run it with types

The checker does the same as the machine, except that its stack holds types and not numbers. At `i32.add`, two values of type `i32` have to be there, and one `i32` comes back. It doesn't matter which numbers they are:

```cpp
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
```

128 instructions only calculate. For them, a small table in `box/ops.hpp` says what they take and what they give, so one `if` handles all of them. A mistake in that table would be a hole, and it's far easier to compare a table with the specification than 128 pieces of code.

## Step 2: blocks have a floor

Inside a block, only the values that the block itself has put on the stack count. It can't take one from outside. So each open block remembers how high the stack was when it began, and `pop` stops there:

```cpp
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
```

At the end, exactly the values that the block promised have to be left. That's why the height of the stack at each place in the code is always the same, no matter how the program got there. Keep that in mind. In F3.5 the whole speed depends on it.

The checker also notes the greatest height, `highest`. The interpreter can then ask **once** per call whether there's enough room, and never again.

## Step 3: code that nobody reaches

After an endless loop, a `return` or a `br`, there can be more code. It will never run. Can we skip it?

No. The specification says it has to be valid, and there's a good reason: if two runtimes disagree about what's reachable, they disagree about what's valid. So the checker goes on, but the stack now gives any type that's asked for. In the code, that's an empty `std::optional<Type>`: a value whose type nobody knows.

```cpp
void never_goes_on() {
    stack_.resize(open_.back().height);
    open_.back().unreachable = true;
}
```

This is where runtimes have had real security holes, because the "any type" is easy to get wrong. The appendix of the specification gives the algorithm in one page. We follow it line by line, and don't invent a better one.

## Step 4: a slow judge is a target

The check has to be fast, even for a file that was made to be slow. Look for work that's larger than the bytes that ask for it. Here's one we found in our own first version. A signature can have 1000 parameters. A `call` is two bytes, and in unreachable code, each one asks for 1000 values, which are all there, because everything is there. So a file of 16 MB needs eight billion pops:

```cpp
void pop(const std::vector<Type>& types) {
    for (std::size_t i = types.size(); i > 0; i--) {
        // Nothing left, and that's fine here. Without this line, a few bytes can ask for a thousand pops that do nothing.
        if (open_.back().unreachable && stack_.size() == open_.back().height) return;
        pop(types[i - 1]);
    }
}
```

Without the `if`, our checker needed **8.4 seconds** for that file. With it, 0.07 seconds. If your box checks programs that people upload, that's the difference between an upload and an attack. In code that can be reached, the problem doesn't exist: somebody has to put 1000 values on the stack first, and each of them costs at least two bytes.

`test_greed` contains such a file, and one with 500,000 blocks inside of each other. If your checker called itself for each block, that one would overflow **our** stack. Our open blocks are in a vector.

## Step 5: a type that proves it

Now the most important part of this lesson, and it's only a few lines:

```cpp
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
```

The constructor is private. Only `check` can make a `Program`. In F3.3, the box will take a `Program`, so a module that wasn't checked can't be run, not even by accident, not even by somebody who joins your project in two years and has never read this lesson. If the type exists, the check has happened.

The idea has a name: **parse, don't validate**. A function `bool is_valid(const Module&)` gives an answer that everybody can ignore. A function that turns a `Module` into a `Program` gives you something you can't get in any other way.

The same goes for changes. `module()` returns a `const` reference, so nobody can add a function after the check.

## Step 6: try to get past it

```cpp
void test_unreachable() {
    fine({0x00});
    fine({0x00, 0x6a});                                      // unreachable, i32.add
    fine({0x20, 0, 0x0f, 0x1a, 0x1a, 0x00});
    check(says({0x00, 0x42, 1}, "expected i32, found i64"));
    check(says({0x00, 0x41, 1, 0x41, 1}, "too many values"));
}
```

```text
$ ctest --test-dir build
1/2 Test #1: test_module ......................   Passed    0.12 sec
2/2 Test #2: test_check .......................   Passed    0.48 sec
100% tests passed, 0 tests failed out of 2
```

To write wrong programs by hand, tell `wat2wasm` not to look:

```bash
echo '(module (func (result i32) (i32.add (i32.const 1))))' > no-value.wat
wat2wasm --no-check no-value.wat -o no-value.wasm
build/cinderbox check no-value.wasm
```

## Practice

**1.** Write three programs that `check` refuses, each for a different reason: a value of the wrong type, a jump that leads too far, and a block that leaves something behind.

:::solution
```wat
(module (func (param i64) (result i32) (local.get 0)))
(module (func (block (br 5))))
(module (func (block (i32.const 1))))
```

Each one goes into its own file:

```text
$ cinderbox check type.wasm
refused: byte 28: expected i32, found i64
$ cinderbox check far.wasm
refused: byte 27: this jump leads out of the function
$ cinderbox check behind.wasm
refused: byte 28: this block leaves too many values behind
```
:::

**2.** The messages name a byte, but not the function. Change that.

:::solution
In `check`, around the line that checks a function:

```cpp
try {
    program.checked_.push_back(FunctionChecker(known, function, here.signatures[function.signature]).run());
} catch (const Invalid& problem) {
    throw Invalid(std::format("function {}, {}", known.functions.size() - here.functions.size() + program.checked_.size(), problem.what()));
}
```

```text
$ cinderbox check wrong-type.wasm
refused: function 1, byte 35: expected i32, found i64
```

Imported functions are counted first, so the number is the one that other tools show, too.
:::

**3.** A colleague says: "We compile all programs ourselves, with Clang. Clang only makes valid modules, so we can switch the check off and start faster." What do you answer?

:::answer
Who makes sure that the file is still the one that Clang made? It may have been on a server, in an e-mail, or on a disk with a bad day. And without the check, one wrong byte isn't a wrong result but foreign access to your memory. The check of a program takes milliseconds. If that's too slow, keep the result: remember the SHA-256 of files that have passed.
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

add_library(flags INTERFACE)
target_compile_options(flags INTERFACE -Wall -Wextra -Wpedantic -Wshadow -Wconversion $<$<BOOL:${STRICT}>:-Werror>)
target_compile_definitions(flags INTERFACE _GLIBCXX_ASSERTIONS _LIBCPP_HARDENING_MODE=_LIBCPP_HARDENING_MODE_FAST)
if(SANITIZE)
  target_compile_options(flags INTERFACE -fsanitize=${SANITIZE} -fno-sanitize-recover=all)
  target_link_options(flags INTERFACE -fsanitize=${SANITIZE})
else()
  target_compile_options(flags INTERFACE -U_FORTIFY_SOURCE -D_FORTIFY_SOURCE=3 -fstack-protector-strong)
endif()

add_library(box STATIC box/reader.cpp box/module.cpp box/check.cpp)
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

struct Checked {                     // what we know about a function after checking it
    const Signature* signature = nullptr;
    std::size_t highest = 0;         // it never has more values on the stack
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
        return result;
    }

private:
    using MaybeType = std::optional<Type>;                   // nothing: code that's never reached may use any type

    struct Open {                                            // a block that hasn't ended yet
        std::uint8_t op = 0;
        std::vector<Type> gives;
        std::size_t height = 0;                              // of the stack when it began
        bool unreachable = false;                            // the rest of it is never run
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
        open_.push_back({op, std::move(gives), stack_.size(), false});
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
            open(op, std::move(block.gives));
            break;
        }
        case 0x0b: {                                         // end
            const Open block = close();
            if (block.op == 0x04 && !block.gives.empty()) fail("an if without else can't give a value");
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

:::solution box/ops.hpp
```cpp
// ops.hpp - what every simple instruction takes and gives
#ifndef BOX_OPS_HPP
#define BOX_OPS_HPP

#include <array>
#include <cstdint>
#include <optional>

#include "box/module.hpp"

struct Simple {
    int count = 0;                   // takes one value or two, both of the same type
    Type takes = Type::i32;
    Type gives = Type::i32;
};

// The instructions 0x45 to 0xc4, which only calculate
constexpr std::optional<Simple> simple(std::uint8_t op) {
    using enum Type;
    struct Group { std::uint8_t last; Simple shape; };
    static constexpr auto groups = std::to_array<Group>({
        {0x45, {1, i32, i32}}, {0x4f, {2, i32, i32}}, {0x50, {1, i64, i32}}, {0x5a, {2, i64, i32}},      // comparisons give an i32
        {0x60, {2, f32, i32}}, {0x66, {2, f64, i32}},
        {0x69, {1, i32, i32}}, {0x78, {2, i32, i32}}, {0x7b, {1, i64, i64}}, {0x8a, {2, i64, i64}},      // arithmetic
        {0x91, {1, f32, f32}}, {0x98, {2, f32, f32}}, {0x9f, {1, f64, f64}}, {0xa6, {2, f64, f64}},
        {0xa7, {1, i64, i32}}, {0xa9, {1, f32, i32}}, {0xab, {1, f64, i32}}, {0xad, {1, i32, i64}},      // from one type to another
        {0xaf, {1, f32, i64}}, {0xb1, {1, f64, i64}}, {0xb3, {1, i32, f32}}, {0xb5, {1, i64, f32}},
        {0xb6, {1, f64, f32}}, {0xb8, {1, i32, f64}}, {0xba, {1, i64, f64}}, {0xbb, {1, f32, f64}},
        {0xbc, {1, f32, i32}}, {0xbd, {1, f64, i64}}, {0xbe, {1, i32, f32}}, {0xbf, {1, i64, f64}},
        {0xc1, {1, i32, i32}}, {0xc4, {1, i64, i64}},
    });
    if (op < 0x45) return std::nullopt;
    for (const Group& group : groups) {
        if (op <= group.last) return group.shape;
    }
    return std::nullopt;
}

struct Access {                      // to the memory
    Type type = Type::i32;
    std::uint32_t size = 0;          // in bytes
    bool with_sign = false;          // a small number that's filled up with its sign
    bool store = false;
};

// The instructions 0x28 to 0x3e
constexpr std::optional<Access> access(std::uint8_t op) {
    using enum Type;
    static constexpr auto all = std::to_array<Access>({
        {i32, 4, false, false}, {i64, 8, false, false}, {f32, 4, false, false}, {f64, 8, false, false},
        {i32, 1, true, false}, {i32, 1, false, false}, {i32, 2, true, false}, {i32, 2, false, false},
        {i64, 1, true, false}, {i64, 1, false, false}, {i64, 2, true, false}, {i64, 2, false, false}, {i64, 4, true, false}, {i64, 4, false, false},
        {i32, 4, false, true}, {i64, 8, false, true}, {f32, 4, false, true}, {f64, 8, false, true},
        {i32, 1, false, true}, {i32, 2, false, true}, {i64, 1, false, true}, {i64, 2, false, true}, {i64, 4, false, true},
    });
    if (op < 0x28 || op > 0x3e) return std::nullopt;
    return all[op - 0x28u];
}

#endif
```
:::

:::solution app/main.cpp
```cpp
// main.cpp - cinderbox, the program
#include <cstdio>
#include <algorithm>
#include <exception>
#include <filesystem>
#include <format>
#include <fstream>
#include <print>
#include <span>
#include <stdexcept>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

#include "box/check.hpp"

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

constexpr std::string_view usage = R"(cinderbox inspect FILE                      what's in this program?
cinderbox check FILE                        is it safe to run?
)";

int start(std::vector<std::string> words) {
    if (words.size() == 2 && words[0] == "inspect") return inspect(words[1]);
    if (words.size() == 2 && words[0] == "check") return check_file(words[1]);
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
    } catch (const std::exception& problem) {
        std::println(stderr, "cinderbox: {}", harmless(problem.what()));
    }
    if (std::fflush(stdout) != 0) return 2;                  // a full disk
    return code;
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

## Self-check

> [!CHECK]
> - How can a program without a single array read our memory?
> - Why is the height of the stack known at each place in the code?
> - Why does code that's never reached have to be valid, too?
> - What does `Program` have that a function `is_valid` doesn't?

## Checkpoint

You know that a program makes sense before it has run a single instruction. That doesn't mean it's friendly. It may still divide by zero, look for memory that doesn't exist, or never end. Only running it shows that, and that's F3.3.
