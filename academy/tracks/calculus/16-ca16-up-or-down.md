---
title: "CA16: Up or down"
group: "Unit 2: What derivatives are good for"
summary: The sign of the derivative tells you where a curve climbs and where it falls.
---
## What you'll learn

- how to find out where a function climbs and where it falls
- how to make a table of signs
- why a zero of the derivative isn't always a turn

## The sign is enough

If the slope is above 0, the curve climbs. If it's below 0, the curve falls. So you don't have to draw anything. You only need to know **where the derivative is above 0**.

*Where does $`f(x) = x^3 - 3x`$ climb?* Take the derivative and factor it:

```math
f'(x) = 3x^2 - 3 = 3(x + 1)(x - 1)
```

It's 0 at $`-1`$ and at $`1`$. Between two zeros, the sign can't change ([AT27](/tracks/algebra-2/at27-above-or-below-zero)). So one test number in each piece is enough:

| Piece | Test number | $`f'`$ there | The curve |
|---|---|---|---|
| $`x < -1`$ | $`-2`$ | $`9`$ | climbs |
| $`-1 < x < 1`$ | $`0`$ | $`-3`$ | falls |
| $`x > 1`$ | $`2`$ | $`9`$ | climbs |

```graph
alt: The curve y = x cubed minus 3x, and dashed its derivative 3 x squared minus 3. The derivative is below the axis from -1 to 1, and there the curve falls. Everywhere else the derivative is above the axis and the curve climbs.
title: A curve, and its derivative (dashed)
x: -4..4
y: -5..5
xstep: 1
ystep: 1
y = x^3 - 3x
dashed curve (t, 3t^2 - 3) for t in -1.7..1.7
point (-1, 0)
point (1, 0)
text (2.3, 2.6) "f"
text (0.7, -2.7) "f '"
```

## The recipe

1. Take the derivative and factor it.
2. Find all places where it's 0, **and all places where it has no value**.
3. Test one number in each piece.

The second kind of place is easy to forget. Take $`f(x) = x + \frac{4}{x}`$:

```math
f'(x) = 1 - \frac{4}{x^2} = \frac{(x + 2)(x - 2)}{x^2}
```

The derivative is 0 at $`-2`$ and $`2`$, and at $`0`$ there's no curve at all. That makes four pieces. The curve climbs up to $`-2`$, falls from $`-2`$ to $`0`$, falls again from $`0`$ to $`2`$, and climbs from there on.

## Zero, but no turn

For $`f(x) = x^3`$, the derivative $`3x^2`$ is 0 at 0. But it's above 0 on both sides. The curve rests for a moment and climbs on. So a zero of the derivative is only a **candidate** for a turn. Look at the signs on both sides.

> [!PITFALL]
> Test numbers go into $`f'`$, not into $`f`$. At $`x = 0.5`$, the curve $`y = x^3 - 3x`$ is below the axis **and** falls. At $`x = 1.5`$, it's below the axis and climbs. How high a curve is says nothing about where it's going.

> [!TIP]
> [`climbs(x^3 - 3x)`](/math#climbs%28x%5E3%20-%203x%29) makes the whole table for you.

## Practice

1. Where does $`f(x) = x^2 - 6x + 5`$ climb?
2. Where does $`f(x) = x^3 - 12x`$ fall?
3. The derivative is $`f'(x) = (x - 1)(x + 4)`$. Where does $`f`$ fall?
4. Does $`f(x) = x^3 + x`$ fall anywhere?
5. Where does $`f(x) = e^x - x`$ climb?
6. Does $`f(x) = \dfrac{1}{x}`$ climb anywhere?
7. Where does $`f(x) = x\ln x`$ fall?
8. A ball is $`30t - 5t^2`$ meters high after $`t`$ seconds. For which $`t`$ does it come down?

:::solution Answers
1. $`x > 3`$
2. $`-2 < x < 2`$
3. $`-4 < x < 1`$. A product of two factors is below 0 between its zeros.
4. No. $`f'(x) = 3x^2 + 1`$ is always above 0.
5. $`x > 0`$
6. No. $`f'(x) = -\dfrac{1}{x^2}`$ is always below 0.
7. $`0 < x < \dfrac{1}{e}`$, because $`f'(x) = \ln x + 1`$.
8. $`t > 3`$
:::

## Self-check

> [!CHECK]
> - What does the sign of the derivative tell you?
> - Which places cut the axis into pieces?
> - Why is one test number per piece enough?

## Checkpoint

Where climbing turns into falling, there's a hill: [CA17](/tracks/calculus/ca17-hills-and-valleys).
