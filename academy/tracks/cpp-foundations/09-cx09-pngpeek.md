---
title: "CX9: pngpeek, look inside a picture"
group: "Part 3: Files, threads and strangers"
summary: Read a binary file that may be lying to you, and learn std::span, byte order, checked arithmetic and fuzzing.
---
## What you'll build

`pngpeek` lists the parts of a PNG picture, checks their checksums, and reports what doesn't belong there:

```text
$ ./pngpeek holiday.png
64 x 48 pixels, 9216 bytes when unpacked
  IHDR        13 bytes  ok
  tEXt        25 bytes  ok
  IDAT      6244 bytes  ok
  IEND         0 bytes  ok
text: Comment\x00meet me at pier 4
! 126 bytes after the end of the picture, which look like a ZIP file
```

A holiday picture with a message in it, and a ZIP file stuck to its end. Any picture viewer would show you the beach and say nothing.

## What you'll learn

- Bytes, `std::byte`, and `std::span`: a pointer that knows its size
- Byte order, and reading numbers out of bytes
- Checking a size from a file without falling into an overflow
- **Fuzzing**: a program that invents broken files for you, by the hundred thousand

## Step 1: what a PNG looks like

A PNG file starts with 8 fixed bytes. After that come **chunks**, one after the other:

| Bytes | Meaning |
|---|---|
| 4 | the size of the body |
| 4 | the type, as letters: `IHDR`, `IDAT`, `IEND` |
| size | the body |
| 4 | a checksum of type and body |

`IHDR` is the header with the width and height. `IDAT` holds the pixels. `IEND` is the end. Most file formats work like this: **a size, and then that many bytes**. Archives, videos, fonts and network messages do too, so what you learn here applies to all of them.

The size has four bytes, with the big end first. The bytes `00 00 01 02` are 1 × 256 + 2 = 258. This is called **big endian**. Your computer most likely stores its own numbers the other way round.

> [!PITFALL]
> Don't copy or cast bytes straight into an `int`. You'd get 33,619,968 and not 258 on most computers, and reading an `int` from an address that isn't meant for one is undefined behavior. Put the number together byte by byte. That works everywhere.

## Step 2: the careless version

```cpp
// naive.cpp - lists the parts of a PNG file, and believes every number in it
#include <cstdint>
#include <fstream>
#include <iterator>
#include <print>
#include <string>
#include <vector>

int main(int argc, char** argv) {
    if (argc != 2) return 2;
    std::ifstream file(argv[1], std::ios::binary);
    const std::vector<unsigned char> data(std::istreambuf_iterator<char>(file), {});
    const auto end = static_cast<std::uint32_t>(data.size());

    const auto byte = [&](std::uint32_t i) { return std::uint32_t{data[i]}; };
    std::uint32_t at = 8;                                    // after the signature
    while (at + 12 <= end) {
        const std::uint32_t size = byte(at) << 24 | byte(at + 1) << 16 | byte(at + 2) << 8 | byte(at + 3);
        if (at + 12 + size > end) break;                     // is there enough left? (bug)
        const unsigned char* body = data.data() + at + 8;
        std::uint32_t sum = 0;
        for (std::uint32_t i = 0; i < size; i++) sum += body[i];
        std::println("{} {} bytes, sum {}", std::string(body - 4, body), size, sum);
        at += 12 + size;
    }
}
```

It doesn't look careless. It even asks whether there's enough left in the file. With a normal picture it works:

```text
$ ./naive plain.png
IHDR 13 bytes, sum 122
tEXt 25 bytes, sum 2185
IDAT 6244 bytes, sum 780318
IEND 0 bytes, sum 0
```

Now a file of 20 bytes, written by somebody who has read the code:

```text
$ printf '\x89PNG\r\n\x1a\n\xff\xff\xff\xf4IDAT0123' > lying.png
$ ./naive lying.png
...
==16651==ERROR: AddressSanitizer: heap-buffer-overflow on address 0x503000000060 at pc 0x5618a54d84c6 bp 0x7fff2027f020 sp 0x7fff2027f010
READ of size 1 at 0x503000000060 thread T0
    #0 0x5618a54d84c5 in main /home/ada/cx9/naive.cpp:22
...
SUMMARY: AddressSanitizer: heap-buffer-overflow /home/ada/cx9/naive.cpp:22 in main
...
```

The size in the file is `ff ff ff f4`, which is 4,294,967,284. The check calculates `at + 12 + size`, so 8 + 12 + 4,294,967,284. That doesn't fit into 32 bits. The sum wraps around, and what's left is **8**. Is 8 bigger than 20? No. So the check says that everything is fine, and the loop runs through 4 GB of memory that don't belong to the file.

Without the sanitizer, the program would have read whatever is behind the file in memory. Holes like this one have been found in picture, font and video libraries again and again, and they're valuable to attackers, because a phone opens a picture without asking anyone.

**The check was there. The arithmetic in the check was the hole.**

## Step 3: compare, don't add

Turn the question around. Not "does the end of this chunk lie inside the file?", but "is the size bigger than what's left?":

```cpp
// (excerpt)
if (at + 12 + size > end) break;      // the sum can wrap around
if (size > rest.size()) break;        // nothing is added, so nothing can wrap
```

To always have "what's left" at hand, use a **`std::span`**. It holds a place and a length, like `string_view`, but for any type:

```cpp
// reader.hpp (excerpt)
class Reader {
public:
    explicit Reader(Bytes data) noexcept : rest_(data) {}

    // The next count bytes, or nothing if there aren't that many. Only success moves on.
    std::optional<Bytes> take(std::size_t count) noexcept {
        if (count > rest_.size()) return std::nullopt;       // compare, don't add
        const Bytes taken = rest_.first(count);
        rest_ = rest_.subspan(count);
        return taken;
    }

    // A number of four bytes with the big end first.
    std::optional<std::uint32_t> number() noexcept {
        const auto bytes = take(4);
        if (!bytes) return std::nullopt;
        std::uint32_t value = 0;
        for (const std::byte b : *bytes) value = value << 8 | std::to_integer<std::uint32_t>(b);
        return value;
    }

    Bytes rest() const noexcept { return rest_; }

private:
    Bytes rest_;
};
```

`std::span<const std::byte>` is a view of bytes that you may read but not change. `first(n)` is a view of the first n, and `subspan(n)` a view of what comes after. `std::byte` is a type for raw bytes. You can't accidentally calculate with it, and `std::to_integer` turns it into a number.

`Reader` has one rule: **`take` is the only way forward, and it checks**. It gives you exactly as many bytes as you asked for, or nothing. The rest of the program can't read outside the file, because it never gets the chance. That's the habit from [CX5](/tracks/cpp-foundations/cx05-gatelist) again: one small class that has to be right, and everything around it is safe.

> [!PITFALL]
> A `span` is a view. It must not outlive the bytes it looks at. And `first` and `subspan` don't check by themselves: asking for more than there is, is undefined behavior. That's why `take` compares first.

## Step 4: sizes that ask for memory

A size can also lie when it's **not** about the file. The header of a picture says how wide and high it is, and a viewer gets memory for all the pixels before it unpacks them. A picture that claims to be 100,000 × 100,000 pixels needs 40 GB, and the file can be tiny.

`pngpeek` doesn't unpack anything, but it tells you how much memory a viewer would need. Even that calculation can overflow, so it uses a checked multiplication:

```cpp
// png.hpp (excerpt)
// a * b, or nothing if the result doesn't fit.
constexpr std::optional<std::uint64_t> multiply(std::uint64_t a, std::uint64_t b) {
    if (b != 0 && a > UINT64_MAX / b) return std::nullopt;
    return a * b;
}
```

If `a` is bigger than the largest number divided by `b`, then `a * b` doesn't fit. Division can't overflow, so the question itself is safe.

```cpp
// png.cpp (excerpt)
    const std::uint64_t row = (*width * *values * bits + 7) / 8;      // at most 2^31 * 4 * 16, which fits
    report.memory = multiply(row, *height);
    if (!report.memory || *report.memory > 1'000'000'000) {
        report.findings.emplace_back("the picture would need more than 1 GB of memory");
    }
}
```

One bad idea is missing in this program: `std::vector<char> body(size);` with a size from the file. That line asks for the memory **first** and finds out later that the bytes aren't there. In `pngpeek`, `read_file` collects what's really in the file, piece by piece and up to a limit. Everything after that is only a view of it.

## Step 5: walk through the chunks

```cpp
// png.cpp (excerpt)
    bool ended = false;
    while (!ended && report.chunks.size() < max_chunks) {
        report.left_over = reader.rest().size();
        const auto size = reader.number();
        const auto type = reader.take(4);
        if (!size || !type) break;
        const auto body = reader.take(*size);
        const auto checksum = reader.number();
        const std::string name = printable(text_of(*type), 4);
        if (!body || !checksum) {
            report.findings.push_back(std::format("{} says it has {} bytes, but the file ends before that", name, *size));
            break;
        }

        const bool ok = crc32(*type, *body) == *checksum;
        report.chunks.push_back(Chunk{name, *size, ok});
        report.left_over = reader.rest().size();
        if (!ok) report.findings.push_back(std::format("the checksum of {} is wrong", name));
        if ((name == "IHDR") != (report.chunks.size() == 1)) {
            report.findings.emplace_back("the header must come first, and only once");
        } else if (name == "IHDR") {
            read_header(*body, report);
        }
        if (name == "tEXt" && report.texts.size() < max_texts) report.texts.push_back(printable(text_of(*body), 200));
        ended = name == "IEND";
    }
```

Read it with an attacker's eyes:

- **It ends.** Every round takes at least 12 bytes or stops, and there's a limit of 10,000 chunks.
- **It keeps little.** At most 100 texts of 200 characters each.
- **Nothing reaches the terminal raw.** Type and text go through `printable`. A chunk type should be four letters, but nobody forces an attacker to use letters.
- **It reports and goes on**, or reports and stops. It never guesses.

The checksum catches damage: one flipped bit, and it's wrong. It doesn't catch an attacker, who simply calculates a new one. A checksum isn't a signature.

## Step 6: what's hidden here

Two places in a PNG can hold more than a picture:

- **`tEXt` chunks** hold comments. Cameras and programs write names, places and software versions into pictures, and people publish them without knowing.
- **Bytes after `IEND`.** Viewers stop reading there. A ZIP file, on the other hand, is read from its **end**. So one file can be a proper picture and a proper archive at the same time.

Make one yourself: `cat beach.png secret.zip > holiday.png`. Both a picture viewer and `unzip` will open it.

`pngpeek` measures what's left after the end and looks at the first four bytes. If you check files that people upload, this is one of the things to look for.

## Step 7: a machine that invents broken files

In [CX4](/tracks/cpp-foundations/cx04-probewatch) you cut one good line at every place. The tests of `pngpeek` do that too, and they flip every single bit of a picture. But all of those are mistakes **you** thought of.

A **fuzzer** invents inputs. It calls your function with random bytes, watches which lines of your code ran, and keeps every input that reached a new line. From those it makes the next ones. So it finds its way into your program, step by step, without knowing what a PNG is.

You write one function, and libFuzzer does the rest. Try it on the careless loop first:

```cpp
// fuzz_naive.cpp - the careless loop, with a fuzzer in front of it
#include <cstddef>
#include <cstdint>

extern "C" int LLVMFuzzerTestOneInput(const std::uint8_t* data, std::size_t size) {
    const auto end = static_cast<std::uint32_t>(size);
    const auto byte = [&](std::uint32_t i) { return std::uint32_t{data[i]}; };
    std::uint32_t at = 0;
    std::uint32_t sum = 0;
    while (at + 12 <= end) {
        const std::uint32_t length = byte(at) << 24 | byte(at + 1) << 16 | byte(at + 2) << 8 | byte(at + 3);
        if (at + 12 + length > end) break;
        for (std::uint32_t i = 0; i < length; i++) sum += byte(at + 8 + i);
        at += 12 + length;
    }
    return sum == 1 ? -1 : 0;
}
```

```text
$ clang++-18 -std=c++23 -g -O1 -fsanitize=fuzzer,address,undefined fuzz_naive.cpp -o fuzz_naive
$ ./fuzz_naive
...
==16664==ERROR: AddressSanitizer: heap-buffer-overflow on address 0x503000003381 at pc 0x561ef1d6fc67 bp 0x7ffc6ae27050 sp 0x7ffc6ae27048
READ of size 1 at 0x503000003381 thread T0
    #0 0x561ef1d6fc66 in LLVMFuzzerTestOneInput::$_0::operator()(unsigned int) const /home/ada/cx9/fuzz_naive.cpp:7:67
    #1 0x561ef1d6fc66 in LLVMFuzzerTestOneInput /home/ada/cx9/fuzz_naive.cpp:13:59
...
SUMMARY: AddressSanitizer: heap-buffer-overflow /home/ada/cx9/fuzz_naive.cpp:7:67 in LLVMFuzzerTestOneInput::$_0::operator()(unsigned int) const
...
artifact_prefix='./'; Test unit written to ./crash-36e2a5fe2c60e79ae0bf9148a50eeca77f27cba7
...
```

It took a fraction of a second. Nobody told it about sizes or overflows. It also saves the input in a file called `crash-` and a long number. **Keep that file.** Run `./fuzz_naive crash-...` to see the same crash again, and make it a test when you've fixed the bug.

Now the real one:

```cpp
// fuzz_png.cpp - libFuzzer calls this with one invented file after the other
#include <cstdint>
#include <cstdlib>
#include <span>

#include "png.hpp"

extern "C" int LLVMFuzzerTestOneInput(const std::uint8_t* data, std::size_t size) {
    const Report report = inspect(std::as_bytes(std::span(data, size)));

    // A rule that must hold for every file: the parts and the rest add up to the whole
    if (!report.chunks.empty()) {
        std::uint64_t sum = 8 + report.left_over;
        for (const Chunk& chunk : report.chunks) sum += 12 + std::uint64_t{chunk.size};
        if (sum != size) std::abort();
    }
    return 0;
}
```

A crash is easy to notice. A wrong answer isn't, so this fuzzer also checks a **rule that must hold for every input**: the sizes of all the chunks and the rest must add up to the size of the file. If they ever don't, `abort` turns the wrong answer into a crash.

```text
$ ./fuzz_png -max_total_time=30 corpus
...
Done 233391 runs in 31 second(s)
```

That's hundreds of thousands of files in half a minute, and none of them broke the rule or the program. In ten minutes it's millions. The folder `corpus` holds a few good pictures to start from. With those, the fuzzer gets deep into the program much sooner.

> [!NOTE]
> libFuzzer comes with Clang: `sudo apt install clang` on Ubuntu, and `brew install llvm` on a Mac, because Apple's own compiler leaves it out. Then use `$(brew --prefix llvm)/bin/clang++` for this one command.

Does this prove that there's no bug? No. It proves that a very stubborn attacker with half a minute didn't find one. Give it an hour before a release, and let it run regularly. [CX11](/tracks/cpp-foundations/cx11-ship-it) shows how to make a server do that.

## Practice

**1.** The network sends a message: two bytes for the length (big end first), then that many bytes of text. Write `std::optional<std::string> read_message(Reader& reader)` with the `Reader` from this lesson.

:::solution
```cpp
// (excerpt)
std::optional<std::string> read_message(Reader& reader) {
    const auto size = reader.take(2);
    if (!size) return std::nullopt;
    const std::size_t count = std::to_integer<std::size_t>((*size)[0]) << 8 | std::to_integer<std::size_t>((*size)[1]);
    const auto body = reader.take(count);
    if (!body) return std::nullopt;
    std::string text;
    for (const std::byte b : *body) text += std::to_integer<char>(b);
    return text;
}
```

Two bytes can say at most 65,535, so the format itself sets a limit. With four bytes you'd add one of your own.
:::

**2.** A protocol lets one side say: "Send me my text back, it's 500 bytes long", when the text is only 3 bytes long. What happens in a server that believes the number?

:::answer
It answers with the 3 bytes and the next 497 bytes of its own memory. Those can be passwords, keys, or other people's messages. This happened in 2014 in OpenSSL, the library behind most of the encrypted web, and became known as **Heartbleed**. The missing line was a comparison of the claimed size with the real one.
:::

**3.** Someone suggests: "Just use 64-bit numbers for `at` and `size`. Then the sum can't wrap." Is that right?

:::answer
For this file, yes: a 32-bit size plus a 64-bit position can't get that high. But it holds only as long as nobody reads a 64-bit size from a file, and many formats have those. Comparing with what's left is right for every size, and you don't have to think about it again.
:::

## Project solution

> [!PROJECT]
> Build `pngpeek FILE`:
> 1. it lists every chunk with its type, its size and whether the checksum is right;
> 2. it shows width, height, and the memory that the pixels would need, calculated without overflow;
> 3. it shows texts, cleaned, and reports data after the end;
> 4. no file, however broken, makes it crash, hang, or use much more memory than the file has;
> 5. a fuzzer runs for a minute without finding anything;
> 6. it returns 0 when all is well, 1 when something doesn't add up, and 2 when the file couldn't be read.

:::solution Project solution
`reader.hpp`:

```cpp
// reader.hpp - walks through bytes and never past the end
#ifndef READER_HPP
#define READER_HPP

#include <cstddef>
#include <cstdint>
#include <optional>
#include <span>

using Bytes = std::span<const std::byte>;

class Reader {
public:
    explicit Reader(Bytes data) noexcept : rest_(data) {}

    // The next count bytes, or nothing if there aren't that many. Only success moves on.
    std::optional<Bytes> take(std::size_t count) noexcept {
        if (count > rest_.size()) return std::nullopt;       // compare, don't add
        const Bytes taken = rest_.first(count);
        rest_ = rest_.subspan(count);
        return taken;
    }

    // A number of four bytes with the big end first.
    std::optional<std::uint32_t> number() noexcept {
        const auto bytes = take(4);
        if (!bytes) return std::nullopt;
        std::uint32_t value = 0;
        for (const std::byte b : *bytes) value = value << 8 | std::to_integer<std::uint32_t>(b);
        return value;
    }

    Bytes rest() const noexcept { return rest_; }

private:
    Bytes rest_;
};

#endif
```

`png.hpp`:

```cpp
// png.hpp - what a PNG file says about itself, and what doesn't add up
#ifndef PNG_HPP
#define PNG_HPP

#include <cstdint>
#include <optional>
#include <string>
#include <string_view>
#include <vector>

#include "reader.hpp"

struct Chunk {
    std::string type;                        // four letters, such as IDAT
    std::uint32_t size = 0;
    bool checksum_ok = false;
};

struct Report {
    std::uint32_t width = 0;
    std::uint32_t height = 0;
    std::optional<std::uint64_t> memory;     // bytes to unpack the pixels, if that can be calculated
    std::vector<Chunk> chunks;
    std::vector<std::string> texts;          // already safe to print
    std::size_t left_over = 0;               // bytes after the end of the picture
    std::vector<std::string> findings;       // what doesn't add up
};

inline constexpr std::size_t max_chunks = 10'000;
inline constexpr std::size_t max_texts = 100;

// Never throws because of what is in data, and never reads outside of it.
Report inspect(Bytes data);

// a * b, or nothing if the result doesn't fit.
constexpr std::optional<std::uint64_t> multiply(std::uint64_t a, std::uint64_t b) {
    if (b != 0 && a > UINT64_MAX / b) return std::nullopt;
    return a * b;
}

std::uint32_t crc32(Bytes a, Bytes b);
std::string printable(std::string_view text, std::size_t limit);

#endif
```

`png.cpp`:

```cpp
// png.cpp
#include "png.hpp"

#include <algorithm>
#include <array>
#include <format>

namespace {

constexpr std::array<unsigned char, 8> signature = {0x89, 'P', 'N', 'G', '\r', '\n', 0x1a, '\n'};

constexpr std::array<std::uint32_t, 256> make_table() {
    std::array<std::uint32_t, 256> table{};
    for (std::uint32_t i = 0; i < 256; i++) {
        std::uint32_t c = i;
        for (int bit = 0; bit < 8; bit++) c = c & 1 ? 0xedb88320 ^ c >> 1 : c >> 1;
        table[i] = c;
    }
    return table;
}
constexpr auto table = make_table();

std::string text_of(Bytes bytes) {
    std::string text;
    for (const std::byte b : bytes) text += std::to_integer<char>(b);
    return text;
}

bool starts_with(Bytes data, std::string_view text) { return text_of(data.first(std::min(data.size(), text.size()))) == text; }

// How many values make up one pixel, by the color type in the header
std::optional<std::uint64_t> values_per_pixel(int color_type) {
    switch (color_type) {
        case 0: return 1;                    // gray
        case 2: return 3;                    // red, green, blue
        case 3: return 1;                    // a place in a palette
        case 4: return 2;                    // gray and see-through
        case 6: return 4;                    // red, green, blue and see-through
        default: return std::nullopt;
    }
}

void read_header(Bytes body, Report& report) {
    Reader reader(body);
    const auto width = reader.number();
    const auto height = reader.number();
    const auto kind = reader.take(5);
    if (!width || !height || !kind || !reader.rest().empty()) {
        report.findings.emplace_back("the header has the wrong size");
        return;
    }
    report.width = *width;
    report.height = *height;
    constexpr std::uint32_t biggest = 0x7fffffff;
    if (*width == 0 || *height == 0 || *width > biggest || *height > biggest) {
        report.findings.emplace_back("the width or height is not allowed");
        return;
    }
    const auto bits = std::to_integer<std::uint64_t>((*kind)[0]);
    const auto values = values_per_pixel(std::to_integer<int>((*kind)[1]));
    if (!values || !(bits == 1 || bits == 2 || bits == 4 || bits == 8 || bits == 16)) {
        report.findings.emplace_back("the kind of color is not known");
        return;
    }
    const std::uint64_t row = (*width * *values * bits + 7) / 8;      // at most 2^31 * 4 * 16, which fits
    report.memory = multiply(row, *height);
    if (!report.memory || *report.memory > 1'000'000'000) {
        report.findings.emplace_back("the picture would need more than 1 GB of memory");
    }
}

}  // namespace

std::uint32_t crc32(Bytes a, Bytes b) {
    std::uint32_t c = 0xffffffff;
    for (const Bytes part : {a, b}) {
        for (const std::byte x : part) c = table[(c ^ std::to_integer<std::uint32_t>(x)) & 0xff] ^ c >> 8;
    }
    return ~c;
}

std::string printable(std::string_view text, std::size_t limit) {
    std::string result;
    for (const char c : text.substr(0, limit)) {
        const auto byte = static_cast<unsigned char>(c);
        if (byte >= 0x20 && byte < 0x7f) {
            result += c;
        } else {
            result += std::format("\\x{:02x}", byte);
        }
    }
    if (text.size() > limit) result += "...";
    return result;
}

Report inspect(Bytes data) {
    Report report;
    Reader reader(data);
    const auto start = reader.take(signature.size());
    if (!start || !std::ranges::equal(*start, signature, {}, [](std::byte b) { return std::to_integer<unsigned char>(b); })) {
        report.findings.emplace_back("this is not a PNG file");
        report.left_over = data.size();
        return report;
    }

    bool ended = false;
    while (!ended && report.chunks.size() < max_chunks) {
        report.left_over = reader.rest().size();
        const auto size = reader.number();
        const auto type = reader.take(4);
        if (!size || !type) break;
        const auto body = reader.take(*size);
        const auto checksum = reader.number();
        const std::string name = printable(text_of(*type), 4);
        if (!body || !checksum) {
            report.findings.push_back(std::format("{} says it has {} bytes, but the file ends before that", name, *size));
            break;
        }

        const bool ok = crc32(*type, *body) == *checksum;
        report.chunks.push_back(Chunk{name, *size, ok});
        report.left_over = reader.rest().size();
        if (!ok) report.findings.push_back(std::format("the checksum of {} is wrong", name));
        if ((name == "IHDR") != (report.chunks.size() == 1)) {
            report.findings.emplace_back("the header must come first, and only once");
        } else if (name == "IHDR") {
            read_header(*body, report);
        }
        if (name == "tEXt" && report.texts.size() < max_texts) report.texts.push_back(printable(text_of(*body), 200));
        ended = name == "IEND";
    }

    if (!ended) report.findings.emplace_back("the end of the picture is missing");
    if (ended && report.left_over > 0) {
        report.findings.push_back(std::format("{} bytes after the end of the picture{}", report.left_over,
                                              starts_with(reader.rest(), "PK\x03\x04") ? ", which look like a ZIP file" : ""));
    }
    return report;
}
```

`pngpeek.cpp`:

```cpp
// pngpeek.cpp - what's inside this picture?
#include <cstddef>
#include <exception>
#include <fstream>
#include <print>
#include <span>
#include <stdexcept>
#include <vector>

#include "png.hpp"

constexpr std::size_t max_file = std::size_t{256} * 1024 * 1024;

// Reads a file piece by piece, so that only what is really there takes up memory.
std::vector<char> read_file(const char* path) {
    std::ifstream file(path, std::ios::binary);
    if (!file) throw std::runtime_error("can't open the file");
    std::vector<char> data;
    std::vector<char> piece(65536);
    while (file.read(piece.data(), std::ssize(piece)) || file.gcount() > 0) {
        data.insert(data.end(), piece.begin(), piece.begin() + file.gcount());
        if (data.size() > max_file) throw std::runtime_error("the file is bigger than 256 MB");
    }
    if (file.bad()) throw std::runtime_error("reading the file failed");
    return data;
}

int main(int argc, char** argv) {
    if (argc != 2) {
        std::println(stderr, "usage: pngpeek FILE");
        return 2;
    }
    try {
        const std::vector<char> data = read_file(argv[1]);
        const Report report = inspect(std::as_bytes(std::span(data)));
        std::println("{} x {} pixels, {} bytes when unpacked", report.width, report.height, report.memory.value_or(0));
        for (const Chunk& chunk : report.chunks) {
            std::println("  {}  {:>8} bytes  {}", chunk.type, chunk.size, chunk.checksum_ok ? "ok" : "WRONG CHECKSUM");
        }
        for (const std::string& text : report.texts) std::println("text: {}", text);
        for (const std::string& finding : report.findings) std::println("! {}", finding);
        return report.findings.empty() ? 0 : 1;
    } catch (const std::exception& problem) {
        std::println(stderr, "pngpeek: {}", problem.what());
        return 2;
    }
}
```

`test_png.cpp`:

```cpp
// test_png.cpp
#undef NDEBUG
#include <cassert>
#include <print>
#include <string>

#include "png.hpp"

using namespace std::string_literals;

static_assert(multiply(1ull << 32, 1ull << 31) == 1ull << 63);
static_assert(!multiply(1ull << 32, 1ull << 32));
static_assert(multiply(5, 0) == 0);

Bytes bytes(const std::string& text) { return std::as_bytes(std::span(text)); }

std::string number(std::uint32_t n) {
    return {static_cast<char>(n >> 24), static_cast<char>(n >> 16), static_cast<char>(n >> 8), static_cast<char>(n)};
}

std::string chunk(const std::string& type, const std::string& body) {
    return number(static_cast<std::uint32_t>(body.size())) + type + body + number(crc32(bytes(type), bytes(body)));
}

std::string picture(std::uint32_t width, std::uint32_t height, const std::string& extra = "") {
    return "\x89PNG\r\n\x1a\n"s + chunk("IHDR", number(width) + number(height) + "\x08\x06\0\0\0"s) + extra +
           chunk("IDAT", "pretend these are pixels") + chunk("IEND", "");
}

bool finds(const std::string& file, std::string_view what) {
    for (const std::string& finding : inspect(bytes(file)).findings) {
        if (finding.contains(what)) return true;
    }
    return false;
}

int main() {
    assert(crc32(bytes("1234"), bytes("56789")) == 0xcbf43926);      // the published test value

    const std::string good = picture(640, 480, chunk("tEXt", "Comment\0hi\x1b[2J"s));
    const Report report = inspect(bytes(good));
    assert(report.findings.empty() && report.chunks.size() == 4);
    assert(report.width == 640 && report.memory == 640 * 480 * 4);
    assert(report.texts.at(0) == "Comment\\x00hi\\x1b[2J");

    // Cut off after every byte: always a finding, never a crash
    for (std::size_t n = 0; n < good.size(); n++) assert(!inspect(bytes(good.substr(0, n))).findings.empty());

    // One changed bit anywhere is noticed
    for (std::size_t i = 0; i < good.size(); i++) {
        for (int bit = 0; bit < 8; bit++) {
            std::string bad = good;
            bad[i] = static_cast<char>(bad[i] ^ (1 << bit));
            assert(!inspect(bytes(bad)).findings.empty());
        }
    }

    // Lies
    const std::string start = good.substr(0, 8);
    for (const std::uint32_t size : {0xffffffffu, 0xfffffff4u, 0xfffffff0u, 0x7fffffffu, 13u}) {
        assert(finds(start + number(size) + "IHDR", "the file ends before that"));
    }
    assert(finds(picture(0, 5), "not allowed"));
    assert(finds(picture(0x7fffffff, 0x7fffffff), "more than 1 GB"));
    assert(finds(good + "PK\x03\x04", "4 bytes after the end of the picture, which look like a ZIP file"));
    assert(finds(start + chunk("IEND", ""), "header must come first"));
    assert(finds("GIF89a", "not a PNG"));

    std::println("all tests passed");
}
```

`fuzz_png.cpp` is the one from step 7.

`Makefile`:

```makefile
# Makefile
CXX      ?= c++
WARN     := -std=c++23 -Wall -Wextra -Wpedantic -Wshadow -Wconversion
CHECKED  := -D_GLIBCXX_ASSERTIONS -D_LIBCPP_HARDENING_MODE=_LIBCPP_HARDENING_MODE_FAST
DEV      := $(WARN) $(CHECKED) -g -fsanitize=address,undefined -fno-sanitize-recover=all
SHIP     := $(WARN) $(CHECKED) -O2 -U_FORTIFY_SOURCE -D_FORTIFY_SOURCE=3 -fstack-protector-strong

.PHONY: all test clean

all: pngpeek

pngpeek: pngpeek.cpp png.cpp png.hpp reader.hpp
	$(CXX) $(SHIP) pngpeek.cpp png.cpp -o $@

test: test_png.cpp png.cpp png.hpp reader.hpp
	$(CXX) $(DEV) test_png.cpp png.cpp -o test_png
	./test_png

clean:
	rm -f pngpeek test_png
```
:::

> [!CHALLENGE]
> Write `pngclean`, which copies a picture and keeps only the chunks it needs: `IHDR`, `PLTE`, `tRNS`, `IDAT` and `IEND`. Save it the way you learned in [CX7](/tracks/cpp-foundations/cx07-emberconf). Then check with `pngpeek` that nothing about you is left in it.

## Quick reference

| Need | Write |
|---|---|
| A view of bytes | `std::span<const std::byte>` |
| Bytes of a vector | `std::as_bytes(std::span(data))` |
| The first n, and the rest | `s.first(n)`, `s.subspan(n)`, after comparing with `s.size()` |
| A byte as a number | `std::to_integer<int>(b)` |
| Is there enough left? | `if (size > rest.size())`, never `at + size > end` |
| Does a × b fit? | `a > max / b` means no |
| Build a fuzzer | `clang++ -fsanitize=fuzzer,address,undefined` |
| Repeat a crash | `./fuzz_png crash-...` |

## The habits so far

1. Make wrong objects impossible. Everything has exactly one owner. Prepare first, then switch.
2. **A size from outside is a claim.** Compare it with what's really there.
3. **Compare, don't add.** The check must not overflow either.
4. **One small reader checks. Everyone else goes through it.**
5. **Memory only for what has arrived**, not for what was announced.
6. **Let a fuzzer read your files before a stranger does**, and turn every crash into a test.

## Self-check

**Q1.** Why did `at + 12 + size > end` let the lying file through?

:::answer
The sum was too big for 32 bits and wrapped around to a small number. The comparison was right, but with a wrong sum.
:::

**Q2.** What does a fuzzer do that random bytes alone don't?

:::answer
It watches which parts of the program each input reaches and keeps the ones that got somewhere new. So it works its way past the first checks, where purely random bytes would nearly always stop.
:::

**Q3.** All the checksums in a picture are right. Is it safe?

:::answer
No. The checksum shows that the file wasn't damaged by accident. Whoever makes a hostile file puts the right checksum in.
:::

## Checkpoint

You can open files from strangers, and you've had more than a hundred thousand of them invented to prove it. Next: [CX10](/tracks/cpp-foundations/cx10-hashhunt), where your program does several things at the same time, and a new kind of bug appears that shows up only sometimes.
