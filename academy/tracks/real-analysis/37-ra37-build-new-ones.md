---
title: "RA37: Build new ones"
group: "Unit 3: Continuity"
summary: Sums, products, quotients and chains of continuous functions are continuous, so nearly every formula is.
---
## What you'll learn

- why every formula you know is continuous where it has a value
- what a chain of functions does to $`\varepsilon`$ and $`\delta`$
- why sine and cosine have no gaps

## Bricks and glue

You don't want to find a $`\delta`$ for each formula. So start with two simple bricks: a constant $`c`$, and $`x`$ itself. Both are continuous everywhere. For $`x`$, take $`\delta = \varepsilon`$.

> [!NOTE]
> **The rules.** If $`f`$ and $`g`$ are continuous at $`a`$, so are $`f + g`$, $`f - g`$ and $`f \cdot g`$. If $`g(a) \ne 0`$, then $`\frac{f}{g}`$ is, too.

> **Why?** Take any sequence $`x_n \to a`$. Then $`f(x_n) \to f(a)`$ and $`g(x_n) \to g(a)`$. By the rules from [RA9](/tracks/real-analysis/ra09-plus-times-and-over), $`f(x_n) + g(x_n) \to f(a) + g(a)`$, and in the same way for the others. For the quotient, $`g`$ isn't 0 near $`a`$, because it keeps its sign ([RA35](/tracks/real-analysis/ra35-no-gap-here)). Sequences decide, so we're done. ∎

So $`x \cdot x = x^2`$ is continuous, and $`x^3`$, and $`5x^3 - 2x + 1`$. **All polynomials** are continuous everywhere, and **all fractions of polynomials** wherever the bottom isn't 0. That's thousands of proofs with $`\delta`$ that you'll never have to write.

## One after the other

> [!NOTE]
> **Chains.** If $`g`$ is continuous at $`a`$, and $`f`$ is continuous at $`g(a)`$, then $`f(g(x))`$ is continuous at $`a`$.

> **Why?** Somebody names an $`\varepsilon`$. As $`f`$ is continuous at $`g(a)`$, there's an $`\eta > 0`$ so that $`|f(y) - f(g(a))| < \varepsilon`$ whenever $`|y - g(a)| < \eta`$. Now use $`\eta`$ as the epsilon for $`g`$: there's a $`\delta`$ with $`|g(x) - g(a)| < \eta`$ whenever $`|x - a| < \delta`$. Put $`y = g(x)`$. ∎

The band for $`f`$ becomes a strip, and that strip is the band for $`g`$. It's a relay race. So $`\sqrt{x^2 + 1}`$ is continuous everywhere, and so is $`|x^3 - x|`$.

Is $`|x|`$ itself continuous? By the other half of the detour, $`||x| - |a|| \le |x - a|`$, so $`\delta = \varepsilon`$ works.

## Sine and cosine

On the unit circle, an arc is at least as long as the straight line between its ends. So for all $`x`$ and $`a`$:

```math
|\sin(x) - \sin(a)| \le |x - a|, \qquad |\cos(x) - \cos(a)| \le |x - a|
```

Again, $`\delta = \varepsilon`$ works, at every place. (Later, in unit 5, sine and cosine get a definition without a circle.)

## The larger one of two

> [!NOTE]
> If $`f`$ and $`g`$ are continuous, then so is $`m(x) = \max(f(x), g(x))`$, the larger one of the two values.

> **Why?** $`\max(u, v) = \frac{u + v + |u - v|}{2}`$. If $`u`$ is larger, this is $`\frac{u + v + u - v}{2} = u`$, and in the same way for $`v`$. The right side is made of sums, differences and a chain with $`|x|`$. ∎

> [!PITFALL]
> The rules only go one way. $`f + g`$ can be continuous though neither $`f`$ nor $`g`$ is: take a function with a jump, and add its opposite. The sum is 0 everywhere.

> [!TIP]
> `delta(sin(x), 0, 1/2)` ([try it](/math#delta%28sin%28x%29%2C%200%2C%201%2F2%29)) finds the largest $`\delta`$ for the sine at 0. It's a bit more than $`\varepsilon`$, just as the arc is a bit longer than the line.

## Practice

Is it continuous everywhere?

1. $`x^5 - 3x + 2`$
2. $`\frac{1}{x^2 + 1}`$
3. $`\frac{1}{x^2 - 1}`$, with the value 0 at $`1`$ and at $`-1`$
4. $`\sin(x^2)`$
5. $`|x| \cdot \cos(x)`$

And now:

6. For which $`x`$ does $`\frac{x + 1}{x^2 - 9}`$ have no value? Give the positive one.
7. $`f(x) = 2x`$ and $`g(x) = 3x`$. You want $`f(g(x))`$ within $`\varepsilon = \frac{1}{10}`$. How close does $`g(x)`$ have to be?
8. In exercise 7, how close does $`x`$ have to be?
9. What's $`\frac{u + v + |u - v|}{2}`$ for $`u = 3`$ and $`v = 8`$?

:::solution Answers
1. Yes. It's a polynomial.
2. Yes. The bottom is never 0.
3. No. It passes every number near 1, so no value closes that gap.
4. Yes. It's a chain.
5. Yes. It's a product.
6. $`3`$.
7. $`\frac{1}{20}`$.
8. $`\frac{1}{60}`$. The band for $`f`$ is passed on to $`g`$.
9. $`8`$.
:::
