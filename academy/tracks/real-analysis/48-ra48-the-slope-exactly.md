---
title: "RA48: The slope, exactly"
group: "Unit 4: Derivatives and integrals"
summary: A derivative is the limit of a quotient, and with the exact definition you can say where there's none.
---
## What you'll learn

- the definition of the derivative, now with all its small print
- slopes from the left and from the right
- corners, tips and upright tangents

## A limit like any other

In calculus, you let a second point come closer and closer until the line through both points becomes the tangent. Now you know what "closer and closer" means.

> [!NOTE]
> Let $`f`$ be defined on an open interval around $`a`$. Its **derivative** at $`a`$ is the limit below, if it exists as a number. Then $`f`$ is called **differentiable** at $`a`$.

```math
f'(a) = \lim_{x \to a} \frac{f(x) - f(a)}{x - a}
```

With $`h = x - a`$, it's the same as $`\lim_{h \to 0} \frac{f(a + h) - f(a)}{h}`$. The place $`a`$ itself is left out, and that's good, because there the quotient is $`\frac{0}{0}`$.

**With epsilon and delta.** Take $`f(x) = x^2`$ at $`a = 3`$. For $`x \ne 3`$, the quotient is $`\frac{x^2 - 9}{x - 3} = x + 3`$. We claim that the limit is 6. The distance is $`|x + 3 - 6| = |x - 3|`$. So $`\delta = \varepsilon`$ works. ∎

At any place $`a`$, the quotient is $`x + a`$, and it goes to $`2a`$.

## Two sides

A limit exists only if both sides agree ([RA32](/tracks/real-analysis/ra32-a-limit-at-a-place)). So look at each side alone, and compare:

| Function at 0 | From the left | From the right | What you see |
|---|---|---|---|
| $`x^2`$ | 0 | 0 | slope 0 |
| $`\sqrt{x^2}`$, the size of $`x`$ | $`-1`$ | 1 | a **corner** |
| $`\sqrt[3]{x}`$ | grows without end | grows without end | an **upright tangent** |
| $`\sqrt[3]{x^2}`$ | down without end | up without end | a **tip** |

For $`\sqrt[3]{x}`$, the quotient at 0 is $`\frac{\sqrt[3]{x}}{x} = \frac{1}{\sqrt[3]{x^2}}`$. It has no bound. There is a tangent, but it's upright, and an upright line has no slope.

```graph
alt: Three curves near the point (0, 0): a corner made of two straight parts, a curve that goes straight up through the point, and a tip that points down.
title: No slope at 0, for three reasons
x: -1.5..1.5
y: -1.3..1.6
xstep: 1
ystep: 1
y = abs(x)
y = cbrt(x)
y = cbrt(x^2)
point (0, 0)
text (1.25, 0.9) "corner"
text (-1.0, -0.72) "upright"
text (-1.1, 1.38) "tip"
```

## Swings

$`f(x) = x\sin(\frac{1}{x})`$, with $`f(0) = 0`$, is continuous at 0 ([RA38](/tracks/real-analysis/ra38-kinds-of-gaps)). The quotient at 0 is

```math
\frac{x\sin(\frac{1}{x})}{x} = \sin(\frac{1}{x})
```

and that swings between $`-1`$ and 1 forever. So there's no slope at 0, not even from one side.

One more factor $`x`$ tames it. For $`g(x) = x^2\sin(\frac{1}{x})`$, with $`g(0) = 0`$, the quotient is $`x\sin(\frac{1}{x})`$. Its size is at most $`|x|`$, so it goes to 0. So $`g'(0) = 0`$, though $`g`$ swings endlessly often close to 0. Keep this function in mind. You'll need it again in [RA62](/tracks/real-analysis/ra62-slopes-that-jump).

> [!PITFALL]
> $`f'(a) = \infty`$ isn't a derivative. The limit has to be a number.

> [!TIP]
> `slopekind(abs(x), 0)` ([try it](/math#slopekind%28abs%28x%29%2C%200%29)) looks at both sides of a place, and says what's there.

## Practice

What's the slope of the line through the points of the graph at $`a`$ and at $`x`$, as a formula in $`x`$? Then: what's the derivative at $`a`$?

1. $`f(x) = 5x - 2`$, $`a = 1`$
2. $`f(x) = x^2`$, $`a = 7`$
3. $`f(x) = x^3`$, $`a = 1`$
4. $`f(x) = \frac{1}{x}`$, $`a = 2`$

And now:

5. $`f(x) = |x - 3|`$. What's the slope at 3 from the left?
6. $`f(x) = 2x + |x|`$. What's the slope at 0 from the right?
7. What's the derivative of $`x \cdot |x|`$ at 0?
8. $`f(x) = x^2`$ and $`a = 3`$. How close to 3 does $`x`$ have to be so that the quotient is less than $`\frac{1}{100}`$ away from 6?
9. Does $`\sqrt{|x|}`$ have a slope at 0?

:::solution Answers
1. $`5`$. The quotient is 5 at every $`x`$.
2. $`14`$. The quotient is $`x + 7`$.
3. $`3`$. The quotient is $`x^2 + x + 1`$.
4. $`-\frac{1}{4}`$. The quotient is $`-\frac{1}{2x}`$.
5. $`-1`$. There, the function is $`3 - x`$.
6. $`3`$. There, it's $`3x`$.
7. $`0`$. The quotient is $`|x|`$.
8. $`\frac{1}{100}`$. The distance is $`|x - 3|`$.
9. No. There's a tip: the quotients grow without end.
:::
