---
title: "NM32: Between two measurements"
group: "Unit 3: Curves through points"
summary: A straight line is the simplest guess about what nobody measured.
---
## What you'll learn

- how to guess a value between two points
- how to read the line the other way around
- how this looks as one short formula

## What was it at nine?

At 8 o'clock, the water in a pond had 12 °C. At 11 o'clock, it had 21 °C. Nobody looked in between. What was it at 9?

You can't know. But you can make an honest guess: the water got warmer little by little. From 8 to 11, there are 3 hours, and at 9, one of them is over. That's $`\frac{1}{3}`$ of the time. So take $`\frac{1}{3}`$ of the 9 degrees, too:

```math
12 + \frac{1}{3} \cdot 9 = 15
```

```graph
alt: Two measurements, 12 degrees at 8 o'clock and 21 degrees at 11 o'clock, joined by a line. A slider moves a time from 8 to 11, and the point on the line shows the temperature.
title: What was it in between?
x: 7..12
y: 0..24
xstep: 1
ystep: 3
slider h = 9 (8..11 step 0.1)
segment (8, 12) (11, 21)
point (8, 12)
point (11, 21)
point (h, 12 + 3(h - 8))
dashed line (h, 0) (h, 12 + 3(h - 8))
show "degrees" = 12 + 3(h - 8)
```

A value between known values is called an **interpolated** one. This way of doing it is called **linear interpolation**, because the guess is on a line.

## One formula

Take two points $`(a, u)`$ and $`(b, v)`$. How much of the way from $`a`$ to $`b`$ is behind you when you're at $`x`$?

```math
t = \frac{x - a}{b - a}
```

At the start, $`t`$ is 0, and at the end, it's 1. Now go just as far from $`u`$ to $`v`$:

```math
y = u + t \cdot (v - u)
```

You can also write this as $`y = (1 - t) \cdot u + t \cdot v`$. It's a mix of the two values. The closer you are to a point, the more its value counts. You'll see mixes like this one in the whole unit.

## Tables of long ago

Before there were calculators, people had thick books with tables of roots, sines and logarithms. If a number wasn't in the book, they used the line.

A table says $`\sqrt{20} \approx 4.4721`$ and $`\sqrt{21} \approx 4.5826`$. What's $`\sqrt{20.4}`$? Go 0.4 of the way:

```math
4.4721 + 0.4 \cdot 0.1105 = 4.5163
```

The true value is 4.5166. That's good for a bit of head work. In [NM36](/tracks/numerical-methods/nm36-how-far-off-in-between), you'll find out in advance how good it is.

## The other way around

When did the water have 18 °C? Now you know the value and look for the place. Swap the roles: 18 is 6 degrees above 12, and that's $`\frac{6}{9} = \frac{2}{3}`$ of the way. So it was after $`\frac{2}{3}`$ of 3 hours, at 10 o'clock.

You did the same in [NM18](/tracks/numerical-methods/nm18-aim-with-a-line), when you looked for the place where a line meets the axis.

> [!PITFALL]
> The line only knows its two ends. If the sun came out at 10 and it was cool before, the guess for 9 is wrong, and nothing tells you so.

> [!TIP]
> `between([8, 12], [11, 21], 9)` ([try it](/math#between%28%5B8%2C%2012%5D%2C%20%5B11%2C%2021%5D%2C%209%29)) goes the way step by step.

## Practice

1. A line goes through $`(2, 5)`$ and $`(6, 13)`$. What's its value at 3?
2. And at 5?
3. Through $`(10, 50)`$ and $`(20, 80)`$: what's the value at 14?
4. How much of the way from 10 to 20 is behind you at 14? Write a decimal.
5. Through $`(1, 8)`$ and $`(5, 2)`$: what's the value at 2?
6. A phone has 90% after 1 hour and 60% after 4 hours. After how many hours did it have 70%?
7. What's $`(1 - t) \cdot 4 + t \cdot 10`$ for $`t = \frac{1}{2}`$?
8. You know that $`x^2`$ is 1 at 1 and 9 at 3. The line between these points gives a guess for $`2^2`$. By how much is it off?
9. A line goes through $`(0, 3)`$ and $`(4, 3)`$. What's its value at 1.7?

:::solution Answers
1. $`7`$. That's $`\frac{1}{4}`$ of the way from 5 to 13.
2. $`11`$. $`\frac{3}{4}`$ of the way
3. $`62`$. $`50 + 0.4 \cdot 30`$
4. $`0.4`$. $`\frac{4}{10}`$
5. $`6.5`$. It falls by 6 in 4 steps, so by 1.5 in one.
6. $`3`$. It loses 30 points in 3 hours, so 20 points take 2 hours, and 2 hours after the first is the third.
7. $`7`$. That's the middle between 4 and 10.
8. $`1`$. The line says 5, and $`2^2 = 4`$.
9. $`3`$. The line is flat.
:::

## Self-check

> [!CHECK]
> - What does the line assume about the time between two measurements?
> - What do the two numbers $`t`$ and $`1 - t`$ do in the mix?
> - How do you find the place for a given value?

## Checkpoint

Two points give a line. What do three, four or ten points give? You could solve a linear system, as in [LA44](/tracks/linear-algebra/la44-through-every-point). But there's a way without any system, where everyone gets a turn. [NM33](/tracks/numerical-methods/nm33-everyone-gets-a-turn).
