---
title: "CA9: Its own slope"
group: "Unit 1: Derivatives"
summary: One function is as steep as it is high, at every place. Its base is the number e.
---
## What you'll learn

- why the slope of an exponential is proportional to its height
- what makes the number e special
- the derivatives of exponential functions

## The slope of 2 to the x

The power rule doesn't help with $`2^x`$, because the letter is above. So back to the limit, one last time:

```math
\frac{2^{x + h} - 2^x}{h} = 2^x \cdot \frac{2^h - 1}{h}
```

The $`2^x`$ has nothing to do with $`h`$ and stays. What's left is just a number. Let $`h`$ go to 0, for several bases:

| Base | 2 | 2.5 | $`e`$ | 3 | 4 |
|---|---|---|---|---|---|
| $`\frac{a^h - 1}{h}`$ goes to | 0.693 | 0.916 | 1 | 1.099 | 1.386 |

> **An exponential function is steep where it's high. The slope is always the height times a fixed number.**

For the base 2 this number is a bit too small, and for 3 it's a bit too large. In between, there's a base for which it's exactly 1. That's the number $`e \approx 2.71828`$ you know from interest ([AT39](/tracks/algebra-2/at39-interest-and-the-number-e)).

## The nicest derivative

```math
\frac{d}{dx} e^x = e^x
```

The slope of $`e^x`$ is its own height. At the height 1 the slope is 1, and at the height 50 it's 50.

```graph
alt: The curve y = e to the x with a tangent at a movable point. The numbers below show that the height of the point and the slope of the tangent are always equal.
title: As steep as it is high
x: -3..3
y: -1..8
xstep: 1
ystep: 1
slider a = 1 (-2..2 step 0.1)
y = e^x
dashed line (a, exp(a)) (a + 1, 2exp(a))
point (a, exp(a))
show "height" = exp(a)
show "slope" = exp(a)
```

## Other bases, and chains

The numbers in the table are old friends: 0.693 is $`\ln 2`$, and 1.099 is $`\ln 3`$. Here's why. Write $`2^x`$ as $`e^{x\ln 2}`$. The chain rule gives a factor $`\ln 2`$:

```math
\frac{d}{dx} 2^x = 2^x \ln 2 \qquad \frac{d}{dx} a^x = a^x \ln a
```

With something else in the exponent, don't forget the inside:

```math
\frac{d}{dx} e^{3x} = 3e^{3x} \qquad \frac{d}{dx} e^{-x^2} = -2x e^{-x^2} \qquad \frac{d}{dx} (x e^x) = e^x + x e^x
```

## Why nature loves e

Bacteria, money in the bank, a cup of coffee that cools: all of them change in proportion to what's there. That's just what $`e^{kx}`$ does, because its slope is $`k`$ times its height. The last unit is all about this.

> [!PITFALL]
> $`x^5`$ and $`5^x`$ need different rules. Letter below: the power rule, $`5x^4`$. Letter above: $`5^x \ln 5`$. The derivative of $`e^x`$ is never $`x e^{x - 1}`$.

## Practice

Find the derivative in problems 1 to 6.

1. $`7e^x`$
2. $`e^{4x}`$
3. $`3^x`$
4. $`x^2 e^x`$
5. $`e^{x^2 + 1}`$
6. $`\dfrac{e^x}{x}`$
7. How steep is $`y = e^{2x}`$ at $`x = 0`$?
8. A colony of $`500e^{0.2t}`$ bacteria grows. How fast does it grow at $`t = 0`$, in bacteria per hour?

:::solution Answers
1. $`7e^x`$
2. $`4e^{4x}`$
3. $`3^x \ln 3`$
4. $`2x e^x + x^2 e^x`$
5. $`2x e^{x^2 + 1}`$
6. $`\dfrac{x e^x - e^x}{x^2}`$
7. $`2`$
8. $`100`$
:::

## Self-check

> [!CHECK]
> - What makes e different from all other bases?
> - Where does the factor ln 2 come from?
> - How do you tell a power from an exponential?

## Checkpoint

The exponential undoes the logarithm, so the logarithm can't be far: [CA10](/tracks/calculus/ca10-the-slope-of-a-logarithm).
