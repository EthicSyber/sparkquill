---
title: "AB29: The kernel"
group: "Unit 2: Inside a group"
summary: A map can forget things. The kernel says exactly what gets lost, and how many answers an equation has.
---
## What you'll learn

- what the kernel and the image of a map are
- why the kernel is always normal
- how many solutions $`\varphi(x) = b`$ has

## What goes to nothing

Take $`\varphi(x) = 3x`$ on the clock with 12 numbers:

| $`x`$ | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| $`3x`$ | 0 | 3 | 6 | 9 | 0 | 3 | 6 | 9 | 0 | 3 | 6 | 9 |

> [!NOTE]
> - The **kernel** is everything that goes to $`e`$. Here, it's $`\{0, 4, 8\}`$.
> - The **image** is everything that's reached. Here, it's $`\{0, 3, 6, 9\}`$.

The kernel is a subgroup of the first group, and the image is a subgroup of the second one. You met both for matrices, in [LA33](/tracks/linear-algebra/la33-what-gets-lost) and [LA34](/tracks/linear-algebra/la34-what-can-come-out).

## The kernel is normal

> If $`\varphi(n) = e`$, then $`\varphi(xnx^{-1}) = \varphi(x) \cdot e \cdot \varphi(x)^{-1} = e`$. So the conjugates of $`n`$ are in the kernel, too. ∎

That's the easiest way to show that a subgroup is normal: find a map that has it as its kernel.

- The sign map on $`S_n`$ has the kernel $`A_n`$.
- The determinant has the matrices with determinant 1 as its kernel.
- The rest after dividing by 12 has the kernel $`12\mathbb{Z}`$.

## Who goes to the same place?

In the table, 1, 5 and 9 all go to 3. That's a coset of the kernel, $`1 + \{0, 4, 8\}`$. And that's always so:

```math
\varphi(a) = \varphi(b) \quad \text{when} \quad \varphi(a^{-1} b) = e
```

> [!NOTE]
> The equation $`\varphi(x) = b`$ has no solution at all, or exactly as many as the kernel has members. If you know one solution, multiply it by the kernel, and you have them all.

You've seen this pattern again and again. For a system of linear equations, it's "one solution plus everything that goes to 0". For $`\sin`$, it's "plus $`2\pi`$ times a whole number". For an integral, it's "$`+ C`$", because the derivative sends constants to 0. It's the same theorem each time.

And there's a quick test: a map is **one to one** exactly when only $`e`$ goes to $`e`$.

> [!PITFALL]
> Only maps that keep the rule have this. $`x^2`$ on all numbers with $`+`$ isn't one, so you can't tell from "only 0 goes to 0" that it's one to one: 2 and $`-2`$ go to the same place.

> [!TIP]
> `kernel(3x, x, Z_12, Z_12)` ([try it](/math#kernel%283x%2C%20x%2C%20Z_12%2C%20Z_12%29)) finds the kernel, and `keepsrule(3x, x, Z_12, Z_12)` ([try it](/math#keepsrule%283x%2C%20x%2C%20Z_12%2C%20Z_12%29)) shows the whole map.

## Practice

How many members does the kernel have?

1. $`3x`$ on $`Z_{12}`$
2. the sign on $`S_4`$
3. $`x^2`$ on $`U_8`$
4. $`2x`$ on $`Z_9`$

And now:

5. How many members does the image of $`3x`$ on $`Z_{12}`$ have?
6. How many members does the image of $`x^2`$ on $`U_8`$ have?
7. How many solutions does $`3x = 6`$ have on the clock with 12 numbers?
8. How many solutions does $`3x = 7`$ have on the clock with 12 numbers?
9. Is $`5x`$ on $`Z_{12}`$ one to one?

:::solution Answers
1. $`3`$: 0, 4 and 8.
2. $`12`$, all even permutations.
3. $`4`$. Everybody there undoes themselves.
4. $`1`$. 2 and 9 share no factor.
5. $`4`$: 0, 3, 6 and 9.
6. $`1`$. Only 1 is reached.
7. $`3`$: 2, 6 and 10.
8. $`0`$. 7 isn't in the image.
9. Yes. $`5x = 0`$ only works for 0.
:::

## Self-check

> [!CHECK]
> - What's the kernel, and what's the image?
> - How many solutions can $`\varphi(x) = b`$ have?
> - How do you see that a map is one to one?
