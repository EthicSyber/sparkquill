---
title: "ST92: When the line is a curve"
group: "Unit 6: Connections"
summary: Take the logarithm, and the curve becomes a line.
---
## What you'll learn

- how to fit growth by a factor
- how to fit a power of $`x`$
- how to choose the right shape

## Bacteria

Somebody counts bacteria every hour: 100, 210, 390, 820, 1550, 3300. They nearly double each time. That's no line. That's

```math
y = a \cdot b^x
```

There's no simple formula for the best $`a`$ and $`b`$. But you know what logarithms do to a power ([AT43](/tracks/algebra-2/at43-exponents-come-to-the-front)). They bring the exponent down:

```math
\ln y = \ln a + x \cdot \ln b
```

Look closely. $`\ln a`$ is just a number, and $`\ln b`$ is just a number. So $`\ln y`$ lies on a **line**!

```graph
alt: The logarithms of the six counts climb in nearly equal steps, from 4.6 at hour 0 to 8.1 at hour 5, along a line.
title: The logarithms lie on a line
x: -0.6..5.6
y: -0.8..9
fit (0, 4.61) (1, 5.35) (2, 5.97) (3, 6.71) (4, 7.35) (5, 8.1) "r"
scatter (0, 4.61) (1, 5.35) (2, 5.97) (3, 6.71) (4, 7.35) (5, 8.1)
text (0.85, 8.4) "ln of the count"
text (5.1, 0.45) "hours"
```

1. Take the logarithm of each $`y`$: 4.61, 5.35, 5.97, 6.71, 7.35 and 8.1.
2. Find the best line for them: $`\ln y \approx 0.692x + 4.616`$.
3. Undo the logarithm: $`a = e^{4.616} \approx 101`$ and $`b = e^{0.692} \approx 2`$.

```math
\hat{y} = 101 \cdot 2^x
```

They double every hour. After 6 hours, you expect about $`101 \cdot 64 = 6464`$.

> **If something grows by a factor, take the logarithm of y. If it's a power of x, take the logarithm of both. Then use the line you already know.**

## The planets

How long does a planet need for one trip around the sun? The distance is counted in distances from the earth to the sun, and the time in years.

| | Mercury | Venus | Earth | Mars | Jupiter | Saturn | Uranus | Neptune |
|---|---|---|---|---|---|---|---|---|
| Distance | 0.387 | 0.723 | 1 | 1.524 | 5.203 | 9.537 | 19.19 | 30.07 |
| Years | 0.241 | 0.615 | 1 | 1.881 | 11.86 | 29.46 | 84.01 | 164.8 |

Growth by a factor doesn't fit here. Try a **power**, $`y = a \cdot x^b`$. Take the logarithm of both sides:

```math
\ln y = \ln a + b \cdot \ln x
```

Now $`\ln y`$ lies on a line over $`\ln x`$, and its slope is the exponent.

```graph
alt: Eight dots for the planets, with the logarithms of distance and time. They lie exactly on a line with the slope 1.5.
title: All eight on one line
x: -1.7..4.2
y: -2.6..6.2
fit (-0.95, -1.42) (-0.32, -0.49) (0.0, 0.0) (0.42, 0.63) (1.65, 2.47) (2.26, 3.38) (2.95, 4.43) (3.4, 5.1)
scatter (-0.95, -1.42) (-0.32, -0.49) (0.0, 0.0) (0.42, 0.63) (1.65, 2.47) (2.26, 3.38) (2.95, 4.43) (3.4, 5.1)
text (0.75, 5.6) "ln of the years"
text (3.2, 0.5) "ln of the distance"
text (3.35, 4.1) "Neptune"
text (-0.3, -1.6) "Mercury"
```

The best line has the slope 1.4997 and the height 0.0003. So

```math
\hat{y} = x^{1.5}
```

or $`y^2 = x^3`$. Johannes Kepler needed ten years to find this law, without logarithms at first. It was in 1618, just when the first tables of logarithms were going around. You need two minutes.

## Which shape?

| What you know | Try |
|---|---|
| the same **amount** is added with each step | a line |
| it's **multiplied** by the same factor with each step | $`a \cdot b^x`$ |
| twice the $`x`$ always gives the same factor for $`y`$ | $`a \cdot x^b`$ |

And then look at the gaps ([ST88](/tracks/statistics/st88-whats-left-over)). If they still have a pattern, it was the wrong shape.

> [!PITFALL]
> Logarithms only work with numbers above 0. And if $`x`$ is a year such as 2026, count from the first year instead: 0, 1, 2. Otherwise $`a`$ is the value for the year 0, and that's a monster of a number.

> [!TIP]
> `expreg([0, 1, 2, 3, 4, 5], [100, 210, 390, 820, 1550, 3300])` ([try it](/math#expreg%28%5B0%2C%201%2C%202%2C%203%2C%204%2C%205%5D%2C%20%5B100%2C%20210%2C%20390%2C%20820%2C%201550%2C%203300%5D%29)) fits growth by a factor, and `powreg([0.387, 0.723, 1, 1.524, 5.203, 9.537, 19.19, 30.07], [0.241, 0.615, 1, 1.881, 11.86, 29.46, 84.01, 164.8])` ([try it](/math#powreg%28%5B0.387%2C%200.723%2C%201%2C%201.524%2C%205.203%2C%209.537%2C%2019.19%2C%2030.07%5D%2C%20%5B0.241%2C%200.615%2C%201%2C%201.881%2C%2011.86%2C%2029.46%2C%2084.01%2C%20164.8%5D%29)) a power.

## Practice

The curve is $`\hat{y} = 5 \cdot 2^x`$.

1. What does it say for $`x = 4`$?
2. For which $`x`$ does it say 40?

The best line for the logarithms is $`\ln y = 0.5x + 2`$, so $`y = a \cdot b^x`$.

3. What's $`a`$? Round to two decimals.

The best line for both logarithms is $`\ln y = 2 \ln x`$.

4. What's $`y`$ for $`x = 5`$?

Work it out.

5. A planet is 4 times as far from the sun as the earth. How many years does it need for one trip?

Which logarithm do you take, of $`x`$, of $`y`$ or of both?

6. Money that grows by 3% each year
7. The area of a circle, depending on its radius

Think it through.

8. The number of leaves is 3, 6, 12, 24. Is that growth by a factor?
9. One of your $`y`$ is 0. Can you take its logarithm?

:::solution Answers
1. 80
2. 3
3. 7.39
4. 25
5. 8
6. y
7. Both
8. Yes
9. No
:::

## Self-check

> [!CHECK]
> - What does the logarithm do to $`a \cdot b^x`$?
> - What's the slope for a power, if you take both logarithms?
> - How do you decide between a line, growth and a power?

## Checkpoint

You've got your line. But is it real, or just luck with a few dots? [ST93](/tracks/statistics/st93-could-the-line-be-luck).
