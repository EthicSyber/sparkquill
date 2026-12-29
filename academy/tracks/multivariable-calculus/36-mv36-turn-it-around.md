---
title: "MV36: Turn it around"
group: "Unit 3: Double and triple integrals"
summary: Some integrals can't be done at all, until you change the order.
---
## What you'll learn

- how to change the order when the limits have letters
- why a sketch does the work
- how an impossible integral becomes an easy one

## Stuck

```math
\int_0^1 \int_x^1 e^{y^2} \, dy \, dx
```

The inner integral has no antiderivative that anybody could write down ([CA50](/tracks/calculus/ca50-when-no-formula-helps)). That isn't your fault, there really is none. But the volume exists. So slice the other way.

## First the picture

Read the limits as a description. $`x`$ goes from 0 to 1. At each $`x`$, $`y`$ goes from the line $`y = x`$ up to $`y = 1`$. That's the triangle above the line:

```graph
alt: The triangle with the corners (0, 0), (0, 1) and (1, 1). At a height that a slider sets, a level stroke goes from the y-axis to the slanted line y = x.
x: -0.2..1.4
y: -0.2..1.2
slider k = 0.6 (0..1 step 0.05)
polygon (0, 0) (0, 1) (1, 1)
segment (0, k) (k, k)
point (0, k) "in"
point (k, k) "out"
```

Now draw a **level** stroke at a fixed $`y`$. It goes in at $`x = 0`$, and out at the slanted line, at $`x = y`$. The strokes start at $`y = 0`$ and end at $`y = 1`$:

```math
\int_0^1 \int_0^y e^{y^2} \, dx \, dy
```

## Now it's easy

Inside, $`e^{y^2}`$ is just a number, and the stroke has the length $`y`$:

```math
\int_0^1 y e^{y^2} \, dy = \left[ \frac{1}{2} e^{y^2} \right]_0^1 = \frac{e - 1}{2}
```

The new order put a $`y`$ in front, and that's exactly the inner derivative that was missing.

> **To change the order: read the region from the limits, sketch it, and describe it again with strokes in the other direction.**

## The borders turn around

If a border is a curve, solve it for the other letter. The region between $`y = x^2`$ and $`y = x`$, with $`x`$ from 0 to 1, has the curves $`x = \sqrt{y}`$ and $`x = y`$ when you look from the side. At $`y = \frac{1}{4}`$, the stroke goes from $`\frac{1}{4}`$ to $`\frac{1}{2}`$, so $`y`$ comes first and $`\sqrt{y}`$ second:

```math
\int_0^1 \int_{x^2}^{x} f \, dy \, dx = \int_0^1 \int_y^{\sqrt{y}} f \, dx \, dy
```

## Sometimes it takes two

$`\int_0^2 \int_0^{4 - x^2} f \, dy \, dx`$ becomes a single integral again: $`x`$ goes from 0 to $`\sqrt{4 - y}`$, and $`y`$ from 0 to 4. But if $`x`$ starts at $`-1`$, the level strokes begin at $`-1`$ in the lower part and at the curve in the upper part. Then you have to cut the region at the height where that changes, at $`y = 3`$, and add two integrals.

> [!PITFALL]
> Don't just swap the two signs. $`\int_x^1 \int_0^1 e^{y^2} \, dx \, dy`$ has a letter outside, and that makes no sense. The limits have to be found again.

> [!TIP]
> `swaporder(e^(y^2), (y, x, 1), (x, 0, 1))` ([try it](/math#swaporder%28e%5E%28y%5E2%29%2C%20%28y%2C%20x%2C%201%29%2C%20%28x%2C%200%2C%201%29%29)) turns an integral around. Its answer is a line that you can put into the math tools again.

## Practice

Turn the order around. What are the new limits?

1. $`\int_0^2 \int_0^x f \, dy \, dx`$. From where to where does $`x`$ go, at a fixed $`y`$?
2. $`\int_0^1 \int_0^{x^2} f \, dy \, dx`$. Where does $`x`$ start, at a fixed $`y`$?
3. $`\int_0^4 \int_{\sqrt{x}}^{2} f \, dy \, dx`$. Where does $`x`$ end, at a fixed $`y`$?
4. $`\int_1^e \int_0^{\ln x} f \, dy \, dx`$. Where does $`x`$ start, at a fixed $`y`$?

Now calculate:

5. $`\int_0^1 \int_x^1 \cos(y^2) \, dy \, dx`$
6. $`\int_0^{\pi} \int_x^{\pi} \frac{\sin y}{y} \, dy \, dx`$
7. $`\int_0^4 \int_{\sqrt{x}}^{2} \frac{1}{y^3 + 1} \, dy \, dx`$
8. $`\int_0^1 \int_{3y}^{3} e^{x^2} \, dx \, dy`$
9. How many integrals do you need for $`\int_{-1}^{2} \int_0^{4 - x^2} f \, dy \, dx`$ in the other order?

:::solution Answers
1. $`y`$ to $`2`$. The stroke goes from the line to the upright side.
2. $`\sqrt{y}`$. It ends at 1.
3. $`y^2`$. It starts at 0, and $`y`$ goes from 0 to 2.
4. $`e^y`$. It ends at $`e`$, and $`y`$ goes from 0 to 1.
5. $`\frac{\sin 1}{2}`$. $`\int_0^1 y\cos(y^2) \, dy`$
6. $`2`$. The strokes have the length $`y`$, so $`\int_0^{\pi} \sin y \, dy`$ is left.
7. $`\frac{\ln 9}{3}`$. $`\int_0^2 \frac{y^2}{y^3 + 1} \, dy = \frac{1}{3}\ln(y^3 + 1)`$ from 0 to 2
8. $`\frac{e^9 - 1}{6}`$. $`y`$ goes from 0 to $`\frac{x}{3}`$, so $`\int_0^3 \frac{x}{3} e^{x^2} \, dx`$ is left.
9. $`2`$. Below $`y = 3`$, the strokes start at $`-1`$, and above it at the curve.
:::

## Self-check

> [!CHECK]
> - What do you draw first?
> - How do you get the new borders from the old curves?
> - When does the region have to be cut?

## Checkpoint

You can find the volume under any roof now. Divide it by the area of the floor, and you get a number that people use every day: [MV37](/tracks/multivariable-calculus/mv37-the-average-height).
