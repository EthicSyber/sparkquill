---
title: Standards and compilers
group: Start here
summary: What each version of C++ brought, which compiler supports what, how to choose a version, and how to test for a feature in code.
---
## The versions

C++ gets a new standard every three years. Older code keeps working almost always.

| Standard | What it's known for |
|---|---|
| C++11 | `auto`, lambdas, moving, `unique_ptr`, threads: the start of "modern" C++ |
| C++14 | small improvements, `make_unique` |
| C++17 | `optional`, `string_view`, `filesystem`, `variant`, structured bindings |
| C++20 | concepts, ranges, `format`, `span`, modules, coroutines |
| C++23 | `print`, `expected`, `ranges::to`, `flat_map`, checked and small additions everywhere |
| C++26 | contracts, reflection, a hardened library; finished but not published at the end of 2026 |

## The compilers

| Compiler | Where | Comes with | C++23 as used here |
|---|---|---|---|
| **GCC** (`g++`) | Linux, and Windows with MinGW | libstdc++ | 14 or newer |
| **Clang** (`clang++`) | everywhere | libc++, or uses libstdc++ | 18 or newer, with libc++ |
| **Apple Clang** | macOS, with Xcode | libc++ | Xcode 16 or newer |
| **MSVC** (`cl`) | Windows, with Visual Studio | its own library | Visual Studio 2022, current version |

The **compiler** and the **library** are two things. `std::print` can be missing even though the compiler knows C++23, because the library beside it is older. On Linux, Clang uses the library of the installed GCC unless you add `-stdlib=libc++`.

## Choose a version

```bash
c++ -std=c++23 app.cpp          # the standard
c++ -std=gnu++23 app.cpp        # the standard plus extensions of the compiler
c++ --version
```

Always write the version down, in the command or in `CMakeLists.txt`. Without it, each compiler picks its own.

## Test for a feature

```cpp
#include <version>

#ifdef __cpp_lib_print
#include <print>
#else
#include <cstdio>
#endif

int main() {
#ifdef __cpp_lib_print
    std::println("std::print is here");
#else
    std::puts("std::print is missing");
#endif
}
```

`<version>` defines a name for each library feature. The names are in the feature tables of [cppreference.com](https://en.cppreference.com/w/cpp/feature_test).

## What to leave in the past

You'll meet these in older code and tutorials. There's something better today:

| Old | Now |
|---|---|
| `new` and `delete` by hand | `std::vector`, `std::make_unique` |
| `char buffer[100]` | `std::string`, `std::array` |
| `NULL`, `0` for a pointer | `nullptr` |
| `typedef` | `using Name = Type;` |
| `printf` | `std::println` |
| `(int)x` | `static_cast<int>(x)` |
| `#define LIMIT 10` | `constexpr int limit = 10;` |
| `std::endl` everywhere | `'\n'`, or `println` |
| `rand()` | `<random>`, see [time and random numbers](/cpp-reference/time-and-random-numbers) |
| `enum` | `enum class` |
| `using namespace std;` in a header | write `std::` |
