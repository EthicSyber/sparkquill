---
title: "RA45: A limit on steepness"
group: "Unit 3: Continuity"
summary: If no line through two points of the graph is steeper than L, one simple delta works everywhere.
---
## What you'll learn

- what a Lipschitz function is
- how slopes give you the number $`L`$
- why the root is uniformly continuous without being Lipschitz

## A speed limit

A car never drives faster than 50 km/h. So in half an hour, it can't get further than 25 km, whenever you start the clock. The same idea for functions:

> [!NOTE]
> $`f`$ is a **Lipschitz** function on a set if there's a number $`L`$ with $`|f(x) - f(y)| \le L \cdot |x - y|`$ for all $`x`$ and $`y`$ in the set.

Divide by $`|x - y|`$, and it says: no line through two points of the graph is steeper than $`L`$. At each point of the graph, you can put an hourglass with the slopes $`L`$ and $`-L`$, and the graph never leaves it.

```graph
alt: The curve y = sin(x) from -4 to 4, and through the point (0, 0) two dashed lines with the slopes 1 and -1. The curve stays between them, on the left and on the right.
title: The graph never leaves the hourglass
x: -4..4
y: -2.5..2.5
xstep: 1
ystep: 1
y = sin(x)
dashed line (0, 0) (1, 1)
dashed line (0, 0) (1, -1)
point (0, 0)
```

> [!NOTE]
> Every Lipschitz function is uniformly continuous, with $`\delta = \frac{\varepsilon}{L}`$.

> **Why?** From $`|x - y| < \frac{\varepsilon}{L}`$ follows $`|f(x) - f(y)| \le L|x - y| < \varepsilon`$. (For $`L = 0`$, the function is constant, and any $`\delta`$ works.) ∎

No other kind of continuity gives you a $`\delta`$ this easily.

## Find the number

**By hand.** For $`x^2`$ on $`[0, 3]`$, $`|x^2 - y^2| = |x + y| \cdot |x - y| \le 6|x - y|`$. So $`L = 6`$.

**With slopes.** 6 is also the largest slope of $`x^2`$ on $`[0, 3]`$, and that's no accident. If $`|f'(x)| \le L`$ everywhere on an interval, then $`f`$ is Lipschitz with this $`L`$. The reason is the mean value theorem from [CA21](/tracks/calculus/ca21-somewhere-in-between): the line through two points is as steep as the tangent somewhere in between. (Its proof comes in unit 4. Until then, it's borrowed.)

**With a corner.** $`|x|`$ has no slope at 0. Still, $`||x| - |y|| \le |x - y|`$, so $`L = 1`$. A Lipschitz function may have corners, but no upright parts.

## Between the two

```math
\text{Lipschitz} \;\Rightarrow\; \text{uniformly continuous} \;\Rightarrow\; \text{continuous}
```

No arrow can be turned around. For the second one, you know $`x^2`$ on all real numbers. For the first one, take $`\sqrt{x}`$ on $`[0, 1]`$. It's uniformly continuous, by Heine. But from 0 to $`x`$, the line has the slope

```math
\frac{\sqrt{x} - 0}{x - 0} = \frac{1}{\sqrt{x}}
```

and that passes every number as $`x`$ goes to 0. No $`L`$ is large enough. What $`\delta`$ does the root need? From $`|\sqrt{x} - \sqrt{y}| \le \sqrt{|x - y|}`$, you get $`\delta = \varepsilon^2`$. For a small $`\varepsilon`$, that's far smaller than $`\frac{\varepsilon}{L}`$ for any $`L`$.

> [!PITFALL]
> $`L`$ has to work for **all** pairs. That the slope is small at one place tells you nothing about the others.

> [!TIP]
> `lipschitz(x^3 - 3x, -1, 1)` ([try it](/math#lipschitz%28x%5E3%20-%203x%2C%20-1%2C%201%29)) finds the smallest $`L`$ between two ends. It works with corners, too: `lipschitz(abs(x - 1) + x^2, 0, 2)` ([try it](/math#lipschitz%28abs%28x%20-%201%29%20%2B%20x%5E2%2C%200%2C%202%29)).

## Practice

What's the smallest $`L`$?

1. $`4x - 7`$ on all real numbers
2. $`x^2`$ on $`[0, 5]`$
3. $`\frac{1}{x}`$ on $`[1, 10]`$
4. $`\sin(x)`$ on all real numbers
5. $`|x| + 2x`$ on $`[-1, 1]`$

And now:

6. $`f`$ has $`L = 20`$. Which $`\delta`$ is enough for $`\varepsilon = \frac{1}{10}`$?
7. $`f(0) = 5`$ and $`L = 3`$. What's the largest value that $`f(4)`$ can have?
8. Is $`\sqrt{x}`$ a Lipschitz function on $`[1, 4]`$?
9. What's the $`\delta`$ for $`\sqrt{x}`$ on all $`x \ge 0`$ with $`\varepsilon = \frac{1}{10}`$, from $`|\sqrt{x} - \sqrt{y}| \le \sqrt{|x - y|}`$?

:::solution Answers
1. $`4`$.
2. $`10`$. That's the slope at the right end.
3. $`1`$. At 1, the slope is $`-1`$, and to the right it's flatter.
4. $`1`$.
5. $`3`$. On the left, the slope is 1, and on the right 3.
6. $`\frac{1}{200}`$.
7. $`17`$. That's $`5 + 3 \cdot 4`$.
8. Yes. The slope is at most $`\frac{1}{2}`$ there. The trouble is only at 0.
9. $`\frac{1}{100}`$.
:::
