---
title: "RA52: Level somewhere"
group: "Unit 4: Derivatives and integrals"
summary: If a function starts and ends at the same height, it's level in between.
---
## What you'll learn

- Rolle's theorem and its short proof
- why it needs every one of its conditions
- how to count the zeros of a function

## Up and down again

You throw a ball. It leaves your hand and comes back to the same height. At some moment, it goes neither up nor down.

> [!NOTE]
> **Rolle.** Let $`f`$ be continuous on $`[a, b]`$ and differentiable on $`(a, b)`$, with $`f(a) = f(b)`$. Then there's a $`c`$ in $`(a, b)`$ with $`f'(c) = 0`$.

> **Why?** On the closed interval, $`f`$ has a largest and a smallest value ([RA43](/tracks/real-analysis/ra43-highest-and-lowest)).
>
> - If one of them is reached inside, at $`c`$, then $`f'(c) = 0`$ by Fermat ([RA51](/tracks/real-analysis/ra51-flat-at-the-top)).
> - Otherwise, both are reached only at the ends. But the ends have the same value. So the largest value is the smallest one, $`f`$ is constant, and $`f'(c) = 0`$ at every $`c`$ inside. ∎

```graph
alt: The curve y = x(3 - x)(x + 1)/2 for x from 0 to 3. It starts and ends on the axis. At about x = 1.87, at its highest point of about 3.03, a dashed level line touches it.
title: Same height at both ends, level in between
x: 0..3.4
y: 0..3.6
xstep: 1
ystep: 1
y = x*(3 - x)*(x + 1)/2 for 0..3
dashed line (0, 3.032) (1, 3.032)
point (1.8685, 3.032) "c"
point (0, 0)
point (3, 0)
```

## Every condition counts

| What's missing | Example | Why there's no level place |
|---|---|---|
| a slope at one place | $`\sqrt{x^2}`$ on $`[-1, 1]`$ | the corner at 0 |
| no gap at an end | $`x`$ on $`[0, 1)`$, and 0 at 1 | it jumps down at the last moment |
| the same height | $`x`$ on $`[0, 1]`$ | it only climbs |

But at the **ends**, a slope isn't needed. $`\sqrt{x(1 - x)}`$ is half a circle over $`[0, 1]`$. It's upright at both ends, and that doesn't matter. In the middle, it's level.

## Count zeros

Between two zeros of $`f`$, there's a zero of $`f'`$. Turn it around:

> [!NOTE]
> If $`f'`$ has at most $`n`$ zeros on an interval, then $`f`$ has at most $`n + 1`$ zeros there.

> **Why?** If $`f`$ had $`n + 2`$ zeros, there would be $`n + 1`$ spaces between them. Each has a zero of $`f'`$ inside, and they're all different. That's too many. ∎

**How many zeros does $`x^5 + 3x - 1`$ have?** The derivative $`5x^4 + 3`$ is never 0. So there's at most one zero. And the values at 0 and at 1 are $`-1`$ and 3, so there's at least one ([RA42](/tracks/real-analysis/ra42-nothing-is-skipped)). Together: exactly one. Neither theorem could do it alone.

**Polynomials.** A polynomial of degree 1 has at most one zero. If all polynomials of degree $`n`$ have at most $`n`$ zeros, then one of degree $`n + 1`$ has a derivative of degree $`n`$, so it has at most $`n + 1`$. By induction, a polynomial of degree $`n`$ has at most $`n`$ zeros. In [AB55](/tracks/abstract-algebra/ab55-divide-and-count-the-zeros), you proved this with division, and here it is again, with slopes.

> [!PITFALL]
> Rolle tells you **that** there's a level place, but not where, and not how many. $`\sin(x)`$ on $`[0, 10\pi]`$ has ten.

> [!TIP]
> `rolle(x^3 - 3x, 0, sqrt(3))` ([try it](/math#rolle%28x%5E3%20-%203x%2C%200%2C%20sqrt%283%29%29)) checks the conditions and finds the place.

## Practice

Where between the two ends is the function level?

1. $`x^2 - 6x`$ on $`[0, 6]`$
2. $`x^2 - 6x`$ on $`[1, 5]`$
3. $`x^3 - 12x`$ on $`[0, \sqrt{12}]`$
4. $`\sin(x)`$ on $`[0, \pi]`$
5. $`\sqrt{x(8 - x)}`$ on $`[0, 8]`$

And now:

6. $`f'`$ has 3 zeros. How many zeros can $`f`$ have at most?
7. How many zeros does $`x^3 + x - 5`$ have?
8. $`f`$ has 6 zeros and is differentiable everywhere. How many zeros does $`f'`$ have at least?
9. In exercise 8, how many zeros does $`f''`$ have at least, if $`f'`$ is differentiable, too?

:::solution Answers
1. $`3`$. $`2x - 6 = 0`$
2. $`3`$. Both ends have the height $`-5`$.
3. $`2`$. $`3x^2 = 12`$
4. $`\frac{\pi}{2}`$. $`\cos(x) = 0`$
5. $`4`$. It's the top of a half circle.
6. $`4`$. One more than the derivative.
7. $`1`$. The derivative $`3x^2 + 1`$ is never 0, and the sign changes.
8. $`5`$. One in each space.
9. $`4`$. The same once more.
:::
