---
title: "CA22: The best you can do"
group: "Unit 2: What derivatives are good for"
summary: The largest box, the best price, the smallest sum: turn the question into a function and look for its level place.
---
## What you'll learn

- how to turn "as large as possible" into a function
- a recipe for all of these problems
- how to be sure that you've found the best one

## The recipe

1. **Name it.** Draw a picture, and give a letter to what you can choose.
2. **Write a function** for what should be as large or as small as possible.
3. **Which values are allowed?** Lengths can't be below 0.
4. **Find the level places** and compare them with the ends ([CA19](/tracks/calculus/ca19-the-highest-of-all)).
5. **Answer the question.** Was it the place, or the value?

The second step is the hard one. The rest is calculus, and that's easy by now.

## A box from a sheet

You have a square sheet, 12 cm by 12 cm. Cut a small square out of each corner, and fold up the sides. You get a box without a lid. *How large should the small squares be so that the box holds as much as possible?*

Call the side of the small squares $`x`$. The box is $`x`$ high, and its bottom has the sides $`12 - 2x`$.

```math
V(x) = x(12 - 2x)^2
```

Two cuts of $`x`$ have to fit into 12, so $`0 \le x \le 6`$. Now the derivative, with the product rule and the chain rule:

```math
V'(x) = (12 - 2x)^2 - 4x(12 - 2x) = (12 - 2x)(12 - 6x)
```

It's 0 at $`x = 6`$ and $`x = 2`$. Compare: $`V(0) = 0`$, $`V(2) = 128`$, $`V(6) = 0`$. So cut out squares of 2 cm, and the box holds 128 cm³.

```graph
alt: The volume of the box, y = x times (12 minus 2x) squared, from 0 to 6. It climbs from 0 to 128 at x = 2 and falls back to 0 at 6. A slider moves a point along the curve, and the height, the side of the bottom and the volume are shown.
title: How much the box holds
x: 0..7
y: 0..140
xstep: 1
ystep: 20
slider a = 4 (0..6 step 0.1)
curve (t, t*(12 - 2t)^2) for t in 0..6
point (a, a*(12 - 2a)^2)
show "height" = a
show "side of the bottom" = 12 - 2a
show "volume" = a*(12 - 2a)^2
```

## The best price

A stand sells lemonade. At a price of $`p`$ dollars, it sells $`120 - 20p`$ cups a day. *Which price brings in the most?*

Income is price times cups:

```math
R(p) = p(120 - 20p) = 120p - 20p^2 \qquad R'(p) = 120 - 40p
```

That's 0 at $`p = 3`$. The second derivative is $`-40`$, so it's a hill. At 3 dollars, the stand sells 60 cups and takes in $`R(3) = 180`$ dollars.

You could have done this one with a parabola ([AL66](/tracks/algebra/al66-largest-and-smallest)). The box you couldn't.

> [!PITFALL]
> Don't stop at $`f'(x) = 0`$. The box had two level places, and one of them was the worst box of all.

> [!TIP]
> [`extremes(x(12 - 2x)^2, 0, 6)`](/math#extremes%28x%2812%20-%202x%29%5E2%2C%200%2C%206%29) checks the calculus. The function itself is up to you.

## Practice

1. Two numbers add up to 30. How large can their product be?
2. $`x`$ is above 0. What's the smallest value of $`x + \dfrac{25}{x}`$?
3. The sheet for the box is 18 cm by 18 cm. How large are the best squares, in cm?
4. How much does that box hold, in cm³?
5. A rectangle stands on the x-axis, under the parabola $`y = 12 - x^2`$. Its upper corners are at $`x`$ and $`-x`$ on the curve. How large can its area be?
6. At a price of $`p`$ dollars, a shop sells $`400 - 50p`$ tickets. Which price brings in the most, in dollars?
7. How much does it bring in, in dollars?
8. Which number is larger than its square by as much as possible?

:::solution Answers
1. $`225`$, because $`15 \cdot 15 = 225`$.
2. $`10`$, at $`x = 5`$.
3. $`3`$
4. $`432`$
5. $`32`$, at $`x = 2`$.
6. $`4`$
7. $`800`$
8. $`\dfrac{1}{2}`$
:::

## Self-check

> [!CHECK]
> - Which step of the recipe needs the most thought?
> - Why do you write down which values are allowed?
> - How do you know that a level place is the best one?

## Checkpoint

Often there are two letters at first. Then a second equation helps: [CA23](/tracks/calculus/ca23-cans-fences-and-routes).
