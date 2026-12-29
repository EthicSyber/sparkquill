---
title: "RA67: Gaps can't appear"
group: "Unit 5: Sequences of functions"
summary: If continuous functions converge uniformly, the limit is continuous. The proof has three steps of a third each.
---
## What you'll learn

- why a uniform limit of continuous functions has no gaps
- how to use that to see at once that something isn't uniform
- when point by point is already enough

## The theorem

> [!NOTE]
> If continuous functions $`f_n`$ converge **uniformly** to $`f`$, then $`f`$ is continuous.

The idea: to compare $`f(x)`$ with $`f(a)`$, don't go directly. Take a detour over one good approximation $`f_n`$.

```math
f(x) \to f_n(x) \to f_n(a) \to f(a)
```

> **Why?** Let $`a`$ be a place, and $`\varepsilon > 0`$. Because the convergence is uniform, there's an $`n`$ with $`|f_n(x) - f(x)| < \frac{\varepsilon}{3}`$ for **all** $`x`$. Take this one $`n`$. The function $`f_n`$ is continuous at $`a`$, so there's a $`\delta`$ with $`|f_n(x) - f_n(a)| < \frac{\varepsilon}{3}`$ for $`|x - a| < \delta`$. Now add up the detour:
>
> ```math
> |f(x) - f(a)| \le |f(x) - f_n(x)| + |f_n(x) - f_n(a)| + |f_n(a) - f(a)| < \frac{\varepsilon}{3} + \frac{\varepsilon}{3} + \frac{\varepsilon}{3} = \varepsilon
> ```
>
> ∎

Where did it need "uniform"? In the first step. The place $`x`$ moves, and the same $`n`$ has to be good for all of them. With point by point convergence, each $`x`$ asks for its own $`n`$, each $`n`$ has its own $`\delta`$, and the $`\delta`$s can shrink to nothing.

## A quick no

Turn the theorem around: **if the limit has a gap, the convergence wasn't uniform.** No calculation needed.

- $`x^n`$ on $`[0, 1]`$: the limit jumps at 1. Not uniform.
- $`\frac{1}{1 + nx^2}`$: the limit is 1 at 0, and 0 elsewhere. Not uniform.
- $`\arctan(nx)`$: the limit is $`-\frac{\pi}{2}`$, 0 and $`\frac{\pi}{2}`$. Not uniform.

The other direction is false. In [RA66](/tracks/real-analysis/ra66-the-largest-distance), the bumps $`\frac{nx}{1 + n^2 x^2}`$ had the continuous limit 0, and it wasn't uniform.

## Two limits that trade places

What the theorem really says is that you may swap two limits:

```math
\lim_{x \to a} \lim_{n \to \infty} f_n(x) = \lim_{n \to \infty} \lim_{x \to a} f_n(x)
```

Without a reason, that's wrong. For $`x^n`$ and $`x \to 1`$ from the left, the left side is 0, and the right side is 1. It's the same trouble as with the two bookkeepers in [RA28](/tracks/real-analysis/ra28-add-in-any-direction). "Uniform" is the reason that you need.

## When it only falls

Sometimes, you get uniform for free.

> [!NOTE]
> **Dini's theorem.** Let $`f_n`$ be continuous on $`[a, b]`$, and let them converge to a **continuous** $`f`$, point by point. If the values only fall at each place (or only rise), then the convergence is uniform.

> **Why?** Take $`g_n = f_n - f`$. These functions are continuous, never negative, and they fall to 0 at each place. Let $`\varepsilon > 0`$. For each place $`p`$, there's an $`n_p`$ with $`g_{n_p}(p) < \varepsilon`$. The function has no gap, so this is still true on a small open interval around $`p`$. All these intervals together cover $`[a, b]`$. By Heine and Borel ([RA41](/tracks/real-analysis/ra41-finitely-many-are-enough)), finitely many of them are enough. Let $`N`$ be the largest of their finitely many numbers $`n_p`$. The values only fall, so $`g_n(x) < \varepsilon`$ for all $`n \ge N`$ on every one of these intervals. That's everywhere. ∎

Check what's missing in the examples: $`x^n`$ falls at each place, but its limit isn't continuous. The bumps have a continuous limit, but they rise first and then fall.

> [!PITFALL]
> "The limit is continuous" doesn't prove uniform convergence. "The limit has a gap" disproves it.

> [!TIP]
> `pointlimit(atan(n*x), [-1, 0, 1])` ([try it](/math#pointlimit%28atan%28n%2Ax%29%2C%20%5B-1%2C%200%2C%201%5D%29)) shows a limit with a jump. `distances(x^n, 0, 0, 1/2)` ([try it](/math#distances%28x%5En%2C%200%2C%200%2C%201%2F2%29)) shows how well $`x^n`$ behaves away from 1.

## Practice

The functions are continuous. Can the convergence be uniform, if this is the limit?

1. $`f(x) = 0`$ for $`x < 2`$, and $`f(x) = 5`$ for $`x \ge 2`$
2. $`f(x) = |x|`$
3. $`f(x) = \frac{x^2 - 1}{x - 1}`$ for $`x \ne 1`$, and $`f(1) = 7`$

Does Dini's theorem apply on $`[0, 1]`$?

4. $`\frac{x}{n} \to 0`$
5. $`x^n`$ with its limit
6. $`\sqrt{x^2 + \frac{1}{n}} \to |x|`$

And now:

7. What's $`\lim_{x \to 1} (\lim_{n \to \infty} x^n)`$, from the left?
8. What's $`\lim_{n \to \infty} (\lim_{x \to 1} x^n)`$?
9. In the proof, you want $`|f(x) - f(a)| < \frac{3}{10}`$. How close do $`f_n`$ and $`f`$ have to be everywhere?

:::solution Answers
1. No. It has a jump.
2. Yes. It has no gap. (Only the theorem doesn't promise it.)
3. No. The limit has a hole at 1: it goes to 2 there, and not to 7.
4. Yes. The values fall at each place, and the limit is continuous.
5. No. The limit isn't continuous.
6. Yes. With growing $`n`$, the root only falls.
7. $`0`$.
8. $`1`$.
9. $`\frac{1}{10}`$. A third of it.
:::
