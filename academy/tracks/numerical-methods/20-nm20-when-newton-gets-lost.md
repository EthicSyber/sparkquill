---
title: "NM20: When Newton gets lost"
group: "Unit 2: Solving equations step by step"
summary: Four ways to fail, and a leash that prevents them all.
---
## What you'll learn

- how Newton's method can fail
- why a double zero makes it slow
- how to make it fast and safe

## Too far to the side

$`f(x) = \arctan x`$ has only one zero, at 0. There's no simpler place to look for. The derivative is $`\frac{1}{1 + x^2}`$, so the step is

```math
x_{\text{next}} = x - (1 + x^2) \cdot \arctan x
```

Move the start and watch where the tangent goes:

```graph
alt: The curve y = arc tangent of x with a tangent at a point that a slider moves from 0.2 to 2. The tangent meets the axis on the other side. For a point below 1.39 it lands closer to 0, and for a point above it lands farther away.
title: Move the start and watch the next guess
x: -6..3
y: -2..2
xstep: 1
ystep: 1
slider a = 1.2 (0.2..2 step 0.1)
y = atan(x)
dashed line (a, atan(a)) (a + 1, atan(a) + 1/(1 + a^2))
point (a, atan(a))
point (a - atan(a)*(1 + a^2), 0)
show "guess" = a
show "next guess" = a - atan(a)*(1 + a^2)
```

From 1.3, you go to $`-1.162`$, then to 0.859, $`-0.374`$ and 0.034. You're there. From 1.5, you go to $`-1.694`$, then to 2.321, $`-5.114`$ and 32.3. Each step is worse than the one before. The curve is flat out there, and a flat tangent throws you far away.

The border is near 1.39. Nobody tells you that in advance.

## Three more ways to fail

- **A level tangent.** For $`x^2 - 2`$ and the start 0, you'd have to divide by 0.
- **Round in circles.** For $`x^3 - 2x + 2`$, 0 leads to 1, and 1 leads back to 0.
- **Out of bounds.** For $`\ln x`$ and the start 3, the next guess is $`3 - 3 \ln 3 \approx -0.296`$. There, the logarithm has no value, and the program stops.

## Slow at a double zero

$`f(x) = x^2`$ has a zero at 0, but the curve only touches the axis. The step is

```math
x - \frac{x^2}{2x} = \frac{x}{2}
```

From 1, you go to 0.5, 0.25, 0.125 and so on. The error is only cut in half, just like with bisection. The doubling of the digits is gone.

> **At a zero where the curve only touches the axis, Newton's method is slow.**

If you know that it's a double zero, go twice as far: $`x - 2 \cdot \frac{f(x)}{f'(x)}`$. Then it's fast again.

## A leash for Newton

Bisection is safe and slow. Newton's method is fast and wild. Why not use both?

1. Start with a bracket.
2. Take a Newton step. If it stays inside the bracket, go there.
3. If it leads out, or if the steps hardly get shorter, cut the bracket in half instead.
4. After each step, keep the part where the sign changes.

At first, when you're far away, the method may cut a few times. As soon as you're close, the tangents take over, and the digits double.

For $`\arctan x`$ with the bracket from $`-3`$ to 5, this starts in the middle, at 1, and it's there after five steps. No start can throw it off.

> [!PITFALL]
> If a program prints a number, that doesn't mean the method has worked. Put the result back into the equation. For a circle like 0, 1, 0, 1, you'd see at once that $`f(1) = 1`$.

> [!TIP]
> `safenewton(x^3 - 2x + 2, -3, 0)` ([try it](/math#safenewton%28x%5E3%20-%202x%20%2B%202%2C%20-3%2C%200%29)) shows for each step whether the tangent was good enough. Compare it with `newton(x^3 - 2x + 2, 0)` ([try it](/math#newton%28x%5E3%20-%202x%20%2B%202%2C%200%29)).

## Practice

1. $`f(x) = x^2 - 6x + 5`$. At which start is the tangent level?
2. $`f(x) = x^3 - 2x + 2`$. Start at 1. What's the next guess?
3. $`f(x) = \ln x`$. Start at 1. What's the next guess?
4. $`f(x) = \ln x`$. Start at $`e`$. What's the next guess?
5. $`f(x) = (x - 3)^2`$. Start at 5. What's the next guess?
6. Same function and start, but go twice as far. Where do you land?
7. The bracket goes from 1 to 2, and Newton's step from 1.5 leads to 2.4. Where do you go instead, if you cut the bracket from 1 to 1.5 in half?
8. At a double zero, how many steps cut the error to a thousandth or less?
9. Newton's method gives 0, 1, 0, 1. Is one of these numbers a zero of $`x^3 - 2x + 2`$?

:::solution Answers
1. $`3`$. $`f'(x) = 2x - 6`$
2. $`0`$. $`f(1) = 1`$ and $`f'(1) = 1`$, so $`1 - 1 = 0`$
3. $`1`$. $`\ln 1 = 0`$, so you're there already.
4. $`0`$. $`e - 1 \cdot e = 0`$, and there, the logarithm has no value.
5. $`4`$. $`5 - \frac{4}{4}`$, half of the way
6. $`3`$. $`5 - 2 \cdot \frac{4}{4}`$, and that's the zero.
7. $`1.25`$. $`\frac{1 + 1.5}{2}`$
8. $`10`$. $`2^{10} = 1024`$
9. No. The values there are 2 and 1.
:::

## Self-check

> [!CHECK]
> - Which four things can go wrong with Newton's method?
> - What's special about a double zero?
> - How does a bracket make it safe?

## Checkpoint

Now it's fast and safe. There's one more wish: Newton's method needs a derivative, and sometimes you don't have one. [NM21](/tracks/numerical-methods/nm21-two-points-no-slope).
