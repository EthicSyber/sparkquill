---
title: "RA54: What a slope tells"
group: "Unit 4: Derivatives and integrals"
summary: A function with the slope 0 everywhere is constant. That's obvious, and only now it's proven.
---
## What you'll learn

- why "slope 0 everywhere" means "constant"
- why two antiderivatives differ by a constant
- when a positive slope makes a function climb

## It never moves

> [!NOTE]
> If $`f'(x) = 0`$ for all $`x`$ in an interval, then $`f`$ is constant there.

> **Why?** Take any two places $`x`$ and $`y`$ in the interval. By the mean value theorem ([RA53](/tracks/real-analysis/ra53-the-average-is-reached)), $`f(x) - f(y) = f'(c)(x - y) = 0 \cdot (x - y) = 0`$. ∎

Try to prove it without the theorem. "The function doesn't move at any moment, so it doesn't move at all" sounds fine, but it isn't a proof. The devil's staircase from [RA46](/tracks/real-analysis/ra46-the-way-back-has-no-gap) shows the danger: it has the slope 0 at **nearly every** place, and still climbs from 0 to 1. Only "at every single place" is enough.

> [!NOTE]
> If $`f' = g'`$ on an interval, then $`f = g + C`$ with a constant $`C`$.

> **Why?** $`f - g`$ has the slope 0 everywhere. ∎

That's the reason for the $`+ C`$ in [CA30](/tracks/calculus/ca30-the-way-back). When you've found one antiderivative, you've found them all.

**An identity without a trick.** $`f(x) = \sin(x)^2 + \cos(x)^2`$ has the derivative $`2\sin(x)\cos(x) - 2\cos(x)\sin(x) = 0`$. So it's constant. At 0, it's 1. So it's 1 everywhere.

**Only one function is its own slope.** Let $`f' = f`$ and $`f(0) = 1`$. Then $`f(x) \cdot e^{-x}`$ has the derivative $`f'e^{-x} - fe^{-x} = 0`$, so it's constant, and it's 1 at 0. So $`f(x) = e^x`$. No other function does it.

## Up and down

> [!NOTE]
> On an interval:
> - $`f' \ge 0`$ everywhere exactly if $`f`$ is rising: from $`x < y`$ follows $`f(x) \le f(y)`$.
> - If $`f' > 0`$ everywhere, then $`f`$ is strictly rising.

> **Why?** If $`x < y`$, then $`f(y) - f(x) = f'(c)(y - x)`$. With $`f' \ge 0`$, this is at least 0, and with $`f' > 0`$, it's above 0. For the other direction, let $`f`$ be rising. Then all quotients $`\frac{f(x) - f(a)}{x - a}`$ are at least 0, and so is their limit $`f'(a)`$. ∎

The second line has no way back: $`x^3`$ is strictly rising, but has the slope 0 at 0.

**The interval matters.** $`-\frac{1}{x}`$ has the slope $`\frac{1}{x^2} > 0`$ at each place where it has a value. But its value at $`-1`$ is 1, and at 1 it's $`-1`$. It isn't rising on the whole. There's a hole at 0, and the theorem needs an interval.

## One place isn't enough

$`f'(a) > 0`$ at a **single** place $`a`$ says less than you'd think. Just to the right of $`a`$, the values are above $`f(a)`$, and just to the left, they're below. But that doesn't mean that $`f`$ climbs in a strip around $`a`$. For $`\frac{x}{2} + x^2\sin(\frac{1}{x})`$, with the value 0 at 0, the slope at 0 is $`\frac{1}{2}`$. But as close to 0 as you like, there are places with a slope below 0. It climbs through 0 and trembles all the way.

> [!PITFALL]
> "$`f`$ has the slope 0 wherever it has a slope" isn't enough to be constant, not even without gaps. The staircase has no slope at some places of the Cantor set.

> [!TIP]
> `climbs(x^3 - 3x)` ([try it](/math#climbs%28x%5E3%20-%203x%29)) shows where a function climbs.

## Practice

1. $`f' = 0`$ everywhere, and $`f(3) = 8`$. What's $`f(100)`$?
2. $`f'(x) = 2x`$ everywhere, and $`f(0) = 5`$. What's $`f(3)`$?
3. $`f' = g'`$ everywhere, $`f(0) = 7`$ and $`g(0) = 3`$. What's $`f(10) - g(10)`$?
4. $`f' = f`$ and $`f(0) = 6`$. What's $`f(x)`$?
5. $`\arcsin(x) + \arccos(x)`$ has the derivative 0 on $`(-1, 1)`$. What's its value?
6. $`x^3 - 12x`$ falls between $`-2`$ and which number?
7. For which numbers $`k`$ is $`x^3 + kx`$ rising everywhere? Give the smallest one.
8. $`f'(x) \ge 4`$ everywhere, and $`f(2) = 1`$. What's the smallest value that $`f(5)`$ can have?
9. Is $`\tan(x)`$ rising on the whole set where it has values?

:::solution Answers
1. $`8`$. It's constant.
2. $`14`$. $`x^2 + 5`$ is the only one.
3. $`4`$. The difference is constant.
4. $`6e^x`$. By the same proof.
5. $`\frac{\pi}{2}`$. Put in 0.
6. $`2`$. The slope $`3x^2 - 12`$ is below 0 in between.
7. $`0`$. For $`k < 0`$, the slope at 0 is below 0.
8. $`13`$. $`1 + 4 \cdot 3`$
9. No. It climbs on each piece, but $`\tan(\frac{\pi}{4}) = 1`$ and $`\tan(\frac{3\pi}{4}) = -1`$.
:::
