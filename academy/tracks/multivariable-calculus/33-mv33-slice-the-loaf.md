---
title: "MV33: Slice the loaf"
group: "Unit 3: Double and triple integrals"
summary: Cut the volume into slices like bread. Each slice is a normal area.
---
## What you'll learn

- how two normal integrals make a double integral
- how to work from the inside to the outside
- why the other letter counts as a number

## One slice

Take the roof $`z = 1 + xy`$ over the square again. Cut the space below it like a loaf of bread, at a fixed $`x`$:

```graph
alt: The roof z = 1 + xy with one upright slice through it. A slider moves the slice along the x-axis.
view: 215, 30, 0.6
x: -1.9..1.4
y: -0.3..4.3
slider k = 1 (0..2 step 0.1)
surface 1 + x*y for x in 0..2, y in 0..2
polygon (k, 0, 0) (k, 2, 0) (k, 2, 1 + 2k) (k, 0, 1)
polygon (0, 0, 0) (2, 0, 0) (2, 2, 0) (0, 2, 0)
```

The slice is flat. Its lower edge goes from $`y = 0`$ to $`y = 2`$, and its upper edge is the curve $`1 + xy`$, where $`x`$ is just a number. So its area is a normal integral ([CA37](/tracks/calculus/ca37-two-values-are-enough)):

```math
A(x) = \int_0^2 (1 + xy) \, dy = \left[ y + \frac{xy^2}{2} \right]_{y=0}^{y=2} = 2 + 2x
```

The slice at $`x = 0`$ has the area 2, the one at $`x = 2`$ has the area 6. Move the slider and check.

## All the slices

Each slice is a little bit thick, $`dx`$, so its volume is $`A(x) \, dx`$. Add them up, and that's another normal integral:

```math
\int_0^2 (2 + 2x) \, dx = \left[ 2x + x^2 \right]_0^2 = 4 + 4 = 8
```

There are exactly 8 cubic meters of air under the roof. (The four boxes happened to be right.)

## Written in one line

```math
\int_0^2 \int_0^2 (1 + xy) \, dy \, dx
```

Read it like an onion. The inner integral comes first, and it belongs to the inner letter, $`dy`$. The outer integral belongs to $`dx`$.

> **A double integral is two normal integrals. Work from the inside to the outside. While you integrate for one letter, the other one is a number.**

That's the partial derivative, backwards ([MV5](/tracks/multivariable-calculus/mv05-only-one-letter-moves)).

## One more

```math
\int_0^1 \int_1^3 6x^2 y \, dy \, dx
```

- **Inside**, $`x`$ is a number: $`\left[ 3x^2 y^2 \right]_{y=1}^{y=3} = 27x^2 - 3x^2 = 24x^2`$.
- **Outside:** $`\int_0^1 24x^2 \, dx = 8`$.

After the first step, the $`y`$ has to be gone. If it isn't, something went wrong.

> [!PITFALL]
> Put the limits into the **right letter**. In $`\left[ 3x^2 y^2 \right]_1^3`$, the 1 and the 3 are values of $`y`$. It helps to write $`y=1`$ and $`y=3`$ until you're sure.

> [!TIP]
> `double(1 + x*y, (y, 0, 2), (x, 0, 2))` ([try it](/math#double%281%20%2B%20x%2Ay%2C%20%28y%2C%200%2C%202%29%2C%20%28x%2C%200%2C%202%29%29)) shows both integrals. The inner one comes first.

## Practice

1. $`\int_0^3 (x + 2y) \, dy`$, with $`x`$ as a number
2. $`\int_0^1 6xy^2 \, dy`$
3. $`\int_0^2 \int_0^3 (x + 2y) \, dy \, dx`$
4. $`\int_0^1 \int_0^2 xy \, dy \, dx`$
5. $`\int_1^2 \int_0^1 (3x^2 + 4y) \, dy \, dx`$
6. $`\int_0^1 \int_0^1 e^{x + y} \, dy \, dx`$
7. $`\int_0^{\pi} \int_0^1 y \sin x \, dy \, dx`$
8. The roof is $`z = 6 - x - 2y`$, over $`0 \le x \le 2`$ and $`0 \le y \le 1`$. How much space is under it?
9. $`\int_1^e \int_0^4 \frac{y}{x} \, dy \, dx`$

:::solution Answers
1. $`3x + 9`$. $`\left[ xy + y^2 \right]_{y=0}^{y=3}`$
2. $`2x`$. $`\left[ 2xy^3 \right]_{y=0}^{y=1}`$
3. $`24`$. The inner integral is number 1: $`\int_0^2 (3x + 9) \, dx = 6 + 18`$
4. $`1`$. Inside $`2x`$, outside $`\left[ x^2 \right]_0^1`$
5. $`9`$. Inside $`3x^2 + 2`$, outside $`\left[ x^3 + 2x \right]_1^2 = 12 - 3`$
6. $`(e - 1)^2`$. Inside $`e^{x+1} - e^x = e^x(e - 1)`$
7. $`1`$. Inside $`\frac{1}{2}\sin x`$, and the sine has the area 2 from 0 to $`\pi`$.
8. $`8`$. Inside $`6 - x - 1 = 5 - x`$, outside $`10 - 2`$
9. $`8`$. Inside $`\frac{8}{x}`$, outside $`8 \ln e`$
:::

## Self-check

> [!CHECK]
> - What is the inner integral in the picture, and what is the outer one?
> - Which letter must be gone after the first step?
> - Why is a slice at a fixed $`x`$ a normal area?

## Checkpoint

You cut the loaf across. You could just as well have cut it lengthwise. Does that give the same volume, and is it the same amount of work? [MV34](/tracks/multivariable-calculus/mv34-either-way-around).
