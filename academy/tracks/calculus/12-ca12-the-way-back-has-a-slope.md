---
title: "CA12: The way back has a slope"
group: "Unit 1: Derivatives"
summary: Mirror a curve, and its slope turns upside down. That gives you the derivatives of the arc functions.
---
## What you'll learn

- how the slopes of a function and its inverse are connected
- the derivatives of arcsine and arctangent
- why there are no angles in them

## Mirrored slopes

The graph of an inverse function is the mirror image at the line $`y = x`$ ([AT10](/tracks/algebra-2/at10-the-way-back)). In the mirror, "up" and "to the side" change places. So a slope of 3 becomes $`\frac{1}{3}`$.

*Example:* $`x^2`$ has the slope 6 at the point $`(3, 9)`$. So $`\sqrt{x}`$ has the slope $`\frac{1}{6}`$ at the point $`(9, 3)`$. Check: $`\frac{1}{2\sqrt{9}} = \frac{1}{6}`$.

```graph
alt: The curve y = x squared for x above 0 and its mirror image, the square root. A tangent touches the first curve at a movable point and another one touches the second curve at the mirrored point. The two slopes shown below always multiply to 1.
title: A mirror turns a slope upside down
size: equal
x: -1..6
y: -1..6
slider a = 1.5 (0.4..2.3 step 0.1)
y = x^2 for 0..3
y = sqrt(x)
dashed line (0, 0) (1, 1)
line (a, a^2) (a + 1, a^2 + 2a)
line (a^2, a) (a^2 + 2a, a + 1)
point (a, a^2)
point (a^2, a)
show "slope of the square" = 2a
show "slope of the root" = 1/(2a)
```

## The arcsine

Let $`y = \arcsin x`$ ([TR36](/tracks/trigonometry/tr36-the-other-two-keys)). Then $`\sin y = x`$, and $`y`$ hides inside. Take the derivative of both sides:

```math
\cos y \cdot y' = 1
```

So $`y'`$ is $`\frac{1}{\cos y}`$. Now get rid of the angle. In a triangle with the hypotenuse 1 and the opposite side $`x`$, the other leg is $`\sqrt{1 - x^2}`$, and that's the cosine:

```math
\frac{d}{dx} \arcsin x = \frac{1}{\sqrt{1 - x^2}}
```

## The other two

The arccosine falls where the arcsine climbs, so it only has another sign:

```math
\frac{d}{dx} \arccos x = -\frac{1}{\sqrt{1 - x^2}}
```

For $`y = \arctan x`$, start with $`\tan y = x`$. The slope of the tangent is $`\frac{1}{\cos^2 y}`$, and that's the same as $`1 + \tan^2 y`$. So:

```math
\frac{d}{dx} \arctan x = \frac{1}{1 + x^2}
```

> **You put in an arc function with an angle, and out comes plain algebra.** This will be very useful for integrals.

## With an inside

The chain rule works as always:

```math
\frac{d}{dx} \arctan 3x = \frac{3}{1 + 9x^2}
```

> [!PITFALL]
> The square belongs to the whole inside. For $`\arctan 3x`$ it's $`(3x)^2 = 9x^2`$, not $`3x^2`$.

> [!NOTE]
> The arcsine starts at $`x = -1`$ and ends at $`x = 1`$. At both ends the formula has a 0 below, because the curve goes straight up there.

## Practice

Find the derivative in problems 1 to 5.

1. $`5\arctan x`$
2. $`\arcsin 2x`$
3. $`\arctan(x^2)`$
4. $`x\arctan x`$
5. $`\arcsin x + \arccos x`$
6. How steep is $`y = \arctan x`$ at $`x = 0`$?
7. How steep is $`y = \arcsin x`$ at $`x = \dfrac{3}{5}`$?
8. $`f(2) = 7`$ and $`f'(2) = 5`$. What's the slope of the inverse function at 7?

:::solution Answers
1. $`\dfrac{5}{1 + x^2}`$
2. $`\dfrac{2}{\sqrt{1 - 4x^2}}`$
3. $`\dfrac{2x}{1 + x^4}`$
4. $`\arctan x + \dfrac{x}{1 + x^2}`$
5. $`0`$. Their sum is always $`\frac{\pi}{2}`$.
6. $`1`$
7. $`\dfrac{5}{4}`$
8. $`\dfrac{1}{5}`$
:::

## Self-check

> [!CHECK]
> - What does a mirror do to a slope?
> - How do you get rid of the angle y?
> - Which arc function has a root in its derivative, and which one hasn't?

## Checkpoint

What if the letter is below and above at the same time? [CA13](/tracks/calculus/ca13-take-the-logarithm-first).
