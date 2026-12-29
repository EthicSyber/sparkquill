---
title: "NM6: Gaps between numbers"
group: "Unit 1: Rounding and errors"
summary: Next to every number in a computer is a hole. How wide is it?
---
## What you'll learn

- how far it is from one number of a computer to the next
- what machine epsilon is
- why $`2^{53} + 1`$ is a problem

## The next one, please

On the number line, there's no "next number" after 1. Between any two numbers, there's always another one. In a computer, there **is** a next one, and between the two is nothing at all.

After 1 comes the number where only the very last of the 52 digits is a 1. That place is worth $`2^{-52}`$:

```math
1 + 2^{-52} \approx 1.00000000000000022
```

> **The gap after 1 is called machine epsilon: $`\varepsilon = 2^{-52} \approx 2.2 \cdot 10^{-16}`$.**

## The gaps grow

Between 1 and 2, all the gaps are $`2^{-52}`$. From 2 to 4, the exponent is larger by one, and so everything is twice as large, also the gap. From 4 to 8, it doubles again. Here it is for the tiny machine from [NM4](/tracks/numerical-methods/nm04-a-machine-with-four-digits), where the last digit after 1 is worth 0.25:

```graph
alt: Steps that go up to the right. From 1 to 2, the gap is 0.25, from 2 to 4 it's 0.5, and from 4 to 8 it's 1.
title: The gap in the tiny machine
x: -0.3..8.6
y: -0.2..1.3
ystep: 0.25
segment (1, 0.25) (2, 0.25)
segment (2, 0.5) (4, 0.5)
segment (4, 1) (8, 1)
point (1, 0.25)
point (2, 0.5)
point (4, 1)
hollow point (2, 0.25)
hollow point (4, 0.5)
hollow point (8, 1)
```

So the absolute gap grows with the numbers. Compared with the number, it always stays about the same:

> **When a computer stores a number, the relative error is at most half an epsilon, about $`1.1 \cdot 10^{-16}`$.**

That's the promise behind everything in this unit. Every number, large or small, is right in about 16 digits.

## Holes among the whole numbers

If the gap keeps doubling, it gets to 1 at some point. That's at $`2^{52}`$, and from $`2^{53}`$ on, it's 2:

```python
>>> 2.0**53
9007199254740992.0
>>> 2.0**53 + 1
9007199254740992.0
```

There's no odd number up there anymore. For a counter, that can be bad: it gets to 9,007,199,254,740,992 and then stands still, no matter how often you add 1.

With 32 bits, it happens much earlier, at $`2^{24}`$, and that's 16,777,216. Old games that kept the position of a player in 32 bits start to stutter if you walk far enough. The world gets coarse.

## How to use a gap

If two results differ by only one or two gaps, they're as equal as a computer can make them. So never ask a computer whether two results are exactly the same. Ask if they're close enough. [NM15](/tracks/numerical-methods/nm15-check-what-you-get) shows how.

> [!PITFALL]
> Machine epsilon isn't the smallest number that a computer has. That's about $`2.2 \cdot 10^{-308}`$ and even less. Epsilon is the smallest step **away from 1**.

> [!TIP]
> `spacing(1000)` ([try it](/math#spacing%281000%29)) finds the gap at any number, also at `spacing(2^53)` ([try it](/math#spacing%282%5E53%29)).

## Practice

1. The gap at 1 is $`\varepsilon`$. How many epsilons is the gap at 5?
2. And at 0.5?
3. In the drawing, what's the gap at 3?
4. In the tiny machine, which number comes after 2.5?
5. The gap at $`2^{53}`$ is 2. What's the gap at $`2^{54}`$?
6. What's $`2^{53} + 2`$ in a computer: exact or rounded?
7. A toy machine keeps 4 significant digits in base 10. Which number comes after 1?
8. For the same machine: which number comes after 5000?
9. A machine keeps 10 digits after the point in base 2. How large is its epsilon, as a fraction?

:::solution Answers
1. $`4`$. 5 lies between 4 and 8, two doublings above 1.
2. $`\frac{1}{2}`$. Below 1, the gaps get smaller.
3. $`0.5`$. 3 lies on the middle step.
4. $`3`$. $`2.5 + 0.5`$
5. $`4`$. One doubling more
6. Exact. All the even numbers are there.
7. $`1.001`$. The last of the four digits goes up by one.
8. $`5001`$. Again the last digit, but now it's worth 1.
9. $`\frac{1}{1024}`$. $`2^{-10}`$
:::

## Self-check

> [!CHECK]
> - What's machine epsilon?
> - Which error stays the same for large and small numbers?
> - Why does a counter get stuck at $`2^{53}`$?

## Checkpoint

Storing one number costs you half a gap at most. But a calculation has many steps, and the computer rounds after each one. [NM7](/tracks/numerical-methods/nm07-round-every-time).
