---
title: "RA34: Find the delta"
group: "Unit 3: Continuity"
summary: When the graph isn't a line, stay close first, and then find a number that the rest can't pass.
---
## What you'll learn

- how to get a $`\delta`$ for squares, fractions and roots
- why "at most 1 away" is such a useful first step
- why the $`\delta`$ depends on the place

## A factor that isn't a number

Show that $`\lim_{x \to 3} x^2 = 9`$. You want $`|x^2 - 9| < \varepsilon`$. Take it apart:

```math
|x^2 - 9| = |x + 3| \cdot |x - 3|
```

The second factor is the one you control. But the first one has an $`x`$ in it, and $`\delta = \frac{\varepsilon}{|x + 3|}`$ isn't allowed: $`\delta`$ may not depend on $`x`$.

The way out: stay close first. Decide that $`\delta`$ will be at most 1. Then $`x`$ is between 2 and 4, so $`|x + 3| < 7`$. And then

```math
|x^2 - 9| < 7|x - 3|
```

So $`\delta = \frac{\varepsilon}{7}`$ is enough, as long as it isn't above 1. Take the smaller one of the two.

> **Proof.** Let $`\varepsilon > 0`$ and let $`\delta`$ be the smaller one of 1 and $`\frac{\varepsilon}{7}`$. For $`|x - 3| < \delta`$, we have $`|x + 3| < 7`$, because $`\delta \le 1`$. So $`|x^2 - 9| < 7 \cdot \delta \le \varepsilon`$. ∎

> [!NOTE]
> **The recipe.** Take $`|x - a|`$ out as a factor. Stay within a fixed distance of $`a`$, such as 1. Find a number $`M`$ that the other factor can't pass there. Then take the smaller one of 1 and $`\frac{\varepsilon}{M}`$.

## A fraction

Show that $`\lim_{x \to 2} \frac{1}{x} = \frac{1}{2}`$.

```math
\left|\frac{1}{x} - \frac{1}{2}\right| = \frac{|2 - x|}{2|x|} = \frac{1}{2|x|} \cdot |x - 2|
```

Now $`x`$ mustn't come close to 0. With $`\delta \le 1`$, $`x`$ is above 1, so $`\frac{1}{2|x|} < \frac{1}{2}`$. So the smaller one of 1 and $`2\varepsilon`$ works.

At the place $`a = \frac{1}{10}`$, "at most 1 away" would let $`x`$ be 0. There, start with half the distance to 0, so $`\frac{1}{20}`$. Then $`x > \frac{1}{20}`$, and the other factor $`\frac{10}{x}`$ is below 200. Suddenly you need $`\delta = \frac{\varepsilon}{200}`$.

So **the same function needs different strips at different places**. For $`\frac{1}{x}`$, they get narrower and narrower towards 0. Keep this in mind: it's the whole story of [RA44](/tracks/real-analysis/ra44-one-delta-for-all).

## A root

Show that $`\lim_{x \to 4} \sqrt{x} = 2`$. Here, multiply above and below by $`\sqrt{x} + 2`$:

```math
|\sqrt{x} - 2| = \frac{|x - 4|}{\sqrt{x} + 2} \le \frac{|x - 4|}{2}
```

because $`\sqrt{x} \ge 0`$. So $`\delta = 2\varepsilon`$ works. (Keep it at 4 or below, so that $`x`$ isn't negative.)

> [!PITFALL]
> Make the other factor **larger**, never smaller. From $`|x^2 - 9| > 5|x - 3|`$, you learn nothing about how small $`|x^2 - 9|`$ is.

> [!TIP]
> `delta(1/x, 1/2, 1/10)` ([try it](/math#delta%281%2Fx%2C%201%2F2%2C%201%2F10%29)) finds the largest $`\delta`$. Yours is allowed to be smaller. Try other places, and watch how it shrinks.

## Practice

Stay at most 1 away from $`a`$. Which number is the other factor always below?

1. $`|x + 5|`$ at $`a = 5`$
2. $`|x + 1|`$ at $`a = 0`$
3. $`|x + 10|`$ at $`a = 10`$

What's the $`\delta`$ from the recipe?

4. $`x^2`$ at 5 with $`\varepsilon = \frac{1}{10}`$
5. $`x^2`$ at 5 with $`\varepsilon = 22`$
6. $`\sqrt{x}`$ at 9 with $`\varepsilon = \frac{1}{10}`$, from $`|\sqrt{x} - 3| \le \frac{|x - 9|}{3}`$

And now:

7. $`f(x) = \frac{1}{x}`$ at $`a = 4`$, and $`\delta \le 2`$. Which number is $`\frac{1}{4|x|}`$ always below?
8. Does the largest $`\delta`$ for $`x^2`$ and $`\varepsilon = \frac{1}{10}`$ get smaller if you go from $`a = 3`$ to $`a = 30`$?
9. What's the largest $`\delta`$ for $`\sqrt{x}`$ at 0 with $`\varepsilon = \frac{1}{10}`$? Only $`x \ge 0`$ counts.

:::solution Answers
1. $`11`$. There, $`x`$ is between 4 and 6.
2. $`2`$.
3. $`21`$.
4. $`\frac{1}{110}`$. That's $`\varepsilon`$ divided by 11, and it's below 1.
5. $`1`$, because $`\frac{22}{11} = 2`$ is larger than 1.
6. $`\frac{3}{10}`$.
7. $`\frac{1}{8}`$, because $`x`$ is above 2.
8. Yes. The graph is steeper there, so the strip has to be narrower.
9. $`\frac{1}{100}`$. From $`\sqrt{x} < \varepsilon`$ follows $`x < \varepsilon^2`$.
:::
