---
title: "RA44: One delta for all"
group: "Unit 3: Continuity"
summary: Uniformly continuous: a single strip width that works at every place.
---
## What you'll learn

- the difference between continuous and **uniformly** continuous
- why $`x^2`$ and $`\frac{1}{x}`$ aren't
- why on a closed, bounded interval, you get it for free

## The place comes too early

In [RA34](/tracks/real-analysis/ra34-find-the-delta), the $`\delta`$ for $`\frac{1}{x}`$ got smaller and smaller towards 0. The function is continuous at each place $`x > 0`$, but each place needs its own $`\delta`$. Sometimes you need one that works for all of them.

> [!NOTE]
> $`f`$ is **uniformly continuous** on a set if for each $`\varepsilon > 0`$, there's a $`\delta > 0`$ so that $`|f(x) - f(y)| < \varepsilon`$ for **all** $`x`$ and $`y`$ in the set with $`|x - y| < \delta`$.

Compare the order of the moves. Continuous: $`\varepsilon`$, then the place $`a`$, then $`\delta`$. Uniformly continuous: $`\varepsilon`$, then $`\delta`$, and the places come last. In the second game, you have to choose your $`\delta`$ without knowing where it will be tried.

*It works:* $`f(x) = 3x`$ with $`\delta = \frac{\varepsilon}{3}`$. And $`\sin(x)`$ with $`\delta = \varepsilon`$, because $`|\sin(x) - \sin(y)| \le |x - y|`$. Nothing there depends on the place.

## It doesn't always work

To beat a $`\delta`$, the skeptic needs two places close together with values far apart.

**$`x^2`$ on all real numbers.** Take $`\varepsilon = 1`$ and any $`\delta`$. Look at $`x`$ and $`x + \frac{\delta}{2}`$:

```math
\left(x + \frac{\delta}{2}\right)^2 - x^2 = x\delta + \frac{\delta^2}{4} > x\delta
```

For $`x = \frac{1}{\delta}`$, that's more than 1. Far out, the curve is too steep for any fixed strip.

**$`\frac{1}{x}`$ on $`(0, 1]`$.** The places $`\frac{1}{n}`$ and $`\frac{1}{n + 1}`$ come as close together as you like. Their values $`n`$ and $`n + 1`$ are always 1 apart.

> [!NOTE]
> $`f`$ isn't uniformly continuous exactly if there are sequences $`x_n`$ and $`y_n`$ with $`x_n - y_n \to 0`$, but $`|f(x_n) - f(y_n)| \ge \varepsilon`$ for some fixed $`\varepsilon > 0`$.

## Free on compact sets

Both examples need an open end: 0, or infinity. Without one, there's no place to run to.

> [!NOTE]
> **Heine.** If $`f`$ is continuous on $`[a, b]`$, it's uniformly continuous there.

> **Why?** Assume it isn't. Then there's an $`\varepsilon`$, and there are $`x_n`$ and $`y_n`$ with $`|x_n - y_n| < \frac{1}{n}`$ and $`|f(x_n) - f(y_n)| \ge \varepsilon`$. A part of $`x_n`$ goes to some $`c`$ in $`[a, b]`$. The same part of $`y_n`$ goes to $`c`$, too, because the distances go to 0. As $`f`$ is continuous at $`c`$, both $`f(x_n)`$ and $`f(y_n)`$ go to $`f(c)`$ along this part. So their distance goes to 0. But it's always at least $`\varepsilon`$. Contradiction. ∎

What is it good for? In unit 4, you'll trap the area under a curve between rectangles. If the rectangles are narrower than one $`\delta`$, the function changes by less than $`\varepsilon`$ in **each** of them. Without Heine's theorem, there'd be no such $`\delta`$, and no proof that continuous functions have an integral.

## To the edge

Uniformly continuous functions can't go wild at the edge of their set. If $`f`$ is uniformly continuous on $`(a, b)`$, then it has limits at both ends. The reason: if $`x_n \to a`$, then the $`x_n`$ crowd together, so the $`f(x_n)`$ crowd together, so they have a limit ([RA15](/tracks/real-analysis/ra15-close-to-each-other)). That's why $`\sin(\frac{1}{x})`$ can't be uniformly continuous on $`(0, 1)`$, although it's bounded.

> [!PITFALL]
> "Uniformly continuous" is a property of a function **on a set**. $`x^2`$ has it on $`[0, 100]`$, and it doesn't have it on all real numbers.

> [!TIP]
> `farapart(x^2, 1, 1/100)` ([try it](/math#farapart%28x%5E2%2C%201%2C%201%2F100%29)) plays the skeptic and beats your $`\delta`$. `onedelta(x^2, 0, 3, 1/10)` ([try it](/math#onedelta%28x%5E2%2C%200%2C%203%2C%201%2F10%29)) finds a $`\delta`$ for a whole interval.

## Practice

Is it uniformly continuous there?

1. $`x^2`$ on $`[0, 1000]`$
2. $`x^2`$ on all real numbers
3. $`5x - 2`$ on all real numbers
4. $`\frac{1}{x}`$ on $`[1, 2]`$
5. $`\frac{1}{x}`$ on $`(0, 1)`$
6. $`\cos(x)`$ on all real numbers

And now:

7. $`\sin(\frac{1}{x})`$ on $`(0, 1)`$: is it uniformly continuous?
8. $`f(x) = x^2`$ on $`[0, 3]`$. There, $`|x^2 - y^2| \le 6|x - y|`$. Which $`\delta`$ works for $`\varepsilon = \frac{1}{10}`$ at all places?
9. For $`\frac{1}{x}`$, how far apart are the values at $`\frac{1}{100}`$ and $`\frac{1}{101}`$?

:::solution Answers
1. Yes. The interval is closed and bounded.
2. No. Far out, it gets too steep.
3. Yes. $`\delta = \frac{\varepsilon}{5}`$ works everywhere.
4. Yes. Again, it's closed and bounded.
5. No. Towards 0, it gets too steep.
6. Yes. $`\delta = \varepsilon`$ works everywhere.
7. No. It has no limit at 0.
8. $`\frac{1}{60}`$.
9. $`1`$.
:::
