---
title: "NM7: Round every time"
group: "Unit 1: Rounding and errors"
summary: Every step of a calculation is rounded. Suddenly, the order makes a difference.
---
## What you'll learn

- what a computer promises about each single step
- why old rules like $`(a + b) + c = a + (b + c)`$ break
- where a half goes when you round

## The promise

For each plus, minus, times and divided by, a computer promises: the result is as if it had calculated **exactly**, and then rounded **once**. That's as good as it gets. The relative error of one step is at most $`1.1 \cdot 10^{-16}`$.

But that's **one** step. Then the next one starts with a number that's already rounded, and rounds again.

```graph
alt: Rounding to whole numbers, as a staircase. Between -0.5 and 0.5, the result is 0, between 0.5 and 1.5 it's 1, and so on. A thin line shows the numbers themselves.
title: Rounding makes stairs
x: -0.6..4.6
y: -0.6..4.6
size: equal
y = x
segment (-0.5, 0) (0.5, 0)
segment (0.5, 1) (1.5, 1)
segment (1.5, 2) (2.5, 2)
segment (2.5, 3) (3.5, 3)
segment (3.5, 4) (4.5, 4)
```

## The order counts

You learned in school that you can add in any order. Let the machine with 4 digits try it with 1000, 0.4 and 0.4. From left to right:

```math
1000 + 0.4 = 1000.4 \to 1000
```

```math
1000 + 0.4 = 1000.4 \to 1000
```

The small ones first:

```math
0.4 + 0.4 = 0.8
```

```math
1000 + 0.8 = 1000.8 \to 1001
```

The true sum is 1000.8. Neither is perfect, but the second one is much closer. So in a computer, $`(a + b) + c`$ and $`a + (b + c)`$ can be two different numbers.

What about the other rules?

| Rule | On a computer |
|---|---|
| $`a + b = b + a`$ | still true |
| $`a \cdot b = b \cdot a`$ | still true |
| $`(a + b) + c = a + (b + c)`$ | not always |
| $`(a \cdot b) \cdot c = a \cdot (b \cdot c)`$ | not always |
| $`a \cdot (b + c) = a \cdot b + a \cdot c`$ | not always |

> **On a computer, two ways that are equal in algebra can give two answers.**

That sounds like bad news. But it's a chance, too: among all the ways that are equal in algebra, you may pick the **best** one. That's what [NM9](/tracks/numerical-methods/nm09-write-it-another-way) is about.

## Where does a half go?

What's 2.5, rounded to a whole number? In school, a half goes up, so 3. A computer does it differently: it rounds to the **even** neighbor, so 2. And 3.5 becomes 4.

Why? If every half goes up, long sums creep upward. If half of them go up and half of them down, that evens out. Python does it as well:

```python
>>> round(2.5), round(3.5)
(2, 4)
```

It's called **banker's rounding**. On this page, the tools that count in base 10 round as in school, away from zero.

> [!PITFALL]
> Try `round(2.675, 2)` in Python. You'd expect 2.68, and you get 2.67. The rounding isn't guilty here. 2.675 can't be stored exactly, and the stored number is a little below the half.

> [!TIP]
> `addup([1000, 0.4, 0.4], 4)` ([try it](/math#addup%28%5B1000%2C%200.4%2C%200.4%5D%2C%204%29)) adds in the given order, from small to large, and with a trick that you'll see in [NM10](/tracks/numerical-methods/nm10-small-ones-first).

## Practice

1. Round 4.5 to a whole number, as a computer does.
2. Round 5.5 to a whole number, as a computer does.
3. The machine keeps 3 significant digits. What's $`(100 + 0.4) + 0.4`$?
4. The same machine: what's $`100 + (0.4 + 0.4)`$?
5. The machine keeps 2 significant digits. What's $`(3 \cdot 3.5) \cdot 2`$? Round halves up.
6. The same machine: what's $`3 \cdot (3.5 \cdot 2)`$?
7. Is $`a + b`$ always the same as $`b + a`$ on a computer?
8. You add 0.5, 1.5, 2.5 and 3.5, but round each one to the even neighbor first. What's the sum?
9. What if you round every half up first?

:::solution Answers
1. $`4`$. 4 is even.
2. $`6`$. 6 is even.
3. $`100`$. Both times, 0.4 gets lost.
4. $`101`$. $`100.8 \to 101`$
5. $`22`$. $`10.5 \to 11`$, and then $`2 \cdot 11`$
6. $`21`$. Here, nothing has to be rounded.
7. Yes. The exact sum is the same, and it's rounded once.
8. $`8`$. $`0 + 2 + 2 + 4`$, and that's the true sum, too.
9. $`10`$. $`1 + 2 + 3 + 4`$, so 2 too many
:::

## Self-check

> [!CHECK]
> - What does a computer promise for one step?
> - Which rules of algebra break?
> - Why does a computer round halves to the even neighbor?

## Checkpoint

Small roundings are harmless, most of the time. There's one step that turns them into a disaster, and it's a simple minus. [NM8](/tracks/numerical-methods/nm08-when-digits-vanish).
