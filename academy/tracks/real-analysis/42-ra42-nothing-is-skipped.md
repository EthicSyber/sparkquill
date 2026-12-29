---
title: "RA42: Nothing is skipped"
group: "Unit 3: Continuity"
summary: A continuous function that starts below a height and ends above it has to reach it.
---
## What you'll learn

- the intermediate value theorem, finally with proof
- how the proof finds the place, digit by digit
- why it's false among the fractions

## Obvious, but not free

In [PC45](/tracks/precalculus/pc45-there-must-be-a-zero), you found zeros with a simple idea: if $`f(a) < 0 < f(b)`$, and there's no gap, then there's a zero in between. It looks so obvious that for centuries nobody saw a reason to prove it. Then look at this:

$`f(x) = x^2 - 2`$, but only the fractions exist. $`f(1) = -1`$ and $`f(2) = 2`$. The function is continuous at every fraction. And it has **no zero**, because $`\sqrt{2}`$ isn't a fraction. The graph slips through the hole. So the theorem can't be true just because of continuity. It needs that the numbers have no holes.

> [!NOTE]
> **Intermediate values.** Let $`f`$ be continuous on $`[a, b]`$, and let $`h`$ be between $`f(a)`$ and $`f(b)`$. Then there's a $`c`$ in $`[a, b]`$ with $`f(c) = h`$.

> **Why?** Let $`f(a) \le h \le f(b)`$. (Otherwise, look at $`-f`$.) Cut the interval in half, and look at the middle $`m`$. If $`f(m) \le h`$, go on with $`[m, b]`$, otherwise with $`[a, m]`$. Repeat. You get nested intervals $`[a_n, b_n]`$ with
>
> ```math
> f(a_n) \le h \le f(b_n)
> ```
>
> and their lengths go to 0. So there's a number $`c`$ in all of them ([RA11](/tracks/real-analysis/ra11-up-but-never-over)), and $`a_n \to c`$ and $`b_n \to c`$. As $`f`$ is continuous at $`c`$, $`f(a_n) \to f(c)`$ and $`f(b_n) \to f(c)`$. Limits keep $`\le`$, so $`f(c) \le h \le f(c)`$. So $`f(c) = h`$. ∎

Both ingredients are there: completeness gives you the $`c`$, and continuity says that $`f(c)`$ is right. And the proof is a recipe. It's the method of halving from [NM17](/tracks/numerical-methods/nm17-cut-it-in-half).

## What you get from it

**Roots exist.** Is there an $`x`$ with $`x^5 = 7`$? $`x^5`$ is continuous, $`1^5 < 7`$ and $`2^5 > 7`$. So yes. In [RA2](/tracks/real-analysis/ra02-no-holes-left), it took a page to show this for $`\sqrt{2}`$.

**Odd polynomials have a zero.** For $`x^3 + \dots`$, far out on the left, the values are negative, and far out on the right, they're positive. So there's a zero in between, whatever the other terms are.

**Intervals stay intervals.** If $`f`$ is continuous on an interval, then the set of all its values is an interval, too: with two heights, everything in between is reached.

**The hike.** You climb a mountain on Saturday, from 8 to 18 o'clock. On Sunday, you go down the same way, also from 8 to 18 o'clock. There's a time at which you're at the same height on both days. Look at the difference of the two heights: it starts below 0 and ends above 0.

## The other direction is false

Does a function that never skips a height have to be continuous? No. $`\sin(\frac{1}{x})`$, with the value 0 at 0, reaches all heights between any two of its values. Still, it has a gap at 0. You'll meet more of these in unit 4: every derivative has this property, even if it isn't continuous.

> [!PITFALL]
> $`f(a)`$ and $`f(b)`$ have the same sign: then the theorem says **nothing**. There can still be zeros, two or ten or none.

> [!TIP]
> `bisect(x^5 - 7, 1, 2, 6)` ([try it](/math#bisect%28x%5E5%20-%207%2C%201%2C%202%2C%206%29)) shows the first intervals from the proof.

## Practice

Does the theorem promise a zero in the interval?

1. $`x^3 - x - 1`$ on $`[1, 2]`$
2. $`\frac{1}{x}`$ on $`[-1, 1]`$
3. $`x^2 - 1`$ on $`[-2, 2]`$
4. $`\cos(x) - x`$ on $`[0, 1]`$

And now:

5. For $`x^3 - x - 1`$, which half of $`[1, 2]`$ comes next in the proof? Give its right end.
6. How long is the interval after 10 cuts, if you start with $`[1, 2]`$?
7. $`f`$ is continuous on $`[0, 5]`$ with $`f(0) = 3`$ and $`f(5) = -4`$. How many whole numbers does it reach at least?
8. $`f`$ is continuous on $`[0, 1]`$, and all its values are fractions. $`f(0) = \frac{1}{2}`$. What's $`f(1)`$?
9. Does every polynomial of degree 4 have a zero?

:::solution Answers
1. Yes. The values at the ends are $`-1`$ and 5.
2. No. The function has a gap at 0.
3. No. Both ends have the value 3. There are zeros anyway.
4. Yes. The values at the ends are 1 and about $`-0.46`$.
5. $`\frac{3}{2}`$. There the value is $`\frac{7}{8}`$, so it's above 0.
6. $`\frac{1}{1024}`$.
7. $`8`$. All from $`-4`$ to 3.
8. $`\frac{1}{2}`$. If it had another value, it would have to reach an irrational number in between.
9. No. $`x^4 + 1`$ has none.
:::
