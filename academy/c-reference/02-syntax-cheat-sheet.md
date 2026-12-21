---
title: C syntax cheat sheet
group: Start here
summary: The whole language on one page, from variables to pointers and structs, with one short example each.
---
Every block on this page compiles with `gcc -std=c17 -Wall -Wextra`. Follow the links for the details.

## A complete program

```c
#include <stdio.h>

int main(void) {
    printf("Hello, C!\n");
    return 0; // 0 means success
}
```

```bash
gcc -std=c17 -Wall -Wextra -g hello.c -o hello
./hello
```

## Variables and types

```c
int count = 0;              // at least 16 bits; 32 on every desktop
long big = 1234567890L;
unsigned int flags = 0x1Fu;
double price = 9.99;
float ratio = 0.5f;
char letter = 'A';          // a small integer: 65
bool done = false;          // <stdbool.h> (a keyword in C23)
int32_t exact = -5;         // <stdint.h>: exact sizes
uint8_t byte = 255;
size_t n = sizeof price;    // 8
const double PI = 3.14159;  // read only
```

More: [types and variables](/c-reference/types-and-variables).

## Operators

| Kind | Operators |
|---|---|
| arithmetic | `+ - * / %` (integer `/` truncates toward zero) |
| compare | `== != < > <= >=` (result is `int` 0 or 1) |
| logic | `&& \|\| !` (short-circuit) |
| bits | `& \| ^ ~ << >>` |
| assign | `= += -= *= /= %= &= \|= ^= <<= >>=` |
| increment | `++i`, `i++`, `--i`, `i--` |
| pointers | `&x` (address of), `*p` (value at), `p->field`, `a[i]` |
| other | `sizeof`, `(type)value`, `cond ? a : b`, `,` |

## Control flow

```c
int n = 7;
if (n % 2 == 0) {
    puts("even");
} else if (n > 5) {
    puts("odd and big");
} else {
    puts("odd");
}

for (int i = 0; i < 3; i++) {
    printf("%d ", i);
}

int tries = 0;
while (tries < 3) tries++;

do {
    tries--;
} while (tries > 0);

switch (n) {
case 1:
case 2:
    puts("small");
    break;          // without break, execution falls through to the next case
default:
    puts("other");
}
```

More: [control flow](/c-reference/control-flow).

## Functions

```c
#include <stdio.h>

double average(const int *values, size_t count);   // prototype (usually in a header)

int main(void) {
    int scores[] = {90, 72, 88};
    printf("%.1f\n", average(scores, 3));
    return 0;
}

double average(const int *values, size_t count) {
    if (count == 0) return 0.0;
    long sum = 0;
    for (size_t i = 0; i < count; i++) sum += values[i];
    return (double)sum / count;
}
```

Arguments are always passed **by value**; pass a pointer to let a function change the caller's variable. More: [functions](/c-reference/functions).

## Arrays and strings

```c
int primes[5] = {2, 3, 5, 7, 11};
size_t len = sizeof primes / sizeof primes[0];   // 5 (only works on a real array)
char name[16] = "Ada";                            // 'A' 'd' 'a' '\0' and zeros
char greeting[32];
snprintf(greeting, sizeof greeting, "Hi, %s!", name); // never overflows
printf("%zu %s %zu\n", len, greeting, strlen(greeting));
```

More: [arrays and strings](/c-reference/arrays-and-strings).

## Pointers

```c
#include <stdio.h>

void swap(int *a, int *b) {
    int tmp = *a;
    *a = *b;
    *b = tmp;
}

int main(void) {
    int x = 1, y = 2;
    int *p = &x;        // p holds the address of x
    *p = 10;            // x is now 10
    swap(&x, &y);
    printf("%d %d\n", x, y); // 2 10
    int *nothing = NULL;
    if (nothing == NULL) puts("no target");
    return 0;
}
```

More: [pointers](/c-reference/pointers).

## Structs and enums

```c
#include <stdio.h>

enum level { LOW, MEDIUM, HIGH };

struct task {
    char title[64];
    enum level priority;
    int done;
};

typedef struct { double x, y; } Point;   // typedef: use "Point" without "struct"

int main(void) {
    struct task t = { .title = "Patch server", .priority = HIGH };
    struct task *tp = &t;
    tp->done = 1;                         // same as (*tp).done = 1
    Point origin = {0};
    printf("%s %d %d %.1f\n", t.title, t.priority, t.done, origin.x);
    return 0;
}
```

More: [structs, unions and enums](/c-reference/structs-unions-and-enums).

## Dynamic memory

```c
size_t count = 100;
int *data = malloc(count * sizeof *data);
if (data == NULL) {
    perror("malloc");
    return 1;
}
for (size_t i = 0; i < count; i++) data[i] = (int)i;
free(data);
data = NULL;   // so a mistaken later use fails loudly instead of quietly
```

More: [dynamic memory](/c-reference/dynamic-memory).

## Files

```c
FILE *f = fopen("notes.txt", "w");
if (!f) { perror("notes.txt"); return 1; }
fprintf(f, "line %d\n", 1);
fclose(f);

f = fopen("notes.txt", "r");
if (!f) { perror("notes.txt"); return 1; }
char line[256];
while (fgets(line, sizeof line, f)) {
    printf("read: %s", line);
}
fclose(f);
```

More: [stdio and files](/c-reference/stdio-and-files).

## printf formats

| Format | For |
|---|---|
| `%d` `%i` / `%u` | `int` / `unsigned` |
| `%ld` `%lld` / `%lu` `%llu` | `long`, `long long` / unsigned |
| `%zu` | `size_t` |
| `%f` `%.2f` `%e` `%g` | `double` (and `float`, which is promoted) |
| `%c` / `%s` | a `char` / a string |
| `%p` | a pointer (cast to `void *`) |
| `%x` `%X` `%o` | hex, upper hex, octal |
| `%5d` `%-5d` `%05d` | width, left-aligned, zero-padded |
| `%%` | a literal `%` |
| `PRId64`, `PRIu32` | `<inttypes.h>` macros: `printf("%" PRId64, x)` |
