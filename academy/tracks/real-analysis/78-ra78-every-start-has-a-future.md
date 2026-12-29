---
title: "RA78: Every start has a future"
group: "Unit 5: Sequences of functions"
summary: A differential equation with a start has exactly one solution. The proof builds it, round by round.
---
## What you'll learn

- the contraction theorem, for numbers and for functions
- how to turn a differential equation into an integral
- Picard's rounds, and when they work

## Shrink all distances

In [RA47](/tracks/real-analysis/ra47-a-point-that-stays), a continuous map of $`[a, b]`$ into itself had **at least one** point that stays. If the map also shrinks distances, you get much more.

> [!NOTE]
> **The contraction theorem.** Let $`g`$ send $`[a, b]`$ into itself, and let there be a number $`q < 1`$ with $`|g(u) - g(v)| \le q|u - v|`$ for all $`u`$ and $`v`$. Then exactly one point $`p`$ stays, and from **every** start, the steps $`x_{n + 1} = g(x_n)`$ go to $`p`$.

> **Why?** The distance between two steps in a row shrinks each time: $`|x_{n + 1} - x_n| \le q^n |x_1 - x_0|`$. For $`m > n`$, a geometric series puts a bound on the whole way:
>
> ```math
> |x_m - x_n| \le (q^n + q^{n + 1} + \dots)|x_1 - x_0| = \frac{q^n}{1 - q}|x_1 - x_0|
> ```
>
> That goes to 0, so it's a Cauchy sequence. It has a limit $`p`$. In $`x_{n + 1} = g(x_n)`$, let $`n`$ go to infinity: $`p = g(p)`$. Two such points $`p`$ and $`r`$ would give $`|p - r| = |g(p) - g(r)| \le q|p - r|`$, and that's only possible for $`p = r`$. ∎

$`\cos`$ on $`[0, 1]`$ has slopes with a size of at most $`\sin(1) \approx 0.84`$. So if you press the cosine key again and again, you always arrive at $`0.739\dots`$

Now read the proof again. Which facts about numbers does it use? Only distances, the way around, and that Cauchy sequences have limits. **Continuous functions on an interval have all of that**, with the distance $`\|f - g\|`$: Cauchy's test gives a limit ([RA65](/tracks/real-analysis/ra65-everywhere-at-once)), and the limit is continuous ([RA67](/tracks/real-analysis/ra67-gaps-cant-appear)). So the theorem is also true for maps that turn functions into functions. That was Stefan Banach's idea in 1922.

## An equation becomes a map

You want a function $`y`$ with

```math
y' = F(x, y), \qquad y(x_0) = y_0
```

Integrate both sides from $`x_0`$:

```math
y(x) = y_0 + \int_{x_0}^{x} F(t, y(t))\,dt
```

By the fundamental theorem, a continuous $`y`$ solves one exactly if it solves the other. And the second one says: put $`y`$ into the right side, and $`y`$ comes out. **The solution is a function that stays.** So start with any guess, and put it in again and again.

*For $`y' = y`$ with $`y(0) = 1`$*, start with the constant 1:

```math
1, \qquad 1 + x, \qquad 1 + x + \frac{x^2}{2}, \qquad 1 + x + \frac{x^2}{2} + \frac{x^3}{6}, \qquad \dots
```

The exponential series grows by itself.

```graph
alt: The first rounds for y' = y with the start (0, 1): the level line 1, the line 1 + x, the parabola 1 + x + x^2/2, and the solution e to the x.
title: Each round holds on a bit longer
x: -2..2
y: -1..7
xstep: 1
ystep: 1
y = 1
y = 1 + x
y = 1 + x + x^2/2
y = e^x
point (0, 1)
```

## The theorem

> [!NOTE]
> **Picard and Lindelöf.** Let $`F`$ be continuous, and let there be a number $`L`$ with $`|F(x, u) - F(x, v)| \le L|u - v|`$ for all $`x`$ in an interval around $`x_0`$ and all $`u`$ and $`v`$. Then $`y' = F(x, y)`$ with $`y(x_0) = y_0`$ has exactly one solution on this interval.

> **Why?** Take a width $`h`$ with $`Lh < 1`$, and look at $`[x_0 - h, x_0 + h]`$. For a continuous $`u`$, let $`\Phi(u)`$ be the right side of the integral equation. How far apart are $`\Phi(u)`$ and $`\Phi(v)`$?
>
> ```math
> |\Phi(u)(x) - \Phi(v)(x)| \le \left|\int_{x_0}^{x} L|u(t) - v(t)|\,dt\right| \le Lh \cdot \|u - v\|
> ```
>
> So $`\Phi`$ shrinks distances with $`q = Lh < 1`$. By the contraction theorem, exactly one function stays. Then start again at the end of this piece, and so on. The width $`h`$ is always the same, so you get through the whole interval. ∎

So the future of a system is determined by its start: the swing of a pendulum, the orbit of a planet, the charge in a circuit. (For more than one letter, the proof is the same, with vectors.)

## When it doesn't work

**Without $`L`$, there can be two futures.** $`y' = 3y^{\frac{2}{3}}`$ with $`y(0) = 0`$ has the solution $`y = 0`$. But $`y = x^3`$ is one, too: $`3(x^3)^{\frac{2}{3}} = 3x^2`$. Close to 0, $`y^{\frac{2}{3}}`$ is steeper than any $`L`$.

**Without one $`L`$ for all $`y`$, the future can end.** $`y' = y^2`$ with $`y(0) = 1`$ has the solution $`\frac{1}{1 - x}`$, and it runs to infinity at $`x = 1`$. For larger $`y`$, $`y^2`$ gets steeper and steeper. Close to the start, everything is fine, and that's all you can promise.

> [!PITFALL]
> "$`|g(u) - g(v)| < |u - v|`$" isn't enough for the contraction theorem. You need one number $`q`$ below 1 for all pairs.

> [!TIP]
> `contraction(cos(x), 0, 1, 1/1000)` ([try it](/math#contraction%28cos%28x%29%2C%200%2C%201%2C%201%2F1000%29)) says how many rounds are enough. `picard(x + y, 0, 1, 3)` ([try it](/math#picard%28x%20%2B%20y%2C%200%2C%201%2C%203%29)) does Picard's rounds and shows each integral.

## Practice

What's the smallest $`q`$? Is it a contraction?

1. $`g(x) = \frac{x}{3} + 2`$ on $`[0, 6]`$
2. $`g(x) = \frac{x^2 + 1}{4}`$ on $`[0, 1]`$
3. $`g(x) = 1 - x`$ on $`[0, 1]`$: is it a contraction?

What's the point that stays?

4. $`g(x) = \frac{x}{3} + 2`$
5. $`g(x) = \frac{1}{2}(x + \frac{5}{x})`$, for $`x > 0`$

Do Picard's rounds.

6. $`y' = 2x`$ with $`y(0) = 3`$. What's the first round, at $`x = 2`$?
7. $`y' = y`$ with $`y(0) = 1`$. What's the second round, at $`x = 1`$?
8. $`y' = x + y`$ with $`y(0) = 0`$. What's the second round, at $`x = 1`$?

And now:

9. $`F(x, y) = 5y + x`$. What's the smallest $`L`$?

:::solution Answers
1. $`\frac{1}{3}`$. Yes, it's a contraction: the values are from 2 to 4.
2. $`\frac{1}{2}`$. The slope is $`\frac{x}{2}`$. Yes, the values are from $`\frac{1}{4}`$ to $`\frac{1}{2}`$.
3. No. All distances stay the same, so $`q = 1`$. It jumps back and forth forever, except in the middle.
4. $`3`$. $`\frac{2}{3}x = 2`$
5. $`\sqrt{5}`$. That's how you take roots step by step.
6. $`7`$. $`3 + x^2`$, and that's already the solution.
7. $`\frac{5}{2}`$. $`1 + 1 + \frac{1}{2}`$
8. $`\frac{2}{3}`$. The first round is $`\frac{x^2}{2}`$, and the second one $`\frac{x^2}{2} + \frac{x^3}{6}`$.
9. $`5`$. The $`x`$ cancels.
:::
