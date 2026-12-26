---
title: "AL48: What factoring is for"
group: "Unit 6: Factoring"
summary: Multiplying out hides things. Factoring brings them back, and you can always check it.
---
## What you'll learn

- what it means to factor
- what a product tells you that a sum hides
- how to check a factored form

## The way back

15 is $`3 \cdot 5`$. Writing a number as a product is called **factoring**, and the 3 and the 5 are its **factors**. With polynomials it's the same:

```math
x^2 + 7x + 12 = (x + 3)(x + 4)
```

From right to left you know the way: every term with every term. From left to right you need new ideas, because nothing in $`x^2 + 7x + 12`$ shows you the 3 and the 4 directly.

It's harder than multiplying out, and that's true for numbers as well. $`61 \cdot 53`$ takes a minute on paper. But which two numbers give 3,233? Try to find them, and you'll see the difference. RSA, which protects many connections on the internet, rests on exactly this, with numbers of more than 600 digits.

## Why it's worth it

Both forms are the same number for every $`x`$. But they're good at different things:

| | $`x^2 + 7x + 12`$ | $`(x + 3)(x + 4)`$ |
|---|---|---|
| Add another polynomial | easy | not directly |
| See the degree and the height at 0 | easy | takes a moment |
| See where it's 0 | hidden | at -3 and -4 |
| Cancel in a fraction | not allowed | easy |

The last two lines are the reason for this whole unit. In [AL47](/tracks/algebra/al47-graphs-and-zeros) you read zeros off a product. Now you'll make the product yourself.

```graph
alt: The curve y = x^2 + 7x + 12. It crosses the x-axis at -4 and at -3, and the y-axis at 12.
title: y = x^2 + 7x + 12
x: -7..1
y: -2..14
xstep: 1
ystep: 2
y = x^2 + 7x + 12
point (-4, 0) "-4"
point (-3, 0) "-3"
point (0, 12) "12"
```

The sum tells you the point on the right, the product tells you the two on the left.

## When is it finished?

$`12 = 2 \cdot 6`$ is a product, but the 6 can still be split. $`2 \cdot 2 \cdot 3`$ is finished, because prime numbers can't be split any further.

Some polynomials can't be split either, at least not with whole numbers. $`x + 3`$ is one, and so is $`x^2 + 4`$. They're called **irreducible**, and they play the part of the prime numbers. Factoring completely means going on until only such factors are left:

```math
\begin{aligned}
2x^3 - 18x &= 2x (x^2 - 9) \\
&= 2x (x + 3)(x - 3)
\end{aligned}
```

> [!NOTE]
> Apart from the order, there's only one way to factor completely, as with prime numbers. If you and somebody else get different results, one of you isn't finished, or one is wrong.

## Check it, always

Factoring often takes a guess. Checking doesn't: **multiply out**, and you must get back what you started with.

Is $`x^2 - x - 6 = (x - 2)(x + 3)`$ right? Multiplying out gives $`x^2 + x - 6`$. The sign in the middle is wrong, so it has to be $`(x + 2)(x - 3)`$.

> [!PITFALL]
> $`x (x + 7) + 12`$ is not a factored form. The last thing you do in it is **adding**. In a product, the last thing you do is multiplying.

## Practice

Which of these are products, and which are sums? For the products, multiply out.

1. $`(x + 1)(x + 9)`$
2. $`x(x - 2) + 5`$
3. $`3(x - 4)`$
4. $`(x + 2)^2`$
5. $`(x + 2)^2 - 1`$
6. Factor 60 completely.
7. Is $`x^2 + 2x - 8 = (x + 4)(x - 2)`$ right?
8. Is $`x^2 - 9x + 14 = (x - 7)(x + 2)`$ right?
9. What are the zeros of $`(x - 7)(x - 2)`$?

:::solution Answers
1. $`x^2 + 10x + 9`$. It's a product.
2. A sum. The 5 is added at the end.
3. $`3x - 12`$. It's a product.
4. $`x^2 + 4x + 4`$. A square is a product.
5. A sum, since the 1 is taken away at the end.
6. $`2^2 \cdot 3 \cdot 5`$
7. Yes, $`4 - 2 = 2`$ and $`4 \cdot (-2) = -8`$.
8. No. That gives $`x^2 - 5x - 14`$. Right is $`(x - 7)(x - 2)`$.
9. $`x = 7 \text{ or } x = 2`$
:::

## Self-check

> [!CHECK]
> - What can you see in a product that a sum hides?
> - How do you check a factored form?
> - When are you finished?

## Checkpoint

You know what you're looking for. The first way to find it works for almost everything, and it always comes first: [AL49](/tracks/algebra/al49-take-out-a-common-factor).
