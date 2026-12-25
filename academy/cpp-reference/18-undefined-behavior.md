---
title: Undefined behavior
group: Language
summary: What it is, why the compiler makes it worse than it looks, the kinds you'll meet most, and which tool finds each one.
---
## What it means

For some mistakes the language makes no promise at all. The program may crash, give a wrong answer, seem to work, or let an attacker in. The compiler may assume that they **never happen**, and it uses that to make the program faster:

```cpp
bool will_overflow(int x) { return x + 1 < x; }   // an optimizing compiler: always false
```

Signed overflow is undefined, so for the compiler `x + 1` is always bigger than `x`. The check disappears. The right way asks before calculating: `x == std::numeric_limits<int>::max()`.

"It works on my computer" proves nothing here. Another compiler, another flag, or one more line somewhere else can change it.

## The kinds you'll meet

| Mistake | Example | Found by |
|---|---|---|
| outside of a container | `v[v.size()]` | library checks, ASan |
| use after free, dangling view | see [lifetimes](/cpp-reference/references-pointers-and-lifetimes) | ASan |
| reading a variable without a value | `int n; use(n);` | `-Wall`, MemorySanitizer |
| signed overflow | `INT_MAX + 1` | UBSan |
| shift too far | `1 << 32` | UBSan |
| division by zero | `n / 0` | UBSan |
| null pointer | `*p` when `p` is `nullptr` | UBSan, or a crash |
| empty optional | `*o` when there's nothing in it | library checks |
| data race | two threads, one variable, no lock | ThreadSanitizer |
| no `return` in a function with a result | | `-Wall` |
| two different definitions of one thing | the same struct in two headers | `-flto`, sometimes nothing |
| a comparison that contradicts itself | `sort` with `<=` | debug mode of the library |
| wrong type for memory | reading an `int` as a `float` by pointer | often nothing; use `std::bit_cast` |

## Not undefined, but still surprising

- **Unsigned overflow** wraps around: `0u - 1` is the largest number.
- **The order of arguments** isn't fixed. In `f(a(), b())`, `b` may run first.
- **Converting** a number that's too big for a signed type wraps around, since C++20.

## How to keep it out

1. Compile with `-Wall -Wextra -Wconversion -Wshadow`, and fix every warning.
2. Run your tests with `-fsanitize=address,undefined`, and again with `-fsanitize=thread` if there are threads.
3. Switch on the checks of the library, in the release too: `-D_GLIBCXX_ASSERTIONS` for GCC's, `-D_LIBCPP_HARDENING_MODE=_LIBCPP_HARDENING_MODE_FAST` for Clang's.
4. Write code in which it can't happen: `for (const auto& x : v)`, `at()`, owners, `std::optional` and small types that check once.
5. Use `constexpr` tests. The compiler refuses undefined behavior in them:

```cpp
constexpr int third(const int (&values)[3], int i) { return values[i]; }
constexpr int data[3] = {1, 2, 3};
static_assert(third(data, 2) == 3);
// static_assert(third(data, 3) == 0);   doesn't compile: outside of the array

int main() {}
```
