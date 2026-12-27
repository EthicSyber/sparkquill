---
title: "CA71: How good is the copy?"
group: "Unit 5: Series"
summary: The next derivative tells you how far off you can be at most.
---
## What you'll learn

- a limit for the error of a Taylor polynomial
- how many terms you need for the digits you want
- how to prove that a series really is its function

## The first term you left out

When you stop a Taylor series, the error looks nearly like the next term. Only nobody knows exactly where between the center and $`x`$ to take the derivative. So take the largest it can be:

**If $`\left|f^{(n+1)}\right|`$ is at most $`M`$ between $`a`$ and $`x`$, then**

```math
\left|f(x) - T_n(x)\right| \le \frac{M \, |x - a|^{n+1}}{(n + 1)!}
```

It's named after Joseph-Louis Lagrange. For $`n = 0`$ it's the mean value theorem ([CA21](/tracks/calculus/ca21-somewhere-in-between)): the value can't change by more than the steepest slope times the distance.

*How good is $`\sin x \approx x - \frac{x^3}{6}`$ at $`x = 0.5`$?* The degree is 3, but there's no $`x^4`$ in the sine, so it's also the copy of degree 4. The fifth derivative is a cosine, and $`M = 1`$:

```math
\text{error} \le \frac{0.5^5}{5!} = \frac{1}{3840} \approx 0.00026
```

## How many terms?

*Find $`e`$ with an error of less than one millionth.* Between 0 and 1, all the derivatives are $`e^x`$, so they're less than 3. The error is at most $`\frac{3}{(n + 1)!}`$. Try some $`n`$:

| n | At most |
|---|---|
| 5 | $`0.0042`$ |
| 7 | $`0.000074`$ |
| 9 | $`0.00000083`$ |

So degree 9 is enough: 10 numbers, and you know $`e \approx 2.718282`$. Every further term adds more than one new digit.

```graph
alt: The error of three copies of the sine, from 0 to 4. Degree 1 leaves zero first, soon after 0.5. Degree 3 follows at about 1.5 and degree 5 at about 2.5.
title: The error stays near 0, and then it takes off
x: -0.4..4.4
y: -0.12..1.15
xstep: 1
ystep: 0.5
curve (t, t - sin(t)) for t in 0..1.95
dashed curve (t, sin(t) - t + t^3/6) for t in 0..2.75
curve (t, t - t^3/6 + t^5/120 - sin(t)) for t in 0..3.65
text (1.32, 0.9) "1"
text (2.3, 0.9) "3"
text (3.24, 0.9) "5"
```

## Two shortcuts

- If the signs of the series take turns and the terms shrink, the error is smaller than the **first term you leave out** ([CA64](/tracks/calculus/ca64-plus-minus-plus)). You don't need an $`M`$.
- If you know how far off you may be, solve for $`x`$. *For which angles is $`\sin x \approx x`$ right to within $`0.001`$?* You need $`\frac{x^3}{6} \le 0.001`$, so $`x \le \sqrt[3]{0.006} \approx 0.18`$. That's about 10 degrees. Formulas for pendulums use this all the time.

## The copy is the original

Now you can prove it for the sine. All its derivatives are waves between $`-1`$ and 1, so $`M = 1`$ for **every** $`n`$ and every $`x`$:

```math
\left|\sin x - T_n(x)\right| \le \frac{|x|^{n+1}}{(n + 1)!} \to 0
```

The factorial wins, and the error vanishes. So the series doesn't only converge. It converges to $`\sin x`$, for every $`x`$.

> [!PITFALL]
> $`M`$ belongs to the **next** derivative, number $`n + 1`$, and to the whole stretch between $`a`$ and $`x`$, not only to the center.

> [!TIP]
> [`taylorerror(sin(x), 0, 4, 0.5)`](/math#taylorerror%28sin%28x%29%2C%200%2C%204%2C%200.5%29) gives the real error of the copy at $`0.5`$, and the limit you just found.

## Practice

Give the best limit you get for the error.

1. $`\sin x \approx x`$ at $`x = 0.1`$. Use degree 2.
2. $`\cos x \approx 1 - \dfrac{x^2}{2}`$ at $`x = 0.2`$. Use degree 3.
3. $`e^x \approx 1 + x + \dfrac{x^2}{2} + \dfrac{x^3}{6}`$ at $`x = 1`$, with $`M = 3`$
4. $`\ln(1 + x) \approx x - \dfrac{x^2}{2}`$ at $`x = 0.1`$. The signs take turns.
5. $`\sqrt{1 + x} \approx 1 + \dfrac{x}{2}`$ at $`x = 0.1`$. The second derivative is at most $`\dfrac{1}{4}`$ in size.
6. $`e^{-x} \approx 1 - x + \dfrac{x^2}{2}`$ at $`x = 0.5`$. The signs take turns.
7. How many terms of $`1 - \dfrac{1}{3!} + \dfrac{1}{5!} - \dfrac{1}{7!} + \dots`$ do you need, so that the error is surely less than one millionth?
8. Which degree is enough to find $`e`$ with an error of at most $`\dfrac{3}{(n + 1)!} < 0.001`$?

:::solution Answers
1. $`\dfrac{1}{6000}`$
2. $`\dfrac{1}{15000}`$
3. $`\dfrac{1}{8}`$
4. $`\dfrac{1}{3000}`$
5. $`\dfrac{1}{800}`$
6. $`\dfrac{1}{48}`$
7. $`5`$ terms, because $`\frac{1}{11!}`$ is less than one millionth, and $`\frac{1}{9!}`$ isn't.
8. $`6`$, because $`\frac{3}{7!} \approx 0.0006`$.
:::

## Self-check

> [!CHECK]
> - What does $`M`$ stand for?
> - When can you do without it?
> - Why does the error of the sine series go to 0 for every $`x`$?

## Checkpoint

You know the great series now. With them, you can build others without a single derivative: [CA72](/tracks/calculus/ca72-new-series-from-old).
