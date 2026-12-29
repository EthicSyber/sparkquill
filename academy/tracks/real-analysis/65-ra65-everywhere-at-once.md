---
title: "RA65: Everywhere at once"
group: "Unit 5: Sequences of functions"
summary: Uniform convergence asks for one number that works at all places. It's the strong kind of limit, and the one that keeps its promises.
---
## What you'll learn

- uniform convergence, as a picture and in symbols
- how to show that a sequence doesn't converge uniformly
- a test that doesn't need the limit

## A tube around the limit

Draw the limit $`f`$. Then draw a tube around it, $`\varepsilon`$ up and $`\varepsilon`$ down. **Uniform** means: from some $`n`$ on, the **whole** graph of $`f_n`$ is inside the tube.

```graph
alt: The curve of sin(x) with a tube of the height 0.3 above and below it. A wavy curve, sin(x) plus sin(9x)/9, stays inside the tube all the way.
title: The whole graph has to be in the tube
x: 0..6.3
y: -1.6..1.6
xstep: 1
ystep: 1
y = sin(x)
y = sin(x) + 0.3
y = sin(x) - 0.3
y = sin(x) + sin(9x)/9
```

> [!NOTE]
> Functions $`f_n`$ on $`D`$ converge **uniformly** to $`f`$ if for every $`\varepsilon > 0`$, there's an $`N`$ with $`|f_n(x) - f(x)| < \varepsilon`$ for all $`n \ge N`$ and **all $`x`$ in $`D`$**.

Compare the order:

- point by point: for every $`x`$ and every $`\varepsilon`$, there's an $`N`$
- uniformly: for every $`\varepsilon`$, there's an $`N`$, for every $`x`$

In the second line, $`N`$ is chosen before anybody names a place. So it has to work everywhere. Uniform convergence gives point by point convergence for free, but not the other way around.

## Yes, on this set

**$`\frac{x}{n} \to 0`$ on $`[0, 1]`$.** The size is at most $`\frac{1}{n}`$, wherever you are. So any $`N > \frac{1}{\varepsilon}`$ works. Uniform.

**$`\frac{\sin(nx)}{n} \to 0`$ on the whole line.** The size is at most $`\frac{1}{n}`$ again. Uniform.

**$`\frac{x}{n} \to 0`$ on the whole line.** For any $`n`$, take $`x = n`$. The value there is 1. So no graph fits into the tube with $`\varepsilon = \frac{1}{2}`$. Not uniform!

The rule is the same as in the first example. Only the set has changed. So "uniform" is always about a sequence **and** a set.

## No, and how to prove it

> [!NOTE]
> To show that $`f_n \to f`$ isn't uniform, find an $`\varepsilon`$ and for each $`n`$ a place $`x_n`$ with $`|f_n(x_n) - f(x_n)| \ge \varepsilon`$.

For $`x^n`$ on $`[0, 1]`$, take $`x_n = \sqrt[n]{\frac{1}{2}}`$. That's below 1, so the limit there is 0. But $`x_n^n = \frac{1}{2}`$. So each graph is $`\frac{1}{2}`$ away from the limit somewhere, forever. Not uniform.

On $`[0, \frac{1}{2}]`$, everything is fine: $`x^n \le (\frac{1}{2})^n`$. The trouble sits close to 1, and if you stay away from it, it's gone.

## Without knowing the limit

In [RA15](/tracks/real-analysis/ra15-close-to-each-other), you met a test for numbers that doesn't need the limit: the terms get close to each other. It works for functions, too.

> [!NOTE]
> **Cauchy's test for functions.** If for every $`\varepsilon > 0`$, there's an $`N`$ with $`|f_n(x) - f_m(x)| < \varepsilon`$ for all $`n, m \ge N`$ and all $`x`$ in $`D`$, then the $`f_n`$ converge uniformly to some function.

> **Why?** Fix an $`x`$. The numbers $`f_n(x)`$ are a Cauchy sequence, so they have a limit. Call it $`f(x)`$. That's how $`f`$ is made, one place at a time. Is the convergence uniform? Take $`\varepsilon`$ and its $`N`$. For all $`n, m \ge N`$ and all $`x`$, $`|f_n(x) - f_m(x)| < \varepsilon`$. Now keep $`n`$ and $`x`$, and let $`m`$ go to infinity. The limit keeps the order ([RA10](/tracks/real-analysis/ra10-caught-in-between)), so $`|f_n(x) - f(x)| \le \varepsilon`$. And $`N`$ never knew about $`x`$. ∎

So the real numbers have no holes, and because of that, the world of functions has none either, if you measure this way. In [RA78](/tracks/real-analysis/ra78-every-start-has-a-future), this builds the solution of a differential equation out of nothing.

> [!PITFALL]
> It isn't enough that each place has its limit, and that the graphs "look close". Always ask for the **worst** place of each $`f_n`$.

> [!TIP]
> `uniformfrom(sin(n*x)/n, 0, 0, 1, 1/20)` ([try it](/math#uniformfrom%28sin%28n%2Ax%29%2Fn%2C%200%2C%200%2C%201%2C%201%2F20%29)) finds the first $`n`$ from which on the whole graph is in the tube.

## Practice

Does it converge uniformly to 0 on this set?

1. $`\frac{x}{n}`$ on $`[0, 50]`$
2. $`\frac{x}{n}`$ on $`[0, \infty)`$
3. $`x^n`$ on $`[0, \frac{9}{10}]`$
4. $`x^n`$ on $`[0, 1)`$
5. $`\frac{1}{n + x}`$ on $`[0, \infty)`$

And now:

6. $`f_n(x) = \frac{x}{n}`$ on $`[0, 50]`$ and $`\varepsilon = \frac{1}{10}`$. From which $`n`$ on is the whole graph in the tube?
7. $`f_n(x) = \frac{\cos(x)}{n}`$ and $`\varepsilon = \frac{1}{8}`$. From which $`n`$ on, for all $`x`$?
8. At which place is $`x^2 = \frac{1}{4}`$ on $`[0, 1]`$?
9. $`f_n \to f`$ uniformly on $`[0, 1]`$, and also on $`[1, 2]`$. Is it uniform on $`[0, 2]`$?

:::solution Answers
1. Yes. The size is at most $`\frac{50}{n}`$.
2. No. At $`x = n`$, the value is 1.
3. Yes. $`(\frac{9}{10})^n`$ is a bound for all places.
4. No. The place $`\sqrt[n]{\frac{1}{2}}`$ is in this set, too.
5. Yes. The size is at most $`\frac{1}{n}`$.
6. $`501`$. $`\frac{50}{n} < \frac{1}{10}`$ means $`n > 500`$.
7. $`9`$. At $`x = 0`$, the size is exactly $`\frac{1}{n}`$.
8. $`\frac{1}{2}`$. There, $`x^2`$ is still $`\frac{1}{4}`$ away from its limit 0.
9. Yes. Take the larger of the two numbers $`N`$.
:::
