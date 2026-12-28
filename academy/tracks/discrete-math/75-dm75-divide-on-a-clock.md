---
title: "DM75: Divide on a clock"
group: "Unit 5: Whole numbers and primes"
summary: On a clock, there are no fractions. Still, you can often undo a multiplication.
---
## What you'll learn

- what an inverse is, and how to find it
- when there is one
- how to solve $`ax \equiv b \pmod n`$

## Undo a multiplication

In ordinary numbers, you undo "times 3" with "times $`\frac{1}{3}`$". On a clock with 7 hours, there's no $`\frac{1}{3}`$. But look at this:

```math
3 \cdot 5 = 15 \equiv 1 \pmod 7
```

So "times 5" undoes "times 3"! Start with 4: times 3 is $`12 \equiv 5`$. Times 5 is $`25 \equiv 4`$. You're back.

> [!NOTE]
> The **inverse** of $`a`$ modulo $`n`$ is the number $`x`$ with $`ax \equiv 1 \pmod n`$. It's written $`a^{-1}`$.

## The whole table

Here's the times table for 5 and for 6, without the zeros:

| × (mod 5) | 1 | 2 | 3 | 4 |
|---|---|---|---|---|
| **1** | 1 | 2 | 3 | 4 |
| **2** | 2 | 4 | 1 | 3 |
| **3** | 3 | 1 | 4 | 2 |
| **4** | 4 | 3 | 2 | 1 |

| × (mod 6) | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| **1** | 1 | 2 | 3 | 4 | 5 |
| **2** | 2 | 4 | 0 | 2 | 4 |
| **3** | 3 | 0 | 3 | 0 | 3 |
| **4** | 4 | 2 | 0 | 4 | 2 |
| **5** | 5 | 4 | 3 | 2 | 1 |

For 5, each row has every number once. So there's a 1 in each row, and everything has an inverse. For 6, only the rows of 1 and 5 have a 1. And there's something strange: $`2 \cdot 3 \equiv 0`$, although neither of them is 0.

> [!NOTE]
> $`a`$ has an inverse modulo $`n`$ exactly when $`a`$ and $`n`$ are **coprime**. If $`n`$ is a prime, everything except for 0 has one.

> *Why?* $`ax \equiv 1 \pmod n`$ means $`ax + ny = 1`$ for some $`y`$. By [DM68](/tracks/discrete-math/dm68-two-jugs-of-water), that has a solution exactly when $`\gcd(a, n) = 1`$. ∎

The proof tells you how to **find** it, too. Bézout's $`x`$ is the inverse. For small numbers, just try: *what's the inverse of 7 modulo 10?* $`7 \cdot 3 = 21`$, so it's 3. For large ones, take Euclid's algorithm. It's quick even with 600 digits.

## Solve an equation

$`3x \equiv 5 \pmod 7`$. Multiply both sides by the inverse of 3, that's 5:

```math
x \equiv 5 \cdot 5 = 25 \equiv 4 \pmod 7
```

Check: $`3 \cdot 4 = 12 \equiv 5`$ ✓. So $`x`$ is 4, or 11, or 18, or $`-3`$: all of $`4 + 7k`$.

**And if there's no inverse?** Look at $`d = \gcd(a, n)`$:

- $`6x \equiv 5 \pmod{10}`$: 2 divides $`6x`$ and 10, but not 5. **No solution.**
- $`6x \equiv 4 \pmod{10}`$: 2 divides everything. Divide all **three** numbers by it: $`3x \equiv 2 \pmod 5`$. So $`x \equiv 4 \pmod 5`$. On the clock with 10 hours, those are **two** solutions, 4 and 9.

> [!NOTE]
> $`ax \equiv b \pmod n`$ has a solution exactly when $`d = \gcd(a, n)`$ divides $`b`$. Then there are $`d`$ of them on the clock.

> [!PITFALL]
> If you divide both sides by a number that isn't coprime to $`n`$, you have to divide $`n`$, too. From $`6x \equiv 4 \pmod{10}`$ to $`3x \equiv 2 \pmod{10}`$, you'd lose the solution 9.

> [!TIP]
> `modinv(3, 7)` ([try it](/math#modinv%283%2C%207%29)) finds an inverse with Euclid, `congruence(6, 4, 10)` ([try it](/math#congruence%286%2C%204%2C%2010%29)) solves an equation, and `timestable(6)` ([try it](/math#timestable%286%29)) draws the table.

## Practice

What's the inverse?

1. of 2 modulo 9
2. of 4 modulo 11
3. of $`-1`$ modulo 8
4. of 17 modulo 60

Solve it. Give the smallest solution from 0 up, or say that there's none:

5. $`5x \equiv 3 \pmod 8`$
6. $`4x \equiv 7 \pmod{12}`$
7. $`9x \equiv 6 \pmod{15}`$

Think:

8. How many of the numbers from 1 to 9 have an inverse modulo 10?
9. How many solutions does $`8x \equiv 0 \pmod{12}`$ have among 0 to 11?

:::solution Answers
1. $`5`$, because $`2 \cdot 5 = 10`$.
2. $`3`$, because $`4 \cdot 3 = 12`$.
3. $`7`$. It undoes itself, because $`-1 \equiv 7`$ and $`7 \cdot 7 = 49 \equiv 1`$.
4. $`53`$, because $`17 \cdot 53 = 901 = 15 \cdot 60 + 1`$.
5. $`7`$, because the inverse of 5 is 5, and $`5 \cdot 3 = 15 \equiv 7`$.
6. No solution. 4 divides 12, but not 7.
7. $`4`$, because $`3x \equiv 2 \pmod 5`$. 9 and 14 work, too.
8. $`4`$: 1, 3, 7 and 9.
9. $`4`$: 0, 3, 6 and 9.
:::

## Self-check

> [!CHECK]
> - When does $`a`$ have an inverse modulo $`n`$?
> - How does Bézout's identity give it to you?
> - Why can an equation have more than one solution on the clock?

## Checkpoint

One equation, one clock. Now a riddle from China, about 1700 years old, with three clocks at the same time: [DM76](/tracks/discrete-math/dm76-two-clocks-at-once).
