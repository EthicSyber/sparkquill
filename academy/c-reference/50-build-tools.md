---
title: Build tools - compiler flags, Make and CMake
group: Tools and safety
summary: The compile and link steps, the warning and debug flags worth always using, a Makefile with automatic header dependencies, and the same project in CMake with tests and a sanitizer option.
---
## Compile, then link

Every C build has two steps, even when one command does both:

1. **Compile**: each `.c` file becomes an object file (`.o`) on its own. The compiler only sees that file plus the headers it includes.
2. **Link**: the linker joins the object files and libraries into one program, matching each call to the one definition of that function.

```bash
cc -std=c17 -Wall -Wextra -c src/greet.c -o greet.o    # compile only
cc -std=c17 -Wall -Wextra -c src/main.c -o main.o
cc main.o greet.o -o greet                              # link
cc -std=c17 -Wall -Wextra src/*.c -o greet              # both at once
```

An error that names a function and says `undefined reference to` comes from the linker: the declaration was found, but no object file defines it. See [warnings and crashes](/c-reference/warnings-and-crashes).

## Flags worth knowing

| Flag | Does |
|---|---|
| `-std=c17` / `-std=c23` | pick the language version (`gnu17` adds GNU extensions) |
| `-Wall -Wextra` | the warnings everyone should see; always on |
| `-Wpedantic` | warn about anything not in the chosen standard |
| `-Werror` | turn warnings into errors (good in CI, annoying on new compilers) |
| `-Wshadow -Wconversion -Wformat=2` | stricter checks for new code |
| `-O0` / `-O2` / `-Os` | no optimisation (debugging) / fast / small |
| `-g` | debug information for `gdb`, `lldb` and sanitizer reports |
| `-fsanitize=address,undefined` | catch memory errors and undefined behaviour at run time |
| `-D NAME=value` | define a macro, same as `#define` |
| `-I dir` | add a directory to search for `#include "..."` headers |
| `-L dir` / `-l name` | add a library directory / link `libname` (put `-l` after the files that use it) |
| `-MMD -MP` | write a `.d` dependency file per object (used by Make below) |
| `-fstack-protector-strong -D_FORTIFY_SOURCE=3` | hardening for release builds (see [secure C](/c-reference/secure-c)) |

`-lm` links the maths library on Linux; macOS includes it automatically.

## A small project

The examples below build this layout. `greet()` writes a greeting into a caller's buffer and returns `-1` when it does not fit.

```text
demo/
  src/greet.h
  src/greet.c
  src/main.c
  tests/test_greet.c
  Makefile
  CMakeLists.txt
```

```c
// src/greet.h
#ifndef GREET_H
#define GREET_H
#include <stddef.h>

int greet(char *out, size_t size, const char *name);

#endif
```

```c
// src/greet.c
#include "greet.h"
#include <stdio.h>

int greet(char *out, size_t size, const char *name) {
    int n = snprintf(out, size, "hello, %s", name);
    return (n < 0 || (size_t)n >= size) ? -1 : n;
}
```

```c
// tests/test_greet.c
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "greet.h"

int main(void) {
    char buf[16];
    assert(greet(buf, sizeof buf, "ada") == 10);
    assert(strcmp(buf, "hello, ada") == 0);
    assert(greet(buf, sizeof buf, "a very long name") == -1);
    puts("all tests passed");
    return 0;
}
```

## Make

`make` reads a **Makefile** of rules: a target, what it depends on, and the commands (each indented with a **tab**, not spaces) that rebuild the target when a dependency is newer.

```makefile
# Makefile
CC      ?= cc
CFLAGS  ?= -std=c17 -Wall -Wextra -Wpedantic -O2 -g
CPPFLAGS += -Isrc -MMD -MP
LDLIBS  +=

SRC  := src/greet.c
OBJ  := $(SRC:%.c=build/%.o)
DEPS := $(OBJ:.o=.d) build/src/main.d build/tests/test_greet.d

.PHONY: all test clean asan

all: build/greet

build/greet: build/src/main.o $(OBJ)
	$(CC) $(LDFLAGS) $^ $(LDLIBS) -o $@

build/test_greet: build/tests/test_greet.o $(OBJ)
	$(CC) $(LDFLAGS) $^ $(LDLIBS) -o $@

build/%.o: %.c
	@mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CFLAGS) -c $< -o $@

test: build/test_greet
	./build/test_greet

asan:
	$(MAKE) clean
	$(MAKE) test CFLAGS="-std=c17 -Wall -Wextra -O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer" \
	             LDFLAGS="-fsanitize=address,undefined"

clean:
	rm -rf build

-include $(DEPS)
```

| Piece | Means |
|---|---|
| `$@` | the target being built |
| `$<` | the first dependency |
| `$^` | all dependencies |
| `?=` / `+=` / `:=` | set if unset / append / set now |
| `build/%.o: %.c` | a pattern rule: how to build any object from its source |
| `.PHONY` | targets that are not files, so `make test` always runs |
| `-MMD -MP` and `-include $(DEPS)` | rebuild objects when a header they include changes |

```text
$ make
cc -Isrc -MMD -MP -std=c17 -Wall -Wextra -Wpedantic -O2 -g -c src/main.c -o build/src/main.o
cc -Isrc -MMD -MP -std=c17 -Wall -Wextra -Wpedantic -O2 -g -c src/greet.c -o build/src/greet.o
cc  build/src/main.o build/src/greet.o  -o build/greet
$ make test
cc -Isrc -MMD -MP -std=c17 -Wall -Wextra -Wpedantic -O2 -g -c tests/test_greet.c -o build/tests/test_greet.o
cc  build/tests/test_greet.o build/src/greet.o  -o build/test_greet
./build/test_greet
all tests passed
$ make
make: Nothing to be done for 'all'.
```

> [!PITFALL]
> `Makefile:16: *** missing separator.  Stop.` means a recipe line starts with spaces. Recipe lines must start with a tab; set your editor to keep tabs in Makefiles.

Run `make -j8` to build in parallel and `make -n` to print the commands without running them.

## CMake

CMake does not build anything itself. It **generates** a build (Makefiles or Ninja files) for the current platform, so the same project builds on Linux, macOS and Windows. It describes **targets** (libraries and programs) and what each one needs.

```cmake
# CMakeLists.txt
cmake_minimum_required(VERSION 3.20)
project(greet VERSION 1.0.0 LANGUAGES C)

set(CMAKE_C_STANDARD 17)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_C_EXTENSIONS OFF)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)   # compile_commands.json for clangd and clang-tidy

# Must come before the targets: these only apply to targets defined after them.
option(GREET_SANITIZE "Build with AddressSanitizer and UBSan" OFF)
if(GREET_SANITIZE)
  add_compile_options(-fsanitize=address,undefined -fno-omit-frame-pointer)
  add_link_options(-fsanitize=address,undefined)
endif()

add_library(greetlib src/greet.c)
target_include_directories(greetlib PUBLIC src)
target_compile_options(greetlib PRIVATE -Wall -Wextra -Wpedantic)

add_executable(greet src/main.c)
target_link_libraries(greet PRIVATE greetlib)
target_compile_options(greet PRIVATE -Wall -Wextra -Wpedantic)

include(CTest)
if(BUILD_TESTING)
  add_executable(test_greet tests/test_greet.c)
  target_link_libraries(test_greet PRIVATE greetlib)
  add_test(NAME greet COMMAND test_greet)
endif()

install(TARGETS greet)
```

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release   # configure: generate the build in build/
cmake --build build                               # compile and link
ctest --test-dir build                            # run the tests
cmake -S . -B build-asan -DGREET_SANITIZE=ON      # a second build folder with sanitizers
cmake --build build-asan && ctest --test-dir build-asan
```

| Idea | Means |
|---|---|
| `target_*` commands | settings for one target; `PUBLIC` also passes them to targets that link it, `PRIVATE` does not |
| `CMAKE_BUILD_TYPE` | `Debug` (`-g`), `Release` (`-O3`), `RelWithDebInfo` (`-O2 -g`), `MinSizeRel` |
| out-of-source builds | everything generated goes in `build/`; delete it to start over |
| `compile_commands.json` | tells editors (clangd) and `clang-tidy` how each file is compiled |
| `-G Ninja` | generate Ninja files instead of Makefiles; faster for big projects |

> [!TIP]
> Make is fine for a small tool you build on one kind of system. Reach for CMake when the code must build on Windows too, when other projects will use your library, or when you want IDE support.

## Other tools you will meet

- **pkg-config** prints the flags for an installed library: `cc app.c $(pkg-config --cflags --libs libcurl)`.
- **Meson** is a newer build system with a simpler syntax that also generates Ninja files.
- **clang-format** formats code and **clang-tidy** finds bugs and style problems; both read `compile_commands.json`.
- **ccache** caches compiler output so rebuilds after `make clean` are fast.
