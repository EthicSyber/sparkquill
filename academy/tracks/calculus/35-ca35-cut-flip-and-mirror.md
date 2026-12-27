---
title: "CA35: Cut, flip and mirror"
group: "Unit 3: Integrals"
summary: Rules that make integrals shorter before you work anything out.
---
## What you'll learn

- how to cut an integral in two, and why the limits can be swapped
- what symmetry saves you
- how to estimate an integral at a glance

## Cut

From $`a`$ to $`c`$ is the same as from $`a`$ to $`b`$ and then from $`b`$ to $`c`$:

```math
\int_a^c f(x) \, dx = \int_a^b f(x) \, dx + \int_b^c f(x) \, dx
```

That's handy when a function has pieces. For $`\int_0^5 |x - 2| \, dx`$, cut at 2, where the inside changes its sign: two triangles, $`2 + 4.5 = 6.5`$.

## Flip

What if the upper limit is the smaller one? Then you walk from right to left, and every width $`\Delta x`$ is negative:

```math
\int_b^a f(x) \, dx = -\int_a^b f(x) \, dx \qquad\text{and}\qquad \int_a^a f(x) \, dx = 0
```

With this rule, cutting works for **any** three numbers, in any order.

## Sums and multiples

Heights can be added strip by strip, and a number in front of every height can wait outside:

```math
\int_a^b \left(3f(x) + g(x)\right) dx = 3\int_a^b f(x) \, dx + \int_a^b g(x) \, dx
```

## Mirror

If the limits are $`-a`$ and $`a`$, look at the symmetry first ([AT7](/tracks/algebra-2/at07-even-and-odd)).

- An **even** function, such as $`x^2`$ or $`\cos x`$, has the same area on both sides: $`\int_{-a}^{a} f(x) \, dx = 2\int_0^a f(x) \, dx`$.
- An **odd** function, such as $`x^3`$ or $`\sin x`$, has the same area on both sides, but once above and once below the axis: $`\int_{-a}^{a} f(x) \, dx = 0`$.

```graph
alt: The curve y = x cubed minus 4x from -2 to 2. The hill on the left and the valley on the right have the same size, so the integral is 0.
title: An odd function: both parts cancel
x: -3..3
y: -4..4
xstep: 1
ystep: 1
y = x^3 - 4x
area x^3 - 4x for -2..2
text (-1, 1.2) "+4"
text (1, -1.2) "-4"
```

So $`\int_{-5}^{5} (x^7 - 3x^3 + \sin x) \, dx = 0`$, without any work.

## Estimate

If a function stays between a lowest value $`m`$ and a highest value $`M`$, its integral lies between two rectangles:

```math
m \cdot (b - a) \le \int_a^b f(x) \, dx \le M \cdot (b - a)
```

For $`\int_1^3 \frac{1}{x} \, dx`$ the values are between $`\frac{1}{3}`$ and $`1`$, and the width is 2. So the integral is between $`\frac{2}{3}`$ and $`2`$. If you ever get 5, you know that something went wrong.

> [!PITFALL]
> A **product** can't be cut: $`\int_0^1 x \cdot x \, dx = \frac{1}{3}`$, but $`\int_0^1 x \, dx \cdot \int_0^1 x \, dx = \frac{1}{4}`$.

## Practice

You know that $`\int_0^2 f(x) \, dx = 5`$, $`\int_2^6 f(x) \, dx = -3`$ and $`\int_0^2 g(x) \, dx = 4`$.

1. $`\int_0^6 f(x) \, dx`$
2. $`\int_2^0 f(x) \, dx`$
3. $`\int_0^2 \left(2f(x) - g(x)\right) dx`$
4. $`\int_6^6 f(x) \, dx`$
5. $`\int_{-4}^{4} x^5 \, dx`$
6. $`\int_{-3}^{3} (x^3 + 2) \, dx`$
7. $`h`$ is even, and $`\int_0^5 h(x) \, dx = 7`$. What's $`\int_{-5}^5 h(x) \, dx`$?
8. A function stays between 2 and 6. Between which numbers is its integral from 1 to 4?

:::solution Answers
1. $`2`$
2. $`-5`$
3. $`6`$
4. $`0`$
5. $`0`$, because $`x^5`$ is odd.
6. $`12`$. The odd part gives 0, and the rectangle is 6 wide and 2 high.
7. $`14`$
8. Between $`6`$ and $`18`$.
:::

## Self-check

> [!CHECK]
> - What happens when you swap the limits?
> - When is an integral from $`-a`$ to $`a`$ zero at once?
> - How can you see that a result is far too large?

## Checkpoint

Now comes the most surprising idea in all of calculus. It ties the area to the slope: [CA36](/tracks/calculus/ca36-the-growing-area).
