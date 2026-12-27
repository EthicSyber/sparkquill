---
title: "CA73: Any power at all"
group: "Unit 5: Series"
summary: Pascal's triangle works for roots and fractions, too. It only never ends.
---
## What you'll learn

- a series for $`(1 + x)^p`$ with any exponent
- how to work out roots by hand
- why physicists write $`1 + px`$ so often

## Beyond Pascal's triangle

For a whole number $`n`$, you know how to expand $`(1 + x)^n`$ ([AT60](/tracks/algebra-2/at60-pascals-triangle)). The numbers in front are

```math
\binom{n}{k} = \frac{n (n - 1) (n - 2) \cdots (n - k + 1)}{k!}
```

Nothing in this formula needs $`n`$ to be a whole number! Around 1665, Newton simply put in $`\frac{1}{2}`$. With $`k = 2`$ he got

```math
\binom{1/2}{2} = \frac{\frac{1}{2} \cdot \left(-\frac{1}{2}\right)}{2} = -\frac{1}{8}
```

And today you can check that he was right: the derivatives of $`(1 + x)^p`$ at 0 are $`p`$, $`p(p - 1)`$, $`p(p - 1)(p - 2)`$, so its Taylor series is exactly this:

**The binomial series, for any $`p`$ and $`-1 < x < 1`$:**

```math
(1 + x)^p = 1 + px + \frac{p(p - 1)}{2!} x^2 + \frac{p(p - 1)(p - 2)}{3!} x^3 + \dots
```

If $`p`$ is a whole number, a factor becomes 0 at some point, and the series ends. That's Pascal's triangle. For any other $`p`$, it goes on forever.

## Roots by hand

With $`p = \frac{1}{2}`$:

```math
\sqrt{1 + x} = 1 + \frac{x}{2} - \frac{x^2}{8} + \frac{x^3}{16} - \dots
```

*What's $`\sqrt{1.1}`$?* Four terms: $`1 + 0.05 - 0.00125 + 0.0000625 = 1.0488125`$. The right value is $`1.0488088`$.

For other roots, take a square out first. $`\sqrt{4 + x} = 2 \sqrt{1 + \frac{x}{4}}`$, so

```math
\sqrt{4 + x} = 2 + \frac{x}{4} - \frac{x^2}{64} + \dots
```

It's the polynomial from [CA69](/tracks/calculus/ca69-copy-a-function), without a single derivative.

```graph
alt: The curve root of 1 plus x from minus 1 on, with its polynomials of degree 1, 2 and 3. Near 0 they all lie on the curve. Past 1 they spread out above and below it.
title: Up to 1, more terms help. Past 1, they don't
x: -1.5..3.4
y: -0.4..2.9
xstep: 1
ystep: 1
y = sqrt(1 + x) for -1..3.4
dashed curve (t, 1 + t/2) for t in -1.5..3.4
dashed curve (t, 1 + t/2 - t^2/8) for t in -1.5..3.4
dashed curve (t, 1 + t/2 - t^2/8 + t^3/16) for t in -1.5..2.7
point (0, 1)
text (3.05, 2.8) "1"
text (3.05, 1.15) "2"
text (2.15, 2.5) "3"
```

## When x is tiny

If $`x`$ is much smaller than 1, two terms are enough: $`(1 + x)^p \approx 1 + px`$. You find this everywhere in physics. Einstein's formula for the energy of something that moves is

```math
E = \frac{mc^2}{\sqrt{1 - \frac{v^2}{c^2}}} = mc^2 \left(1 - \frac{v^2}{c^2}\right)^{-1/2}
```

The speed $`v`$ is usually tiny next to the speed of light $`c`$. With $`p = -\frac{1}{2}`$:

```math
E \approx mc^2 \left(1 + \frac{1}{2} \cdot \frac{v^2}{c^2}\right) = mc^2 + \frac{1}{2} mv^2
```

The first part is the famous energy at rest. The second one is what you learn at school as kinetic energy. The old physics is the start of a series!

> [!PITFALL]
> The 1 has to be there. For $`\sqrt{9 + x}`$, don't use $`p = \frac{1}{2}`$ with $`8 + x`$. Take the 9 out, and you get $`3\sqrt{1 + \frac{x}{9}}`$.

> [!TIP]
> [`taylor(sqrt(1+x), 0, 3)`](/math#taylor%28sqrt%281%2Bx%29%2C%200%2C%203%29) checks your numbers.

## Practice

In problems 1 to 6, find the terms up to the power given.

1. $`\dfrac{1}{\sqrt{1 + x}}`$ up to $`x^2`$
2. $`\sqrt[3]{1 + x}`$ up to $`x^2`$
3. $`\dfrac{1}{(1 + x)^2}`$ up to $`x^3`$
4. $`\sqrt{1 - x^2}`$ up to $`x^4`$
5. $`\sqrt{9 + x}`$ up to $`x^2`$
6. $`\dfrac{1}{\sqrt{1 - x^2}}`$ up to $`x^4`$
7. What's $`\binom{1/2}{3}`$?
8. What do three terms of the series give for $`\sqrt{1.02}`$?
9. For which $`x`$ can you use the series of $`\sqrt{1 + 2x}`$, apart from the ends?

:::solution Answers
1. $`1 - \dfrac{x}{2} + \dfrac{3x^2}{8}`$
2. $`1 + \dfrac{x}{3} - \dfrac{x^2}{9}`$
3. $`1 - 2x + 3x^2 - 4x^3`$
4. $`1 - \dfrac{x^2}{2} - \dfrac{x^4}{8}`$
5. $`3 + \dfrac{x}{6} - \dfrac{x^2}{216}`$
6. $`1 + \dfrac{x^2}{2} + \dfrac{3x^4}{8}`$
7. $`\dfrac{1}{16}`$
8. $`1.00995`$
9. $`-\dfrac{1}{2} < x < \dfrac{1}{2}`$
:::

## Self-check

> [!CHECK]
> - How do you work out $`\binom{p}{k}`$ when $`p`$ is a fraction?
> - When does the binomial series end?
> - What do you do with a number other than 1 under the root?

## Checkpoint

Now put something into $`e^x`$ that nobody would think of: [CA74](/tracks/calculus/ca74-five-numbers-in-one-line).
