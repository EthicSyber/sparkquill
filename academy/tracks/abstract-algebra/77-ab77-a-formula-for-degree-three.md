---
title: "AB77: A formula for degree three"
group: "Unit 5: Fields and codes"
summary: In Italy around 1535, people fought duels with equations. The winner had a secret formula, and it needed i.
---
## What you'll learn

- how to solve an equation of degree 3 with roots
- where the trick comes from
- why the formula forced people to accept $`i`$

## Get rid of the square

Everyone knows the formula for degree 2. For $`x^3 + bx^2 + cx + d = 0`$, start in the same way, with a shift. Put in $`x = t - \frac{b}{3}`$, and the square goes away. For example, $`x^3 + 3x^2 + 9x + 5`$ with $`x = t - 1`$:

```math
(t - 1)^3 + 3(t - 1)^2 + 9(t - 1) + 5 = t^3 + 6t - 2
```

So it's enough to solve $`t^3 + pt + q = 0`$.

## Two unknowns for one

Now the trick. Write $`t = u + v`$. Then

```math
(u + v)^3 = u^3 + v^3 + 3uv(u + v)
```

Compare it with $`t^3 = -q - pt`$. It fits if $`u^3 + v^3 = -q`$ and $`3uv = -p`$. So you know the sum of $`u^3`$ and $`v^3`$, and also their product, $`-\frac{p^3}{27}`$. Two numbers with a known sum and a known product are the zeros of a quadratic equation:

```math
z^2 + qz - \frac{p^3}{27} = 0
```

> [!NOTE]
> **Cardano's formula:** a zero of $`t^3 + pt + q`$ is a sum of two cube roots.

```math
t = \sqrt[3]{-\frac{q}{2} + \sqrt{\frac{q^2}{4} + \frac{p^3}{27}}} + \sqrt[3]{-\frac{q}{2} - \sqrt{\frac{q^2}{4} + \frac{p^3}{27}}}
```

**An example.** $`t^3 - 6t - 9 = 0`$. Here, $`\frac{q^2}{4} + \frac{p^3}{27} = \frac{81}{4} - 8 = \frac{49}{4}`$, and its root is $`\frac{7}{2}`$. So $`t = \sqrt[3]{8} + \sqrt[3]{1} = 3`$. Check: $`27 - 18 - 9 = 0`$.

Scipione del Ferro found it first, and Niccolò Tartaglia found it again. He told Gerolamo Cardano, who promised to keep the secret, and printed it in 1545. Cardano's student Lodovico Ferrari found a way for degree 4: it needs one zero of a helper equation of degree 3.

## The case that needed i

Now $`t^3 - 15t - 4 = 0`$. You see the zero 4 at once: $`64 - 60 - 4 = 0`$. But the formula says:

```math
\frac{q^2}{4} + \frac{p^3}{27} = 4 - 125 = -121
```

A root of a negative number! Rafael Bombelli went on anyway, in 1572. The root is $`11i`$, and $`(2 + i)^3 = 2 + 11i`$. So the two cube roots are $`2 + i`$ and $`2 - i`$, and

```math
t = (2 + i) + (2 - i) = 4
```

The strange numbers cancel, and the answer is right. That's how complex numbers came into the world, not with $`x^2 = -1`$. And there's no way around them: if an irreducible equation of degree 3 has three real zeros, no formula with only real roots can give them.

## What the group says

$`S_3`$ has the normal subgroup $`Z_3`$, and the formula goes the same way: first a square root, for the 2 cosets, then a cube root, for the 3 turns. This is the pattern for the next lesson.

> [!PITFALL]
> The two cube roots belong together: $`3uv`$ has to be $`-p`$. With complex numbers, each cube root has three values, and only three of the nine pairs are right. They give the three zeros.

> [!TIP]
> `cardano(x^3 - 6x - 9)` ([try it](/math#cardano%28x%5E3%20-%206x%20-%209%29)) shows every step.

## Practice

1. Which number do you take away from $`t`$ in $`x^3 + 6x^2 + x - 5`$, so that the square goes away?
2. You get $`t^3 + pt + q`$ from $`x^3 + 3x^2 + 5x + 7`$ with $`x = t - 1`$. What's $`p`$?
3. What's $`q`$ there?

What's the real zero, by the formula?

4. $`t^3 + 9t - 26 = 0`$
5. $`t^3 - 12t - 16 = 0`$ (the largest one)

And now:

6. What's under the square root for $`t^3 - 7t + 6`$? Write a fraction.
7. The number under the square root is negative. How many real zeros does the equation have?
8. What's $`(1 + i)^3`$?
9. $`u + v = 5`$ and $`uv = 6`$. Which quadratic polynomial in $`z`$ has the zeros $`u`$ and $`v`$?

:::solution Answers
1. $`2`$. $`\frac{6}{3} = 2`$.
2. $`2`$. $`-6t + 3t + 5t`$ from the three brackets.
3. $`4`$. $`-1 + 3 - 5 + 7 = 4`$.
4. $`2`$. $`169 + 27 = 196`$, so it's $`\sqrt[3]{27} + \sqrt[3]{-1} = 3 - 1`$.
5. $`4`$. $`64 - 64 = 0`$, so it's $`\sqrt[3]{8} + \sqrt[3]{8}`$.
6. $`-\frac{100}{27}`$. $`9 - \frac{343}{27} = \frac{243 - 343}{27}`$.
7. $`3`$. That's the case that needs $`i`$.
8. $`-2 + 2i`$. $`1 + 3i - 3 - i`$.
9. $`z^2 - 5z + 6`$. The sum with a minus, then the product.
:::

## Self-check

> [!CHECK]
> - How do you get rid of the square?
> - Why does $`t = u + v`$ help?
> - Why did people start to calculate with $`i`$?
