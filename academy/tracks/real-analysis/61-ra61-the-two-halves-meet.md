---
title: "RA61: The two halves meet"
group: "Unit 4: Derivatives and integrals"
summary: Areas and slopes undo each other. Here's the proof of the fundamental theorem, with all conditions.
---
## What you'll learn

- why the growing area has a slope
- why one antiderivative is enough for an area
- where integration by parts and substitution come from

## The growing area

Let $`f`$ be integrable on $`[a, b]`$. For each $`x`$, let

```math
F(x) = \int_a^x f(t)\,dt
```

be the area so far. In [CA36](/tracks/calculus/ca36-the-growing-area), you saw that it grows at the rate $`f(x)`$. Which condition does that need?

> [!NOTE]
> **First half.** $`F`$ is continuous on $`[a, b]`$. And at each place $`x`$ where $`f`$ is **continuous**, $`F'(x) = f(x)`$.

> **Why?** Let $`|f| \le M`$. Then $`|F(x) - F(y)|`$ is the size of the integral from $`y`$ to $`x`$, so it's at most $`M|x - y|`$ ([RA60](/tracks/real-analysis/ra60-cut-add-and-compare)). So $`F`$ is even a Lipschitz function.
>
> Now let $`f`$ be continuous at $`x`$, and let $`\varepsilon > 0`$. There's a $`\delta`$ with $`|f(t) - f(x)| < \varepsilon`$ for $`|t - x| < \delta`$. For $`0 < h < \delta`$:
>
> ```math
> \frac{F(x + h) - F(x)}{h} - f(x) = \frac{1}{h}\int_x^{x + h} (f(t) - f(x))\,dt
> ```
>
> (The number $`f(x)`$ is its own average.) The size of the right side is at most $`\frac{1}{h} \cdot \varepsilon h = \varepsilon`$. For $`h < 0`$, it's the same. ∎

So **every continuous function has an antiderivative**: its own growing area. Even $`e^{-x^2}`$, for which no formula exists ([CA50](/tracks/calculus/ca50-when-no-formula-helps)).

What happens at a jump? Let $`f`$ be 0 up to 1, and 1 after that. Then $`F`$ is 0 up to 1, and $`x - 1`$ after that. It has a corner at 1. The integral makes functions smoother: a jump becomes a corner, and a corner becomes a smooth bend.

## Two values are enough

> [!NOTE]
> **Second half.** Let $`G`$ be continuous on $`[a, b]`$, with $`G' = f`$ on $`(a, b)`$, and let $`f`$ be integrable. Then

```math
\int_a^b f(x)\,dx = G(b) - G(a)
```

> **Why?** Take any partition $`a = x_0 < x_1 < \dots < x_n = b`$. The change of $`G`$ is a telescope:
>
> ```math
> G(b) - G(a) = (G(x_1) - G(x_0)) + \dots + (G(x_n) - G(x_{n - 1}))
> ```
>
> By the mean value theorem ([RA53](/tracks/real-analysis/ra53-the-average-is-reached)), each bracket is $`f(c_k)`$ times the width of its piece, for some $`c_k`$ in the piece. So the whole is a Riemann sum, and it's between $`L(P)`$ and $`U(P)`$. That's true for **every** partition. But only one number is between all lower and all upper sums: the integral. ∎

That's a beautiful proof. It doesn't need that $`f`$ is continuous, just integrable.

## Two rules for free

**By parts.** Let $`u`$ and $`v`$ have continuous derivatives. $`(uv)' = u'v + uv'`$, so the integral of the right side is $`u(b)v(b) - u(a)v(a)`$. Take one part to the other side, and you have the rule from [CA44](/tracks/calculus/ca44-the-product-rule-backwards).

**Substitution.** Let $`G' = f`$, and let $`g`$ have a continuous derivative. By the chain rule, $`G(g(x))`$ has the derivative $`f(g(x))g'(x)`$. So

```math
\int_a^b f(g(x))g'(x)\,dx = G(g(b)) - G(g(a)) = \int_{g(a)}^{g(b)} f(u)\,du
```

It isn't magic with $`dx`$ and $`du`$. It's the chain rule.

> [!PITFALL]
> $`-\frac{1}{x}`$ has the derivative $`\frac{1}{x^2}`$. From $`-1`$ to 1, "two values" would give $`-1 - 1 = -2`$, for a function that's never negative! The conditions are broken: $`\frac{1}{x^2}`$ isn't bounded, and $`-\frac{1}{x}`$ has a gap at 0.

> [!TIP]
> `diffint(sin(t^2), t, 0, x)` ([try it](/math#diffint%28sin%28t%5E2%29%2C%20t%2C%200%2C%20x%29)) takes the derivative of a growing area.

## Practice

What's the derivative of $`F`$ at $`x = 2`$?

1. $`F(x) = \int_0^x t^3\,dt`$
2. $`F(x) = \int_5^x \frac{1}{1 + t^2}\,dt`$
3. $`F(x) = \int_x^7 t^2\,dt`$
4. $`F(x) = \int_0^{x^2} (t + 1)\,dt`$

And now:

5. What's $`\int_1^3 (3x^2 - 2)\,dx`$?
6. $`G'(x) = f(x)`$ on $`[0, 5]`$, $`G(0) = 4`$ and $`G(5) = 1`$. What's the integral of $`f`$?
7. $`f`$ is 2 up to the place 1, and 5 after that. What's $`\int_0^3 f(x)\,dx`$?
8. $`|f| \le 6`$, and $`F`$ is its growing area. At most how far are $`F(2)`$ and $`F(2.5)`$ apart?
9. $`f`$ jumps at 1. Is its growing area continuous at 1?

:::solution Answers
1. $`8`$. It's $`2^3`$.
2. $`\frac{1}{5}`$. Where the area starts doesn't matter.
3. $`-4`$. The area shrinks.
4. $`20`$. The chain rule: $`(x^2 + 1) \cdot 2x`$
5. $`22`$. $`x^3 - 2x`$ is 21 at 3, and $`-1`$ at 1.
6. $`-3`$. $`1 - 4`$
7. $`12`$. $`2 \cdot 1 + 5 \cdot 2`$
8. $`3`$. $`6 \cdot 0.5`$
9. Yes. It's continuous everywhere, but it can have a corner there.
:::
