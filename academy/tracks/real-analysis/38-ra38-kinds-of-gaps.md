---
title: "RA38: Kinds of gaps"
group: "Unit 3: Continuity"
summary: A hole, a jump, a pole or endless swings: how a function can fail to be continuous.
---
## What you'll learn

- the names of the gaps
- why a function that only climbs can only jump
- why it can't jump at too many places

## A short list

$`f`$ isn't continuous at $`a`$. What went wrong? Look at the limits from both sides.

| Kind | What the sides do | Example at 0 |
|---|---|---|
| **hole** | same limit, but no value, or a wrong one | $`\frac{\sin(x)}{x}`$ |
| **jump** | two different limits | $`\frac{\sqrt{x^2}}{x}`$ |
| **pole** | at least one side grows without end | $`\frac{1}{x}`$ |
| **wild** | at least one side has no limit at all | $`\sin(\frac{1}{x})`$ |

(The root of $`x^2`$ is $`|x|`$, so the example for a jump is 1 on the right and $`-1`$ on the left.) Only a hole can be closed with a new value. For the others, no number works, because the sides don't agree on one.

$`x \cdot \sin(\frac{1}{x})`$ swings endlessly often, too. But $`-|x| \le x\sin(\frac{1}{x}) \le |x|`$, and both walls go to 0. So by squeezing ([RA10](/tracks/real-analysis/ra10-caught-in-between)), it's just a hole, and the value 0 closes it.

## If it only climbs

Functions that never go down (or never up) are tame. Let $`f`$ be **rising**: from $`x < y`$ follows $`f(x) \le f(y)`$.

> [!NOTE]
> A rising function has a limit from the left and from the right at each place inside its interval. So the only gaps it can have are jumps.

> **Why?** Look at the place $`a`$. All values to the left of $`a`$ are at most $`f(a)`$. So they have a supremum $`s`$ ([RA2](/tracks/real-analysis/ra02-no-holes-left)). We show that $`s`$ is the limit from the left. Let $`\varepsilon > 0`$. As $`s - \varepsilon`$ isn't an upper bound, there's an $`x_0 < a`$ with $`f(x_0) > s - \varepsilon`$. For all $`x`$ between $`x_0`$ and $`a`$, we get $`s - \varepsilon < f(x_0) \le f(x) \le s`$. On the right, use the infimum. ∎

The left limit is at most $`f(a)`$, and the right one is at least $`f(a)`$. So if they're the same, $`f(a)`$ is in between, and there's no gap at all: a rising function has no holes with wrong values either.

## How many jumps?

> [!NOTE]
> A rising function has at most countably many jumps.

> **Why?** At each jump, there's an empty space between the left limit and the right limit. In this space, there's a fraction ([RA4](/tracks/real-analysis/ra04-fractions-everywhere)). Different jumps have different spaces, and these don't overlap, because the function climbs. So each jump gets its own fraction, and there are only countably many fractions. ∎

Can there really be a jump at every fraction? Yes! Take the list $`r_1, r_2, r_3, \dots`$ of all fractions from [RA29](/tracks/real-analysis/ra29-a-blanket-for-all-fractions), and give number $`k`$ the step $`\frac{1}{2^k}`$. Let $`f(x)`$ be the sum of all steps $`\frac{1}{2^k}`$ with $`r_k \le x`$. The steps have the finite sum 1. The function climbs up to 1 and jumps at every single fraction, and it has no gap at any irrational number.

> [!PITFALL]
> "It isn't continuous" isn't the same as "it jumps". $`\sin(\frac{1}{x})`$ has a gap at 0 for every value you give it there, but it doesn't jump from one height to another.

> [!TIP]
> `kindofgap(abs(x)/x, 0)` ([try it](/math#kindofgap%28abs%28x%29%2Fx%2C%200%29)) names the gap. Try $`\frac{1}{x}`$, $`\frac{\sin(x)}{x}`$ and `floor(x)` at 2.

## Practice

Which kind of gap is it at 0?

1. $`\frac{x^2}{x}`$
2. $`\frac{1}{x^2}`$
3. $`\cos(\frac{1}{x})`$
4. $`x^2\cos(\frac{1}{x})`$
5. $`\frac{x + |x|}{x}`$

And now:

6. How large is the jump in exercise 5?
7. A rising function goes from 0 to 10. How many jumps of the size 1 or more can it have at most?
8. Can a rising function have a pole inside its interval?
9. A function jumps at every irrational number. Can it be rising?

:::solution Answers
1. A hole. The value 0 closes it.
2. A pole.
3. Wild. The values swing between $`-1`$ and 1.
4. A hole. By squeezing, the limit is 0.
5. A jump. On the left it's 0, and on the right 2.
6. $`2`$.
7. $`10`$. All the jumps together can't be larger than the way from 0 to 10.
8. No. All values to the left stay below the value at the place.
9. No. There are too many irrational numbers: they're uncountable.
:::
