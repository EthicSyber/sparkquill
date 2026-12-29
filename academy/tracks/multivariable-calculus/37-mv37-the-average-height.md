---
title: "MV37: The average height"
group: "Unit 3: Double and triple integrals"
summary: Volume divided by area: what a function is worth on average, over a whole region.
---
## What you'll learn

- how to get an area from a double integral
- what the average of a function over a region is
- how to add up densities: people, rain and chances

## Area is a volume, too

Put a roof of the height 1 on a region. Its volume is as large as the area below:

```math
\text{area of } D = \iint_D 1 \, dA
```

That sounds like a silly detour, but in the next lessons, it gives you areas that are hard to get in any other way.

## Level the roof

Imagine that the roof is made of sand. Shake it until it's flat. How high is it now? The volume hasn't changed, so

> **average of $`f`$ over $`D`$ $`= \frac{1}{\text{area of } D} \iint_D f \, dA`$**

It's the same idea as for a curve ([CA41](/tracks/calculus/ca41-level-ground)), only that you divide by an area instead of a width.

## The temperature of a plate

A metal plate covers $`0 \le x \le 2`$, $`0 \le y \le 3`$, and its temperature is $`T = 20 + xy`$ degrees. How warm is it on average?

```math
\int_0^2 \int_0^3 (20 + xy) \, dy \, dx = \int_0^2 \left( 60 + \frac{9x}{2} \right) dx = 120 + 9 = 129
```

The area is 6, so the average is $`\frac{129}{6} = 21.5`$ degrees.

The coldest place has 20 degrees, the warmest one 26. The average has to be in between. Always check that.

## Densities

A **density** says how much there is per square unit. Multiply it with a tiny area, add up, and you have the total:

| Density | Its integral |
|---|---|
| people per km² | people |
| millimeters of rain | the volume of the water |
| kilograms per m² | the mass |
| chance per unit of area | a chance |

The last one is from statistics ([ST38](/tracks/statistics/st38-chances-as-areas)). There, chances are areas under a curve. With two random numbers, they're volumes under a surface, and the whole volume is 1.

Say two friends arrive at random times between 0 and 1 (in hours), independently. Then the density is 1 on the unit square. The chance that the first one comes at least half an hour before the second is the area where $`y \ge x + \frac{1}{2}`$: a triangle with the legs $`\frac{1}{2}`$, so $`\frac{1}{8}`$.

> [!PITFALL]
> The average isn't the value in the middle of the region, and it isn't the mean of the values at the corners. For a plane, all of them agree. For $`x^2`$ on $`0 \le x \le 1`$, $`0 \le y \le 1`$, the middle says $`\frac{1}{4}`$, the corners say $`\frac{1}{2}`$, and the average is $`\frac{1}{3}`$.

> [!TIP]
> `averageover(20 + x*y, (y, 0, 3), (x, 0, 2))` ([try it](/math#averageover%2820%20%2B%20x%2Ay%2C%20%28y%2C%200%2C%203%29%2C%20%28x%2C%200%2C%202%29%29)) divides by the area for you.

## Practice

1. The double integral of $`f`$ over a region is 30, and its area is 12. What's the average?
2. The average height of a roof over a floor of 40 m² is 3 m. How much space is under it?
3. What's the average of $`x + y`$ on the square from $`(0, 0)`$ to $`(4, 4)`$?
4. What's the average of $`xy`$ on the same square?
5. The average of $`x^2 + y^2`$ on the unit square, from $`(0, 0)`$ to $`(1, 1)`$
6. What's the average of $`x`$ on the triangle with the corners $`(0, 0)`$, $`(3, 0)`$ and $`(3, 3)`$?
7. In a town of 2 km by 2 km, there are $`1000(3 - x)`$ people per km² at the distance $`x`$ km from the station street. How many people live there, for $`x`$ and $`y`$ from 0 to 2?
8. Two random numbers from 0 to 1 are independent. What's the chance that their sum is at most 1?
9. A density is $`c \cdot xy`$ on the unit square, and 0 elsewhere. Which $`c`$ makes the whole chance 1?

:::solution Answers
1. $`2.5`$. $`\frac{30}{12}`$
2. $`120`$. Cubic meters: area times average height
3. $`4`$. It's a plane, so the middle, $`(2, 2)`$, is right.
4. $`4`$. $`\frac{8 \cdot 8}{16}`$
5. $`\frac{2}{3}`$. $`\frac{1}{3} + \frac{1}{3}`$, and the area is 1
6. $`2`$. $`\int_0^3 x \cdot x \, dx = 9`$, divided by the area $`\frac{9}{2}`$
7. $`8000`$. $`\int_0^2 \int_0^2 1000(3 - x) \, dy \, dx = 2000 \cdot 4`$
8. $`\frac{1}{2}`$. The triangle below the line $`x + y = 1`$
9. $`4`$. $`\iint xy \, dA = \frac{1}{4}`$
:::

## Self-check

> [!CHECK]
> - Why does the integral of 1 give the area?
> - Which two numbers must the average lie between?
> - What's the integral of a density?

## Checkpoint

The strokes work well for triangles and parabolas. But try a circle, and the limits get full of square roots. There's a better way to look at round things: [MV38](/tracks/multivariable-calculus/mv38-round-regions).
