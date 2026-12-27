---
title: "CA2: Term by term"
group: "Unit 1: Derivatives"
summary: Take a polynomial apart, take the derivative of each piece, and put it back together.
---
## What you'll learn

- what happens to numbers in front and to sums
- how to find the derivative of any polynomial
- where a curve is level

## Three small rules

- **A number in front stays.** Stretch a curve to 5 times its height, and every slope gets 5 times as large.
- **A sum is done term by term.** If one car gains 3 meters per second on the road and somebody inside walks forward at 1, the two speeds add up.
- **A number on its own disappears.** It only moves the curve up or down, and no slope changes.

```math
\frac{d}{dx} (5x^3) = 15x^2 \qquad \frac{d}{dx} (x^2 + x) = 2x + 1 \qquad \frac{d}{dx} (x^2 + 9) = 2x
```

All three come from the rules for limits ([PC41](/tracks/precalculus/pc41-put-the-number-in)).

## Any polynomial

```math
f(x) = 2x^4 - 5x^2 + 3x - 8 \qquad f'(x) = 8x^3 - 10x + 3
```

Term by term: $`2 \cdot 4x^3`$, then $`-5 \cdot 2x`$, then $`3 \cdot 1`$, and the $`-8`$ is gone. The derivative of a polynomial is a polynomial again, and its degree is 1 smaller.

If there are brackets, multiply them out first:

```math
\frac{d}{dx} ((x + 3)(x - 1)) = \frac{d}{dx} (x^2 + 2x - 3) = 2x + 2
```

## Tangents without a limit

*What's the tangent to $`y = x^3 - 2x`$ at $`x = 1`$?* The slope is $`3 \cdot 1^2 - 2 = 1`$, and the point is $`(1, -1)`$. So the tangent is $`y = (x - 1) - 1`$, or $`y = x - 2`$ ([PC50](/tracks/precalculus/pc50-the-line-that-touches)).

## Where is it level?

Hills and valleys have a level tangent. So look for the places with $`f'(x) = 0`$. For $`f(x) = x^3 - 3x`$:

```math
f'(x) = 3x^2 - 3
```

That's 0 for $`x = -1`$ and $`x = 1`$.

```graph
alt: The curve y = x cubed minus 3x with a hill at (-1, 2) and a valley at (1, -2), and a level dashed tangent at each of them.
title: Level at the hill and in the valley
x: -4..4
y: -5..5
xstep: 1
ystep: 1
y = x^3 - 3x
dashed segment (-2.2, 2) (0.2, 2)
dashed segment (-0.2, -2) (2.2, -2)
point (-1, 2)
point (1, -2)
```

Unit 2 does much more with this idea. For now it's enough to find the places.

> [!TIP]
> [`diff(2x^4 - 5x^2 + 3x - 8)`](/math#diff%282x%5E4%20-%205x%5E2%20%2B%203x%20-%208%29) checks your derivative, and [`tangent(x^3 - 2x, 1)`](/math#tangent%28x%5E3%20-%202x%2C%201%29) your tangent.

## Practice

Find the derivative in problems 1 to 4.

1. $`7x^2 - 4x + 9`$
2. $`x^5 - 2x^3 + x`$
3. $`\dfrac{x^4}{2} - 6`$
4. $`(x + 2)(x - 5)`$
5. How steep is $`y = 3x^2 - 5x`$ at $`x = 2`$?
6. What's the tangent to $`y = x^2 - 4x`$ at $`x = 3`$? Answer with an equation.
7. Where is $`y = x^2 - 10x + 7`$ level? Answer with the place.
8. A ball is $`20t - 5t^2`$ meters high after $`t`$ seconds. How fast does it climb after 1 second, in meters per second?

:::solution Answers
1. $`14x - 4`$
2. $`5x^4 - 6x^2 + 1`$
3. $`2x^3`$
4. $`2x - 3`$
5. $`7`$
6. $`y = 2x - 9`$
7. $`5`$
8. $`10`$
:::

## Self-check

> [!CHECK]
> - Why does a number on its own disappear?
> - What happens to a number in front?
> - How do you find the places where a curve is level?

## Checkpoint

The power rule can do more than whole numbers: [CA3](/tracks/calculus/ca03-any-exponent-will-do).
