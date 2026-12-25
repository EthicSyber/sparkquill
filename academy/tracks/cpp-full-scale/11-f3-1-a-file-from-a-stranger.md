---
title: "F3.1: A file from a stranger"
group: "Level 3: Engine (cinderbox)"
summary: Start a runtime for WebAssembly - read its binary format from the specification, one byte at a time, and never believe a number that you find in a file.
decks: [cpp]
tags: [cpp, webassembly, parsing, secure-coding]
---
## What you'll build

Browsers run programs from people you've never met. So do games with mods, shops with plugins, and clouds that run your function next to your competitor's. All of them need a **box**: a place where a program can calculate as much as it likes, and can't touch anything else.

**WebAssembly** is a language made for such boxes. It isn't written by hand. It's what compilers for C++, Rust, Go and others produce, for a computer that doesn't exist. In this level you build that computer, and call it **cinderbox**. After six lessons it runs programs that Clang has compiled, passes the official tests, and stops everything that tries to get out.

Today it opens a file and says what's inside:

```text
$ cinderbox inspect numbers.wasm
161 bytes, 4 functions
offers  fib (i32) -> i32
offers  gcd (i64 i64) -> i64
offers  half (f64) -> f64
offers  divide (i32 i32) -> i32
```

## What you'll learn

- To build from a specification, and not from an example
- Numbers in LEB128, which most binary formats of today use
- Why a file of seven bytes can fill your memory
- To write a reader that can't be used the wrong way

## The plan

A program in the box takes this way:

```text
bytes of a file
   |  F3.1  read     -> Module
   |  F3.2  check    -> Program
   |  F3.3  run      -> Box
   v
a result, or a trap
```

Each arrow gives you a new type. Later, `Box` will only accept a `Program`, and you only get a `Program` from the check. So nobody can forget the check, because it wouldn't compile.

The specification is public and well written: [webassembly.github.io/spec](https://webassembly.github.io/spec/core/). You need the chapter "Binary Format" today. We build version 1.0, plus a few instructions that came later and that compilers use everywhere.

> [!NOTE]
> You need the tool `wat2wasm`. It turns the text form of WebAssembly into the binary one. It's in the package `wabt`: `sudo apt install wabt`, or `brew install wabt` on a Mac.

## Break it: seven bytes

A function in WebAssembly says how many local variables it has, and of which type. The format saves space: "4 billion of type i64" takes six bytes. Here is a reader for just that part. It believes what it reads:

```cpp
// greedy.cpp - believes every number in the file
#include <cstdint>
#include <cstdio>
#include <print>
#include <vector>

struct Function {
    std::vector<std::uint8_t> locals;                        // the type of each one
};

std::uint32_t leb(std::FILE* file) {
    std::uint32_t number = 0;
    for (int shift = 0;; shift += 7) {
        const int byte = std::getc(file);
        number |= static_cast<std::uint32_t>(byte & 0x7f) << shift;
        if (byte < 0x80) return number;
    }
}

// The file: how many functions there are, and then for each one how many local variables, and of which type
int main(int, char** argv) {
    std::FILE* file = std::fopen(argv[1], "rb");
    std::vector<Function> functions(leb(file));
    std::size_t bytes = 0;
    for (Function& function : functions) {
        const std::uint32_t count = leb(file);
        if (argv[2] != nullptr && count > 50'000) return std::puts("too many local variables"), 1;
        function.locals.assign(count, static_cast<std::uint8_t>(std::getc(file)));
        bytes += count;
    }
    std::println("{} bytes in the file, {} MB in memory", std::ftell(file), bytes / 1'000'000);
}
```

The first file has one function, with four billion variables. The number of functions, the number of variables and the type are seven bytes together:

```text
$ ./greedy one
7 bytes in the file, 4000 MB in memory
```

(Try it only if you have that much memory free.) Four gigabytes, for a file that fits into a text message. So let's have a limit. The program has one already, 50,000 variables per function, if you give it a second word:

```text
$ ./greedy one limit
too many local variables
$ ./greedy many limit
400003 bytes in the file, 5000 MB in memory
```

The second file has 100,000 functions, and each of them stays within the limit. A file of 400 KB still becomes 5 GB. A limit for one thing doesn't help when a stranger can have many of these things.

The real mistake isn't a missing limit. It's that **few bytes became many**. The file says "50,000 times i64", and the program writes i64 down 50,000 times. We'll keep it the way it's in the file, as a number and a type. Then the memory we need can only grow as fast as the file.

## Step 1: one door to the bytes

All bytes of the file go through one class. Its functions either give you what you asked for or throw. There's no way to read behind the end, and no way to forget to look:

```cpp
class Reader {
public:
    explicit Reader(Bytes bytes, std::size_t base = 0) : bytes_(bytes), base_(base) {}

    bool empty() const { return at_ == bytes_.size(); }
    std::size_t left() const { return bytes_.size() - at_; }
    std::size_t place() const { return base_ + at_; }        // in the file, for messages
    std::size_t at() const { return at_; }

    std::uint8_t byte();
    Bytes take(std::size_t size);
    Reader part(std::size_t size);                           // a reader for the next bytes, which this one skips

    // Numbers in LEB128: 7 bits per byte, and the highest bit says that more follow
    std::uint32_t u32();
    std::int32_t s32();
    std::int64_t s64();
    std::uint32_t f32();                                     // the bits of a float, as they are
    std::uint64_t f64();

    std::string name();                                      // valid UTF-8
    std::uint32_t count();                                   // of things that need at least a byte each

    [[noreturn]] void fail(const std::string& what) const;

private:
    template <int Bits>
    std::int64_t with_sign();

    Bytes bytes_;
    std::size_t at_ = 0;
    std::size_t base_;
};
```

`part` is the most useful one. It gives you a reader for the next section only. If the section lies about its content, it can't reach into the next one.

`count` reads the number of things in a list. Each thing needs at least one byte, so a list of four billion things can't be in a file of 60 bytes, and we know that **before** we ask for memory:

```cpp
std::uint32_t Reader::count() {
    const std::uint32_t number = u32();
    if (number > left()) fail(std::format("{} things can't fit into {} bytes", number, left()));
    return number;
}
```

## Step 2: numbers that grow

LEB128 writes a number with 7 bits per byte, the lowest ones first. The highest bit says that another byte follows. 624,485 is `e5 8e 26`:

```text
    e5          8e          26
 1 1100101   1 0001110   0 0100110
 |                       |
 more follow             the last one

 0100110 0001110 1100101  = 624485
```

```cpp
std::uint32_t Reader::u32() {
    std::uint32_t value = 0;
    for (int shift = 0; shift < 35; shift += 7) {
        const std::uint8_t next = byte();
        if (shift == 28 && next > 0x0f) fail("this number has more than 32 bits");
        value |= static_cast<std::uint32_t>(next & 0x7f) << shift;
        if (next < 0x80) return value;
    }
    fail("this number has more than 32 bits");
}
```

A number with 32 bits needs five bytes at most, and only four bits of the fifth one count. A careless reader ignores the others. Then two programs can read the same file and see **different numbers**. If one of them is the virus scanner and the other one the runtime, that's a hole. So everything that the specification forbids is an error here.

## Step 3: sections

A module is eight bytes that never change, and then sections. Each one begins with its number and its size:

```text
00 61 73 6d  "\0asm"
01 00 00 00  version 1
01 07 ...    section 1: signatures
03 02 ...    section 3: functions
07 07 ...    section 7: exports
0a 09 ...    section 10: code
```

```cpp
Module read_module(std::vector<std::uint8_t> file) {
    Module module;
    module.file = std::move(file);
    Reader in(module.file);
    constexpr std::array<std::uint8_t, 8> beginning = {0, 'a', 's', 'm', 1, 0, 0, 0};
    if (in.left() < beginning.size() || !std::ranges::equal(in.take(beginning.size()), beginning)) {
        throw Malformed("this isn't a WebAssembly module of version 1");
    }

    std::vector<std::uint32_t> declared;                     // the signatures of the functions, which come before the bodies
    std::uint8_t last = 0;
    while (!in.empty()) {
        const std::uint8_t id = in.byte();
        Reader section = in.part(in.u32());
        if (id == 0) {                                       // names for debuggers and the like: nothing for us
            section.name();
            continue;
        }
        if (id <= last) section.fail("the sections are in the wrong order");
        last = id;
        read_section(id, section, module, declared);
        if (!section.empty()) section.fail("this section is longer than what's in it");
    }
    if (module.functions.size() != declared.size()) in.fail("there are functions without a body");
    return module;
}
```

Three checks are easy to forget, and all three are in the specification. The sections have to be in order, so each one comes once at most. A section has to end exactly where its content ends. And functions are split into two sections, signatures here and code there, which have to fit together.

The local variables stay in groups. `end` is the number behind the last variable of the group, which makes it easy to find the type of number 40,000 later:

```cpp
void read_code(Reader& in, Function& function) {
    Reader body = in.part(in.u32());
    for (std::uint32_t groups = body.count(); groups > 0; groups--) {
        const std::uint32_t before = count_of(function.locals);
        const std::uint32_t number = body.u32();             // can be four billion
        if (number > max_locals - before) body.fail(std::format("more than {} local variables", max_locals));
        const Type type = read_type(body);
        if (number > 0) function.locals.push_back({before + number, type});
    }
    function.place = body.place();
    function.code = body.take(body.left());
    if (function.code.empty() || function.code.back() != 0x0b) body.fail("this function has no end");
}
```

Look at `number > max_locals - before`. The obvious way to write it is `before + number > max_locals`, and with 32 bits that sum can overflow. Then four billion plus something is a small number, and the limit is gone. **Subtract from what you know, and don't add to what a stranger says.**

## Step 4: a module that can't be copied

A module keeps the bytes of the file, and the code of each function is a `std::span` into them. So nothing is copied, no matter how large the file is. But a copy of the module would have spans that point into the original:

```cpp
Module() = default;
Module(Module&&) = default;                              // the vector's memory moves along, so Bytes stay right
Module& operator=(Module&&) = default;
Module(const Module&) = delete;                          // a copy would point into the original
Module& operator=(const Module&) = delete;
~Module() = default;
```

Moving is fine, because a vector that moves takes its memory along. Copying is forbidden. The compiler now keeps a rule that would otherwise be a comment.

## Step 5: names can bite

`inspect` prints names from the file, and a name can be anything, for example the characters that tell your terminal to clear the screen or to change its title. `harmless` in `app/main.cpp` turns all of those into question marks. Every text from the file goes through it.

And `inspect` works before anything is checked. An export may point to function 7,000,000 in a module that has four. That's why `signature_text` looks before it reaches.

Try it with a program of your own. This is what the text form looks like:

```wat
(func $fib (export "fib") (param $n i32) (result i32)
  (if (result i32) (i32.lt_u (local.get $n) (i32.const 2))
    (then (local.get $n))
    (else (i32.add (call $fib (i32.sub (local.get $n) (i32.const 1)))
                   (call $fib (i32.sub (local.get $n) (i32.const 2)))))))
```

```bash
cmake -B build -G Ninja && cmake --build build
wat2wasm samples/numbers.wat -o numbers.wasm
build/cinderbox inspect numbers.wasm
build/cinderbox inspect /bin/ls
```

```text
$ cinderbox inspect /bin/ls
not a program: this isn't a WebAssembly module of version 1
```

## Step 6: test with files you write yourself

The tests need files that no compiler would ever make. `tests/build.hpp` writes them, byte by byte, with a few small functions. And one test cuts a good file off after each byte, from none to all but one. Every one of these files has to end in `Malformed`, and none in a crash:

```cpp
const Code whole = small({0x20, 0});
for (std::size_t size = 0; size < whole.size(); size++) problem_in(Code(whole.begin(), whole.begin() + static_cast<std::ptrdiff_t>(size)));
```

```text
$ ctest --test-dir build
1/1 Test #1: test_module ......................   Passed    0.12 sec
100% tests passed, 0 tests failed out of 1
```

This run used AddressSanitizer and UndefinedBehaviorSanitizer, with `cmake -B build-san -DSANITIZE=address,undefined`.

## Practice

**1.** Write 300 in LEB128, by hand. Then write -300 in the version with a sign, where the highest bit of the last 7 bits is the sign.

:::hint
300 is 10 0101100 in bits. For -300, take the bits of -300 as a number with a sign, and stop when only copies of the sign are left.
:::

:::answer
300 is `ac 02`: the lowest seven bits are 0101100, with a 1 in front because more follow, and then 0000010.

-300 is `d4 7d`: the lowest seven bits are 1010100, with a 1 in front, and then 1111101. Its highest bit of seven is 1, so the number is negative.
:::

**2.** Sections with the number 0 belong to others, for example to debuggers. We skip them. Let `inspect` show their names and sizes.

:::solution
In `box/module.hpp`, `Module` gets one more member (and the file `#include <utility>`):

```cpp
std::vector<std::pair<std::string, std::size_t>> extras;     // sections for others: their names and sizes
```

In `read_module`:

```cpp
if (id == 0) {
    std::string name = section.name();
    module.extras.emplace_back(std::move(name), section.left());
    continue;
}
```

And at the end of `inspect`:

```cpp
for (const auto& [name, size] : module.extras) std::println("extra   {}, {} bytes", harmless(name), size);
```

A program that Clang made has three of them:

```text
$ cinderbox inspect work.wasm | grep extra
extra   name, 57 bytes
extra   producers, 46 bytes
extra   target_features, 45 bytes
```

`harmless` again: this name comes from the file, too.
:::

**3.** `count` compares with the bytes that are left. Why isn't a fixed limit, say a million, just as good?

:::answer
It would be too much and too little at the same time. A file of 60 bytes could still ask for a million signatures of 48 bytes each, which is 48 MB. And a large, honest program could need more than a million. The bytes that are left are a limit that fits every file, because the sender has to pay for it.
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

add_library(box STATIC box/reader.cpp box/module.cpp)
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
```
:::

:::solution .gitignore
```text
build*/
*.wasm
spec/
```
:::

:::solution box/module.hpp and box/module.cpp
```cpp
// module.hpp - a program, taken apart but not yet trusted
#ifndef BOX_MODULE_HPP
#define BOX_MODULE_HPP

#include <cstdint>
#include <optional>
#include <string>
#include <string_view>
#include <vector>

#include "box/reader.hpp"

enum class Type : std::uint8_t { i32 = 0x7f, i64 = 0x7e, f32 = 0x7d, f64 = 0x7c };
std::string_view name_of(Type type);

struct Signature {
    std::vector<Type> takes;
    std::vector<Type> gives;                                 // one at most
    bool operator==(const Signature&) const = default;
};
std::string text_of(const Signature& signature);             // (i32 i32) -> i32

struct Range {                       // for the size of a memory (in pages of 64 KB) or a table
    std::uint32_t least = 0;
    std::optional<std::uint32_t> most;
};

struct GlobalType {
    Type type = Type::i32;
    bool changes = false;
};

enum class Kind : std::uint8_t { function = 0, table = 1, memory = 2, global = 3 };

struct Import {
    std::string from;
    std::string name;
    Kind kind = Kind::function;
    std::uint32_t signature = 0;     // of a function
    Range range;                     // of a table or a memory
    GlobalType global;
};

struct Export {
    std::string name;
    Kind kind = Kind::function;
    std::uint32_t index = 0;
};

struct Start {                       // the first value of a global, or the place of some data: one simple instruction
    std::uint8_t instruction = 0;
    std::uint64_t value = 0;         // the bits of a number, or the index of a global
};

struct Global {
    GlobalType type;
    Start start;
};

struct Locals {                      // some local variables of one type
    std::uint32_t end = 0;           // the number behind the last one
    Type type = Type::i32;
};

struct Function {
    std::uint32_t signature = 0;
    std::vector<Locals> locals;      // without the parameters. In groups, as in the file, so that few bytes stay few.
    Bytes code;                      // up to and including the last `end`
    std::size_t place = 0;           // of the code in the file, for messages
};

struct Elements {                    // functions that go into the table
    std::uint32_t table = 0;
    Start place;
    std::vector<std::uint32_t> functions;
};

struct Data {                        // bytes that go into the memory
    std::uint32_t memory = 0;
    Start place;
    Bytes bytes;
};

struct Module {
    std::vector<std::uint8_t> file;  // Bytes in here point into this
    std::vector<Signature> signatures;
    std::vector<Import> imports;
    std::vector<Function> functions;
    std::vector<Range> tables;
    std::vector<Range> memories;
    std::vector<Global> globals;
    std::vector<Export> exports;
    std::vector<Elements> elements;
    std::vector<Data> data;
    std::optional<std::uint32_t> start;

    Module() = default;
    Module(Module&&) = default;                              // the vector's memory moves along, so Bytes stay right
    Module& operator=(Module&&) = default;
    Module(const Module&) = delete;                          // a copy would point into the original
    Module& operator=(const Module&) = delete;
    ~Module() = default;
};

inline std::uint32_t count_of(const std::vector<Locals>& locals) { return locals.empty() ? 0 : locals.back().end; }

// Throws Malformed.
Module read_module(std::vector<std::uint8_t> file);

#endif
```

```cpp
// module.cpp
#include "box/module.hpp"

#include <algorithm>
#include <array>
#include <format>
#include <utility>

namespace {

constexpr std::uint32_t max_locals = 50'000;                 // in one function
constexpr std::size_t max_parameters = 1'000;

Type read_type(Reader& in) {
    const std::uint8_t byte = in.byte();
    if (byte < 0x7c || byte > 0x7f) in.fail(std::format("0x{:02x} is not a type", byte));
    return static_cast<Type>(byte);
}

std::vector<Type> read_types(Reader& in) {
    std::vector<Type> types(in.count());
    for (Type& type : types) type = read_type(in);
    return types;
}

Range read_range(Reader& in) {
    const std::uint8_t kind = in.byte();
    if (kind > 1) in.fail("this range begins with neither 0 nor 1");
    Range range;
    range.least = in.u32();
    if (kind == 1) range.most = in.u32();
    return range;
}

Range read_table(Reader& in) {
    if (in.byte() != 0x70) in.fail("a table can only hold functions");
    return read_range(in);
}

GlobalType read_global_type(Reader& in) {
    GlobalType global;
    global.type = read_type(in);
    const std::uint8_t changes = in.byte();
    if (changes > 1) in.fail("a global either changes or doesn't");
    global.changes = changes == 1;
    return global;
}

Start read_start(Reader& in) {
    Start start;
    start.instruction = in.byte();
    switch (start.instruction) {
        case 0x23: start.value = in.u32(); break;            // global.get
        case 0x41: start.value = static_cast<std::uint32_t>(in.s32()); break;
        case 0x42: start.value = static_cast<std::uint64_t>(in.s64()); break;
        case 0x43: start.value = in.f32(); break;
        case 0x44: start.value = in.f64(); break;
        default: in.fail("only a constant or a global can stand here");
    }
    if (in.byte() != 0x0b) in.fail("only one instruction can stand here");
    return start;
}

Import read_import(Reader& in) {
    Import import;
    import.from = in.name();
    import.name = in.name();
    const std::uint8_t kind = in.byte();
    switch (kind) {
        case 0: import.signature = in.u32(); break;
        case 1: import.range = read_table(in); break;
        case 2: import.range = read_range(in); break;
        case 3: import.global = read_global_type(in); break;
        default: in.fail("nothing of this kind can be imported");
    }
    import.kind = static_cast<Kind>(kind);
    return import;
}

void read_code(Reader& in, Function& function) {
    Reader body = in.part(in.u32());
    for (std::uint32_t groups = body.count(); groups > 0; groups--) {
        const std::uint32_t before = count_of(function.locals);
        const std::uint32_t number = body.u32();             // can be four billion
        if (number > max_locals - before) body.fail(std::format("more than {} local variables", max_locals));
        const Type type = read_type(body);
        if (number > 0) function.locals.push_back({before + number, type});
    }
    function.place = body.place();
    function.code = body.take(body.left());
    if (function.code.empty() || function.code.back() != 0x0b) body.fail("this function has no end");
}

void read_section(std::uint8_t id, Reader& in, Module& module, std::vector<std::uint32_t>& declared) {
    if (id == 8) {
        module.start = in.u32();
        return;
    }
    const std::uint32_t count = in.count();
    if (id == 10 && count != declared.size()) in.fail("there are more functions than bodies, or the other way round");
    for (std::uint32_t i = 0; i < count; i++) {
        switch (id) {
            case 1: {
                if (in.byte() != 0x60) in.fail("a signature begins with 0x60");
                std::vector<Type> takes = read_types(in);
                if (takes.size() > max_parameters) in.fail(std::format("more than {} parameters", max_parameters));
                module.signatures.push_back({std::move(takes), read_types(in)});
                break;
            }
            case 2: module.imports.push_back(read_import(in)); break;
            case 3: declared.push_back(in.u32()); break;
            case 4: module.tables.push_back(read_table(in)); break;
            case 5: module.memories.push_back(read_range(in)); break;
            case 6: {
                const GlobalType type = read_global_type(in);
                module.globals.push_back({type, read_start(in)});
                break;
            }
            case 7: {
                Export exported;
                exported.name = in.name();
                const std::uint8_t kind = in.byte();
                if (kind > 3) in.fail("nothing of this kind can be exported");
                exported.kind = static_cast<Kind>(kind);
                exported.index = in.u32();
                module.exports.push_back(std::move(exported));
                break;
            }
            case 9: {
                Elements elements;
                elements.table = in.u32();
                elements.place = read_start(in);
                elements.functions.resize(in.count());
                for (std::uint32_t& function : elements.functions) function = in.u32();
                module.elements.push_back(std::move(elements));
                break;
            }
            case 10: {
                Function function;
                function.signature = declared[i];
                read_code(in, function);
                module.functions.push_back(std::move(function));
                break;
            }
            case 11: {
                Data data;
                data.memory = in.u32();
                data.place = read_start(in);
                data.bytes = in.take(in.u32());
                module.data.push_back(data);
                break;
            }
            default: in.fail("there is no such section");
        }
    }
}

}  // namespace

std::string_view name_of(Type type) {
    switch (type) {
        case Type::i32: return "i32";
        case Type::i64: return "i64";
        case Type::f32: return "f32";
        case Type::f64: return "f64";
    }
    return "?";
}

std::string text_of(const Signature& signature) {
    std::string text = "(";
    for (const Type type : signature.takes) {
        if (text.size() > 1) text += ' ';
        text += name_of(type);
    }
    text += ")";
    if (!signature.gives.empty()) text += " ->";
    for (const Type type : signature.gives) (text += ' ') += name_of(type);
    return text;
}

Module read_module(std::vector<std::uint8_t> file) {
    Module module;
    module.file = std::move(file);
    Reader in(module.file);
    constexpr std::array<std::uint8_t, 8> beginning = {0, 'a', 's', 'm', 1, 0, 0, 0};
    if (in.left() < beginning.size() || !std::ranges::equal(in.take(beginning.size()), beginning)) {
        throw Malformed("this isn't a WebAssembly module of version 1");
    }

    std::vector<std::uint32_t> declared;                     // the signatures of the functions, which come before the bodies
    std::uint8_t last = 0;
    while (!in.empty()) {
        const std::uint8_t id = in.byte();
        Reader section = in.part(in.u32());
        if (id == 0) {                                       // names for debuggers and the like: nothing for us
            section.name();
            continue;
        }
        if (id <= last) section.fail("the sections are in the wrong order");
        last = id;
        read_section(id, section, module, declared);
        if (!section.empty()) section.fail("this section is longer than what's in it");
    }
    if (module.functions.size() != declared.size()) in.fail("there are functions without a body");
    return module;
}
```
:::

:::solution box/reader.hpp and box/reader.cpp
```cpp
// reader.hpp - the only way to the bytes of a stranger's program
#ifndef BOX_READER_HPP
#define BOX_READER_HPP

#include <cstddef>
#include <cstdint>
#include <span>
#include <stdexcept>
#include <string>

using Bytes = std::span<const std::uint8_t>;

// The bytes aren't a WebAssembly module at all.
struct Malformed : std::runtime_error {
    using std::runtime_error::runtime_error;
};

class Reader {
public:
    explicit Reader(Bytes bytes, std::size_t base = 0) : bytes_(bytes), base_(base) {}

    bool empty() const { return at_ == bytes_.size(); }
    std::size_t left() const { return bytes_.size() - at_; }
    std::size_t place() const { return base_ + at_; }        // in the file, for messages
    std::size_t at() const { return at_; }

    std::uint8_t byte();
    Bytes take(std::size_t size);
    Reader part(std::size_t size);                           // a reader for the next bytes, which this one skips

    // Numbers in LEB128: 7 bits per byte, and the highest bit says that more follow
    std::uint32_t u32();
    std::int32_t s32();
    std::int64_t s64();
    std::uint32_t f32();                                     // the bits of a float, as they are
    std::uint64_t f64();

    std::string name();                                      // valid UTF-8
    std::uint32_t count();                                   // of things that need at least a byte each

    [[noreturn]] void fail(const std::string& what) const;

private:
    template <int Bits>
    std::int64_t with_sign();

    Bytes bytes_;
    std::size_t at_ = 0;
    std::size_t base_;
};

#endif
```

```cpp
// reader.cpp
#include "box/reader.hpp"

#include <format>

void Reader::fail(const std::string& what) const { throw Malformed(std::format("byte {}: {}", place(), what)); }

std::uint8_t Reader::byte() {
    if (empty()) fail("the file ends too early");
    return bytes_[at_++];
}

Bytes Reader::take(std::size_t size) {
    if (size > left()) fail("the file ends too early");
    const Bytes taken = bytes_.subspan(at_, size);
    at_ += size;
    return taken;
}

Reader Reader::part(std::size_t size) {
    const std::size_t start = place();
    return Reader(take(size), start);
}

std::uint32_t Reader::u32() {
    std::uint32_t value = 0;
    for (int shift = 0; shift < 35; shift += 7) {
        const std::uint8_t next = byte();
        if (shift == 28 && next > 0x0f) fail("this number has more than 32 bits");
        value |= static_cast<std::uint32_t>(next & 0x7f) << shift;
        if (next < 0x80) return value;
    }
    fail("this number has more than 32 bits");
}

template <int Bits>
std::int64_t Reader::with_sign() {
    std::uint64_t value = 0;
    for (int shift = 0; shift < Bits; shift += 7) {
        const std::uint8_t next = byte();
        value |= static_cast<std::uint64_t>(next & 0x7f) << shift;
        if (Bits - shift < 7) {                              // the last byte: what has no room must repeat the sign
            const int used = Bits - shift;
            const int rest = (next & 0x7f) >> (used - 1);
            if (next >= 0x80 || (rest != 0 && rest != (0x7f >> (used - 1)))) fail(std::format("this number has more than {} bits", Bits));
        }
        if (next < 0x80) {
            if (shift + 7 < 64 && (next & 0x40) != 0) value |= ~std::uint64_t{0} << (shift + 7);
            return static_cast<std::int64_t>(value);
        }
    }
    fail(std::format("this number has more than {} bits", Bits));
}

std::int32_t Reader::s32() { return static_cast<std::int32_t>(with_sign<32>()); }
std::int64_t Reader::s64() { return with_sign<64>(); }

std::uint32_t Reader::f32() {
    std::uint32_t bits = 0;
    int shift = 0;
    for (const std::uint8_t next : take(4)) {
        bits |= std::uint32_t{next} << shift;
        shift += 8;
    }
    return bits;
}

std::uint64_t Reader::f64() {
    const std::uint64_t low = f32();
    return low | std::uint64_t{f32()} << 32;
}

std::uint32_t Reader::count() {
    const std::uint32_t number = u32();
    if (number > left()) fail(std::format("{} things can't fit into {} bytes", number, left()));
    return number;
}

namespace {

bool is_utf8(Bytes text) {
    for (std::size_t i = 0; i < text.size();) {
        const std::uint8_t first = text[i++];
        if (first < 0x80) continue;
        const int more = first >= 0xf0 ? 3 : first >= 0xe0 ? 2 : 1;
        if (first < 0xc2 || first > 0xf4 || text.size() - i < static_cast<std::size_t>(more)) return false;
        std::uint32_t letter = first & (0x3fu >> more);
        for (int k = 0; k < more; k++) {
            if ((text[i] & 0xc0) != 0x80) return false;
            letter = letter << 6 | (text[i++] & 0x3fu);
        }
        const std::uint32_t least = more == 3 ? 0x10000 : more == 2 ? 0x800 : 0x80;
        if (letter < least || letter > 0x10ffff || (letter >= 0xd800 && letter < 0xe000)) return false;
    }
    return true;
}

}  // namespace

std::string Reader::name() {
    const Bytes text = take(u32());
    if (!is_utf8(text)) fail("this name isn't valid UTF-8");
    return {text.begin(), text.end()};
}
```
:::

:::solution app/main.cpp
```cpp
// main.cpp - cinderbox, the program
#include <cstdio>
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

#include "box/module.hpp"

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

constexpr std::string_view usage = R"(cinderbox inspect FILE                      what's in this program?
)";

int start(std::vector<std::string> words) {
    if (words.size() == 2 && words[0] == "inspect") return inspect(words[1]);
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
    } catch (const std::exception& problem) {
        std::println(stderr, "cinderbox: {}", harmless(problem.what()));
    }
    if (std::fflush(stdout) != 0) return 2;                  // a full disk
    return code;
}
```
:::

:::solution samples/numbers.wat
```wat
(module
  (func $fib (export "fib") (param $n i32) (result i32)
    (if (result i32) (i32.lt_u (local.get $n) (i32.const 2))
      (then (local.get $n))
      (else (i32.add (call $fib (i32.sub (local.get $n) (i32.const 1)))
                     (call $fib (i32.sub (local.get $n) (i32.const 2)))))))
  (func (export "gcd") (param $a i64) (param $b i64) (result i64)
    (local $rest i64)
    (loop $again
      (if (i64.ne (local.get $b) (i64.const 0))
        (then
          (local.set $rest (i64.rem_u (local.get $a) (local.get $b)))
          (local.set $a (local.get $b))
          (local.set $b (local.get $rest))
          (br $again))))
    (local.get $a))
  (func (export "half") (param f64) (result f64)
    (f64.div (local.get 0) (f64.const 2)))
  (func (export "divide") (param i32 i32) (result i32)
    (i32.div_s (local.get 0) (local.get 1))))
```
:::

:::solution tests/build.hpp
```cpp
// build.hpp - writes small programs for the tests, byte by byte
#ifndef TESTS_BUILD_HPP
#define TESTS_BUILD_HPP

#include <cstdint>
#include <initializer_list>
#include <string_view>
#include <vector>

using Code = std::vector<std::uint8_t>;

inline Code operator+(Code a, const Code& b) {
    for (const std::uint8_t byte : b) a.push_back(byte);
    return a;
}

inline Code leb(std::uint64_t number) {
    Code code;
    for (; number >= 0x80; number >>= 7) code.push_back(static_cast<std::uint8_t>(number | 0x80));
    code.push_back(static_cast<std::uint8_t>(number));
    return code;
}

inline Code leb_signed(std::int64_t number) {
    Code code;
    for (; number < -64 || number > 63; number >>= 7) code.push_back(static_cast<std::uint8_t>((number & 0x7f) | 0x80));
    code.push_back(static_cast<std::uint8_t>(number & 0x7f));
    return code;
}

inline Code with_size(const Code& code) { return leb(code.size()) + code; }
inline Code text(std::string_view name) { return with_size(Code(name.begin(), name.end())); }

inline Code list(const std::vector<Code>& items) {
    Code code = leb(items.size());
    for (const Code& item : items) code = code + item;
    return code;
}

inline Code section(std::uint8_t id, const Code& content) { return Code{id} + with_size(content); }
inline Code file(const std::vector<Code>& sections) {
    Code code = {0, 'a', 's', 'm', 1, 0, 0, 0};
    for (const Code& part : sections) code = code + part;
    return code;
}

inline Code body(const Code& locals, const Code& instructions) { return with_size(locals + instructions + Code{0x0b}); }

constexpr std::uint8_t i32 = 0x7f, i64 = 0x7e, f32 = 0x7d, f64 = 0x7c;

// A program with a page of memory and one function "run" that takes and gives i32
inline Code small(const Code& instructions, const Code& locals = {0}) {
    return file({section(1, list({{0x60, 1, i32, 1, i32}})), section(3, list({{0}})), section(5, list({{1, 1, 4}})),
                 section(7, list({text("run") + Code{0, 0}})), section(10, list({body(locals, instructions)}))});
}

#endif
```
:::

:::solution tests/check.hpp
```cpp
// check.hpp - a test that fails says where, and the others go on
#ifndef TESTS_CHECK_HPP
#define TESTS_CHECK_HPP

#include <print>
#include <source_location>

inline int failures = 0;

inline bool check(bool ok, std::source_location where = std::source_location::current()) {
    if (ok) return true;
    failures++;
    std::println(stderr, "{}:{}: failed", where.file_name(), where.line());
    return false;
}

inline int result() {
    if (failures == 0) std::println("all tests passed");
    return failures == 0 ? 0 : 1;
}

#endif
```
:::

:::solution tests/test_module.cpp
```cpp
// test_module.cpp
#include <chrono>
#include <string>

#include "box/module.hpp"
#include "tests/build.hpp"
#include "tests/check.hpp"

namespace {

std::string problem_in(const Code& code) {
    try {
        read_module(code);
        return "none";
    } catch (const Malformed& problem) {
        return problem.what();
    }
}

bool says(const Code& code, std::string_view word) { return problem_in(code).contains(word); }

void test_numbers() {
    const auto u32 = [](Code code) { return Reader(code).u32(); };
    const auto s32 = [](Code code) { return Reader(code).s32(); };
    const auto fails = [](auto read, Code code) {
        try {
            read(code);
            return false;
        } catch (const Malformed&) {
            return true;
        }
    };
    check(u32({0x05}) == 5);
    check(u32({0xe5, 0x8e, 0x26}) == 624'485);
    check(u32({0xff, 0xff, 0xff, 0xff, 0x0f}) == 0xffff'ffff);
    check(u32({0x85, 0x80, 0x00}) == 5);                     // longer than it needs to be, but allowed
    check(fails(u32, {0xff, 0xff, 0xff, 0xff, 0x1f}));       // 33 bits
    check(fails(u32, {0x80, 0x80, 0x80, 0x80, 0x80, 0x00})); // six bytes
    check(fails(u32, {0x80}));                               // the end is missing
    check(s32({0x7f}) == -1);
    check(s32({0x80, 0x80, 0x80, 0x80, 0x78}) == INT32_MIN);
    check(fails(s32, {0x80, 0x80, 0x80, 0x80, 0x70}));
    check(Reader(Code{0x80, 0x80, 0x80, 0x80, 0x80, 0x80, 0x80, 0x80, 0x80, 0x7f}).s64() == INT64_MIN);
    for (const std::int64_t number : {0LL, -1LL, 63LL, 64LL, -64LL, -65LL, 1'000'000'007LL, -9'000'000'000'000LL}) {
        check(Reader(leb_signed(number)).s64() == number);
    }
}

void test_module() {
    const Module module = read_module(small({0x20, 0}));
    check(module.signatures.size() == 1 && text_of(module.signatures[0]) == "(i32) -> i32");
    check(module.functions.size() == 1 && module.functions[0].code.size() == 3);
    check(module.memories.size() == 1 && module.memories[0].most == 4);
    check(module.exports.size() == 1 && module.exports[0].name == "run");
    check(read_module(file({})).functions.empty());
    check(read_module(file({section(0, text("name") + Code{1, 2, 3})})).functions.empty());
}

void test_damage() {
    check(says({}, "isn't a WebAssembly module"));
    check(says({0, 'a', 's', 'm', 2, 0, 0, 0}, "isn't a WebAssembly module"));
    check(says(file({section(3, list({})), section(1, list({}))}), "wrong order"));
    check(says(file({section(1, list({}) + Code{0})}), "longer"));
    check(says(file({{1, 100, 0}}), "end"));
    check(says(file({section(3, list({{0}}))}), "without a body"));
    check(says(file({section(7, list({Code{2, 0xc3, 0x28, 0, 0}}))}), "UTF-8"));
    const Code whole = small({0x20, 0});
    for (std::size_t size = 0; size < whole.size(); size++) problem_in(Code(whole.begin(), whole.begin() + static_cast<std::ptrdiff_t>(size)));
}

// A few bytes that ask for a lot
void test_greed() {
    check(says(file({section(1, leb(4'000'000'000))}), "can't fit"));
    check(says(small({0x20, 0}, list({leb(4'000'000'000) + Code{i32}})), "local variables"));
    check(says(small({0x20, 0}, list({leb(50'000) + Code{i32}, leb(1) + Code{i32}})), "local variables"));
    check(says(file({section(1, list({Code{0x60} + leb(1001) + Code(1001, i32) + Code{0}}))}), "parameters"));

    // 100,000 functions, each with 50,000 local variables in 6 bytes
    std::vector<Code> bodies(100'000, body(list({leb(50'000) + Code{i64}}), {}));
    const Code many = file({section(1, list({{0x60, 0, 0}})), section(3, leb(100'000) + Code(100'000, 0)), section(10, [&] {
        Code code = leb(bodies.size());
        for (const Code& one : bodies) code.insert(code.end(), one.begin(), one.end());
        return code;
    }())});
    const auto begin = std::chrono::steady_clock::now();
    check(read_module(many).functions.size() == 100'000);
    check(std::chrono::steady_clock::now() - begin < std::chrono::seconds(5));
}

}  // namespace

int main() {
    test_numbers();
    test_module();
    test_damage();
    test_greed();
    return result();
}
```
:::

## Self-check

> [!CHECK]
> - Why does a limit for each function not help against a file with many functions?
> - What can go wrong if two programs read the same number differently?
> - Why may a module be moved, but not copied?
> - What's wrong with `before + number > limit`?

## Checkpoint

You can take a file apart, and nothing in it can hurt you. But you only know its shape. The code of the functions is still a row of bytes that nobody has looked at. Would it be safe to run them? In F3.2 you answer that without running a single one.
