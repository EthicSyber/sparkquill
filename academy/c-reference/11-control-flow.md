---
title: Operators and control flow
group: Language
summary: Operators and their precedence, if and the ternary operator, switch and fall-through, for, while and do-while, break, continue and goto for cleanup.
---
## Operator precedence that bites

Most precedence is what you'd expect. These are the ones that catch people:

| Expression | Means | Not |
|---|---|---|
| `x & MASK == 0` | `x & (MASK == 0)` | `(x & MASK) == 0` |
| `*p++` | `*(p++)`: use `*p`, then move `p` | `(*p)++` |
| `a << 1 + 2` | `a << 3` | `(a << 1) + 2` |
| `if (x = 5)` | assigns 5, always true | `if (x == 5)` |
| `!x == y` | `(!x) == y` | `!(x == y)` |

When in doubt, add parentheses. `-Wall` warns about `if (x = 5)` and some of the others.

## Integer division and remainder

```c
printf("%d %d\n", 7 / 2, -7 / 2);   // 3 -3: truncates toward zero
printf("%d %d\n", 7 % 3, -7 % 3);   // 1 -1: the sign follows the dividend
printf("%.1f\n", 7 / 2.0);          // 3.5: one double operand makes it floating division
```

Division by zero is undefined behaviour for integers. Check first.

## if and the conditional operator

```c
int temp = 23;
if (temp > 30) {
    puts("hot");
} else if (temp > 15) {
    puts("mild");
} else {
    puts("cold");
}
const char *coat = temp < 10 ? "yes" : "no";
printf("coat: %s\n", coat);
```

Always use braces, even for one line. The Apple "goto fail" TLS bug (2014) was one unbraced `if` with a duplicated line beneath it.

## switch

```c
char cmd = 'q';
switch (cmd) {
case 'a':
case 'A':
    puts("add");
    break;
case 'q':
    puts("quit");
    break;
default:
    puts("unknown");
    break;
}
```

- `switch` works on integers (including `char` and `enum`), not strings.
- Without `break`, execution **falls through** into the next case. Mark deliberate fall-through with a comment (or `[[fallthrough]];` in C23); `-Wimplicit-fallthrough` (part of `-Wextra`) warns about the rest.
- With an `enum`, leave out `default` so `-Wswitch` tells you when a new value isn't handled.

## Loops

```c
for (int i = 0; i < 5; i++) { printf("%d ", i); }       // 0 1 2 3 4
puts("");

int n = 27, steps = 0;
while (n != 1) {
    n = n % 2 == 0 ? n / 2 : 3 * n + 1;
    steps++;
}
printf("%d steps\n", steps);

int choice;
do {
    choice = 3;                  // read input here; runs at least once
} while (choice < 1 || choice > 3);

for (;;) {                       // forever, until break
    if (++steps > 200) break;
}
```

- `break` leaves the innermost loop or `switch`; `continue` skips to the next iteration.
- To leave nested loops, use a flag, move the loops into a function and `return`, or `goto`.

## goto for cleanup

`goto` has one widely accepted use in C: jumping to the cleanup code at the end of a function, so every exit path frees what it allocated. The Linux kernel uses this pattern everywhere.

```c
#include <stdio.h>
#include <stdlib.h>

int copy_first_line(const char *src, const char *dst) {
    int result = -1;
    char *buf = NULL;
    FILE *in = NULL, *out = NULL;

    in = fopen(src, "r");
    if (!in) goto done;
    out = fopen(dst, "w");
    if (!out) goto done;
    buf = malloc(4096);
    if (!buf) goto done;
    if (fgets(buf, 4096, in) && fputs(buf, out) >= 0) result = 0;

done:                       // every path ends here, and each resource is released once
    free(buf);              // free(NULL) is allowed and does nothing
    if (out) fclose(out);
    if (in) fclose(in);
    return result;
}

int main(void) {
    printf("%d\n", copy_first_line("/etc/hostname", "/tmp/first-line.txt"));
    return 0;
}
```

Never jump backwards or into a block; keep `goto` for this one pattern.
