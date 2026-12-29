---
title: "RA69: Limits and slopes"
group: "Unit 5: Sequences of functions"
summary: Slopes are more delicate than values and areas. This time, it's the slopes that have to converge uniformly.
---
## What you'll learn

- why a uniform limit of smooth functions can have corners
- the right condition for swapping limit and slope
- how integrals prove a theorem about slopes

## Two disappointments

You'd expect the pattern to go on: values, areas, slopes. It doesn't.

**The slopes don't have to converge.** $`f_n(x) = \frac{\sin(nx)}{n}`$ goes to 0 uniformly on the whole line. The limit has the slope 0 everywhere. But $`f_n'(x) = \cos(nx)`$, and at 0, that's 1 for every $`n`$. At $`\pi`$, it's even $`-1, 1, -1, 1, \dots`$

**The limit doesn't need to have a slope.** Take $`f_n(x) = \sqrt{x^2 + \frac{1}{n}}`$. Each one is smooth everywhere. The limit is $`\sqrt{x^2} = |x|`$.

```graph
alt: The corner of |x| and three smooth curves above it, for n = 2, 10 and 60. They come closer and closer to the corner.
title: Smooth curves on their way to a corner
x: -1..1
y: 0..1.3
xstep: 0.5
ystep: 0.5
y = abs(x)
y = sqrt(x^2 + 1/2)
y = sqrt(x^2 + 1/10)
y = sqrt(x^2 + 1/60)
```

And it's uniform. The distance from $`|x|`$ is largest at 0:

```math
\sqrt{x^2 + \frac{1}{n}} - |x| = \frac{\frac{1}{n}}{\sqrt{x^2 + \frac{1}{n}} + |x|} \le \frac{1}{\sqrt{n}}
```

So smooth curves come as close as you like to a curve with a corner. Being close says something about heights, and nothing about steepness: a tiny wave can be as steep as a wall.

## Look at the slopes instead

> [!NOTE]
> Let $`f_n`$ have continuous slopes $`f_n'`$ on $`[a, b]`$. If
>
> - the **slopes** $`f_n'`$ converge uniformly to some $`g`$, and
> - the values $`f_n(a)`$ converge at the one place $`a`$,
>
> then the $`f_n`$ converge uniformly to a function $`f`$, and $`f' = g`$.

> **Why?** The fundamental theorem ([RA61](/tracks/real-analysis/ra61-the-two-halves-meet)) builds each function out of its slope:
>
> ```math
> f_n(x) = f_n(a) + \int_a^x f_n'(t)\,dt
> ```
>
> Let $`n`$ go to infinity. The first part has a limit. Call it $`f(a)`$. The slopes converge uniformly, so the integral goes to $`\int_a^x g(t)\,dt`$ ([RA68](/tracks/real-analysis/ra68-first-the-limit-or-the-area)). So there's a limit at each $`x`$:
>
> ```math
> f(x) = f(a) + \int_a^x g(t)\,dt
> ```
>
> $`g`$ is a uniform limit of continuous functions, so it's continuous ([RA67](/tracks/real-analysis/ra67-gaps-cant-appear)). The other half of the fundamental theorem says $`f'(x) = g(x)`$. And the convergence is uniform, because
>
> ```math
> |f_n(x) - f(x)| \le |f_n(a) - f(a)| + (b - a) \cdot \|f_n' - g\|
> ```
>
> and the right side goes to 0 and doesn't know $`x`$. ∎

The roles are reversed: integrals calm things down, slopes stir them up. So a condition on the slopes tells you something about the functions, and not the other way around.

The second condition is only there to hold the functions in place. $`f_n(x) = n`$ has the slopes 0, 0, 0 and so on, and still runs away.

## An example

$`f_n(x) = \frac{x^{n + 1}}{n(n + 1)}`$ on $`[0, 1]`$. The slopes are $`\frac{x^n}{n}`$. Their size is $`\frac{1}{n}`$, so they go to 0 uniformly. And $`f_n(0) = 0`$. So the $`f_n`$ converge uniformly to a function with the slope 0, and that's the function 0. Here, you may swap.

One more derivative, and you get $`x^{n - 1}`$. That doesn't converge uniformly on $`[0, 1]`$, so for the second derivative, there's no promise.

> [!PITFALL]
> "It converges uniformly, so I can take the derivative of the limit" is the classic mistake. Check the **slopes**.

> [!TIP]
> `distances(sqrt(x^2 + 1/n), abs(x), -1, 1)` ([try it](/math#distances%28sqrt%28x%5E2%20%2B%201%2Fn%29%2C%20abs%28x%29%2C%20-1%2C%201%29)) shows how smooth curves get close to a corner. `distances(x^n/n, 0, 0, 1)` ([try it](/math#distances%28x%5En%2Fn%2C%200%2C%200%2C%201%29)) checks the slopes in the example.

## Practice

What does the sequence of slopes at 0 go to?

1. $`f_n(x) = \frac{\sin(nx)}{n}`$
2. $`f_n(x) = \frac{x}{n}`$
3. $`f_n(x) = \sqrt{x^2 + \frac{1}{n}}`$

What's the largest distance from the limit?

4. $`\sqrt{x^2 + \frac{1}{n}}`$ from $`|x|`$, for $`n = 25`$
5. $`\frac{\sin(nx)}{n}`$ from 0, for $`n = 25`$

Does the theorem let you take the derivative of the limit on $`[0, 1]`$?

6. $`f_n(x) = \frac{x^n}{n}`$
7. $`f_n(x) = \frac{\sin(nx)}{n^2}`$

And now:

8. $`f_n' \to 2x`$ uniformly on $`[0, 3]`$, and $`f_n(0) \to 5`$. What does $`f_n(3)`$ go to?
9. $`f_n(x) = \frac{\sin(n^2 x)}{n}`$. What's the slope at 0 for $`n = 10`$?

:::solution Answers
1. $`1`$. $`\cos(0)`$ for every $`n`$. But the limit function has the slope 0.
2. $`0`$. The slopes are $`\frac{1}{n}`$.
3. $`0`$. $`\frac{x}{\sqrt{x^2 + \frac{1}{n}}}`$ is 0 at 0. But the limit $`|x|`$ has no slope there.
4. $`\frac{1}{5}`$. At $`x = 0`$.
5. $`\frac{1}{25}`$.
6. No. The slopes $`x^{n - 1}`$ don't converge uniformly.
7. Yes. The slopes $`\frac{\cos(nx)}{n}`$ go to 0 uniformly.
8. $`14`$. $`5 + 3^2`$
9. $`10`$. $`n\cos(0)`$. The slopes even run away.
:::
