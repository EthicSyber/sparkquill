---
title: "C7: bmpfilter, an image filter"
group: "Part 3: Systems programming"
summary: Read and write BMP image files byte by byte, apply filters, and learn binary file formats, endianness, why you parse bytes instead of casting structs, and how to fuzz a parser.
---
## What you'll build

`bmpfilter` reads a BMP image, runs it through a chain of filters and writes the result:

```text
$ bmpfilter -d demo.bmp                       # a 256 x 160 test picture to play with
$ bmpfilter -f grey,blur3 demo.bmp soft.bmp
$ bmpfilter -f mirror,flip,bright+40 demo.bmp turned.bmp
$ bmpfilter -i demo.bmp
demo.bmp: 122934 bytes
  header      40 bytes, pixel data at offset 54
  size        256 x 160 (bottom-up)
  format      24 bits per pixel, compression 0
  status      OK
```

The filters are the fun part. The real lesson is the parser. Image decoders are among the most attacked code there is, because images arrive from strangers: in email, in chat apps, on web pages. A width, a height or an offset read from the file and used without checking has been behind a long list of real vulnerabilities in image libraries and phones. `bmpfilter` treats every byte of the file as hostile, and you'll prove it with a fuzzer that throws ten million broken files at it in a minute:

```text
$ bmpfilter -f grey short.bmp out.bmp
bmpfilter: short.bmp: pixel data (offset 54, 122880 bytes) runs past the end of the file (100 bytes)
$ bmpfilter -i not.bmp
not.bmp: 6 bytes
  status      file too small for a BMP header (6 bytes)
```

Open the BMP files in any image viewer or browser to see the results.

## What you'll learn

- How a binary file format is laid out: a header, offsets and pixel data
- Little-endian and big-endian, and reading integers byte by byte so the code works on any CPU
- Why `fread` into a `struct` breaks, and the safe alternative
- Validating every size and offset before using it, without integer overflow
- Filters: greyscale, invert, brightness, mirror, flip, and a box blur with edge handling
- Writing a valid file back, with each row padded to 4 bytes
- Fuzzing with libFuzzer, ASan and UBSan

## The BMP format

A BMP file (Windows bitmap) is one of the simplest image formats: a small header, then the pixels, uncompressed. Here are the first 54 bytes of `demo.bmp`:

```text
$ xxd -l 54 demo.bmp
00000000: 424d 36e0 0100 0000 0000 3600 0000 2800  BM6.......6...(.
00000010: 0000 0001 0000 a000 0000 0100 1800 0000  ................
00000020: 0000 00e0 0100 130b 0000 130b 0000 0000  ................
00000030: 0000 0000 0000                           ......
```

| Offset | Size | Field | In `demo.bmp` |
|---|---|---|---|
| 0 | 2 | signature | `42 4d` = `BM` |
| 2 | 4 | file size | `36 e0 01 00` = 122,934 |
| 10 | 4 | offset of the pixel data | `36 00 00 00` = 54 |
| 14 | 4 | info header size | `28 00 00 00` = 40 (`BITMAPINFOHEADER`) |
| 18 | 4 | width (signed) | `00 01 00 00` = 256 |
| 22 | 4 | height (signed) | `a0 00 00 00` = 160 |
| 26 | 2 | planes | `01 00` = 1 |
| 28 | 2 | bits per pixel | `18 00` = 24 |
| 30 | 4 | compression | `0` = none |

Three quirks of the pixel data:

- **Rows are stored bottom-up**: the first row in the file is the bottom of the picture. A **negative** height means top-down instead.
- **Colours are stored B, G, R**, not R, G, B. 32-bit images add a fourth byte per pixel, usually alpha or unused.
- **Every row is padded** to a multiple of 4 bytes. A 3-pixel-wide 24-bit row is 9 bytes of colour plus 3 bytes of padding.

The [hexview](/tracks/c-foundations/c01-hexview) tool from C1 shows the same bytes; try it on a BMP.

## Step 1: little-endian, byte by byte

The file size bytes are `36 e0 01 00`. BMP stores numbers **little-endian**: least significant byte first, so the value is `0x0001e036` = 122,934. Build each number from its bytes with shifts:

```c
#include <stdint.h>
#include <stdio.h>
#include <string.h>

static uint32_t read_u32le(const uint8_t *p) {
    return (uint32_t)p[0] | (uint32_t)p[1] << 8 | (uint32_t)p[2] << 16 | (uint32_t)p[3] << 24;
}

int main(void) {
    const uint8_t bytes[4] = {0x36, 0xe0, 0x01, 0x00};   // file size from the header above
    uint32_t cast;
    memcpy(&cast, bytes, 4);                              // whatever this CPU's byte order says
    printf("byte by byte: %u\n", (unsigned)read_u32le(bytes));
    printf("memcpy:       %u (correct only on a little-endian CPU)\n", (unsigned)cast);
    return 0;
}
```

```text
byte by byte: 122934
memcpy:       122934 (correct only on a little-endian CPU)
```

Both print the same on x86 and Apple Silicon, which are little-endian. On a big-endian CPU (some network equipment, older PowerPC, IBM mainframes) `memcpy` gives 920,649,984 (`0x36e00100`). The shift version describes the **file format**, not the machine, so it's right everywhere. Casting the bytes (`*(uint32_t *)(data + 2)`) is worse still: it's undefined behaviour if the address isn't aligned for a `uint32_t`, and it breaks C's aliasing rules.

The `(uint32_t)` casts matter too: `p[3]` is promoted to `int`, and `p[3] << 24` overflows a signed `int` when `p[3] >= 0x80`, which is undefined behaviour. UBSan catches that.

## Step 2: why not fread into a struct?

It's tempting to describe the header as a struct and read it in one go:

```c
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>

/* The 14-byte BMP file header, written as a struct. Looks right; isn't. */
struct file_header {
    char     magic[2];       // "BM"
    uint32_t file_size;
    uint16_t reserved1, reserved2;
    uint32_t data_offset;
};

int main(void) {
    printf("sizeof = %zu (the file has 14)\n", sizeof(struct file_header));
    printf("file_size at offset %zu (the file has 2)\n", offsetof(struct file_header, file_size));
    return 0;
}
```

```text
sizeof = 16 (the file has 14)
file_size at offset 4 (the file has 2)
```

The compiler adds two bytes of **padding** after `magic` so that `file_size` sits on a 4-byte boundary. Every field after it is now read from the wrong place. `__attribute__((packed))` removes the padding, but it's a compiler extension, it still gets endianness wrong, and it makes unaligned accesses. Parse into a struct field by field from a byte buffer instead: it's a few more lines, and it's correct on every compiler and CPU.

> [!NOTE]
> The [bit manipulation](/c-reference/bit-manipulation) page covers shifts and masks, and [structs, unions and enums](/c-reference/structs-unions-and-enums) has more on padding.

## Step 3: check everything, in the right order

Read the whole file into memory first (it's capped at 1 GiB), so every check can compare against one number: the real size. Then:

1. Is the buffer at least 54 bytes? Without this, reading the header itself reads past the end.
2. Does it start with `BM`? Is the header size one we know (40, 108 or 124)?
3. Planes 1, bits per pixel 24 or 32, compression 0? Everything else is refused with a message that says what was found.
4. Are width and height within limits? `bmpfilter` allows 1 to 16,384 for each. The height is signed: check its range **before** negating it, because `-INT32_MIN` overflows.
5. Does all the pixel data fit inside the file?

```c
// bmp.c (excerpt)
size_t stride = row_bytes(hdr.width, hdr.bits_per_pixel);
size_t need = stride * (size_t)height;
if (hdr.data_offset < 14 + hdr.header_size || hdr.data_offset > size || need > size - hdr.data_offset)
    FAIL("pixel data (offset %u, %zu bytes) runs past the end of the file (%zu bytes)",
         (unsigned)hdr.data_offset, need, size);
```

Look closely at the last test. The obvious version, `data_offset + need > size`, can **overflow**: a huge `data_offset` wraps around to a small number and passes. `need > size - data_offset` can't overflow, because the previous test already made sure `data_offset <= size`. Writing bounds checks as "how much is left" instead of "where would I end" is a habit worth building.

The limits in step 4 are what make `stride * height` safe: at most 65,536 bytes per row times 16,384 rows is 1 GiB, far below `SIZE_MAX`. Only **after** all of this does the decoder allocate memory for the image, so a 54-byte file claiming to be 16,384 pixels square can't make it allocate 800 MB.

> [!WARNING]
> Every number read from a file is a claim, not a fact. The width, height, offset and file-size fields can all be lies, and they can disagree with each other. `bmpfilter` never uses the file-size field at all: the real size comes from reading the file.

## Step 4: decoding the rows

With the checks done, decoding is a loop that turns stored rows into a simple in-memory layout: R, G, B for each pixel, top row first. Each filter then works on that layout and never thinks about BMP again:

```c
// bmp.c (excerpt)
for (int32_t y = 0; y < height; y++) {
    const uint8_t *src = data + hdr.data_offset + stride * (size_t)(top_down ? y : height - 1 - y);
    uint8_t *dst = img->px + (size_t)y * (size_t)hdr.width * 3;
    for (int32_t x = 0; x < hdr.width; x++, src += bpp, dst += 3) {
        dst[0] = src[2];                                    /* stored as B, G, R */
        dst[1] = src[1];
        dst[2] = src[0];
    }
}
```

The row size rounds the bits up to a multiple of 32, then converts to bytes:

```c
#include <stddef.h>
#include <stdint.h>

static size_t row_bytes(int32_t width, unsigned bpp) {
    return ((size_t)width * bpp + 31) / 32 * 4;
}
```

For a 3-pixel 24-bit row: (72 + 31) / 32 × 4 = 3 × 4 = 12 bytes.

## Step 5: filters

Each filter is a loop over the pixels:

| Filter | Each channel becomes |
|---|---|
| `invert` | `255 - v` |
| `bright+N`, `bright-N` | `v + N`, clamped to 0..255 |
| `grey` | luma = (299 R + 587 G + 114 B) / 1000, in all three channels |
| `mirror`, `flip` | pixels swapped left-right, or rows swapped top-bottom |
| `blur`, `blurN` | the average of the square of radius N around the pixel |

**Clamping** matters for brightness: `uint8_t` arithmetic wraps, so 250 + 10 would become 4, a dark pixel in the middle of a bright area. Do the sum in `int` and clamp:

```c
#include <stdint.h>

static uint8_t clamp255(int v) { return (uint8_t)(v < 0 ? 0 : v > 255 ? 255 : v); }
```

The grey weights come from how sensitive eyes are to each colour: green looks brightest, blue darkest. Integer weights that add up to 1000, plus 500 before dividing to round, avoid floating point entirely.

The **blur** needs neighbours that may be past the edge. `bmpfilter` clamps the coordinate to the nearest edge pixel, so edges don't darken (as they would if missing neighbours counted as black). It also splits the square average into two passes, across and then down: a radius-3 blur reads 14 pixels per output pixel instead of 49, and gives the same result (up to rounding).

## Step 6: writing a BMP

`bmp_encode` always writes the simplest form: a 40-byte header, 24 bits per pixel, bottom-up rows. It uses `calloc` for the whole buffer, so the row padding is already zero, and writes each header field with a little-endian writer, the mirror of Step 1:

```c
#include <stdint.h>

static void wr32(uint8_t *p, uint32_t v) {
    p[0] = (uint8_t)v; p[1] = (uint8_t)(v >> 8); p[2] = (uint8_t)(v >> 16); p[3] = (uint8_t)(v >> 24);
}
```

`write_file` checks the result of `fclose` as well as `fwrite`: data may sit in a buffer until `fclose`, so a full disk can show up only there.

## Step 7: fuzzing

Unit tests check the cases you thought of. A **fuzzer** finds the ones you didn't: it generates inputs, watches which code paths each one reaches (coverage), and keeps mutating the inputs that reached somewhere new. With ASan and UBSan in the same build, any out-of-bounds read, use-after-free or overflow stops the run with a report and the input that caused it.

libFuzzer, built into Clang, needs one function:

```c
// fuzz_bmp.c (excerpt)
int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    struct image img;
    char err[160];
    if (bmp_decode(data, size, &img, NULL, err, sizeof err) == 0)
        image_free(&img);
    return 0;
}
```

```bash
clang -std=c17 -g -O1 -fsanitize=fuzzer,address,undefined fuzz_bmp.c bmp.c filters.c -o fuzz_bmp
mkdir -p fuzz-corpus && ./test_bmp fuzz-corpus       # a few small valid images as seeds
./fuzz_bmp -max_len=4096 -max_total_time=60 fuzz-corpus
```

```text
#5	INITED cov: 209 ft: 402 corp: 4/400b exec/s: 0 rss: 32Mb
#10625534	DONE   cov: 231 ft: 759 corp: 57/7850b lim: 4096 exec/s: 174189 rss: 528Mb
Done 10625534 runs in 61 second(s)
```

Ten million inputs, no crash. To see what a find looks like, delete the `need > size - hdr.data_offset` test from `bmp_decode` and fuzz again. It fails almost at once:

```text
==30478==ERROR: AddressSanitizer: heap-buffer-overflow on address 0x50b000001f78 ...
READ of size 1 at 0x50b000001f78 thread T0
    #0 0x558165057866 in bmp_decode /tmp/c/bug/bmp.c:84:22
SUMMARY: AddressSanitizer: heap-buffer-overflow /tmp/c/bug/bmp.c:84:22 in bmp_decode
Test unit written to ./crash-661ef2628b3f1a6ac9c8f73f25a6a736bd9c6787
```

The saved input is a 102-byte file that claims to be 4 × 431 pixels. The fixed `bmpfilter -i` explains it:

```text
  size        4 x 431 (bottom-up)
  format      32 bits per pixel, compression 0
  status      pixel data (offset 54, 6896 bytes) runs past the end of the file (102 bytes)
```

Run `./fuzz_bmp crash-661e...` to replay one input, and add it to your unit tests so the bug can never come back.

> [!TIP]
> Seeds matter. Started from an empty folder, the same fuzzer spent its minute on inputs that never got past the `BM` check (60 code edges covered instead of 231). A handful of small valid files lets it start deep inside the parser. libFuzzer needs Clang; on macOS use Homebrew's `llvm`, because Apple's Clang doesn't ship the fuzzer library. On Debian and Ubuntu, `-fsanitize=fuzzer` may need the `libclang-rt-dev` package for your Clang version.

## Practice

**1.** A 5-pixel-wide 24-bit row: how many bytes does it take in the file, and how many of them are padding?

:::answer
5 × 3 = 15 bytes of colour, rounded up to a multiple of 4 is 16, so one byte of padding. With the formula: (5 × 24 + 31) / 32 × 4 = 151 / 32 × 4 = 4 × 4 = 16.
:::

**2.** Why does the decoder check `height < -BMP_MAX_SIDE` before computing `-hdr.height`?

:::answer
If the height is `INT32_MIN` (-2,147,483,648), negating it overflows `int32_t`, because +2,147,483,648 doesn't fit. Signed overflow is undefined behaviour. Checking the range first means the negation only ever runs on small values. The unit tests include `0x80000000` for exactly this.
:::

**3.** Add a `sepia` filter: R' = 0.393R + 0.769G + 0.189B, G' = 0.349R + 0.686G + 0.168B, B' = 0.272R + 0.534G + 0.131B, clamped.

:::hint
Use integer weights out of 1000 like `grey` (393, 769, 189, ...), compute all three new values from the **old** pixel before writing any of them, and clamp each with `clamp255`.
:::

**4.** Add `crop=X,Y,W,H`. What has to be validated?

:::solution
X and Y must be inside the image, W and H at least 1, and X + W and Y + H no larger than the width and height. Compare with subtraction so nothing overflows, then copy rows into a new image:

```c
// filters.c (excerpt)
static int crop(struct image *img, long x, long y, long w, long h) {
    if (x < 0 || y < 0 || w < 1 || h < 1 || x >= img->width || y >= img->height
        || w > img->width - x || h > img->height - y)
        return -1;
    struct image out;
    if (image_new(&out, (int32_t)w, (int32_t)h) != 0) return -1;
    for (long r = 0; r < h; r++)
        memcpy(out.px + (size_t)r * (size_t)w * 3,
               img->px + ((size_t)(y + r) * (size_t)img->width + (size_t)x) * 3, (size_t)w * 3);
    image_free(img);
    *img = out;
    return 0;
}
```

Since the filter list is split on commas, use another separator in the argument (for example `crop=10:10:64:64`), and parse the four numbers with `strtol`, checking each one.
:::

## Project solution

> [!PROJECT]
> Build `bmpfilter`:
> 1. `bmp_decode` reads 24- and 32-bit uncompressed BMPs (40, 108 and 124-byte headers, bottom-up or top-down) from a memory buffer, checking every field and every offset against the real size before allocating or reading pixels;
> 2. `bmp_encode` writes a 24-bit BMP that image viewers open;
> 3. filters `grey`, `invert`, `bright+N`/`bright-N`, `blur`/`blurN`, `flip` and `mirror`, chained with commas;
> 4. `-i` explains a file's header, even a broken one; `-d` writes a demo image; exit codes 0 OK, 1 bad file, 2 bad usage;
> 5. `make test` runs unit tests (including every truncation of a valid file and a list of hostile headers) under ASan and UBSan, and `make fuzz` runs libFuzzer for a minute without a crash.

:::hint
Write `bmp_encode` first, then `bmp_decode`, and test the round trip on a tiny image: if encoding and decoding agree, the remaining tests are all about rejecting bad input. Then add the filters one at a time with a test each.
:::

:::solution Project solution
`bmp.h`:

```c
// bmp.h - read and write uncompressed BMP images
#ifndef BMP_H
#define BMP_H
#include <stddef.h>
#include <stdint.h>

enum { BMP_MAX_SIDE = 16384 };          /* refuse anything wider or taller */

/* An image in memory: width * height pixels, 3 bytes each (R, G, B), top row first. */
struct image {
    int32_t width, height;
    uint8_t *px;
};

/* What the header says, for -i */
struct bmp_info {
    uint32_t file_size, data_offset, header_size, compression;
    int32_t width, height;              /* height < 0 means rows are stored top-down */
    uint16_t bits_per_pixel;
};

/* Decodes a 24- or 32-bit uncompressed BMP held in memory. Every size and offset is checked
   against size. Returns 0 (free img->px with image_free), or -1 with a message in err. */
int bmp_decode(const uint8_t *data, size_t size, struct image *img, struct bmp_info *info,
               char *err, size_t errsize);

/* Encodes img as a 24-bit bottom-up BMP. Returns 0 and a malloc'd buffer, or -1. */
int bmp_encode(const struct image *img, uint8_t **out, size_t *outsize);

/* File helpers: read a whole file (up to max bytes) and write a buffer. 0 or -1 with err. */
int read_file(const char *path, size_t max, uint8_t **data, size_t *size, char *err, size_t errsize);
int write_file(const char *path, const uint8_t *data, size_t size, char *err, size_t errsize);

int image_new(struct image *img, int32_t width, int32_t height);   /* 0 or -1; pixels are zero */
void image_free(struct image *img);

#endif
```

`bmp.c`:

```c
// bmp.c
#include "bmp.h"
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* Little-endian readers: byte by byte, so they work on any CPU and at any alignment. */
static uint16_t rd16(const uint8_t *p) { return (uint16_t)(p[0] | p[1] << 8); }
static uint32_t rd32(const uint8_t *p) {
    return (uint32_t)p[0] | (uint32_t)p[1] << 8 | (uint32_t)p[2] << 16 | (uint32_t)p[3] << 24;
}
static void wr16(uint8_t *p, uint16_t v) { p[0] = (uint8_t)v; p[1] = (uint8_t)(v >> 8); }
static void wr32(uint8_t *p, uint32_t v) {
    p[0] = (uint8_t)v; p[1] = (uint8_t)(v >> 8); p[2] = (uint8_t)(v >> 16); p[3] = (uint8_t)(v >> 24);
}

/* Bytes in one stored row: bits rounded up to a multiple of 32, as BMP requires. */
static size_t row_bytes(int32_t width, unsigned bpp) {
    return ((size_t)width * bpp + 31) / 32 * 4;
}

int image_new(struct image *img, int32_t width, int32_t height) {
    img->px = NULL;
    if (width < 1 || height < 1 || width > BMP_MAX_SIDE || height > BMP_MAX_SIDE) return -1;
    img->px = calloc((size_t)width * (size_t)height, 3);   /* fits: 16384 * 16384 * 3 < 2^30 */
    if (!img->px) return -1;
    img->width = width;
    img->height = height;
    return 0;
}

void image_free(struct image *img) {
    free(img->px);
    img->px = NULL;
}

#define FAIL(...) do { snprintf(err, errsize, __VA_ARGS__); return -1; } while (0)

int bmp_decode(const uint8_t *data, size_t size, struct image *img, struct bmp_info *info,
               char *err, size_t errsize) {
    struct bmp_info hdr = {0};
    img->px = NULL;
    if (size < 14 + 40) FAIL("file too small for a BMP header (%zu bytes)", size);
    if (data[0] != 'B' || data[1] != 'M') FAIL("not a BMP file (no 'BM' signature)");
    hdr.file_size = rd32(data + 2);
    hdr.data_offset = rd32(data + 10);
    hdr.header_size = rd32(data + 14);
    if (hdr.header_size != 40 && hdr.header_size != 108 && hdr.header_size != 124)
        FAIL("unsupported header size %u (only BITMAPINFOHEADER and V4/V5)", (unsigned)hdr.header_size);
    if (hdr.header_size > size - 14) FAIL("header runs past the end of the file");
    hdr.width = (int32_t)rd32(data + 18);
    hdr.height = (int32_t)rd32(data + 22);
    uint16_t planes = rd16(data + 26);
    hdr.bits_per_pixel = rd16(data + 28);
    hdr.compression = rd32(data + 30);
    if (info) *info = hdr;

    if (planes != 1) FAIL("planes must be 1, not %u", (unsigned)planes);
    if (hdr.bits_per_pixel != 24 && hdr.bits_per_pixel != 32)
        FAIL("%u bits per pixel is not supported (only 24 and 32)", (unsigned)hdr.bits_per_pixel);
    if (hdr.compression != 0) FAIL("compressed BMPs are not supported (compression %u)", (unsigned)hdr.compression);
    if (hdr.width < 1 || hdr.width > BMP_MAX_SIDE) FAIL("bad width %ld", (long)hdr.width);
    /* height may be negative (top-down), but -INT32_MIN overflows, so check the range first */
    if (hdr.height == 0 || hdr.height < -BMP_MAX_SIDE || hdr.height > BMP_MAX_SIDE)
        FAIL("bad height %ld", (long)hdr.height);
    int top_down = hdr.height < 0;
    int32_t height = top_down ? -hdr.height : hdr.height;

    /* Every row must be inside the file. All values are small enough by now that this
       arithmetic can't overflow a size_t: 16384 rows of at most 65536 bytes. */
    size_t stride = row_bytes(hdr.width, hdr.bits_per_pixel);
    size_t need = stride * (size_t)height;
    if (hdr.data_offset < 14 + hdr.header_size || hdr.data_offset > size || need > size - hdr.data_offset)
        FAIL("pixel data (offset %u, %zu bytes) runs past the end of the file (%zu bytes)",
             (unsigned)hdr.data_offset, need, size);

    if (image_new(img, hdr.width, height) != 0) FAIL("out of memory");
    size_t bpp = hdr.bits_per_pixel / 8;
    for (int32_t y = 0; y < height; y++) {
        const uint8_t *src = data + hdr.data_offset + stride * (size_t)(top_down ? y : height - 1 - y);
        uint8_t *dst = img->px + (size_t)y * (size_t)hdr.width * 3;
        for (int32_t x = 0; x < hdr.width; x++, src += bpp, dst += 3) {
            dst[0] = src[2];                                    /* stored as B, G, R */
            dst[1] = src[1];
            dst[2] = src[0];
        }
    }
    return 0;
}

int bmp_encode(const struct image *img, uint8_t **out, size_t *outsize) {
    size_t stride = row_bytes(img->width, 24);
    size_t total = 14 + 40 + stride * (size_t)img->height;
    if (total > UINT32_MAX) return -1;
    uint8_t *buf = calloc(1, total);                           /* zeroes the row padding too */
    if (!buf) return -1;
    buf[0] = 'B';
    buf[1] = 'M';
    wr32(buf + 2, (uint32_t)total);
    wr32(buf + 10, 14 + 40);                                   /* pixel data offset */
    wr32(buf + 14, 40);                                        /* BITMAPINFOHEADER */
    wr32(buf + 18, (uint32_t)img->width);
    wr32(buf + 22, (uint32_t)img->height);                     /* positive: bottom-up */
    wr16(buf + 26, 1);                                         /* planes */
    wr16(buf + 28, 24);                                        /* bits per pixel */
    wr32(buf + 34, (uint32_t)(stride * (size_t)img->height));  /* image size */
    wr32(buf + 38, 2835);                                      /* 72 DPI, in pixels per metre */
    wr32(buf + 42, 2835);
    for (int32_t y = 0; y < img->height; y++) {
        uint8_t *dst = buf + 54 + stride * (size_t)(img->height - 1 - y);
        const uint8_t *src = img->px + (size_t)y * (size_t)img->width * 3;
        for (int32_t x = 0; x < img->width; x++, src += 3, dst += 3) {
            dst[0] = src[2];
            dst[1] = src[1];
            dst[2] = src[0];
        }
    }
    *out = buf;
    *outsize = total;
    return 0;
}

int read_file(const char *path, size_t max, uint8_t **data, size_t *size, char *err, size_t errsize) {
    FILE *f = fopen(path, "rb");
    if (!f) FAIL("%s: %s", path, strerror(errno));
    size_t cap = 65536, len = 0;
    uint8_t *buf = malloc(cap);
    for (;;) {
        if (!buf) { fclose(f); FAIL("out of memory"); }
        len += fread(buf + len, 1, cap - len, f);
        if (len < cap) break;                                  /* end of file or error */
        if (cap >= max) { free(buf); fclose(f); FAIL("%s: larger than %zu bytes", path, max); }
        cap = cap * 2 > max ? max : cap * 2;
        uint8_t *bigger = realloc(buf, cap);
        if (!bigger) free(buf);
        buf = bigger;
    }
    int bad = ferror(f);
    fclose(f);
    if (bad) { free(buf); FAIL("%s: read error", path); }
    *data = buf;
    *size = len;
    return 0;
}

int write_file(const char *path, const uint8_t *data, size_t size, char *err, size_t errsize) {
    FILE *f = fopen(path, "wb");
    if (!f) FAIL("%s: %s", path, strerror(errno));
    int bad = fwrite(data, 1, size, f) != size;
    bad |= fclose(f) != 0;                                     /* fclose reports a full disk */
    if (bad) FAIL("%s: write failed", path);
    return 0;
}
```

`filters.h`:

```c
// filters.h - image filters for bmpfilter
#ifndef FILTERS_H
#define FILTERS_H
#include <stddef.h>
#include "bmp.h"

/* Applies one filter by name: grey, invert, bright+N, bright-N, blur, blurN (radius 1-10),
   flip, mirror. Returns 0, or -1 with a message in err. */
int apply_filter(struct image *img, const char *name, char *err, size_t errsize);

#endif
```

`filters.c`:

```c
// filters.c
#include "filters.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static uint8_t clamp255(int v) { return (uint8_t)(v < 0 ? 0 : v > 255 ? 255 : v); }

static void grey(struct image *img) {
    size_t n = (size_t)img->width * (size_t)img->height;
    for (uint8_t *p = img->px; n--; p += 3) {
        /* Rec. 601 luma in integers: the weights add up to 1000 */
        uint8_t y = (uint8_t)((299 * p[0] + 587 * p[1] + 114 * p[2] + 500) / 1000);
        p[0] = p[1] = p[2] = y;
    }
}

static void invert(struct image *img) {
    size_t n = (size_t)img->width * (size_t)img->height * 3;
    for (size_t i = 0; i < n; i++) img->px[i] = (uint8_t)(255 - img->px[i]);
}

static void bright(struct image *img, int delta) {
    size_t n = (size_t)img->width * (size_t)img->height * 3;
    for (size_t i = 0; i < n; i++) img->px[i] = clamp255(img->px[i] + delta);
}

static void flip(struct image *img) {                       /* upside down */
    size_t row = (size_t)img->width * 3;
    uint8_t tmp[BMP_MAX_SIDE * 3];
    for (int32_t y = 0; y < img->height / 2; y++) {
        uint8_t *a = img->px + (size_t)y * row, *b = img->px + (size_t)(img->height - 1 - y) * row;
        memcpy(tmp, a, row);
        memcpy(a, b, row);
        memcpy(b, tmp, row);
    }
}

static void mirror(struct image *img) {                     /* left to right */
    for (int32_t y = 0; y < img->height; y++) {
        uint8_t *row = img->px + (size_t)y * (size_t)img->width * 3;
        for (int32_t l = 0, r = img->width - 1; l < r; l++, r--)
            for (int c = 0; c < 3; c++) {
                uint8_t t = row[l * 3 + c];
                row[l * 3 + c] = row[r * 3 + c];
                row[r * 3 + c] = t;
            }
    }
}

/* Box blur: each pixel becomes the average of the (2r+1) x (2r+1) square around it.
   Neighbours past the edge use the nearest edge pixel ("clamp to edge"). Done as two
   passes, across then down, so the cost is 2(2r+1) reads per pixel instead of (2r+1)^2. */
static int blur(struct image *img, int r) {
    int32_t w = img->width, h = img->height;
    uint8_t *tmp = malloc((size_t)w * (size_t)h * 3);
    if (!tmp) return -1;
    int n = 2 * r + 1;
    for (int32_t y = 0; y < h; y++)                          /* across: px -> tmp */
        for (int32_t x = 0; x < w; x++)
            for (int c = 0; c < 3; c++) {
                int sum = 0;
                for (int k = -r; k <= r; k++) {
                    int32_t xx = x + k < 0 ? 0 : x + k >= w ? w - 1 : x + k;
                    sum += img->px[((size_t)y * (size_t)w + (size_t)xx) * 3 + (size_t)c];
                }
                tmp[((size_t)y * (size_t)w + (size_t)x) * 3 + (size_t)c] = (uint8_t)((sum + n / 2) / n);
            }
    for (int32_t y = 0; y < h; y++)                          /* down: tmp -> px */
        for (int32_t x = 0; x < w; x++)
            for (int c = 0; c < 3; c++) {
                int sum = 0;
                for (int k = -r; k <= r; k++) {
                    int32_t yy = y + k < 0 ? 0 : y + k >= h ? h - 1 : y + k;
                    sum += tmp[((size_t)yy * (size_t)w + (size_t)x) * 3 + (size_t)c];
                }
                img->px[((size_t)y * (size_t)w + (size_t)x) * 3 + (size_t)c] = (uint8_t)((sum + n / 2) / n);
            }
    free(tmp);
    return 0;
}

/* Parses an integer that must fill the whole string and be in [lo, hi]. */
static int parse_num(const char *s, int lo, int hi, int *out) {
    char *end;
    long v = strtol(s, &end, 10);
    if (end == s || *end != '\0' || v < lo || v > hi) return -1;
    *out = (int)v;
    return 0;
}

int apply_filter(struct image *img, const char *name, char *err, size_t errsize) {
    int n = 1;                                              /* "blur" alone means radius 1 */
    if (strcmp(name, "grey") == 0 || strcmp(name, "gray") == 0) grey(img);
    else if (strcmp(name, "invert") == 0) invert(img);
    else if (strcmp(name, "flip") == 0) flip(img);
    else if (strcmp(name, "mirror") == 0) mirror(img);
    else if (strncmp(name, "bright", 6) == 0 && (name[6] == '+' || name[6] == '-')
             && parse_num(name + 6, -255, 255, &n) == 0) bright(img, n);
    else if (strcmp(name, "blur") == 0 || (strncmp(name, "blur", 4) == 0 && parse_num(name + 4, 1, 10, &n) == 0)) {
        if (blur(img, n) != 0) { snprintf(err, errsize, "out of memory"); return -1; }
    } else {
        snprintf(err, errsize, "unknown filter '%.30s' (grey, invert, bright+N, bright-N, blur, blurN, flip, mirror)", name);
        return -1;
    }
    return 0;
}
```

`bmpfilter.c`:

```c
// bmpfilter.c - apply filters to BMP images
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include "bmp.h"
#include "filters.h"

enum { MAX_FILE = 1 << 30 };                                /* 1 GiB: the largest valid input */

static void usage(FILE *f) {
    fputs("usage: bmpfilter -f FILTER[,FILTER...] IN.bmp OUT.bmp\n"
          "       bmpfilter -i IN.bmp           show the header\n"
          "       bmpfilter -d OUT.bmp          write a demo image to play with\n"
          "filters: grey, invert, bright+N, bright-N, blur, blurN (1-10), flip, mirror\n", f);
}

/* A 256 x 160 test picture: a colour gradient with a white square and a dark diagonal. */
static int demo(struct image *img) {
    if (image_new(img, 256, 160) != 0) return -1;
    for (int y = 0; y < 160; y++)
        for (int x = 0; x < 256; x++) {
            uint8_t *p = img->px + ((size_t)y * 256 + (size_t)x) * 3;
            p[0] = (uint8_t)x;
            p[1] = (uint8_t)(y * 255 / 159);
            p[2] = (uint8_t)(255 - x);
            if (x >= 96 && x < 160 && y >= 48 && y < 112) p[0] = p[1] = p[2] = 255;
            if (abs(x - y) < 3) p[0] = p[1] = p[2] = 20;
        }
    return 0;
}

static int save(const struct image *img, const char *path) {
    uint8_t *buf;
    size_t size;
    char err[160];
    if (bmp_encode(img, &buf, &size) != 0) { fprintf(stderr, "bmpfilter: image too large to encode\n"); return 1; }
    int rc = write_file(path, buf, size, err, sizeof err);
    free(buf);
    if (rc != 0) { fprintf(stderr, "bmpfilter: %s\n", err); return 1; }
    return 0;
}

int main(int argc, char *argv[]) {
    const char *filters = NULL, *info_path = NULL, *demo_path = NULL;
    int c;
    while ((c = getopt(argc, argv, "f:i:d:h")) != -1) {
        switch (c) {
        case 'f': filters = optarg; break;
        case 'i': info_path = optarg; break;
        case 'd': demo_path = optarg; break;
        case 'h': usage(stdout); return 0;
        default: usage(stderr); return 2;
        }
    }
    char err[160];
    struct image img;

    if (demo_path) {
        if (demo(&img) != 0) { fputs("bmpfilter: out of memory\n", stderr); return 1; }
        int rc = save(&img, demo_path);
        image_free(&img);
        return rc;
    }

    const char *in = info_path ? info_path : (argc - optind == 2 ? argv[optind] : NULL);
    if (!in || (!info_path && !filters)) { usage(stderr); return 2; }

    uint8_t *data;
    size_t size;
    if (read_file(in, MAX_FILE, &data, &size, err, sizeof err) != 0) {
        fprintf(stderr, "bmpfilter: %s\n", err);
        return 1;
    }
    struct bmp_info info;
    int rc = bmp_decode(data, size, &img, &info, err, sizeof err);
    free(data);
    if (info_path) {
        printf("%s: %zu bytes\n", in, size);
        if (size >= 54) {
            printf("  header      %u bytes, pixel data at offset %u\n", (unsigned)info.header_size, (unsigned)info.data_offset);
            printf("  size        %ld x %ld (%s)\n", (long)info.width, (long)info.height, info.height < 0 ? "top-down" : "bottom-up");
            printf("  format      %u bits per pixel, compression %u\n", (unsigned)info.bits_per_pixel, (unsigned)info.compression);
        }
        printf("  status      %s\n", rc == 0 ? "OK" : err);
        image_free(&img);
        return rc == 0 ? 0 : 1;
    }
    if (rc != 0) { fprintf(stderr, "bmpfilter: %s: %s\n", in, err); return 1; }

    char *list = strdup(filters);                          /* strtok writes into its input */
    if (!list) { image_free(&img); fputs("bmpfilter: out of memory\n", stderr); return 1; }
    rc = 0;
    for (char *name = strtok(list, ","); name && rc == 0; name = strtok(NULL, ",")) {
        if (apply_filter(&img, name, err, sizeof err) != 0) {
            fprintf(stderr, "bmpfilter: %s\n", err);
            rc = 2;
        }
    }
    free(list);
    if (rc == 0) rc = save(&img, argv[optind + 1]);
    image_free(&img);
    return rc;
}
```

`test_bmp.c`:

```c
// test_bmp.c
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "bmp.h"
#include "filters.h"

static char err[160];

static void set32(uint8_t *p, uint32_t v) {
    p[0] = (uint8_t)v; p[1] = (uint8_t)(v >> 8); p[2] = (uint8_t)(v >> 16); p[3] = (uint8_t)(v >> 24);
}

/* A 3 x 2 image with a different colour in every pixel */
static void make_small(struct image *img) {
    assert(image_new(img, 3, 2) == 0);
    for (int i = 0; i < 18; i++) img->px[i] = (uint8_t)(i * 13);
}

/* Decodes buf and expects failure with a message containing want. */
static void expect_bad(const uint8_t *buf, size_t size, const char *want) {
    struct image img;
    if (bmp_decode(buf, size, &img, NULL, err, sizeof err) != -1) {
        fprintf(stderr, "accepted a bad file (expected '%s')\n", want);
        exit(1);
    }
    assert(img.px == NULL);
    if (!strstr(err, want)) { fprintf(stderr, "got '%s', expected '%s'\n", err, want); exit(1); }
}

/* With a folder argument, also writes small valid images there as fuzzing seeds. */
static void write_seeds(const char *dir) {
    const int32_t sizes[][2] = {{1, 1}, {3, 2}, {4, 3}, {7, 5}};
    for (size_t i = 0; i < sizeof sizes / sizeof sizes[0]; i++) {
        struct image img;
        uint8_t *buf;
        size_t size;
        char path[256];
        assert(image_new(&img, sizes[i][0], sizes[i][1]) == 0);
        for (size_t k = 0; k < (size_t)sizes[i][0] * (size_t)sizes[i][1] * 3; k++) img.px[k] = (uint8_t)(k * 29);
        assert(bmp_encode(&img, &buf, &size) == 0);
        snprintf(path, sizeof path, "%s/seed-%dx%d.bmp", dir, (int)sizes[i][0], (int)sizes[i][1]);
        assert(write_file(path, buf, size, err, sizeof err) == 0);
        free(buf);
        image_free(&img);
    }
}

int main(int argc, char *argv[]) {
    if (argc == 2) write_seeds(argv[1]);
    struct image a, b;
    uint8_t *buf;
    size_t size;

    /* round trip: 3 pixels = 9 bytes per row, padded to 12 */
    make_small(&a);
    assert(bmp_encode(&a, &buf, &size) == 0);
    assert(size == 54 + 12 * 2);
    assert(bmp_decode(buf, size, &b, NULL, err, sizeof err) == 0);
    assert(b.width == 3 && b.height == 2 && memcmp(a.px, b.px, 18) == 0);
    image_free(&b);

    /* every truncated copy must be rejected, never read past the end (ASan checks) */
    for (size_t n = 0; n < size; n++) {
        uint8_t *cut = malloc(n ? n : 1);
        memcpy(cut, buf, n);
        assert(bmp_decode(cut, n, &b, NULL, err, sizeof err) == -1);
        free(cut);
    }

    /* hostile headers */
    uint8_t bad[78];
    memcpy(bad, buf, size);
    bad[0] = 'P';                        expect_bad(bad, size, "not a BMP");
    memcpy(bad, buf, size);
    set32(bad + 18, 0);                  expect_bad(bad, size, "bad width");
    memcpy(bad, buf, size);
    set32(bad + 18, 0x7fffffff);         expect_bad(bad, size, "bad width");
    memcpy(bad, buf, size);
    set32(bad + 22, 0x80000000u);        expect_bad(bad, size, "bad height");   /* INT32_MIN */
    memcpy(bad, buf, size);
    set32(bad + 22, 3);                  expect_bad(bad, size, "runs past the end");
    memcpy(bad, buf, size);
    set32(bad + 10, 0xfffffff0u);        expect_bad(bad, size, "runs past the end");
    memcpy(bad, buf, size);
    set32(bad + 10, 20);                 expect_bad(bad, size, "runs past the end");  /* inside the header */
    memcpy(bad, buf, size);
    bad[28] = 8;                         expect_bad(bad, size, "8 bits per pixel");
    memcpy(bad, buf, size);
    set32(bad + 30, 1);                  expect_bad(bad, size, "compressed");
    memcpy(bad, buf, size);
    set32(bad + 14, 12);                 expect_bad(bad, size, "header size 12");
    free(buf);

    /* filters */
    make_small(&b);
    assert(apply_filter(&b, "invert", err, sizeof err) == 0 && b.px[0] == 255 && b.px[17] == 255 - 17 * 13);
    assert(apply_filter(&b, "invert", err, sizeof err) == 0 && memcmp(a.px, b.px, 18) == 0);
    assert(apply_filter(&b, "mirror", err, sizeof err) == 0 && memcmp(b.px, a.px + 6, 3) == 0);
    assert(apply_filter(&b, "mirror", err, sizeof err) == 0 && memcmp(a.px, b.px, 18) == 0);
    assert(apply_filter(&b, "flip", err, sizeof err) == 0 && memcmp(b.px, a.px + 9, 9) == 0);
    assert(apply_filter(&b, "bright+255", err, sizeof err) == 0 && b.px[0] == 255);     /* clamps */
    assert(apply_filter(&b, "bright-255", err, sizeof err) == 0 && b.px[5] == 0);
    image_free(&b);

    make_small(&b);
    assert(apply_filter(&b, "grey", err, sizeof err) == 0);
    assert(b.px[0] == b.px[1] && b.px[1] == b.px[2]);
    assert(b.px[0] == (299 * 0 + 587 * 13 + 114 * 26 + 500) / 1000);
    image_free(&b);

    assert(image_new(&b, 5, 4) == 0);                       /* a flat image stays flat */
    memset(b.px, 77, 60);
    assert(apply_filter(&b, "blur3", err, sizeof err) == 0);
    for (int i = 0; i < 60; i++) assert(b.px[i] == 77);
    image_free(&b);

    assert(image_new(&b, 3, 1) == 0);                       /* edge pixels clamp, not wrap */
    b.px[0] = 90;                                           /* only the left pixel's red is set */
    assert(apply_filter(&b, "blur", err, sizeof err) == 0);
    assert(b.px[0] == 60 && b.px[3] == 30 && b.px[6] == 0);  /* (90+90+0)/3, (90+0+0)/3, 0 */
    image_free(&b);

    const char *unknown[] = {"sepia", "blur0", "blur11", "bright", "bright+", "bright+300", "brightx", "blur2x"};
    make_small(&b);
    for (size_t i = 0; i < sizeof unknown / sizeof unknown[0]; i++)
        assert(apply_filter(&b, unknown[i], err, sizeof err) == -1);
    image_free(&b);
    image_free(&a);

    puts("all tests passed");
    return 0;
}
```

`fuzz_bmp.c`:

```c
// fuzz_bmp.c - libFuzzer harness: feeds random bytes to bmp_decode
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>
#include "bmp.h"
#include "filters.h"

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    struct image img;
    char err[160];
    if (bmp_decode(data, size, &img, NULL, err, sizeof err) == 0) {
        if ((size_t)img.width * (size_t)img.height <= 4096)   /* keep each run fast */
            apply_filter(&img, "blur", err, sizeof err);
        uint8_t *out;
        size_t outsize;
        if (bmp_encode(&img, &out, &outsize) == 0) free(out);
        image_free(&img);
    }
    return 0;
}
```

`Makefile`:

```makefile
# Makefile
CC      ?= cc
CFLAGS  ?= -std=c17 -Wall -Wextra -Wpedantic -O2 -g
SAN     := -std=c17 -Wall -Wextra -Wpedantic -g -O1 -fsanitize=address,undefined -fno-sanitize-recover=all
SRC     := bmp.c filters.c
HDR     := bmp.h filters.h

.PHONY: all test fuzz clean

all: bmpfilter

bmpfilter: bmpfilter.c $(SRC) $(HDR)
	$(CC) $(CFLAGS) bmpfilter.c $(SRC) -o $@

test: test_bmp.c bmpfilter.c $(SRC) $(HDR)
	$(CC) $(SAN) test_bmp.c $(SRC) -o test_bmp
	./test_bmp
	$(CC) $(SAN) bmpfilter.c $(SRC) -o bmpfilter_san
	./bmpfilter_san -d demo.bmp
	./bmpfilter_san -f grey,blur3,bright+20,mirror,flip,invert demo.bmp out.bmp
	./bmpfilter_san -i out.bmp > /dev/null
	head -c 100 demo.bmp > short.bmp
	./bmpfilter_san -i short.bmp > /dev/null; test $$? -eq 1
	./bmpfilter_san -f sepia demo.bmp out.bmp 2> /dev/null; test $$? -eq 2
	@rm -f short.bmp
	@echo "bmpfilter CLI checks OK"

# libFuzzer needs clang. Seeds the corpus with small valid images, then runs for 60 seconds;
# a crash stops the run and is saved as a crash-* file.
fuzz: fuzz_bmp.c test_bmp.c $(SRC) $(HDR)
	clang -std=c17 -g -O1 -fsanitize=fuzzer,address,undefined fuzz_bmp.c $(SRC) -o fuzz_bmp
	$(CC) $(SAN) test_bmp.c $(SRC) -o test_bmp
	mkdir -p fuzz-corpus
	./test_bmp fuzz-corpus
	./fuzz_bmp -max_len=4096 -max_total_time=60 fuzz-corpus

clean:
	rm -f bmpfilter test_bmp bmpfilter_san fuzz_bmp demo.bmp out.bmp crash-* leak-* timeout-*
	rm -rf fuzz-corpus
```

```text
$ make test
...
./test_bmp
all tests passed
...
bmpfilter CLI checks OK
$ make fuzz
...
Done 10625534 runs in 61 second(s)
```
:::

> [!CHALLENGE]
> Add support for 8-bit images with a colour table (palette): the header's `colors used` field and a table of 4-byte entries before the pixel data. Every pixel is now an index into the table, so check that the table fits in the file and that every index is smaller than the table size. Then fuzz for ten minutes. Palette indexes are a classic place for out-of-bounds reads.

## Quick reference

| Need | Use |
|---|---|
| Read a little-endian `uint32_t` | `p[0] \| p[1] << 8 \| p[2] << 16 \| (uint32_t)p[3] << 24`, each byte cast first |
| Write one | `p[0] = (uint8_t)v; p[1] = (uint8_t)(v >> 8); ...` |
| See a struct's padding | `sizeof`, `offsetof(struct s, field)` |
| BMP row size | `((size_t)width * bpp + 31) / 32 * 4` |
| Bounds check without overflow | `off <= size && len <= size - off` |
| Saturating byte maths | compute in `int`, then clamp to 0..255 |
| Fuzz a parser | `LLVMFuzzerTestOneInput`, `clang -fsanitize=fuzzer,address,undefined` |
| Replay a crash | `./fuzz_bmp crash-<hash>` |

## Self-check

**Q1.** Why read integers byte by byte instead of `memcpy` into a `uint32_t`?

:::answer
The file format fixes the byte order (little-endian for BMP), but `memcpy` copies bytes in the order the CPU uses. Building the value with shifts gives the right number on any CPU, and avoids the alignment and aliasing problems of casting a pointer.
:::

**Q2.** What's wrong with `if (offset + length > size) return -1;`?

:::answer
If the file supplies a huge `offset`, `offset + length` can wrap around past `SIZE_MAX` to a small number and pass the check. Check `offset <= size` first, then `length <= size - offset`, which can't overflow.
:::

**Q3.** Why does `bmp_decode` allocate the image only after every check?

:::answer
Otherwise a tiny file with a huge width and height could make the program allocate gigabytes (a denial of service) before finding out the pixels aren't there. Checking that all the pixel data is really inside the file first caps the allocation at roughly the file's own size.
:::

**Q4.** The fuzzer ran for a minute without a crash. Does that prove the parser is safe?

:::answer
No. It's strong evidence for the paths it reached, and none for the paths it didn't: coverage shows which. Fuzzing complements careful bounds checks and unit tests; it doesn't replace them. Projects that take it seriously fuzz continuously (Google's OSS-Fuzz runs thousands of open-source parsers around the clock).
:::
