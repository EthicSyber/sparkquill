---
title: "DM76: Two clocks at once"
group: "Unit 5: Whole numbers and primes"
summary: If you know the rests for two coprime numbers, you know the rest for their product.
---
## What you'll learn

- how to put several rests together to one number
- when that works, and why there's only one answer
- how computers use it to work on small pieces

## Master Sun's riddle

In a Chinese book from about the year 300, there's this question:

> There are things, and we don't know how many. Counted by threes, 2 are left over. By fives, 3 are left over. By sevens, 2 are left over. How many are there?

In our words:

```math
x \equiv 2 \pmod 3 \qquad x \equiv 3 \pmod 5 \qquad x \equiv 2 \pmod 7
```

Start with the first clue: 2, 5, 8, 11, … Take steps of 3 until the rest for 5 is 3. That's 8. Now take steps of **15**, because they don't change the rests for 3 and 5: 8, 23, … And 23 has the rest 2 for 7. The answer is 23.

> [!NOTE]
> **Chinese remainder theorem:** if $`m`$ and $`n`$ are coprime, then for all rests $`a`$ and $`b`$, there's exactly one $`x`$ from 0 to $`mn - 1`$ with
>
> ```math
> x \equiv a \pmod m \quad \text{and} \quad x \equiv b \pmod n
> ```

So the next solutions after 23 are 128, 233, and so on, always $`3 \cdot 5 \cdot 7 = 105`$ further.

## Why it works

Write the numbers from 0 to 14 into a table with 3 rows and 5 columns. The row is the rest for 3, the column the rest for 5:

| | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| **0** | 0 | 6 | 12 | 3 | 9 |
| **1** | 10 | 1 | 7 | 13 | 4 |
| **2** | 5 | 11 | 2 | 8 | 14 |

Each place is taken exactly once!

> *Why?* If $`x`$ and $`y`$ were in the same place, both 3 and 5 would divide $`x - y`$. They're coprime, so 15 divides it ([DM68](/tracks/discrete-math/dm68-two-jugs-of-water)). But 0 to 14 are less than 15 apart, so $`x = y`$. Hence no two numbers share a place. There are 15 numbers and 15 places, so every place is taken. ∎

It's the pigeonhole argument from [DM40](/tracks/discrete-math/dm40-more-pigeons-than-holes), turned around.

## The recipe for large numbers

Steps of $`m`$ take too long if $`n`$ is huge. Then solve an equation instead. $`x = a + mk`$ has to be $`\equiv b \pmod n`$. So $`mk \equiv b - a \pmod n`$, and that's an equation from [DM75](/tracks/discrete-math/dm75-divide-on-a-clock).

*$`x \equiv 5 \pmod{12}`$ and $`x \equiv 9 \pmod{35}`$:* $`12k \equiv 4 \pmod{35}`$. The inverse of 12 is 3, because $`36 \equiv 1`$. So $`k = 12`$, and $`x = 5 + 12 \cdot 12 = 149`$. Check: $`149 = 4 \cdot 35 + 9`$ ✓.

## If they aren't coprime

$`x \equiv 1 \pmod 4`$ and $`x \equiv 2 \pmod 6`$: the first one says that $`x`$ is odd, the second one that it's even. No solution. But $`x \equiv 1 \pmod 4`$ and $`x \equiv 3 \pmod 6`$ fit together: 9, 21, 33. They repeat every $`\text{lcm}(4, 6) = 12`$.

> [!NOTE]
> In general, there's a solution exactly when $`\gcd(m, n)`$ divides $`a - b`$.

## Small pieces

A number up to $`mn`$ is the same thing as a **pair** of rests. And you can add and multiply the pairs, each rest on its own clock. So a computer can split a calculation with huge numbers into several small ones, do them at the same time, and put the result together at the end. RSA in your browser does exactly that, and it's about four times faster.

> [!PITFALL]
> The theorem gives you $`x`$ only up to the product. "23 things" is right, and "128 things" is right, too. You need to know the size roughly from somewhere else.

> [!TIP]
> `crt([2, 3, 2], [3, 5, 7])` ([try it](/math#crt%28%5B2%2C%203%2C%202%5D%2C%20%5B3%2C%205%2C%207%5D%29)) solves Master Sun's riddle: first the rests, then the moduli.

## Practice

Find the smallest $`x`$ from 0 up:

1. $`x \equiv 1 \pmod 2`$ and $`x \equiv 2 \pmod 3`$
2. $`x \equiv 3 \pmod 4`$ and $`x \equiv 4 \pmod 5`$
3. $`x \equiv 0 \pmod 7`$ and $`x \equiv 1 \pmod 8`$
4. $`x \equiv 1 \pmod 3`$, $`x \equiv 1 \pmod 5`$ and $`x \equiv 0 \pmod 2`$

Is there a solution?

5. $`x \equiv 3 \pmod 6`$ and $`x \equiv 5 \pmod 9`$
6. $`x \equiv 2 \pmod 6`$ and $`x \equiv 5 \pmod 9`$

Think:

7. One lamp blinks every 8 seconds, another one every 15. Both blink now. After how many seconds do they blink together again?
8. A class has fewer than 60 students. In rows of 4, 1 is left over, in rows of 5, 2, and in rows of 3, none. How many students are there?
9. $`x \equiv 6 \pmod 7`$ and $`x \equiv 10 \pmod{11}`$. There's a trick with $`-1`$. What's $`x`$?

:::solution Answers
1. $`5`$
2. $`19`$, because it's $`-1`$ on both clocks.
3. $`49`$
4. $`16`$, because $`x - 1`$ is a multiple of 15, and $`x`$ is even.
5. No. 3 divides 6 and 9, but not $`5 - 3 = 2`$.
6. Yes, for example 14.
7. $`120`$, because 8 and 15 are coprime.
8. $`57`$, because $`57 = 14 \cdot 4 + 1 = 11 \cdot 5 + 2 = 19 \cdot 3`$.
9. $`76`$, because $`x \equiv -1`$ on both clocks, so $`x = 77 - 1`$.
:::

## Self-check

> [!CHECK]
> - Why do steps of 15 keep the rests for 3 and 5?
> - Why can't two numbers from 0 to 14 have the same pair of rests?
> - What goes wrong if the moduli share a factor?

## Checkpoint

Next, something that looks impossible: the last digit of a number that wouldn't fit into the universe. [DM77](/tracks/discrete-math/dm77-huge-powers-small-rests) does it in five lines.
