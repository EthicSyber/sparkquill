---
title: Structs, unions and enums
group: Language
summary: Defining and initialising structs, typedef, passing structs by pointer, nested and self-referential structs, flexible array members, padding, unions, tagged unions and enums.
---
## Structs

```c
#include <stdio.h>
#include <string.h>

struct user {
    char name[32];
    unsigned id;
    double balance;
};

int main(void) {
    struct user a = { .name = "ada", .id = 1, .balance = 12.5 };  // designated initialisers
    struct user b = a;                 // copies every field (including the whole name array)
    strcpy(b.name, "bob");             // fine here: "bob" fits; prefer snprintf for unknown input
    b.id = 2;
    printf("%s %u %.2f | %s %u\n", a.name, a.id, a.balance, b.name, b.id);
    struct user empty = {0};           // every field zero
    printf("[%s] %u\n", empty.name, empty.id);
    return 0;
}
```

Assignment copies a struct; `==` doesn't work on structs (compare field by field).

## typedef

```c
typedef struct {
    double x, y;
} Point;                   // now "Point" is a type name

typedef struct node Node;  // forward name for a struct defined later
```

Style varies: the Linux kernel avoids `typedef` for structs (writing `struct user` everywhere), while many libraries typedef everything. Pick one style per project.

## Pass large structs by pointer

```c
#include <stdio.h>

typedef struct { double x, y; } Point;

static double dist2(const Point *a, const Point *b) {   // const: read only, no copy
    double dx = a->x - b->x, dy = a->y - b->y;
    return dx * dx + dy * dy;
}

static void move_by(Point *p, double dx, double dy) {  // non-const: changes the caller's point
    p->x += dx;
    p->y += dy;
}

int main(void) {
    Point a = {0, 0}, b = {3, 4};
    move_by(&a, 1, 1);
    printf("%.1f\n", dist2(&a, &b));   // (2,3): 4 + 9 = 13.0
    return 0;
}
```

## Self-referential structs: linked lists and trees

A struct can't contain itself, but it can contain a **pointer** to its own type:

```c
#include <stdio.h>
#include <stdlib.h>

struct node {
    int value;
    struct node *next;
};

static struct node *push(struct node *head, int value) {
    struct node *n = malloc(sizeof *n);
    if (!n) return head;                 // out of memory: leave the list unchanged
    n->value = value;
    n->next = head;
    return n;                            // the new head
}

static void free_list(struct node *head) {
    while (head) {
        struct node *next = head->next;  // read next before freeing
        free(head);
        head = next;
    }
}

int main(void) {
    struct node *list = NULL;
    for (int i = 1; i <= 3; i++) list = push(list, i);
    for (struct node *n = list; n; n = n->next) printf("%d ", n->value);  // 3 2 1
    puts("");
    free_list(list);
    return 0;
}
```

## Flexible array members

The last member of a struct can be an array with no size; allocate the struct plus as many elements as you need in one block:

```c
#include <stdlib.h>
#include <string.h>

typedef struct {
    size_t len;
    char data[];            // flexible array member (C99)
} Blob;

Blob *blob_new(const char *src) {
    size_t len = strlen(src);
    Blob *b = malloc(sizeof *b + len + 1);
    if (!b) return NULL;
    b->len = len;
    memcpy(b->data, src, len + 1);
    return b;               // one allocation, one free
}
```

## Padding and layout

The compiler may insert **padding** between fields so each is aligned. Order fields from largest to smallest to waste less:

```c
struct loose { char a; double b; char c; };   // usually 24 bytes
struct tight { double b; char a; char c; };   // usually 16 bytes
printf("%zu %zu\n", sizeof(struct loose), sizeof(struct tight));
```

Because of padding (and byte order), don't `fwrite` a struct to a file or a socket and expect another program to read it; write each field in a defined format.

## Enums

```c
enum level { LEVEL_LOW = 1, LEVEL_MEDIUM, LEVEL_HIGH };   // 1, 2, 3

static const char *level_name(enum level l) {
    switch (l) {                   // no default: -Wswitch warns if a value is missing
    case LEVEL_LOW: return "low";
    case LEVEL_MEDIUM: return "medium";
    case LEVEL_HIGH: return "high";
    }
    return "?";
}
```

Enum values are plain `int` constants in C: nothing stops you assigning `42` to an `enum level`, so validate values that come from outside.

## Unions and tagged unions

A union's members share the same memory; it's as big as its largest member. On its own a union doesn't know which member is current, so pair it with a tag, a "tagged union" (what Rust calls an enum):

```c
#include <stdio.h>

typedef enum { VAL_INT, VAL_REAL, VAL_TEXT } ValKind;

typedef struct {
    ValKind kind;
    union {
        long i;
        double r;
        const char *s;
    } as;
} Value;

static void show(Value v) {
    switch (v.kind) {
    case VAL_INT: printf("int %ld\n", v.as.i); break;
    case VAL_REAL: printf("real %g\n", v.as.r); break;
    case VAL_TEXT: printf("text %s\n", v.as.s); break;
    }
}

int main(void) {
    Value vals[] = {{VAL_INT, {.i = 42}}, {VAL_REAL, {.r = 2.5}}, {VAL_TEXT, {.s = "hi"}}};
    for (int i = 0; i < 3; i++) show(vals[i]);
    printf("%zu bytes each\n", sizeof(Value));
    return 0;
}
```
