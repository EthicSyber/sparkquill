---
title: Bits and bytes
group: Language
summary: Bitwise operators, flags and masks, shifts, testing and setting bits, byte order (endianness), packing values for files and networks, and hex dumps.
---
## The operators

| Operator | Name | `0b1100` op `0b1010` |
|---|---|---|
| `&` | AND: 1 where both are 1 | `0b1000` |
| `\|` | OR: 1 where either is 1 | `0b1110` |
| `^` | XOR: 1 where they differ | `0b0110` |
| `~` | NOT: flip every bit | `~0b1100` = `…11110011` |
| `<<` | shift left: multiply by 2ⁿ | `0b1100 << 1` = `0b11000` |
| `>>` | shift right: divide by 2ⁿ | `0b1100 >> 2` = `0b11` |

Use **unsigned** types for bit work: right-shifting a negative signed number is implementation-defined, and shifting into the sign bit is undefined.

## Flags in one integer

```c
#include <stdio.h>

enum perm { PERM_READ = 1u << 0, PERM_WRITE = 1u << 1, PERM_EXEC = 1u << 2 };

int main(void) {
    unsigned p = PERM_READ | PERM_WRITE;        // set two flags
    p |= PERM_EXEC;                             // turn one on
    p &= ~PERM_WRITE;                           // turn one off
    p ^= PERM_READ;                             // toggle
    int can_exec = (p & PERM_EXEC) != 0;        // test (parenthesise: & binds weaker than !=)
    printf("%u %d\n", p, can_exec);             // 4 1
    return 0;
}
```

This is exactly how Unix file permissions work: `0755` is three groups of read (4), write (2) and execute (1) bits.

## Fields inside a number

Shift then mask to read a field; mask then shift to write one:

```c
#include <stdint.h>
#include <stdio.h>

int main(void) {
    uint32_t ip = (192u << 24) | (168u << 16) | (1u << 8) | 42u;   // 192.168.1.42
    for (int shift = 24; shift >= 0; shift -= 8) {
        printf("%u%s", (ip >> shift) & 0xFFu, shift ? "." : "\n");
    }
    uint32_t mask = 0xFFFFFF00u;                                  // a /24 netmask
    uint32_t net = ip & mask;
    printf("network %u.%u.%u.%u\n", net >> 24, (net >> 16) & 0xFF, (net >> 8) & 0xFF, net & 0xFF);
    return 0;
}
```

## Handy tricks

| Want | Expression (for unsigned `x`) |
|---|---|
| is `x` a power of two? | `x && !(x & (x - 1))` |
| lowest set bit | `x & -x` |
| clear the lowest set bit | `x & (x - 1)` |
| count set bits | `__builtin_popcount(x)` (GCC/Clang), or C23 `stdc_count_ones(x)` |
| round up to a multiple of 8 | `(x + 7) & ~7u` |
| bit `n` set? | `(x >> n) & 1u` |

## Byte order (endianness)

A multi-byte integer can be stored most significant byte first (**big-endian**, "network byte order") or least significant first (**little-endian**, what x86 and ARM computers use).

```c
#include <stdint.h>
#include <stdio.h>
#include <string.h>

int main(void) {
    uint32_t value = 0x11223344;
    unsigned char bytes[4];
    memcpy(bytes, &value, 4);
    printf("in memory: %02x %02x %02x %02x\n", bytes[0], bytes[1], bytes[2], bytes[3]);  // 44 33 22 11 on x86 and ARM
    return 0;
}
```

When you write numbers to a file or a socket, choose an order and encode it explicitly, byte by byte. That code works the same on every machine:

```c
#include <stdint.h>

void put_be32(unsigned char *out, uint32_t v) {
    out[0] = (unsigned char)(v >> 24);
    out[1] = (unsigned char)(v >> 16);
    out[2] = (unsigned char)(v >> 8);
    out[3] = (unsigned char)v;
}

uint32_t get_be32(const unsigned char *in) {
    return (uint32_t)in[0] << 24 | (uint32_t)in[1] << 16 | (uint32_t)in[2] << 8 | in[3];
}
```

(POSIX also has `htonl`/`ntohl` in `<arpa/inet.h>` for network code.)

## A tiny hex dump

```c
#include <ctype.h>
#include <stdio.h>

static void hexdump(const unsigned char *p, size_t n) {
    for (size_t off = 0; off < n; off += 16) {
        printf("%08zx  ", off);
        for (size_t i = 0; i < 16; i++) {
            if (off + i < n) printf("%02x ", p[off + i]); else printf("   ");
        }
        printf(" |");
        for (size_t i = 0; i < 16 && off + i < n; i++) putchar(isprint(p[off + i]) ? p[off + i] : '.');
        puts("|");
    }
}

int main(void) {
    const unsigned char msg[] = "GET / HTTP/1.1\r\nHost: x\r\n";
    hexdump(msg, sizeof msg - 1);
    return 0;
}
```

```text
00000000  47 45 54 20 2f 20 48 54 54 50 2f 31 2e 31 0d 0a  |GET / HTTP/1.1..|
00000010  48 6f 73 74 3a 20 78 0d 0a                       |Host: x..|
```

The C track's module C1 grows this into a complete `hexview` tool.
