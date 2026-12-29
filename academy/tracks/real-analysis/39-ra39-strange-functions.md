---
title: "RA39: Strange functions"
group: "Unit 3: Continuity"
summary: Functions that have a gap everywhere, at a single place only, or at the fractions only.
---
## What you'll learn

- a function with a gap at every place
- a function that's continuous at one single place
- Thomae's function, which knows the fractions

## A gap everywhere

Around 1829, Dirichlet thought of a function that nobody can draw:

```math
D(x) = 1 \text{ if } x \text{ is a fraction}, \qquad D(x) = 0 \text{ if it isn't}
```

> [!NOTE]
> $`D`$ isn't continuous at any place.

> **Why?** Take any $`a`$, and $`\varepsilon = \frac{1}{2}`$. In every strip around $`a`$, there's a fraction and an irrational number ([RA4](/tracks/real-analysis/ra04-fractions-everywhere)). One of them has another value than $`a`$, so it's off by 1. No $`\delta`$ works. ∎

Before Dirichlet, a function was a formula, or a curve that you can draw. After him, it's any rule that gives each $`x`$ a value. That's the definition you grew up with, and it lets in some monsters.

## Continuous at one place only

Now $`f(x) = x \cdot D(x)`$: it's $`x`$ for fractions and 0 for the others.

At 0, we have $`|f(x) - 0| \le |x|`$, so $`\delta = \varepsilon`$ works: $`f`$ **is** continuous at 0. At any other place $`a`$, the values near $`a`$ are close to $`a`$ on the fractions, and 0 elsewhere. There's no limit. So a function can have no gap at exactly one point. Forget the pen!

## Thomae's function

The most beautiful one:

```math
T(x) = \frac{1}{q} \text{ if } x = \frac{p}{q} \text{ in lowest terms}, \qquad T(x) = 0 \text{ if } x \text{ isn't a fraction}
```

```graph
alt: Thomae's function as points from 0 to 1. The highest is (1/2, 1/2), then come 1/3 and 2/3 with the height 1/3, 1/4 and 3/4 with 1/4, the fifths, sixths, sevenths and eighths, lower and lower.
title: Thomae's function
x: 0..1
y: 0..0.6
xstep: 0.25
ystep: 0.1
point (1/2, 1/2)
point (1/3, 1/3)
point (2/3, 1/3)
point (1/4, 1/4)
point (3/4, 1/4)
point (1/5, 1/5)
point (2/5, 1/5)
point (3/5, 1/5)
point (4/5, 1/5)
point (1/6, 1/6)
point (5/6, 1/6)
point (1/7, 1/7)
point (2/7, 1/7)
point (3/7, 1/7)
point (4/7, 1/7)
point (5/7, 1/7)
point (6/7, 1/7)
point (1/8, 1/8)
point (3/8, 1/8)
point (5/8, 1/8)
point (7/8, 1/8)
point (1/9, 1/9)
point (2/9, 1/9)
point (4/9, 1/9)
point (5/9, 1/9)
point (7/9, 1/9)
point (8/9, 1/9)
point (1/10, 1/10)
point (3/10, 1/10)
point (7/10, 1/10)
point (9/10, 1/10)
```

$`T(\frac{1}{2}) = \frac{1}{2}`$, $`T(\frac{3}{8}) = \frac{1}{8}`$, and $`T(\sqrt{2}) = 0`$. High points are rare. To get a value of $`\frac{1}{10}`$ or more, you need a fraction with a bottom of 10 or less, and in an interval there are only finitely many of those.

> [!NOTE]
> Thomae's function is continuous at every irrational number, and it has a gap at every fraction.

> **Why?** At a fraction $`\frac{p}{q}`$, the value is $`\frac{1}{q}`$, and in every strip there's an irrational number with the value 0. So for $`\varepsilon = \frac{1}{q}`$, no $`\delta`$ works.
>
> Now let $`a`$ be irrational, so $`T(a) = 0`$. Let $`\varepsilon > 0`$. Only fractions with $`\frac{1}{q} \ge \varepsilon`$ are too high, so those with $`q \le \frac{1}{\varepsilon}`$. Within a distance of 1 from $`a`$, there are only finitely many of them, and none is $`a`$ itself. Let $`\delta`$ be the distance to the closest one. In this strip, all values are below $`\varepsilon`$. ∎

Can it be the other way round, with a gap at every irrational number, and none at the fractions? No! That's a famous theorem, and the reason is that there are too few fractions. The world of functions is strange, but not everything is possible.

> [!PITFALL]
> $`T(\frac{6}{8})`$ isn't $`\frac{1}{8}`$. Write the fraction in lowest terms first: $`\frac{3}{4}`$, so it's $`\frac{1}{4}`$.

> [!TIP]
> `thomae(sqrt(2), 1/10)` ([try it](/math#thomae%28sqrt%282%29%2C%201%2F10%29)) finds the $`\delta`$ from the proof: how far it is to the closest fraction with a small bottom.

## Practice

What's the value of Thomae's function?

1. $`T(\frac{4}{6})`$
2. $`T(0.35)`$
3. $`T(\pi)`$
4. $`T(5)`$

And now:

5. How many places from 0 to 1, with both ends, have $`T(x) \ge \frac{1}{4}`$?
6. What's $`\lim_{x \to \frac{1}{2}} T(x)`$?
7. Is $`x^2 \cdot D(x)`$ continuous at 0?
8. Is $`D(x) \cdot D(x)`$ continuous anywhere?
9. $`f(x) = D(x) + (1 - D(x))`$. Is it continuous?

:::solution Answers
1. $`\frac{1}{3}`$. In lowest terms, it's $`\frac{2}{3}`$.
2. $`\frac{1}{20}`$, because $`0.35 = \frac{7}{20}`$.
3. $`0`$.
4. $`1`$, because $`5 = \frac{5}{1}`$.
5. $`7`$. They are 0, 1, $`\frac{1}{2}`$, $`\frac{1}{3}`$, $`\frac{2}{3}`$, $`\frac{1}{4}`$ and $`\frac{3}{4}`$.
6. $`0`$. Close to $`\frac{1}{2}`$, all other values are tiny. So the gap there is a hole with a wrong value.
7. Yes. It's at most $`x^2`$ away from 0.
8. No. It's the same as $`D(x)`$.
9. Yes. It's 1 everywhere, though both parts have gaps everywhere.
:::
