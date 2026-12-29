---
title: "RA51: Flat at the top"
group: "Unit 4: Derivatives and integrals"
summary: At a highest point inside an interval, the slope is 0, if there's a slope at all.
---
## What you'll learn

- why hills are level at the top
- which three kinds of places can have the largest value
- a proof that the search for extremes finds everything

## Look from both sides

> [!NOTE]
> **Fermat.** Let $`f`$ have its largest value (or its smallest one) on an open interval at $`c`$, and let $`f`$ be differentiable at $`c`$. Then $`f'(c) = 0`$.

> **Why?** Let $`f(c)`$ be the largest value. So $`f(x) - f(c) \le 0`$ for all $`x`$.
>
> - To the right of $`c`$, $`x - c > 0`$. So the quotient $`\frac{f(x) - f(c)}{x - c}`$ is at most 0, and its limit is, too: $`f'(c) \le 0`$.
> - To the left of $`c`$, $`x - c < 0`$. So the quotient is at least 0: $`f'(c) \ge 0`$.
>
> Both sides have the same limit, so it's 0. ∎

It's enough that $`f(c)`$ is the largest value **close to** $`c`$. So every local peak and every local valley with a slope is level.

## Read the small print

Three words in the theorem do real work.

- **Open.** $`f(x) = x`$ on $`[0, 1]`$ has its largest value at 1, and the slope isn't 0 there. At an end, there's only one side to look from.
- **Differentiable.** $`|x|`$ has its smallest value at 0, in a corner.
- **Then.** It's one direction only. $`x^3`$ is level at 0, but there's no peak and no valley.

## So the search is complete

In [CA19](/tracks/calculus/ca19-the-highest-of-all), you found the highest and the lowest point of a continuous function on $`[a, b]`$ with a list of candidates. Now you can prove that the list is enough.

> [!NOTE]
> Let $`f`$ be continuous on $`[a, b]`$. Its largest value is at an end, or at a place with the slope 0, or at a place without a slope.

> **Why?** There is a largest value, by [RA43](/tracks/real-analysis/ra43-highest-and-lowest). Say, it's at $`c`$. If $`c`$ is an end, it's on the list. Otherwise $`c`$ is in the open interval $`(a, b)`$. If there's no slope at $`c`$, it's on the list. If there's one, it's 0 by Fermat, and $`c`$ is on the list again. ∎

So compute the values at all these places, and take the largest one. You need both halves of the proof: without [RA43](/tracks/real-analysis/ra43-highest-and-lowest), you might compare candidates for a peak that doesn't exist.

**An example.** $`f(x) = x^3 - 3x`$ on $`[0, 3]`$. $`f'(x) = 3x^2 - 3`$ is 0 at 1. The values are $`f(0) = 0`$, $`f(1) = -2`$ and $`f(3) = 18`$. So the largest one is 18, at an end, and the smallest one is $`-2`$.

> [!PITFALL]
> On an open interval, or on all real numbers, the comparison proves nothing on its own. $`x^3 - 3x`$ has a peak of 2 at $`-1`$, but it has no largest value.

> [!TIP]
> `extremes(x^3 - 3x, 0, 3)` ([try it](/math#extremes%28x%5E3%20-%203x%2C%200%2C%203%29)) makes the list and compares.

## Practice

What's the largest value on the interval?

1. $`x(4 - x)`$ on $`[0, 4]`$
2. $`x(4 - x)`$ on $`[0, 1]`$
3. $`x^3 - 3x`$ on $`[-2, 1]`$
4. $`5 - |x - 2|`$ on $`[0, 6]`$
5. $`\frac{1}{x}`$ on $`[2, 8]`$

And now:

6. What's the smallest value of $`x^2 + \frac{16}{x}`$ on $`[1, 4]`$?
7. $`f`$ is differentiable everywhere, and $`f(3)`$ is its largest value. What's $`f'(3)`$?
8. At how many places between 0 and $`2\pi`$ is $`\sin(x)`$ level?
9. $`f'(2) = 0`$. Does $`f`$ surely have a peak or a valley at 2?

:::solution Answers
1. $`4`$. At 2, where the slope is 0.
2. $`3`$. At the right end.
3. $`2`$. At $`-1`$. The end $`-2`$ gives $`-2`$.
4. $`5`$. In the corner at 2.
5. $`\frac{1}{2}`$. At the left end.
6. $`12`$. At 2, where $`2x = \frac{16}{x^2}`$.
7. $`0`$. By Fermat's theorem.
8. $`2`$. At the peak and in the valley.
9. No. $`(x - 2)^3`$ is level there, but keeps climbing.
:::
