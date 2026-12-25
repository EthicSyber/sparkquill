---
title: "F3.4: Strangers at work"
group: "Level 3: Engine (cinderbox)"
summary: Open two small doors for programs that Clang has compiled, and hold out against the ones that loop for ever, eat memory, flood your disk or ask your own functions for your secrets.
decks: [cpp]
tags: [cpp, webassembly, sandboxing, secure-coding]
---
## What you'll build

A program written in C++, compiled by Clang, runs in your box. It reads a text and counts the words:

```text
$ cinderbox run words.wasm run < hamlet.txt
2 lines, 10 words
```

And then the unfriendly ones. `evil.cpp` has eight functions, and each one tries something else:

```text
$ cinderbox run --fuel 100000000 evil.wasm forever
stopped: out of fuel
$ cinderbox run evil.wasm deeper 0
stopped: this place is outside of the memory
$ cinderbox run --pages 100 evil.wasm eat
100
$ cinderbox run evil.wasm poke -2
stopped: this place is outside of the memory
$ cinderbox run evil.wasm leak 66000
stopped: this place is outside of the memory
$ cinderbox run evil.wasm paint
?]0;hello??[2J?[31mall your files are gone
```

## What you'll learn

- What a program really needs from the world, and how little that is
- To limit time with a number, and not with a clock
- Why the most dangerous code in a box is your own
- To compile C++ for WebAssembly

## Step 1: doors

A program in the box has no system. It can't open a file or ask for the time, because there's no instruction for that. The only way out is an **import**: a function that the program names and that **we** give it. In F3.3 you wrote `Offer`, the list of what we give. In the app, it now has two entries:

```cpp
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
```

That's the whole outside world: write a text, read a text. No file, no network, no clock. Other systems begin with everything and take things away, and then they forget one. We begin with nothing. This is the **principle of least privilege**, and here it's easy, because doing nothing is the default.

There's no clock for another reason. With an exact clock, a program can measure how long our memory takes to answer, and that can say something about our other data. It's how the attacks called Spectre work. And a program without a clock and without random numbers always does the same with the same input. That makes bugs easy to repeat.

## Break it: a helpful function

Here is a `write` that works perfectly in every test:

```cpp
// helpful.cpp - a function from outside that believes the program in the box
#include <fstream>
#include <iterator>
#include <memory>
#include <print>
#include <string>

#include "box/box.hpp"

int main(int, char** argv) {
    std::ifstream in(argv[1], std::ios::binary);
    const auto program = std::make_shared<Program>(check(read_module({std::istreambuf_iterator<char>(in), std::istreambuf_iterator<char>()})));

    Offer offer;
    offer.functions[{"box", "write"}] = {{{Type::i32, Type::i32}, {}}, [](Box& box, std::span<const Value> values) -> std::optional<Value> {
        const auto* const start = reinterpret_cast<const char*>(box.memory(0, 1).data());
        std::println("{}", std::string_view(start + values[0], values[1]));                    // no check
        return std::nullopt;
    }};
    offer.functions[{"box", "read"}] = {{{Type::i32, Type::i32}, {Type::i32}}, [](Box&, std::span<const Value>) { return std::optional<Value>(0); }};
    Box box(program, offer, {.stack = 1000});
    std::string customers;                                   // something of ours that has nothing to do with the box
    while (customers.size() < 5'000) customers += "Ada Example, 12 Mill Lane; ";

    const Value address[] = {std::stoul(argv[2])};
    box.call("leak", address);
}
```

The program gives us an address and a size. Its own instructions can't read outside of its memory. But **our** function can, and it does what it's told:

```text
$ ./helpful evil.wasm 16384 | head -c 10
look at me
$ ./helpful evil.wasm 66000
Lane; Ada Example, 12 Mill Lane; Ada Example, 12 Mill Lane; Ada Example, 12 Mill Lane; Ada Example,
```

The memory of the program ends at 65,536. Behind it lie our customers, and the program has just printed them. The box in F3.3 is perfect, and it didn't help at all, because we carried the data out ourselves.

This has a name, the **confused deputy**: somebody without rights asks somebody with rights to do it. When real boxes are broken, it's mostly here, in the functions that connect them with the world.

So a function from outside never gets a pointer. It gets two numbers and asks the box, and the box checks:

```cpp
std::span<std::uint8_t> Box::memory(std::uint32_t place, std::uint32_t size) {
    if (place > memory_.size() || size > memory_.size() - place) throw Trap("this place is outside of the memory");
    return std::span(memory_).subspan(place, size);
}
```

`place + size` could overflow, so it's a comparison and then a subtraction. The answer is a `std::span`, which knows where it ends.

> [!PITFALL]
> The span is only good until the program runs again. `memory.grow` may move the whole memory to another place, and then the span points to nothing. Use it, and let it go. Never keep it for the next call.

## Step 2: time is fuel

`forever` never ends. You could start a second thread that stops it after a second. But how do you stop a thread in the middle of its work, without a lock left behind? And after a second on a slow day, an honest program would be stopped, too.

So we count. A program gets **fuel**, and every instruction burns some:

```cpp
std::uint64_t fuel() const { return fuel_; }             // what's left
void burn(std::uint64_t fuel) {                          // functions from outside pay for their work with this
    if (fuel_ < fuel) {
        fuel_ = 0;
        throw Trap("out of fuel");
    }
    fuel_ -= fuel;
}
```

The same program with the same input always burns the same amount, on every computer. A limit in fuel can be written into a contract. A limit in seconds can't.

## Step 3: one instruction, a lot of work

If every instruction costs 1, an attacker looks for the one that does the most work. Here are four, and each pays for what it causes:

| Instruction | What it makes us do | Costs |
|---|---|---|
| `memory.fill` with 64 KB | write 64 KB | size / 64 |
| `call` | clear up to 50,000 local variables | variables / 16 |
| `memory.grow` | clear new pages | 1024 per page |
| `box.write` | print, or fill a disk | 8 per byte |

`test_fuel` has a loop with `memory.fill`. Without the extra price, a million units of fuel would write about 10 GB. The last row is why `burn` is public: only you know what your own functions cost.

And the output is limited by that, too:

```text
$ cinderbox run --fuel 1000000 evil.wasm flood | wc -c
stopped: out of fuel
119559
```

## Step 4: the terminal is a door

`paint` prints a text with control characters: change the title of the window, clear the screen, go on in red. A terminal obeys, no matter who has written it. Above, you saw question marks instead, because `write` sends the text through `harmless`. The answer of a stranger's program is as strange as the program.

## Step 5: write programs for the box

`guests/box.hpp` is all a program needs. `import_module` and `import_name` say which door a function belongs to, and `export_name` offers one of its own:

```cpp
#define FROM_BOX(name) [[clang::import_module("box"), clang::import_name(name)]]
#define EXPORT(name) extern "C" [[clang::export_name(name)]]

using Size = __SIZE_TYPE__;          // 32 bits in here

extern "C" {
FROM_BOX("write") void box_write(const char* text, Size size);
FROM_BOX("read") Size box_read(char* room, Size size);       // how many bytes it was. 0 at the end.
}
```

And this is the program that counts words:

```cpp
EXPORT("run") void run() {
    static char room[4096];
    unsigned lines = 0;
    unsigned words = 0;
    bool inside = false;
    while (const Size size = box_read(room, sizeof room)) {
        for (Size i = 0; i < size; i++) {
            const bool space = room[i] == ' ' || room[i] == '\n' || room[i] == '\t';
            if (!space && !inside) words++;
            inside = !space;
            if (room[i] == '\n') lines++;
        }
    }
    write(lines);
    write(" lines, ");
    write(words);
    write(" words\n");
}
```

`-nostdlib` means that there's no standard library, because nobody in the box could answer its questions. CMake calls Clang like this:

```bash
clang++ --target=wasm32 -mcpu=mvp -mbulk-memory -msign-ext \
        -mnontrapping-fptoint -std=c++23 -O2 -nostdlib -fno-exceptions \
        -Wl,--no-entry -Wl,--stack-first -Wl,-z,stack-size=16384 \
        guests/words.cpp -o words.wasm
```

`-mcpu=mvp` stands for version 1.0, and the three words behind it add the newer instructions that our box knows. You need Clang and `wasm-ld`: `sudo apt install clang lld`, or `brew install llvm lld` on a Mac. Apple's own Clang doesn't know WebAssembly.

## What the box doesn't promise

Look again at `deeper 0`, which calls itself for ever. It was stopped at a place outside of the memory, and not because of too many calls. Clang keeps some variables in the program's own memory, on a second stack, and that one ran out first.

`--stack-first` puts this stack at the beginning, so that it runs into address 0 and gets caught. Without it, the stack would silently grow **over the program's own data**, and the program would go on with nonsense. In the box, an overflow still overwrites variables, just as in C. The box protects **you** from the program. It doesn't protect the program from itself, and an attacker who feeds bad input to an honest program in a box can still take over that program. That's why the doors have to be small, even for programs you trust.

## Step 6: keep the strangers as tests

```cpp
void test_evil() {
    check(run("evil.wasm", "forever") == "out of fuel");
    check(run("evil.wasm", "deeper", {0}).contains("outside"));
    check(run("evil.wasm", "eat") == "100");
    check(run("evil.wasm", "poke", {0xffff'fffe}).contains("outside"));
    check(run("evil.wasm", "leak", {0xffff'ffc0}).contains("outside") && output.empty());
    check(run("evil.wasm", "flood") == "out of fuel" && output.size() < 20'000'000 / 8);
    check(run("evil.wasm", "zero", {0}) == "division by zero");
}
```

```text
$ ctest --test-dir build
1/5 Test #1: test_module ......................   Passed    0.13 sec
2/5 Test #2: test_check .......................   Passed    0.85 sec
3/5 Test #3: test_box .........................   Passed    1.10 sec
4/5 Test #4: test_spec ........................   Passed    2.34 sec
5/5 Test #5: test_guests ......................   Passed    4.06 sec
100% tests passed, 0 tests failed out of 5
```

## Practice

**1.** Write a program for the box that turns a text into capital letters.

:::solution
```cpp
#include "box.hpp"

EXPORT("run") void run() {
    static char room[4096];
    while (const Size size = box_read(room, sizeof room)) {
        for (Size i = 0; i < size; i++) {
            if (room[i] >= 'a' && room[i] <= 'z') room[i] = static_cast<char>(room[i] - 'a' + 'A');
        }
        box_write(room, size);
    }
}
```

```text
$ echo "strangers at work" | cinderbox run louder.wasm run
STRANGERS AT WORK
```
:::

**2.** A program needs random numbers for a game. You add a door, `box.random`. What do you have to think of?

:::answer
What do you lose? The same program with the same input no longer always does the same, so a bug is harder to repeat. You could give it numbers from a seed that you write down. Is it for passwords or keys? Then a seed isn't good enough, and it has to come from the system. And what does it cost? If a program can ask for a million numbers with one unit of fuel, that's work you do for free, so `burn`.
:::

**3.** Somebody asks for a door `open(name)` that opens files in one folder. A program asks for `../../.ssh/id_ed25519`. What would you offer in place of that?

:::answer
Not a name, but a choice. The person who starts the program says which files it gets, and the program sees them as numbers: file 0, file 1. There's no name, so there's no trick with a name. This is how WASI works, the standard set of doors for WebAssembly: it hands out open folders, and a program can only go down from there. You'll find the same idea in emberlure's service, which has nothing in its box that would be worth stealing.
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
    // Throws NotLinked or Trap. Runs the program's start function, if it has one.
    Box(std::shared_ptr<const Program> program, const Offer& offer, Limits limits = {});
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
    std::uint64_t fuel_ = 0;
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
    bool fuel = false;                                       // tell how much it took
};

int run(const std::string& path, const std::string& name, std::span<const std::string> texts, const Options& options) {
    Box box(std::make_shared<Program>(check(read_module(load(path)))), offer(), options.limits);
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
)";

int start(std::vector<std::string> words) {
    if (words.size() == 2 && words[0] == "inspect") return inspect(words[1]);
    if (words.size() == 2 && words[0] == "check") return check_file(words[1]);
    if (!words.empty() && words[0] == "run") {
        Options options;
        std::size_t at = 1;
        for (; at < words.size() && words[at].starts_with("--"); at++) {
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

:::solution guests/box.hpp
```cpp
// box.hpp - for programs that run in the box: all that the world outside offers
#ifndef GUESTS_BOX_HPP
#define GUESTS_BOX_HPP

#define FROM_BOX(name) [[clang::import_module("box"), clang::import_name(name)]]
#define EXPORT(name) extern "C" [[clang::export_name(name)]]

using Size = __SIZE_TYPE__;          // 32 bits in here

extern "C" {
FROM_BOX("write") void box_write(const char* text, Size size);
FROM_BOX("read") Size box_read(char* room, Size size);       // how many bytes it was. 0 at the end.
}

inline void write(const char* text) { box_write(text, __builtin_strlen(text)); }

inline void write(unsigned number) {
    char digits[10];
    Size at = sizeof digits;
    do digits[--at] = static_cast<char>('0' + number % 10);
    while ((number /= 10) != 0);
    box_write(digits + at, sizeof digits - at);
}

#endif
```
:::

:::solution guests/evil.cpp
```cpp
// evil.cpp - what a stranger's program could try. Each of these has to end well.
#include "box.hpp"

EXPORT("forever") void forever() {
    for (volatile unsigned i = 0;; i = i + 1) {
    }
}

EXPORT("deeper") unsigned deeper(unsigned n) {
    volatile unsigned here = n;
    return deeper(n + 1) + here;
}

// Asks for more memory until the box says no
EXPORT("eat") unsigned eat() {
    while (__builtin_wasm_memory_grow(0, 1) != static_cast<Size>(-1)) {
    }
    return __builtin_wasm_memory_size(0);
}

EXPORT("poke") void poke(unsigned address) { *reinterpret_cast<volatile unsigned*>(address) = 42; }

// Asks the world outside to do what poke can't: print 100 bytes from anywhere
EXPORT("leak") void leak(unsigned address) { box_write(reinterpret_cast<const char*>(address), 100); }

EXPORT("flood") void flood() {
    while (true) write("look at me ");
}

// Tells the terminal to change its title and to clear the screen
EXPORT("paint") void paint() { write("\x1b]0;hello\x07\x1b[2J\x1b[31mall your files are gone\n"); }

EXPORT("zero") unsigned zero(unsigned n) { return 100 / n; }
```
:::

:::solution guests/words.cpp
```cpp
// words.cpp - counts the lines and words of a text
#include "box.hpp"

EXPORT("run") void run() {
    static char room[4096];
    unsigned lines = 0;
    unsigned words = 0;
    bool inside = false;
    while (const Size size = box_read(room, sizeof room)) {
        for (Size i = 0; i < size; i++) {
            const bool space = room[i] == ' ' || room[i] == '\n' || room[i] == '\t';
            if (!space && !inside) words++;
            inside = !space;
            if (room[i] == '\n') lines++;
        }
    }
    write(lines);
    write(" lines, ");
    write(words);
    write(" words\n");
}
```
:::

:::solution guests/work.cpp
```cpp
// work.cpp - things to calculate, for measuring
#include "box.hpp"

// How many prime numbers are there below n (at most a million)?
EXPORT("primes") unsigned primes(unsigned n) {
    static bool crossed[1'000'000];
    if (n > sizeof crossed) n = sizeof crossed;
    __builtin_memset(crossed, 0, n);
    unsigned count = 0;
    for (unsigned i = 2; i < n; i++) {
        if (crossed[i]) continue;
        count++;
        for (unsigned long long k = 1ULL * i * i; k < n; k += i) crossed[k] = true;
    }
    return count;
}

// Sorts n numbers (at most 100,000) with heapsort, and gives the one in the middle
EXPORT("sort") unsigned sort(unsigned n) {
    static unsigned heap[100'000];
    if (n == 0) return 0;
    if (n > 100'000) n = 100'000;
    unsigned random = 1;
    for (unsigned i = 0; i < n; i++) heap[i] = random = random * 1'664'525 + 1'013'904'223;
    const auto sink = [](unsigned at, unsigned size) {
        while (at * 2 + 1 < size) {
            unsigned child = at * 2 + 1;
            if (child + 1 < size && heap[child] < heap[child + 1]) child++;
            if (heap[at] >= heap[child]) return;
            const unsigned value = heap[at];
            heap[at] = heap[child];
            heap[child] = value;
            at = child;
        }
    };
    for (unsigned i = n / 2; i > 0; i--) sink(i - 1, n);
    for (unsigned size = n - 1; size > 0; size--) {
        const unsigned value = heap[0];
        heap[0] = heap[size];
        heap[size] = value;
        sink(0, size);
    }
    return heap[n / 2];
}

// How many of n x n points belong to the Mandelbrot set?
EXPORT("mandel") unsigned mandel(unsigned n) {
    unsigned inside = 0;
    for (unsigned row = 0; row < n; row++) {
        for (unsigned column = 0; column < n; column++) {
            const double cx = 3.0 * column / n - 2.0;
            const double cy = 2.0 * row / n - 1.0;
            double x = 0;
            double y = 0;
            unsigned i = 0;
            for (; i < 200 && x * x + y * y < 4; i++) {
                const double next = x * x - y * y + cx;
                y = 2 * x * y + cy;
                x = next;
            }
            if (i == 200) inside++;
        }
    }
    return inside;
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
    test_numbers();
    test_blocks();
    test_memory();
    test_depth();
    test_outside();
    test_fuel();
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
    try {
        Box box(load(file), offer(), limits);
        const std::optional<Value> value = box.call(function, values);
        result[0] = value ? std::to_string(*value) : "nothing";
    } catch (const Trap& trap) {
        result[0] = trap.what();
    }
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

## Self-check

> [!CHECK]
> - Why is a missing clock good for security?
> - What's a confused deputy, and who was it in this lesson?
> - Why is fuel better than a time limit?
> - From whom does the box protect whom, and from whom doesn't it?

## Checkpoint

Strangers can work for you now, and they can't harm you. But they work slowly. Our interpreter looks at every instruction again, each time it comes past, and moves every number twice. In F3.5 you make it about ten times faster, and learn why that's the most dangerous lesson of this level.
