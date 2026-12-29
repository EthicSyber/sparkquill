---
title: "RA43: Highest and lowest"
group: "Unit 3: Continuity"
summary: On a closed, bounded interval, a continuous function has a largest and a smallest value.
---
## What you'll learn

- why there's always a highest point, and when there isn't
- how compactness does all the work
- the picture of a compact set

## Three ways to have no highest point

In [CA19](/tracks/calculus/ca19-the-highest-of-all), you looked for the largest value on a closed interval. You compared the ends and the places with slope 0. But who says that there **is** a largest value? Look what can go wrong:

- $`\frac{1}{x}`$ on $`(0, 1]`$ passes every number.
- $`x`$ on $`[0, 1)`$ stays below 1, but no value is the largest one.
- $`x`$ on all numbers $`\ge 0`$ never stops.

In the first two, an end point is missing. In the third one, the interval never ends. If the interval is closed and bounded, and there's no gap, nothing can go wrong.

> [!NOTE]
> **Highest and lowest value.** If $`f`$ is continuous on $`[a, b]`$, there are places $`c`$ and $`d`$ in $`[a, b]`$ with $`f(c) \le f(x) \le f(d)`$ for all $`x`$ in $`[a, b]`$.

> **Why?** First step: $`f`$ is bounded above. If it weren't, there'd be an $`x_n`$ with $`f(x_n) > n`$ for each $`n`$. By Bolzano and Weierstrass, a part of this sequence goes to a number $`x`$, and $`x`$ is in $`[a, b]`$ because the interval is closed. As $`f`$ is continuous, the values of this part go to $`f(x)`$. But they pass every number. Contradiction.
>
> Second step: let $`s`$ be the supremum of all values. For each $`n`$, $`s - \frac{1}{n}`$ isn't an upper bound, so there's an $`x_n`$ with $`s - \frac{1}{n} < f(x_n) \le s`$. Again, a part goes to some $`d`$ in $`[a, b]`$, and its values go to $`f(d)`$. By squeezing, they also go to $`s`$. So $`f(d) = s`$: the supremum is reached. For the lowest value, look at $`-f`$. ∎

The proof has a pattern that you'll see again and again: build a sequence that comes closer and closer to what you want, pick a part that settles down, and let continuity finish the job.

## With both theorems together

> [!NOTE]
> If $`f`$ is continuous on $`[a, b]`$, the set of all its values is a closed, bounded interval $`[m, M]`$.

The lowest value $`m`$ and the highest value $`M`$ are reached, and by the last lesson, so is everything in between.

It works for other sets, too. If $`A`$ is compact and $`f`$ is continuous, then the set of all values is compact. The proof is short with sequences: values $`f(x_n)`$ are given, a part of $`x_n`$ goes to an $`x`$ in $`A`$, so the values of this part go to $`f(x)`$.

## An immediate use

**A safe distance.** If $`f`$ is continuous on $`[a, b]`$ and never 0, then it stays away from 0: there's an $`r > 0`$ with $`|f(x)| \ge r`$ everywhere. Take the lowest value of $`|f|`$. It's reached somewhere, so it isn't 0.

On $`(0, 1]`$, that's false: $`f(x) = x`$ is never 0 there, but it comes as close to 0 as you like.

> [!PITFALL]
> The theorem says that there's a highest point. It doesn't tell you where. For that, you need slopes, and they come in unit 4.

> [!TIP]
> `extremes(x^3 - 3x, 0, 2)` ([try it](/math#extremes%28x%5E3%20-%203x%2C%200%2C%202%29)) finds the lowest and the highest value between two ends.

## Practice

Does the theorem promise a largest value?

1. $`\sin(x^2)`$ on $`[0, 10]`$
2. $`\frac{1}{x - 5}`$ on $`[0, 10]`$
3. $`x^2`$ on $`(0, 1)`$
4. $`x^2`$ on all real numbers

And now:

5. What's the largest value of $`x(4 - x)`$ on $`[0, 3]`$?
6. What's the supremum of the values of $`x^2`$ on $`(0, 3)`$?
7. Is that supremum reached?
8. $`f(x) = x^2 - 4x`$ on $`[0, 5]`$ has the values $`[m, M]`$. What's $`M - m`$?
9. $`f(x) = x^2 + \frac{1}{2}`$ on $`[-1, 1]`$ is never 0. What's the largest $`r`$ with $`|f(x)| \ge r`$ everywhere?

:::solution Answers
1. Yes. It's a chain of continuous functions on a closed, bounded interval.
2. No. There's a pole at 5.
3. No. The end points are missing, and there's no largest value.
4. No. The set isn't bounded.
5. $`4`$. It's reached at $`x = 2`$.
6. $`9`$.
7. No. It would need $`x = 3`$.
8. $`9`$. The lowest value is $`-4`$ at 2, and the highest is 5 at 5.
9. $`\frac{1}{2}`$.
:::
