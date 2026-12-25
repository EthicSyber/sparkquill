---
title: Build tools
group: Tools and safety
summary: Compiler flags for work and for release, headers and several files, a CMake project from scratch, presets, and adding a library safely.
---
## One command

For work, with everything that finds mistakes:

```bash
c++ -std=c++23 -Wall -Wextra -Wpedantic -Wshadow -Wconversion -g \
    -D_GLIBCXX_ASSERTIONS -D_LIBCPP_HARDENING_MODE=_LIBCPP_HARDENING_MODE_DEBUG \
    -fsanitize=address,undefined app.cpp -o app
```

For others, fast and with the protections that stay in:

```bash
c++ -std=c++23 -Wall -Wextra -Wpedantic -O2 \
    -D_GLIBCXX_ASSERTIONS -D_LIBCPP_HARDENING_MODE=_LIBCPP_HARDENING_MODE_FAST \
    -U_FORTIFY_SOURCE -D_FORTIFY_SOURCE=3 -fstack-protector-strong app.cpp -o app
```

| Flag | Effect |
|---|---|
| `-Wall -Wextra` | the warnings everybody needs |
| `-Wconversion -Wshadow` | conversions that lose something; a name that hides another one |
| `-Werror` | warnings stop the build: good on your server, annoying for people who build your code with a newer compiler |
| `-g` | names and line numbers for the debugger |
| `-O0`, `-O2` | no optimization; the usual one for a release |
| `-pthread` | for threads |
| `-c` | only compile, don't link |

`_GLIBCXX_ASSERTIONS` is for GCC's library and `_LIBCPP_HARDENING_MODE` for Clang's. The other one is ignored, so you can always give both.

## Several files

```cpp
// money.hpp
#ifndef MONEY_HPP
#define MONEY_HPP
#include <string>
std::string to_text(long long cents);      // only the declaration
#endif
```

```cpp
// money.cpp
#include "money.hpp"
#include <format>
std::string to_text(long long cents) { return std::format("{}.{:02}", cents / 100, cents % 100); }
```

- The three lines with `#` keep a header from being read twice. `#pragma once` does the same in all the common compilers.
- Templates, `constexpr` and `inline` functions go into the header with their body. Everything else goes into the `.cpp` file.
- Include what you use, and don't rely on another header to do it.
- Put functions that only one file needs into a `namespace { }` without a name.
- Never write `using namespace` in a header. Everybody who includes it gets it.

## CMake

```cmake
cmake_minimum_required(VERSION 3.25)
project(shop LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 23)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_library(shop_core src/money.cpp)
target_include_directories(shop_core PUBLIC src)
target_compile_options(shop_core PUBLIC -Wall -Wextra -Wpedantic)
target_compile_definitions(shop_core PUBLIC _GLIBCXX_ASSERTIONS)

add_executable(shop apps/shop.cpp)
target_link_libraries(shop PRIVATE shop_core)

enable_testing()
add_executable(test_money tests/test_money.cpp)
target_link_libraries(test_money PRIVATE shop_core)
add_test(NAME test_money COMMAND test_money)
```

```bash
cmake -B build -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build build
ctest --test-dir build --output-on-failure
```

- `PRIVATE`: only for this target. `INTERFACE`: only for those who use it. `PUBLIC`: both.
- Without `CMAKE_BUILD_TYPE` you get no optimization, and no message about it.
- `-DCMAKE_EXPORT_COMPILE_COMMANDS=ON` writes a file from which editors and `clang-tidy` learn your flags.
- Keep your choices in `CMakePresets.json`. The lesson [Ship it](/tracks/cpp-foundations/cx11-ship-it) has a complete project with presets for work, release, data races and fuzzing.

## A library from somebody else

Fix the version **and** the checksum:

```cmake
include(FetchContent)
FetchContent_Declare(fmt
  URL      https://github.com/fmtlib/fmt/releases/download/12.2.0/fmt-12.2.0.zip
  URL_HASH SHA256=a2f4a8d51178f954e4c339007f77edd76ba0cb2e36f87a48e5a5403d9be5878f
  SYSTEM)
FetchContent_MakeAvailable(fmt)
target_link_libraries(shop PRIVATE fmt::fmt)
```

For many libraries, a package manager such as **vcpkg** or **Conan** is easier. Both can write down exact versions in a file. Commit that file.
