---
title: "NM55: Middle or edges?"
group: "Unit 4: Slopes and areas from numbers"
summary: A flat strip at the height of the middle beats a slanted one.
---
## What you'll learn

- how the midpoint rule works
- why it's twice as good as the trapezoids
- how the two rules together catch the true area

## One strip, two ideas

How large is the area below $`\frac{1}{x}`$ from 1 to 2? You know the exact answer: $`\ln 2 \approx 0.693147`$. Let's see how close one single strip comes.

- **Edges:** the heights are 1 and $`\frac{1}{2}`$, and their mean is 0.75. That's the trapezoid.
- **Middle:** the height at 1.5 is $`\frac{2}{3}`$. A flat strip with this height has the area 0.6667.

The trapezoid is off by 0.057, and the strip through the middle by 0.026. One look in the middle is better than two looks at the edges!

```graph
alt: The curve y = 1/x from 1 to 2, drawn larger. A flat strip at the height of the middle, and the tangent at the middle, which cuts off the same area. The slanted line between the ends is above the curve.
title: One strip: middle and edges
x: 0.75..2.25
y: -0.12..1.3
xstep: 0.5
ystep: 0.5
polygon (1, 0) (1, 2/3) (2, 2/3) (2, 0)
y = 1/x for x in 0.85..2.2
dashed segment (1, 1) (2, 1/2)
segment (1, 0.8889) (2, 0.4444)
point (1.5, 2/3)
hollow point (1, 1)
hollow point (2, 0.5)
```

## Why the middle is so good

A flat strip looks crude. But tilt its top around the middle, until it's the tangent. What you add on one side is just what you take away on the other. So the flat strip is **as large as the one below the tangent**. And a tangent stays close to its curve.

The two rules are off on different sides. $`\frac{1}{x}`$ bends up, so the line between the ends is above the curve, and the tangent is below it. The true area is always in between, as long as the curve bends in only one way.

## The size of the errors

With $`n`$ strips of the width $`h`$ from $`a`$ to $`b`$, the errors are about

```math
\frac{(b - a)h^2}{12} f'' \quad \text{for the edges}, \qquad \frac{(b - a)h^2}{24} f'' \quad \text{for the middles}
```

Here, $`f''`$ is a typical second derivative. Both rules have the order 2, but the middle has half the error, with the other sign.

| Strips | Edges | Error | Middles | Error |
|---|---|---|---|---|
| 1 | $`0.75`$ | $`0.0569`$ | $`0.666667`$ | $`0.0265`$ |
| 2 | $`0.708333`$ | $`0.0152`$ | $`0.685714`$ | $`0.0074`$ |
| 4 | $`0.697024`$ | $`0.0039`$ | $`0.691220`$ | $`0.0019`$ |

Look at each line: the second error is about half of the first one. And look down: twice as many strips leave about a quarter.

## Old work isn't lost

Double the number of strips. The new edges are the old edges **plus the old middles**. So the new trapezoids are simply the mean of the two old results:

```math
\frac{0.75 + 0.666667}{2} \approx 0.708333
```

You only have to work out the new places. You'll need this in [NM57](/tracks/numerical-methods/nm57-halve-mix-repeat).

## A rule without ends

The midpoint rule never looks at the ends. That's handy if the function has no value there. For $`\frac{\sin x}{x}`$ from 0 to 1, the trapezoids would divide by zero at the start. The middles don't even notice.

> [!PITFALL]
> If the true curve is a table of measurements, you don't have the middles. Then the trapezoids are all you can do.

> [!TIP]
> `middles(1/x, 1, 2, 4)` ([try it](/math#middles%281%2Fx%2C%201%2C%202%2C%204%29)) adds up the flat strips.

## Practice

The curve is $`y = x^2`$ from 0 to 2.

1. What does the midpoint rule say with 1 strip?
2. And with 2 strips?
3. What do the trapezoids say with 1 strip?
4. And with 2 strips?
5. The true area is $`\frac{8}{3}`$. By how much are the middles with 2 strips off? Write a fraction.
6. By how much are the trapezoids with 2 strips off? Write a fraction.
7. Trapezoids with 10 strips give 5.2, and middles with 10 strips give 4.9. What do trapezoids with 20 strips give?
8. A curve bends down everywhere. Which rule gives too much, the middles or the edges?
9. The midpoint rule is off by 0.09. You take three times as many strips. What's the error now, about?

:::solution Answers
1. $`2`$. $`2 \cdot 1^2`$
2. $`2.5`$. $`0.25 + 2.25`$
3. $`4`$. $`2 \cdot \frac{0 + 4}{2}`$
4. $`3`$. $`\frac{0}{2} + 1 + \frac{4}{2}`$
5. $`\frac{1}{6}`$. $`\frac{8}{3} - \frac{5}{2}`$
6. $`\frac{1}{3}`$. $`3 - \frac{8}{3}`$. That's twice as much.
7. $`5.05`$. The mean of the two
8. The middles. The tangent is above the curve.
9. $`0.01`$. Three times as many strips make the error 9 times smaller.
:::

## Self-check

> [!CHECK]
> - Why does a flat strip have the same area as the one below the tangent?
> - Why is the true area between the two results?
> - How do you get the trapezoids for twice as many strips?

## Checkpoint

One rule is too large by two parts, and the other one is too small by one part. You surely know by now what to do with that. [NM56](/tracks/numerical-methods/nm56-two-parts-and-one-part).
