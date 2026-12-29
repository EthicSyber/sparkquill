---
title: "RA46: The way back has no gap"
group: "Unit 3: Continuity"
summary: If a continuous function always climbs, its inverse is continuous, too.
---
## What you'll learn

- when a function has an inverse without gaps
- why roots, logarithms and arcsine are continuous
- the devil's staircase, which climbs only on dust

## Turn it around

$`x^2`$ on $`x \ge 0`$ climbs, and its inverse is $`\sqrt{x}`$. You showed that the root is continuous with a trick. For $`\sqrt[5]{x}`$ or $`\ln(x)`$, you'd need new tricks each time. There's a better way. Call a function **strictly rising** if $`x < y`$ always gives $`f(x) < f(y)`$.

> [!NOTE]
> **When a climb has no gap.** A rising function on an interval is continuous exactly if the set of its values is an interval, too.

> **Why?** If it's continuous, nothing is skipped ([RA42](/tracks/real-analysis/ra42-nothing-is-skipped)), so the values form an interval. Now let $`f`$ have a gap. A rising function can only jump ([RA38](/tracks/real-analysis/ra38-kinds-of-gaps)). So there's an empty space between the left limit and the right limit, and at most one height in it is reached, namely the value at the place itself. So the values don't form an interval. ∎

> [!NOTE]
> **The inverse.** Let $`f`$ be continuous and strictly rising on an interval. Then the inverse $`f^{-1}`$ exists on the interval of all values, and it's strictly rising and **continuous**.

> **Why?** Different places have different values, so there's a way back, and it's strictly rising, too. The values of $`f^{-1}`$ are all the places where $`f`$ was defined, and that's an interval. By the first theorem, $`f^{-1}`$ is continuous. ∎

No $`\varepsilon`$, no $`\delta`$, and it works for all of them at once: $`\sqrt[n]{x}`$ is continuous because $`x^n`$ is. The same goes for $`\arcsin`$ and $`\arctan`$, and for $`\ln`$, as soon as $`e^x`$ is built properly in unit 5. For falling functions, look at $`-f`$.

## Without an interval, it fails

The interval matters. Take $`f(x) = x`$ on $`[0, 1]`$ and $`f(x) = x - 1`$ on $`(2, 3]`$. It's continuous wherever it's defined, and strictly rising, with all values from 0 to 2. The way back jumps at the height 1, from the place 1 to places above 2.

## The devil's staircase

Here's the function that [RA31](/tracks/real-analysis/ra31-dust) promised. It climbs from 0 to 1, it has no gap, and it's flat nearly everywhere.

```graph
alt: The devil's staircase from (0, 0) to (1, 1) after three steps: a long flat part at the height 1/2 from 1/3 to 2/3, flat parts at 1/4 and 3/4, shorter ones at the eighths, with steep pieces between them.
title: The devil's staircase, after three steps
x: 0..1
y: 0..1.1
xstep: 1/3
ystep: 0.25
segment (0, 0) (1/27, 1/8)
segment (1/27, 1/8) (2/27, 1/8)
segment (2/27, 1/8) (1/9, 1/4)
segment (1/9, 1/4) (2/9, 1/4)
segment (2/9, 1/4) (7/27, 3/8)
segment (7/27, 3/8) (8/27, 3/8)
segment (8/27, 3/8) (1/3, 1/2)
segment (1/3, 1/2) (2/3, 1/2)
segment (2/3, 1/2) (19/27, 5/8)
segment (19/27, 5/8) (20/27, 5/8)
segment (20/27, 5/8) (7/9, 3/4)
segment (7/9, 3/4) (8/9, 3/4)
segment (8/9, 3/4) (25/27, 7/8)
segment (25/27, 7/8) (26/27, 7/8)
segment (26/27, 7/8) (1, 1)
```

Take the Cantor set again. In step 1, the middle third is taken out: let the height be $`\frac{1}{2}`$ on all of it. In step 2, two pieces are taken out: the heights are $`\frac{1}{4}`$ and $`\frac{3}{4}`$. Then $`\frac{1}{8}, \frac{3}{8}, \frac{5}{8}, \frac{7}{8}`$, and so on. For a point $`x`$ of the Cantor set, take the supremum of all heights to its left (and 0 at 0).

In digits: write $`x`$ in base three with 0 and 2 only, turn each 2 into a 1, and read the result in base two. For $`\frac{1}{4} = 0.020202\dots`$ in base three, you get $`0.010101\dots`$ in base two, and that's $`\frac{1}{3}`$.

> [!NOTE]
> The staircase is rising and continuous, and it's flat on every piece that was taken out.

> **Why?** It never goes down, by the way it's made. If it jumped somewhere, there'd be an empty space between two heights. But the heights $`\frac{k}{2^n}`$ are all reached, and in every space there's one of them. ∎

The flat pieces have the total length 1. So the staircase climbs a full step from 0 to 1, although it only climbs on a set of length zero. At nearly every place, its slope is 0. Remember it for unit 4: a function can have the slope 0 nearly everywhere, and still not be constant.

> [!PITFALL]
> $`\frac{1}{f(x)}`$ and $`f^{-1}(x)`$ are two different things. The inverse of $`x^3`$ is $`\sqrt[3]{x}`$, not $`\frac{1}{x^3}`$.

> [!TIP]
> `stairs(1/4)` ([try it](/math#stairs%281%2F4%29)) finds the height on the staircase from the digits.

## Practice

Does the theorem give you a continuous inverse?

1. $`x^3`$ on all real numbers
2. $`x^2`$ on $`[-1, 1]`$
3. $`\cos(x)`$ on $`[0, \pi]`$
4. $`x + \sin(x)`$ on all real numbers

How high is the staircase there?

5. $`\frac{1}{2}`$
6. $`\frac{1}{9}`$
7. $`\frac{8}{9}`$
8. $`\frac{3}{4}`$

And now:

9. $`f(x) = x^3 + x`$ is strictly rising, and $`f(2) = 10`$. What's $`f^{-1}(10)`$?

:::solution Answers
1. Yes. It's $`\sqrt[3]{x}`$.
2. No. It falls and then it climbs, so there's no way back.
3. Yes. It falls all the way, and the inverse is $`\arccos`$.
4. Yes. It never goes down, and it's never flat on a whole stretch.
5. $`\frac{1}{2}`$. It's in the first piece that's taken out.
6. $`\frac{1}{4}`$. There, the piece of step 2 begins.
7. $`\frac{3}{4}`$. That's the end of the second piece of step 2.
8. $`\frac{2}{3}`$. In base three, it's $`0.2020\dots`$, and in base two $`0.1010\dots`$
9. $`2`$.
:::
