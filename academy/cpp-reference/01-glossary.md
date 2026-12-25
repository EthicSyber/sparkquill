---
title: C++ glossary
group: Start here
summary: The words you'll meet in C++, A to Z, in one plain sentence each, with links to the pages that go deeper.
---
Use your browser's find (Ctrl+F or ⌘F) to jump to a word.

## A–C

| Term | Meaning |
|---|---|
| **aggregate** | A simple struct whose members you can fill in with braces: `Point{1, 2}`. |
| **algorithm** | A ready-made function for a whole range of items, such as `std::ranges::sort`. See [algorithms and ranges](/cpp-reference/algorithms-and-ranges). |
| **ASan** | AddressSanitizer: stops a test build at the first wrong memory access. See [debugging and sanitizers](/cpp-reference/debugging-and-sanitizers). |
| **atomic** | A value that threads can change without getting in each other's way: `std::atomic<int>`. |
| **`auto`** | Lets the compiler work out the type from the value on the right. |
| **capture** | What a lambda takes along from outside: `[count]` is a copy, `[&count]` a reference. |
| **class** | A type with data and functions. Its members are private unless it says otherwise. See [classes](/cpp-reference/classes). |
| **concept** | A named demand on a type, such as `std::integral`. See [templates and concepts](/cpp-reference/templates-and-concepts). |
| **`const`** | Can't be changed through this name. |
| **`constexpr`** | Can be worked out while the program is compiled. |
| **constructor** | The function that makes an object valid when it begins. |
| **container** | An object that holds others, such as `std::vector` or `std::map`. See [containers](/cpp-reference/containers). |

## D–I

| Term | Meaning |
|---|---|
| **dangling** | Said of a pointer, reference or view whose object is gone. |
| **data race** | Two threads use a variable at the same time, and one of them writes. Undefined behavior. |
| **declaration** | Says that something exists and what its type is. |
| **definition** | The thing itself: the body of a function, or the variable that takes up memory. |
| **destructor** | The function `~Name()` that runs when an object ends. |
| **exception** | An error that is thrown and travels up until somebody catches it. See [errors](/cpp-reference/errors). |
| **`explicit`** | Keeps a constructor from being used by accident for a conversion. |
| **fuzzing** | Letting a program invent inputs until one breaks yours. |
| **hardening** | Compiler and library settings that make a bug harder to use for an attack. |
| **header** | A file with declarations that others `#include`. |
| **invariant** | A promise about an object that is true for its whole life. |
| **iterator** | An object that marks a place in a range and can move on. |

## L–R

| Term | Meaning |
|---|---|
| **lambda** | A function without a name, written where it's needed: `[](int n) { return n * 2; }`. |
| **lifetime** | The time between the end of an object's constructor and the start of its destructor. |
| **linker** | The program that joins compiled files into one. "Undefined reference" comes from here. |
| **move** | Hand over what an object owns, without a copy. See [ownership and moving](/cpp-reference/ownership-and-moving). |
| **mutex** | A lock that only one thread at a time can hold. |
| **namespace** | A family name for functions and types: `std::vector`. |
| **`noexcept`** | A promise that a function throws nothing. If it does anyway, the program ends. |
| **`nullptr`** | The pointer that points to nothing. |
| **ODR** | One definition rule: each thing is defined exactly once in the whole program. |
| **overload** | Several functions with the same name and different parameters. |
| **ownership** | The duty to give something back: memory, a file, a lock. |
| **RAII** | An object takes something in its constructor and gives it back in its destructor. |
| **range** | Anything with a beginning and an end that a `for` loop can go through. |
| **reference** | Another name for an existing object: `int& r = n;`. |
| **rule of zero** | A class whose members look after themselves needs no destructor or copy functions of its own. |

## S–Z

| Term | Meaning |
|---|---|
| **scope** | The part of the code where a name is known, usually up to the closing brace. |
| **smart pointer** | An object that owns another one and deletes it: `std::unique_ptr`, `std::shared_ptr`. |
| **span** | A view of items that lie side by side: a place and a length. |
| **stack** | Fast memory for local variables. It's small: a few megabytes. |
| **template** | Code with a blank for a type, filled in by the compiler. |
| **translation unit** | One `.cpp` file with everything it includes. The compiler looks at one at a time. |
| **UBSan** | UndefinedBehaviorSanitizer: reports overflow, bad shifts and similar mistakes. |
| **undefined behavior** | Code for which the language promises nothing at all. See [undefined behavior](/cpp-reference/undefined-behavior). |
| **use after free** | Using memory that was given back. |
| **view** | A light object that looks at data it doesn't own: `std::string_view`, `std::span`. |
| **`virtual`** | A function that a derived class can replace. |
