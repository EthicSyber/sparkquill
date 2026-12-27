---
title: "CA3: Any exponent will do"
group: "Unit 1: Derivatives"
summary: Roots and fractions are powers in disguise, so the same rule works for them.
---
## What you'll learn

- how to use the power rule for roots
- how to use it for fractions with x below
- how to get back from exponents to roots and fractions

## Two old friends

With limits, you found these ([PC51](/tracks/precalculus/pc51-a-slope-for-every-place)):

```math
\frac{d}{dx} \frac{1}{x} = -\frac{1}{x^2} \qquad \frac{d}{dx} \sqrt{x} = \frac{1}{2\sqrt{x}}
```

Write both with exponents ([AL32](/tracks/algebra/al32-zero-and-negative-exponents), [AL36](/tracks/algebra/al36-roots-as-exponents)), and you see the power rule at work:

```math
\frac{d}{dx} x^{-1} = -x^{-2} \qquad \frac{d}{dx} x^{\frac{1}{2}} = \frac{1}{2} x^{-\frac{1}{2}}
```

The exponent comes to the front, and then it gets 1 smaller. From $`-1`$ it goes to $`-2`$, and from $`\frac{1}{2}`$ to $`-\frac{1}{2}`$.

> **The power rule works for every exponent: negative ones, fractions, all of them.**

You'll see a proof in [CA13](/tracks/calculus/ca13-take-the-logarithm-first). Until then, trust the pattern.

## Three steps

1. Write everything with exponents.
2. Use the power rule.
3. Write it with roots and fractions again.

*What's the derivative of $`\frac{4}{x^3}`$?*

```math
\frac{d}{dx} (4x^{-3}) = -12x^{-4} = -\frac{12}{x^4}
```

*And of $`6\sqrt[3]{x}`$?*

```math
\frac{d}{dx} (6x^{\frac{1}{3}}) = 2x^{-\frac{2}{3}}
```

That's 2, divided by the square of the cube root.

## Shorten before you start

Sometimes a fraction falls apart into powers:

```math
\frac{x^3 + 2x}{x^2} = x + \frac{2}{x}
```

So its derivative is $`1 - \frac{2}{x^2}`$. In the same way, $`x\sqrt{x}`$ is $`x^{\frac{3}{2}}`$, and its derivative is $`\frac{3}{2}\sqrt{x}`$.

> [!PITFALL]
> A smaller exponent means further to the left on the number line. $`-3`$ becomes $`-4`$, not $`-2`$.

> [!NOTE]
> The slope of $`\sqrt{x}`$ grows without end as you get close to 0. The curve starts straight up, and at 0 itself it has no slope.

## Practice

Find the derivative in problems 1 to 6.

1. $`\dfrac{1}{x^2}`$
2. $`8\sqrt{x}`$
3. $`\dfrac{5}{x}`$
4. $`x^2 + \dfrac{1}{x}`$
5. $`x^2\sqrt{x}`$
6. $`\dfrac{x^2 + 3}{x}`$
7. How steep is $`y = \sqrt{x}`$ at $`x = 9`$?
8. How steep is $`y = \dfrac{12}{x}`$ at $`x = 2`$?

:::solution Answers
1. $`-\dfrac{2}{x^3}`$
2. $`\dfrac{4}{\sqrt{x}}`$
3. $`-\dfrac{5}{x^2}`$
4. $`2x - \dfrac{1}{x^2}`$
5. $`\dfrac{5x\sqrt{x}}{2}`$
6. $`1 - \dfrac{3}{x^2}`$
7. $`\dfrac{1}{6}`$
8. $`-3`$
:::

## Self-check

> [!CHECK]
> - How do you write a root as a power?
> - What's 1 less than -2?
> - When is it worth shortening a fraction first?

## Checkpoint

Sums are easy. Products have a surprise for you: [CA4](/tracks/calculus/ca04-two-factors).
