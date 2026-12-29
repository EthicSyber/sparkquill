---
title: "RA36: Sequences decide"
group: "Unit 3: Continuity"
summary: A function has a limit at a place if every sequence that goes there says so.
---
## What you'll learn

- how limits of functions and of sequences belong together
- the fastest way to show that there's **no** limit
- why you may pull a limit inside a continuous function

## Walk to the place

Let $`f`$ have the limit $`L`$ at $`a`$. Take any sequence $`x_n`$ that goes to $`a`$, without ever being $`a`$. What do the values $`f(x_n)`$ do? They go to $`L`$, of course. The surprise is that it works backwards, too.

> [!NOTE]
> **Sequences decide.** $`\lim_{x \to a} f(x) = L`$ exactly if $`f(x_n) \to L`$ for **every** sequence $`x_n \to a`$ with $`x_n \ne a`$.

> **Why?** First direction: let $`\varepsilon > 0`$. There's a $`\delta`$ for it. As $`x_n \to a`$, from some $`N`$ on we have $`|x_n - a| < \delta`$. So from there on, $`|f(x_n) - L| < \varepsilon`$.
>
> Second direction: assume that $`L`$ is **not** the limit. Then there's an $`\varepsilon`$ for which no strip is narrow enough. So for each $`n`$, the strip with $`\delta = \frac{1}{n}`$ has an $`x_n \ne a`$ with $`|f(x_n) - L| \ge \varepsilon`$. This sequence goes to $`a`$, but its values don't go to $`L`$. So not every sequence says "yes". ∎

The second half has a trick worth keeping: you take one bad place from each strip, and you get a bad sequence.

## Show that there's no limit

To show that there's **no** limit, two sequences are enough. Look at $`\sin(\frac{1}{x})`$ at 0.

```graph
alt: The curve y = sin(1/x) for x from 0.03 to 0.7. From the right, it's calm, and towards 0 it swings between -1 and 1 faster and faster.
title: sin(1/x) never settles down
x: 0..0.7
y: -1.4..1.4
xstep: 0.1
ystep: 0.5
y = sin(1/x) for 0.03..0.7
dashed line (0, 1) (1, 1)
dashed line (0, -1) (1, -1)
```

Take $`x_n = \frac{1}{\pi n}`$. All the values are $`\sin(\pi n) = 0`$. Now take $`y_n = \frac{1}{2\pi n + \frac{\pi}{2}}`$. All the values are 1. Both sequences go to 0, but their values go to 0 and to 1. So there's no limit, and the proof took two lines.

## Continuous means: the limit goes inside

> [!NOTE]
> $`f`$ is continuous at $`a`$ exactly if $`f(x_n) \to f(a)`$ for every sequence $`x_n \to a`$. In short:
>
> $`\lim_{n \to \infty} f(x_n) = f\left(\lim_{n \to \infty} x_n\right)`$

So you may swap a continuous function and a limit. You've used that for years: $`\sqrt{4 + \frac{1}{n}} \to \sqrt{4} = 2`$, because the root has no gap at 4.

It also explains a step from [RA12](/tracks/real-analysis/ra12-where-a-recipe-leads). If $`x_{n + 1} = g(x_n)`$, and the sequence goes to $`L`$, then both sides have a limit, and $`L = g(L)`$. That needs $`g`$ to be continuous at $`L`$!

## All your old rules come for free

In [RA9](/tracks/real-analysis/ra09-plus-times-and-over), you proved the rules for limits of sequences. With this bridge, each one carries over to functions without a single new $`\delta`$. You'll see it in the next lesson.

> [!PITFALL]
> One sequence never proves that there **is** a limit. For $`\sin(\frac{1}{x})`$, the sequence $`\frac{1}{\pi n}`$ says 0, and it says nothing about the others.

> [!TIP]
> `kindofgap(sin(1/x), 0)` ([try it](/math#kindofgap%28sin%281%2Fx%29%2C%200%29)) looks at both sides. `clusters(sin(pi*n/2))` ([try it](/math#clusters%28sin%28pi%2An%2F2%29%29)) finds the limits that different walks can have.

## Practice

What do the values $`f(x_n)`$ go to?

1. $`f(x) = x^2 + 1`$ and $`x_n = 3 + \frac{1}{n}`$
2. $`f(x) = \sqrt{x}`$ and $`x_n = \frac{9n + 1}{n}`$
3. $`f(x) = \cos(x)`$ and $`x_n = \frac{1}{n}`$
4. $`f(x) = \sin(\frac{1}{x})`$ and $`x_n = \frac{1}{2\pi n + \frac{3\pi}{2}}`$

For $`f(x) = \frac{|x|}{x}`$:

5. What do the values go to for $`x_n = \frac{1}{n}`$?
6. What do they go to for $`x_n = -\frac{1}{n}`$?
7. Do they have a limit for $`x_n = \frac{(-1)^n}{n}`$?

And now:

8. You found one sequence $`x_n \to a`$ with $`f(x_n) \to 5`$. Does $`f`$ have to have the limit 5 at $`a`$?
9. $`x_{n + 1} = \sqrt{x_n + 6}`$ goes to a number $`L \ge 0`$. Which one?

:::solution Answers
1. $`10`$.
2. $`3`$.
3. $`1`$.
4. $`-1`$.
5. $`1`$.
6. $`-1`$.
7. No. They jump between 1 and $`-1`$.
8. No. Another sequence can say something else.
9. $`3`$. From $`L = \sqrt{L + 6}`$, we get $`L^2 - L - 6 = 0`$.
:::
