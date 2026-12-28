---
title: "DM73: Around the clock"
group: "Unit 5: Whole numbers and primes"
summary: If only the rest counts, you can swap a number for a smaller one at any time.
---
## What you'll learn

- how to write "same rest"
- why you can add, subtract and multiply rests
- how to work with huge numbers without ever seeing one

## Numbers on a circle

It's 9 o'clock. In 5 hours, it's 2. On a clock, $`9 + 5 = 2`$, because 14 and 2 are at the same place.

```graph
alt: A clock face with the numbers 0 to 11. 0 is at the top.
grid: none
x: -3..3
y: -2.8..2.8
curve (2cos(t), 2sin(t)) for t in 0..2pi
point (0.0, 2.0) "0"
point (1.0, 1.73) "1"
point (1.73, 1.0) "2"
point (2.0, 0.0) "3"
point (1.73, -1.0) "4"
point (1.0, -1.73) "5"
point (0.0, -2.0) "6"
point (-1.0, -1.73) "7"
point (-1.73, -1.0) "8"
point (-2.0, -0.0) "9"
point (-1.73, 1.0) "10"
point (-1.0, 1.73) "11"
```

> [!NOTE]
> $`a \equiv b \pmod n`$ means: $`a`$ and $`b`$ leave the **same rest** when you divide them by $`n`$. In other words, $`n \mid a - b`$. You say "a is **congruent** to b modulo n". $`n`$ is the **modulus**.

So $`14 \equiv 2 \pmod{12}`$ and $`-1 \equiv 11 \pmod{12}`$. You met this relation in [DM26](/tracks/discrete-math/dm26-the-same-in-a-way), where it split all the whole numbers into $`n`$ classes. Now we calculate with it.

Don't mix up the two ways to use "mod". $`14 \bmod 12`$ is a number, the rest 2. $`14 \equiv 26 \pmod{12}`$ is a statement about two numbers, and neither of them has to be the rest.

## The one rule you need

> [!NOTE]
> If $`a \equiv a'`$ and $`b \equiv b' \pmod n`$, then
>
> ```math
> a + b \equiv a' + b' \qquad a - b \equiv a' - b' \qquad a \cdot b \equiv a' \cdot b' \pmod n
> ```

> *Why for the product?* $`ab - a'b' = a(b - b') + b'(a - a')`$. $`n`$ divides both brackets, so it divides the whole thing. ∎

That means: **you may replace any number by its rest, at any time.** Before you calculate, in the middle, or at the end. The result has the same rest.

*Which rest does $`123 \cdot 456`$ leave for 11?* $`123 = 11 \cdot 11 + 2`$, and $`456 = 41 \cdot 11 + 5`$. So it's $`2 \cdot 5 = 10`$. You never had to know that the product is 56,088.

Powers are products, so they work as well: $`100 \equiv 2 \pmod 7`$ gives $`100^3 \equiv 2^3 = 8 \equiv 1 \pmod 7`$.

> [!TIP]
> Use negative numbers when they're smaller. $`99 \equiv -1 \pmod{100}`$, so $`99^{50} \equiv (-1)^{50} = 1`$. The last two digits of $`99^{50}`$ are 01.

## What you can't do

The **exponent** isn't on the same clock. $`2^{5}`$ and $`2^{2}`$ don't have the same rest for 3, although $`5 \equiv 2 \pmod 3`$: $`32 \equiv 2`$, but $`4 \equiv 1`$. What you can do with exponents, you'll see in [DM78](/tracks/discrete-math/dm78-fermats-little-theorem).

And **dividing** isn't always allowed:

```math
2 \cdot 3 \equiv 2 \cdot 8 \pmod{10}, \quad \text{but} \quad 3 \not\equiv 8 \pmod{10}
```

[DM75](/tracks/discrete-math/dm75-divide-on-a-clock) says when it is.

> [!PITFALL]
> In programs, "take the rest at the end" goes wrong when the numbers get too large on the way. In C or Java, `a * b % n` can overflow. Take the rest after **each** step, and use a type that has room for $`n^2`$.

## An equation without solutions

*Are there whole numbers with $`x^2 + y^2 = 4000003`$?* You'd have to try about 2000 values. Or look at the rests for 4. A square has the rest 0 or 1, because $`0^2, 1^2, 2^2, 3^2`$ give 0, 1, 0, 1. So two squares together have the rest 0, 1 or 2. But 4,000,003 has the rest 3. There's no solution, and there never will be. ∎

Such a proof costs nothing. If an equation has no solution on some clock, it has none at all.

> [!TIP]
> `mod(123*456, 11)` ([try it](/math#mod%28123%2A456%2C%2011%29)) checks the example.

## Practice

What's the rest?

1. $`17 + 25`$ for 12
2. $`38 \cdot 52`$ for 5
3. $`8^{10}`$ for 7
4. $`6 - 20`$ for 9
5. $`1 + 2 + 3 + \dots + 100`$ for 10

True or false?

6. $`-3 \equiv 17 \pmod{10}`$
7. $`40 \equiv 4 \pmod{8}`$

Think:

8. What's the last digit of $`9^{101}`$?
9. Which rest does $`n^2 + n`$ leave for 2?

:::solution Answers
1. $`6`$, because $`42 = 3 \cdot 12 + 6`$.
2. $`1`$, because $`3 \cdot 2 = 6 \equiv 1`$.
3. $`1`$, because $`8 \equiv 1`$.
4. $`4`$, because $`-14 + 18 = 4`$.
5. $`0`$, because the sum is 5050.
6. True. The difference is 20.
7. False. The rests are 0 and 4.
8. $`9`$, because $`9 \equiv -1 \pmod{10}`$, and $`(-1)^{101} = -1 \equiv 9`$.
9. $`0`$, because it's $`n(n + 1)`$, and one of two neighbors is even.
:::

## Self-check

> [!CHECK]
> - What does $`a \equiv b \pmod n`$ say about $`a - b`$?
> - Why may you take the rest before you multiply?
> - Which two things can't you do just like that?

## Checkpoint

Every time you type in a card number or scan a bottle, someone calculates on a clock to catch your typos. See how in [DM74](/tracks/discrete-math/dm74-catch-the-typo).
