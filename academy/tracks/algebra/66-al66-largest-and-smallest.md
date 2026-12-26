---
title: "AL66: The largest and the smallest value"
group: "Unit 7: Quadratic equations"
summary: How big can it get? If the answer is a quadratic, it's the height of the vertex.
---
## What you'll learn

- how to find the largest or smallest value of a quadratic
- how to turn a question about "the most" into one
- which number the question asks for

## The vertex answers it

$`x^2 - 8x + 20`$ gives a different number for every $`x`$. What's the smallest one? The curve opens upward, so it's the height of the vertex:

- the place: $`-\frac{-8}{2} = 4`$
- the height: $`4^2 - 8 \cdot 4 + 20 = 4`$

It's never less than 4. There's no largest value, because the ends go up forever.

With a negative number in front it's the other way around: there's a largest value, and no smallest one.

## A fence

You have 40 meters of fence for a rectangular garden. How large can it get?

A garden of 1 by 19 meters has 19 square meters. One of 5 by 15 has 75. So it depends on the shape, although the fence is the same.

Call one side $`x`$. Two sides next to each other make half of the fence, 20 meters, so the other one is $`20 - x`$. The area is

```math
x(20 - x) = -x^2 + 20x
```

The zeros are 0 and 20, so the vertex is in the middle, at 10. The area there is $`10 \cdot 10 = 100`$. The best garden is a square, and it has 100 square meters.

```graph
alt: A parabola that opens downward, from 0 up to its highest point at (10, 100) and back to 0 at 20.
title: The area for each side x
x: -2..22
y: -10..120
xstep: 5
ystep: 20
y = 20x - x^2
point (10, 100) "100"
point (5, 75) "75"
point (0, 0)
point (20, 0)
```

## With a wall on one side

The garden lies along a wall, and you have 60 meters of fence for the other three sides. Now two sides are $`x`$, and the long one is what's left, $`60 - 2x`$:

```math
x(60 - 2x) = -2x^2 + 60x
```

The place is $`-\frac{60}{2 \cdot (-2)} = 15`$, and the other side is $`60 - 2 \cdot 15 = 30`$. So the area is $`15 \cdot 30 = 450`$ square meters. This time it isn't a square. The long side is twice the short one.

## A price

A band sells 200 tickets at 10 dollars. For every dollar more, 10 people fewer will come. Which price brings in the most?

Let $`x`$ be the number of dollars added. Then the price is $`10 + x`$, and $`200 - 10x`$ people come:

```math
(10 + x)(200 - 10x) = -10x^2 + 100x + 2000
```

The place is $`-\frac{100}{2 \cdot (-10)} = 5`$. So the price is 15 dollars, 150 people come, and they pay $`15 \cdot 150 = 2250`$ dollars instead of 2,000.

> [!PITFALL]
> Read the question again at the end. The place (5), the price (15) and the money (2,250) are three different answers, and only one of them was asked for.

> [!TIP]
> If the expression is a product, don't multiply out. Read off the two zeros and take the middle.

## Practice

1. What is the smallest value of $`x^2 - 6x + 11`$?
2. What is the largest value of $`-x^2 + 6x`$?
3. What is the smallest value of $`3x^2 + 12x + 5`$?
4. What is the largest value of $`x(14 - x)`$?
5. Two numbers have the sum 30. What's the largest product they can have?
6. Two numbers differ by 8. What's the smallest product they can have?
7. You have 100 meters of fence for three sides of a rectangle along a river. What's the largest area?
8. A ball is $`-5t^2 + 20t + 1`$ meters high after $`t`$ seconds. What's the largest height?

:::solution Answers
1. $`2`$, at $`x = 3`$.
2. $`9`$, at $`x = 3`$.
3. $`-7`$, at $`x = -2`$.
4. $`49`$, at $`x = 7`$. The zeros are 0 and 14.
5. From $`x(30 - x)`$ it's $`225`$, with 15 and 15.
6. From $`x(x + 8)`$ it's $`-16`$, with -4 and 4.
7. From $`x(100 - 2x)`$ it's $`1250`$ square meters, with 25 and 50 meters.
8. $`21`$ meters, after 2 seconds.
:::

## Self-check

> [!CHECK]
> - Does $`-x^2 + 5`$ have a largest or a smallest value?
> - What do the zeros tell you about the vertex?
> - What do you do right before you write down the answer?

## Checkpoint

You can find the best value. In [AL67](/tracks/algebra/al67-quadratics-in-words), questions give you the value, and you look for what leads to it.
