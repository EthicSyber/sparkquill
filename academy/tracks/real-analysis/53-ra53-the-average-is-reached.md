---
title: "RA53: The average is reached"
group: "Unit 4: Derivatives and integrals"
summary: Somewhere, the slope is exactly the average slope. Nearly all of calculus hangs on this.
---
## What you'll learn

- the mean value theorem, by tilting Rolle's
- how to turn a bound for the slope into a bound for the change
- two inequalities that come for free

## Tilt it

In [CA21](/tracks/calculus/ca21-somewhere-in-between), you met the theorem and used it. Now comes the proof, and it's short, because the work is already done.

> [!NOTE]
> **The mean value theorem.** Let $`f`$ be continuous on $`[a, b]`$ and differentiable on $`(a, b)`$. Then there's a $`c`$ in $`(a, b)`$ with $`f'(c) = \frac{f(b) - f(a)}{b - a}`$.

> **Why?** Let $`m = \frac{f(b) - f(a)}{b - a}`$ be the average slope. Look at $`g(x) = f(x) - m \cdot (x - a)`$. It's continuous and differentiable where $`f`$ is. And both ends have the same height: $`g(a) = f(a)`$, and
>
> ```math
> g(b) = f(b) - m(b - a) = f(b) - (f(b) - f(a)) = f(a)
> ```
>
> By Rolle ([RA52](/tracks/real-analysis/ra52-level-somewhere)), there's a $`c`$ with $`g'(c) = 0`$. That says $`f'(c) - m = 0`$. ∎

Take the slanted line away, and the picture is Rolle's picture. Put it back, and the level tangent becomes a tangent that's parallel to the line.

Usually you write it as

```math
f(b) - f(a) = f'(c) \cdot (b - a)
```

**The change is a slope times the distance.** You don't know $`c`$. But often you know something about **all** slopes, and that's enough.

## From slopes to changes

> [!NOTE]
> If $`|f'(x)| \le L`$ on an interval, then $`|f(x) - f(y)| \le L|x - y|`$ for all $`x`$ and $`y`$ in it.

> **Why?** $`|f(x) - f(y)| = |f'(c)| \cdot |x - y| \le L|x - y|`$. ∎

That's the loan from [RA45](/tracks/real-analysis/ra45-a-limit-on-steepness), paid back: a bound for the slope makes a Lipschitz function.

**Sine.** The slope of $`\sin(x)`$ is $`\cos(x)`$, and its size is at most 1. So $`|\sin(x) - \sin(y)| \le |x - y|`$.

**A root without a calculator.** How large is $`\sqrt{101}`$? For $`\sqrt{x}`$ from 100 to 101, $`\sqrt{101} - 10 = \frac{1}{2\sqrt{c}}`$ with $`c`$ between 100 and 101. So it's below $`\frac{1}{20}`$. And $`\sqrt{c} < 10.05`$, so it's above $`\frac{1}{20.1}`$. Together: $`10.0497 < \sqrt{101} < 10.05`$.

**The logarithm.** For $`x > 0`$, the change of $`\ln`$ from 1 to $`1 + x`$ is $`\frac{x}{c}`$ with $`1 < c < 1 + x`$. So

```math
\frac{x}{1 + x} < \ln(1 + x) < x
```

> [!PITFALL]
> For a corner, it fails. $`|x|`$ from $`-1`$ to 1 has the average slope 0, but only the slopes $`-1`$ and 1.

> [!TIP]
> `meanvalue(x^2, 1, 5)` ([try it](/math#meanvalue%28x%5E2%2C%201%2C%205%29)) finds the places with the average slope.

## Practice

Where between the ends is the slope as large as on average?

1. $`x^2`$ on $`[2, 8]`$
2. $`x^3`$ on $`[0, 3]`$
3. $`\frac{1}{x}`$ on $`[1, 9]`$
4. $`\sqrt{x}`$ on $`[0, 16]`$

And now:

5. $`f(0) = 5`$, and $`f'(x) \le 3`$ everywhere. What's the largest value that $`f(4)`$ can have?
6. $`f(1) = 10`$, and $`-2 \le f'(x) \le 7`$ everywhere. What's the smallest value that $`f(6)`$ can have?
7. By the mean value theorem, $`\sqrt{26} - 5`$ is below which fraction $`\frac{1}{n}`$? Use the slope at 25.
8. A car passes two cameras that are 12 km apart. It takes 6 minutes. What's the average speed in km per hour?
9. The limit was 100. Can the police be sure that the car was too fast at some moment?

:::solution Answers
1. $`5`$. For $`x^2`$, it's always the middle.
2. $`\sqrt{3}`$. The average slope is 9.
3. $`3`$. The average slope is $`-\frac{1}{9}`$.
4. $`4`$. The average slope is $`\frac{1}{4}`$.
5. $`17`$. $`5 + 3 \cdot 4`$
6. $`0`$. $`10 - 2 \cdot 5`$
7. $`\frac{1}{10}`$. The slope of the root at 25 is $`\frac{1}{10}`$, and it's smaller after that.
8. $`120`$. $`\frac{12}{0.1}`$
9. Yes. At some moment, the speed was exactly 120.
:::
