---
title: Files and streams
group: Standard library
summary: Reading and writing files, checking for errors at the right moment, std::filesystem, and saving so that a crash can't destroy anything.
---
## Read

```cpp
#include <filesystem>
#include <fstream>
#include <iterator>
#include <print>
#include <string>

int main() {
    const auto path = std::filesystem::temp_directory_path() / "cppref-example.txt";
    {
        std::ofstream out(path);
        std::println(out, "one");
        std::println(out, "two");
        out.close();
        if (!out) return 1;                    // was everything written?
    }

    std::ifstream in(path);
    if (!in) return 1;                         // could it be opened?
    int lines = 0;
    for (std::string line; std::getline(in, line);) lines++;
    if (in.bad()) return 1;                    // did reading break off?
    std::println("{} lines", lines);

    std::ifstream again(path, std::ios::binary);
    const std::string all(std::istreambuf_iterator<char>(again), {});
    std::println("{} bytes", all.size());
    std::filesystem::remove(path);
}
```

```text
2 lines
8 bytes
```

| Question | Ask |
|---|---|
| did it open? | `if (!file)` |
| did the last read work? | use the read itself as the condition: `while (std::getline(in, line))` |
| was it the end or an error? | `in.eof()`, `in.bad()` |
| was everything written? | `out.close(); if (!out)` |

> [!PITFALL]
> `while (!in.eof())` runs once too often. The end is only noticed after a read has failed.

Add `std::ios::binary` for everything that isn't text. Otherwise Windows changes line endings.

## Files and folders

```cpp
#include <filesystem>
#include <print>
#include <system_error>

namespace fs = std::filesystem;

int main() {
    const fs::path p = fs::path("logs") / "2026" / "app.log";
    std::println("{} | {} | {}", p.filename().string(), p.extension().string(), p.parent_path().string());
    std::println("{}", (fs::path("/srv/data") / "/etc/passwd").string());

    std::error_code error;
    const auto size = fs::file_size("/no/such/file", error);
    std::println("{} {}", error ? "failed" : "ok", size == static_cast<std::uintmax_t>(-1));
}
```

```text
app.log | .log | logs/2026
/etc/passwd
failed true
```

Look at the second line of the output: joining with a path that starts with `/` **throws away** the first part. A name from a stranger can lead out of your folder that way, and with `..` too. See [secure C++](/cpp-reference/secure-cpp).

Every function of `std::filesystem` comes twice: one throws, and the other one, with an `std::error_code`, tells you.

| Need | Function |
|---|---|
| exists, is a file, is a folder | `exists`, `is_regular_file`, `is_directory` |
| about the link itself | `symlink_status` |
| what's in it | `directory_iterator`, `recursive_directory_iterator` |
| make, copy, rename, delete | `create_directories`, `copy_file`, `rename`, `remove`, `remove_all` |
| free space | `space(path).available` |

Between a question and the next line, somebody else can change the answer. `if (!exists(p)) create(p)` isn't safe in a folder that others can write to. Do it in one step: `std::ofstream out(p, std::ios::noreplace);` creates the file and fails if there is one. Clang's library has it from version 16 on, GCC's from 12 on.

## Save without losing anything

1. Write the new contents to a **new file in the same folder**.
2. Check every step, also `close`.
3. Where a power cut matters, call `fsync` on it (POSIX).
4. `rename` it over the old one. That happens completely or not at all.

The lesson [emberconf](/tracks/cpp-foundations/cx07-emberconf) builds this and tests every step.
