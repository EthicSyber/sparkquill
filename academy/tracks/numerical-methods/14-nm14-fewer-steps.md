---
title: "NM14: Fewer steps"
group: "Unit 1: Rounding and errors"
summary: The fastest way is often the most exact one, too.
---
## What you'll learn

- how to count the work of a method
- how to get the value of a polynomial with very few steps
- what the order of a method is, and how to measure it

## Count the work

What's $`2x^3 - 6x^2 + 2x - 1`$ at $`x = 3`$? The simple way: $`x^3`$ needs two multiplications, times 2 is the third one. Then $`x^2`$ and times 6, that's two more, and one for $`2x`$. Together, that's **6** multiplications.

In general, it's $`n + (n - 1) + \dots + 1 = \frac{n(n + 1)}{2}`$ for the power $`n`$. For $`n = 100`$, that's 5050.

## Horner's way

Pull out $`x`$ wherever you can:

```math
2x^3 - 6x^2 + 2x - 1 = ((2x - 6)x + 2)x - 1
```

Now start inside: times $`x`$, plus the next number, times $`x`$, plus the next number.

| Next number | Times 3 | Sum |
|---|---|---|
| 2 | | 2 |
| -6 | 6 | 0 |
| 2 | 0 | 2 |
| -1 | 6 | 5 |

The value is 5, with only **3** multiplications. For the power 100, it's 100 instead of 5050.

```graph
alt: Two graphs over the power of the polynomial. The number of multiplications with every power on its own bends up steeply. With Horner's way, it's a straight line.
title: How many multiplications
x: 0..8.5
y: 0..37
ystep: 5
y = x*(x + 1)/2
y = x
point (7, 28) "each on its own"
point (7, 7) "Horner"
```

> **Horner's way needs only $`n`$ multiplications. Start with the first coefficient, and then: times $`x`$, plus the next one.**

You've seen this table before. It's synthetic division from [AT24](/tracks/algebra-2/at24-a-faster-division), and the last number is the rest. Fewer steps also mean fewer roundings. So the fast way is the more exact one here.

## How fast does it get better?

Many methods have a step $`h`$, and the error shrinks with it. The question is **how fast**. Say you make $`h`$ half as large, and look at the error:

| Method | Error before | Error after | Factor |
|---|---|---|---|
| A | 0.08 | 0.04 | 2 |
| B | 0.08 | 0.02 | 4 |
| C | 0.08 | 0.005 | 16 |

In method A, half the step means half the error. In method B, it's a quarter, and in method C, a sixteenth. These are powers of 2:

> **A method has order $`p`$ if its error shrinks like $`h^p`$. With half the step, the error gets $`2^p`$ times smaller.**

So A has order 1, B has order 2 and C has order 4. That makes a huge difference. If you want 1000 times less error, A needs 1000 times as many steps, B needs about 32 times as many, and C needs fewer than 6 times as many.

If the factor isn't a neat power of 2, use a logarithm: $`p = \frac{\ln(\text{factor})}{\ln 2}`$. This is how you test in practice whether a program does what it should.

> [!PITFALL]
> A higher order isn't always better. It only says how fast the error shrinks, not how large it is at the start. For a rough answer, the simple method often wins.

> [!TIP]
> `horner(2x^3 - 6x^2 + 2x - 1, 3)` ([try it](/math#horner%282x%5E3%20-%206x%5E2%20%2B%202x%20-%201%2C%203%29)) makes the table, and `orderof([0.08, 0.02, 0.005])` ([try it](/math#orderof%28%5B0.08%2C%200.02%2C%200.005%5D%29)) measures the order.

## Practice

1. How many multiplications does Horner's way need for a polynomial with the power 5?
2. And the simple way?
3. What's $`x^3 - 2x^2 + 4x - 5`$ at $`x = 2`$?
4. What's $`3x^4 - x^2 + 2`$ at $`x = -1`$? Don't forget the zeros.
5. With half the step, an error goes from 0.12 to 0.03. What's the order?
6. With half the step, an error goes from 0.4 to 0.05. What's the order?
7. A method has order 2. You take a step that's 10 times smaller. How many times smaller is the error?
8. A method has order 1, and the error is 0.6 with $`h = 0.1`$. About how large is it with $`h = 0.01`$?
9. A step that's 10 times smaller makes the error 10000 times smaller. What's the order?

:::solution Answers
1. $`5`$. One for each step
2. $`15`$. $`\frac{5 \cdot 6}{2}`$
3. $`3`$. The sums are 1, 0, 4 and 3.
4. $`4`$. The numbers are 3, 0, $`-1`$, 0 and 2, and the sums are 3, $`-3`$, 2, $`-2`$ and 4.
5. $`2`$. The factor is $`4 = 2^2`$.
6. $`3`$. The factor is $`8 = 2^3`$.
7. $`100`$. $`10^2`$
8. $`0.06`$. Ten times smaller, like the step
9. $`4`$. $`10000 = 10^4`$
:::

## Self-check

> [!CHECK]
> - How does Horner's way work?
> - What does "order 2" mean?
> - How do you measure the order of a method?

## Checkpoint

You know where errors come from and how to keep them small. One thing is left: how do you check a result if you don't know the right one? [NM15](/tracks/numerical-methods/nm15-check-what-you-get).
