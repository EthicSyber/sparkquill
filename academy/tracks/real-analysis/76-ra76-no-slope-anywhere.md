---
title: "RA76: No slope anywhere"
group: "Unit 5: Sequences of functions"
summary: Add up endlessly many zigzags, and you get a curve without a gap and without a tangent, at any place. You can build it yourself.
---
## What you'll learn

- how to build a continuous function without a slope anywhere
- a proof that fits on half a page
- why such curves aren't rare at all

## A promise from unit 4

[RA49](/tracks/real-analysis/ra49-smooth-means-no-gaps) said that there are continuous functions that have no slope anywhere. For a long time, nobody believed in them. In 1872, Weierstrass showed one, and others called it a monster. The one in this lesson is simpler. Teiji Takagi found it in 1903.

Start with a zigzag. $`z(x)`$ is the distance from $`x`$ to the nearest whole number. So it climbs from 0 to $`\frac{1}{2}`$, falls back to 0, and so on. Then take copies, each half as wide and half as high as the one before, and add them all up:

```math
T(x) = \sum_{k = 0}^{\infty} \frac{z(2^k x)}{2^k}
```

```graph
alt: Three curves between 0 and 1: one zigzag, the sum of the first two, and the sum of the first seven. The last one looks like a pudding with many small bumps.
title: One zigzag, two, and seven
x: 0..1
y: 0..0.75
xstep: 0.5
ystep: 0.5
y = abs(x - floor(x + 1/2))
y = abs(x - floor(x + 1/2)) + abs(2x - floor(2x + 1/2))/2
y = abs(x - floor(x + 1/2)) + abs(2x - floor(2x + 1/2))/2 + abs(4x - floor(4x + 1/2))/4 + abs(8x - floor(8x + 1/2))/8 + abs(16x - floor(16x + 1/2))/16 + abs(32x - floor(32x + 1/2))/32 + abs(64x - floor(64x + 1/2))/64
```

The curve is called the blancmange curve, after a pudding with this shape.

## No gap

The size of the term number $`k`$ is at most $`\frac{1}{2} \cdot \frac{1}{2^k}`$. These roofs add up to 1. So by the M-test ([RA70](/tracks/real-analysis/ra70-a-roof-of-numbers)), the series converges uniformly. Each zigzag is continuous, so $`T`$ is, too ([RA67](/tracks/real-analysis/ra67-gaps-cant-appear)).

You can even work out values by hand. At $`\frac{1}{4}`$: $`z(\frac{1}{4}) = \frac{1}{4}`$, then $`\frac{1}{2} z(\frac{1}{2}) = \frac{1}{4}`$, and after that, all places are whole numbers, so 0. So $`T(\frac{1}{4}) = \frac{1}{2}`$.

At $`\frac{1}{3}`$, the places $`\frac{1}{3}, \frac{2}{3}, \frac{4}{3}, \dots`$ are always $`\frac{1}{3}`$ away from a whole number. So $`T(\frac{1}{3}) = \frac{1}{3}(1 + \frac{1}{2} + \frac{1}{4} + \dots) = \frac{2}{3}`$. That's the highest point of the curve.

## No slope

First a small helper. The slope is a limit of lines through the point itself. You may also use points on **both sides**:

> [!NOTE]
> If $`f'(x)`$ exists, and $`u_n \le x \le v_n`$ with $`u_n < v_n`$, and both go to $`x`$, then $`\frac{f(v_n) - f(u_n)}{v_n - u_n} \to f'(x)`$.

> **Why?** This quotient is an average of the slopes from $`u_n`$ to $`x`$ and from $`x`$ to $`v_n`$, each one weighted by its width. Both slopes go to $`f'(x)`$, so everything in between does, too. ∎

> [!NOTE]
> $`T`$ has no slope at any place.

> **Why?** Let $`x`$ be any place. For each $`n`$, cut the line into pieces of the width $`\frac{1}{2^n}`$, and let $`[u_n, v_n]`$ be the piece that contains $`x`$, so $`u_n = \frac{j}{2^n}`$ and $`v_n = \frac{j + 1}{2^n}`$. How steep is the line from $`u_n`$ to $`v_n`$? Look at each zigzag by itself.
>
> - For $`k \ge n`$, both $`2^k u_n`$ and $`2^k v_n`$ are whole numbers. So these zigzags are 0 at both ends. They add nothing.
> - For $`k < n`$, the zigzag number $`k`$ is a straight line on this whole piece, because its corners are at multiples of $`\frac{1}{2^{k + 1}}`$. Its slope there is 1 or $`-1`$.
>
> So the slope of the line is a sum of $`n`$ numbers, each of them 1 or $`-1`$. From one $`n`$ to the next, one more of them comes along. (You can always take the next piece inside the last one.) So the slopes are whole numbers, and each one differs from the last by exactly 1. Such a sequence never settles down. By the helper, there's no slope. ∎

```graph
alt: A part of the curve close to 1/3, seven zigzags added up. It still has bumps on its bumps.
title: Ten times as close, and still no straight piece
x: 0.3..0.4
y: 0.62..0.68
xstep: 0.05
ystep: 0.05
y = abs(x - floor(x + 1/2)) + abs(2x - floor(2x + 1/2))/2 + abs(4x - floor(4x + 1/2))/4 + abs(8x - floor(8x + 1/2))/8 + abs(16x - floor(16x + 1/2))/16 + abs(32x - floor(32x + 1/2))/32 + abs(64x - floor(64x + 1/2))/64 + abs(128x - floor(128x + 1/2))/128 + abs(256x - floor(256x + 1/2))/256 + abs(512x - floor(512x + 1/2))/512
```

You can zoom in as much as you like. The next zigzag is already waiting. No tangent fits.

## Monsters are normal

A curve like this isn't an accident. In a sense that can be made exact (with the distance from [RA66](/tracks/real-analysis/ra66-the-largest-distance), and a theorem by Baire), **most** continuous functions have no slope anywhere. The smooth ones are the rare exceptions, like the fractions among the numbers. The path of a grain of dust in water, or the price of a share, looks much more like $`T`$ than like $`x^2`$.

> [!PITFALL]
> The partial sums have slopes nearly everywhere. The limit has none. That's allowed: uniform convergence says nothing about slopes ([RA69](/tracks/real-analysis/ra69-limits-and-slopes)).

> [!TIP]
> `blancmange(1/3)` ([try it](/math#blancmange%281%2F3%29)) gives exact values. `blancmange(1/3, 4)` ([try it](/math#blancmange%281%2F3%2C%204%29)) only adds up the first four zigzags.

## Practice

1. What's $`z(\frac{7}{10})`$?
2. What's $`T(\frac{1}{2})`$?
3. What's $`T(\frac{1}{8})`$?
4. What's $`T(\frac{3}{4})`$?
5. What's $`T(5)`$?

And now:

6. You only add the zigzags $`k = 0`$ to $`k = 3`$. How far off are you at most?
7. What's the slope of the line from $`(0, T(0))`$ to $`(\frac{1}{8}, T(\frac{1}{8}))`$?
8. The slope of the line for $`n = 9`$ is 3. Can it be 3 again for $`n = 10`$?
9. For $`n = 4`$, the slope is a sum of four numbers that are 1 or $`-1`$. Can it be 1?

:::solution Answers
1. $`\frac{3}{10}`$. The nearest whole number is 1.
2. $`\frac{1}{2}`$. Only the first zigzag isn't 0 there.
3. $`\frac{3}{8}`$. $`\frac{1}{8} + \frac{1}{8} + \frac{1}{8}`$
4. $`\frac{1}{2}`$. The same as at $`\frac{1}{4}`$, by symmetry.
5. $`0`$. At whole numbers, all zigzags are 0.
6. $`\frac{1}{16}`$. $`\frac{1}{2}(\frac{1}{16} + \frac{1}{32} + \dots) = \frac{1}{2} \cdot \frac{1}{8}`$
7. $`3`$. All three zigzags climb there.
8. No. It has to be 2 or 4.
9. No. Four odd numbers have an even sum.
:::
