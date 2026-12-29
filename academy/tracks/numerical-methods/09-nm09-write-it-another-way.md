---
title: "NM9: Write it another way"
group: "Unit 1: Rounding and errors"
summary: The same number, another formula, and all the digits are back.
---
## What you'll learn

- how to get rid of a dangerous minus
- how to solve a quadratic equation without losing digits
- what `expm1` and `log1p` are for

## Same value, better way

$`\sqrt{101} - 10`$ was a problem for the machine with 4 digits. Multiply by a clever 1, as you did with complex numbers in [AT17](/tracks/algebra-2/at17-divide-with-the-conjugate):

```math
\sqrt{101} - 10 = \frac{(\sqrt{101} - 10)(\sqrt{101} + 10)}{\sqrt{101} + 10} = \frac{1}{\sqrt{101} + 10}
```

In algebra, nothing has changed. For the machine, everything has: the minus has become a plus.

```math
10.05 + 10 = 20.05
```

```math
\frac{1}{20.05} = 0.049875... \to 0.04988
```

And that's the true value, rounded to 4 digits. The same machine, the same rounding, but all the digits are right.

> **If a minus is dangerous, look for a formula without it.**

## The quadratic formula

Take $`x^2 - 20x + 1 = 0`$. The formula from [AL61](/tracks/algebra/al61-the-quadratic-formula) gives

```math
x = 10 \pm \sqrt{99}
```

With 4 digits, $`\sqrt{99} \to 9.950`$. The large solution is fine: $`19.95`$. The small one is $`10 - 9.95 = 0.05`$, and the true one is 0.050126. Digits have canceled.

But you know something about the two solutions. Their product is the last number of the equation, divided by the first one: $`x_1 \cdot x_2 = 1`$. So take the good one, and divide:

```math
x_2 = \frac{1}{19.95} = 0.050125... \to 0.05013
```

> **Calculate the solution without cancellation first. Get the other one from the product: $`x_1 \cdot x_2 = \frac{c}{a}`$.**

## A box of tricks

| Dangerous | Better |
|---|---|
| $`\sqrt{x + 1} - \sqrt{x}`$ | $`\frac{1}{\sqrt{x + 1} + \sqrt{x}}`$ |
| $`1 - \cos x`$ | $`2 \sin^2(\frac{x}{2})`$ |
| $`x^2 - y^2`$ | $`(x - y)(x + y)`$ |
| $`\ln(x) - \ln(y)`$ | $`\ln(\frac{x}{y})`$ |
| $`\frac{1}{x} - \frac{1}{x + 1}`$ | $`\frac{1}{x(x + 1)}`$ |

If nothing else helps, use the first terms of the Taylor series. For a small $`x`$, $`e^x - 1`$ is nearly $`x + \frac{x^2}{2}`$, and there's no minus in it.

This one comes up so often that every language has its own function for it: `expm1(x)` is $`e^x - 1`$, and `log1p(x)` is $`\ln(1 + x)`$, both with all their digits even if $`x`$ is tiny.

> [!PITFALL]
> Not every rewriting is an improvement. $`(x - y)(x + y)`$ helps, because now you subtract **before** the rounding of the squares. Someone who multiplies it out "to make it simpler" makes it worse.

> [!TIP]
> Compare `fewdigits(sqrt(101) - 10, 4)` ([try it](/math#fewdigits%28sqrt%28101%29%20-%2010%2C%204%29)) with `fewdigits(1/(sqrt(101) + 10), 4)` ([try it](/math#fewdigits%281%2F%28sqrt%28101%29%20%2B%2010%29%2C%204%29)).

## Practice

1. $`\sqrt{50} - 7 = \frac{1}{a}`$. Write $`a`$ with a root.
2. $`\sqrt{x + 4} - \sqrt{x} = \frac{b}{\sqrt{x + 4} + \sqrt{x}}`$. What's $`b`$?
3. $`x^2 - 50x + 2 = 0`$ has two solutions. What's their product?
4. The large one is about 49.96. What's the small one, rounded to 2 places after the point?
5. Write $`\frac{1}{x} - \frac{1}{x + 1}`$ as one fraction.
6. What's $`\frac{1}{100} - \frac{1}{101}`$, as one fraction?
7. How much is $`1001^2 - 1000^2`$? Don't square anything.
8. For a small $`x`$, $`1 - \cos x`$ is nearly $`\frac{x^2}{2}`$. How much is that for $`x = 0.01`$?
9. Which function gives $`\ln(1 + x)`$ with all digits for a tiny $`x`$: `log1p` or `expm1`?

:::solution Answers
1. $`\sqrt{50} + 7`$. On the top, there's $`50 - 49 = 1`$.
2. $`4`$. $`(x + 4) - x`$
3. $`2`$. The last number, divided by the first one
4. $`0.04`$. $`\frac{2}{49.96} \approx 0.04`$
5. $`\frac{1}{x(x + 1)}`$. On the top, there's $`(x + 1) - x`$.
6. $`\frac{1}{10100}`$. $`100 \cdot 101`$
7. $`2001`$. $`(1001 - 1000)(1001 + 1000)`$
8. $`0.00005`$. $`\frac{0.0001}{2}`$
9. `log1p`. The 1p stands for "1 plus".
:::

## Self-check

> [!CHECK]
> - How does multiplying by a clever 1 help?
> - How do you find the small solution of a quadratic equation?
> - Which form is better, $`x^2 - y^2`$ or $`(x - y)(x + y)`$, and why?

## Checkpoint

One dangerous step can be rewritten. But what about a sum with a million terms, each rounded a little? [NM10](/tracks/numerical-methods/nm10-small-ones-first).
