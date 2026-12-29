---
title: "NM39: Don't trust the outside"
group: "Unit 3: Curves through points"
summary: Between the points, a curve is a guess. Beyond them, it's a gamble.
---
## What you'll learn

- what the difference between inside and outside is
- why the error explodes out there
- how to make better forecasts

## Coffee at minus 86 degrees

A cup of coffee cools down. You measure four times:

| Minutes | 0 | 5 | 10 | 15 |
|---|---|---|---|---|
| Degrees | 80 | 68 | 59 | 52 |

The cubic through these points is perfect at all four of them. What does it say after 20 minutes? 46 degrees. That sounds right. And after an hour? **Minus 86 degrees.**

```graph
alt: A cup of coffee cools: 80, 68, 59 and 52 degrees after 0, 5, 10 and 15 minutes. The cubic through the points, dashed, dives below zero after about 40 minutes. The other curve gets flatter and comes close to 20 degrees.
title: Same four points, two stories
x: 0..45
y: -20..90
xstep: 10
ystep: 20
dashed curve (5t, 80 - 12t + 3t*(t - 1)/2 - t*(t - 1)(t - 2)/6) for t in 0..8.9
y = 20 + 60*0.815^(x/5) for x in 0..45
point (0, 80)
point (5, 68)
point (10, 59)
point (15, 52)
```

A value outside of the known places is called an **extrapolated** one. The curve doesn't know anything about coffee. It only knows four points, and beyond them, its highest power takes over. $`x^3`$ always runs off somewhere, up or down.

## Look at the distances

The error formula from [NM36](/tracks/numerical-methods/nm36-how-far-off-in-between) says it with numbers. For the places 0, 1, 2 and 3, the product of the distances is

- $`0.5625`$ at 1.5, in the middle,
- $`6 \cdot 5 \cdot 4 \cdot 3 = 360`$ at 6.

That's 640 times as much. For the sine, the curve through these four points says $`-7.8`$ at 6. The true value is $`-0.28`$, and the sine is never below $`-1`$.

> **Between the points, the known values hold the curve from both sides. Beyond them, nobody holds it.**

## Better forecasts

You can't always stay inside. Everyone who plans for next year has to look outside. Then:

- **Bring in what you know.** Coffee doesn't get colder than the room. If you know that the room has 20 °C, look at how much is left above that: 60, 48, 39 and 32 degrees. Each number is about 0.815 times the one before. So after an hour, it's about 25 °C, and that makes sense. You know such curves from [ST92](/tracks/statistics/st92-when-the-line-is-a-curve).
- **Take a simple curve.** A line or an exponential function doesn't run wild as fast as a high power.
- **Don't go far.** One step beyond the last point is a risk. Ten steps are a fairy tale.
- **Say how unsure you are.** A forecast without a range isn't honest. In [ST94](/tracks/statistics/st94-how-sure-is-the-forecast), you've seen how the range gets wider.

> [!PITFALL]
> A perfect fit inside says nothing about the outside. The cubic hits all four points exactly. The other curve misses them by a little, and still knows far more about the future.

> [!TIP]
> `neville(60, [0, 80], [5, 68], [10, 59], [15, 52])` ([try it](/math#neville%2860%2C%20%5B0%2C%2080%5D%2C%20%5B5%2C%2068%5D%2C%20%5B10%2C%2059%5D%2C%20%5B15%2C%2052%5D%29)) makes ice from coffee. Look at the last note.

## Practice

1. A line goes through $`(0, 10)`$ and $`(1, 12)`$. What does it say at 20?
2. A child is 110 cm tall at 5 and 117 cm at 6. How tall does the line say they are at 25?
3. For the places 0, 1 and 2, how large is the product of the distances at 1.5? Leave the sign out.
4. And at 6?
5. How many times as large is that?
6. You know a curve at 0, 1, 2 and 3. Is 2.9 inside or outside?
7. Take the line through the last two coffee points. What does it say after 20 minutes?
8. And after 60 minutes?
9. $`p(x) = 1 + x(x - 1)(x - 2)`$ is 1 at 0, at 1 and at 2. What is it at 10?

:::solution Answers
1. $`50`$. $`10 + 20 \cdot 2`$
2. $`250`$ cm. $`110 + 20 \cdot 7`$. People stop growing, but the line doesn't know that.
3. $`0.375`$. $`1.5 \cdot 0.5 \cdot 0.5`$
4. $`120`$. $`6 \cdot 5 \cdot 4`$
5. $`320`$. $`\frac{120}{0.375}`$
6. Inside.
7. $`45`$. It falls by 7 in 5 minutes.
8. $`-11`$. $`52 - 9 \cdot 7`$
9. $`721`$. $`1 + 10 \cdot 9 \cdot 8`$
:::

## Self-check

> [!CHECK]
> - What's the difference between interpolation and extrapolation?
> - Why do curves with a high degree run off so fast?
> - What can you bring in to make a forecast better?

## Checkpoint

Long curves with a high degree are touchy: at the edges, and even more beyond them. So let's stop asking one curve to do it all. Many short pieces are easier to control. [NM40](/tracks/numerical-methods/nm40-dot-to-dot).
