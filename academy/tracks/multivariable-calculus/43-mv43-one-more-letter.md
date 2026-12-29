---
title: "MV43: One more letter"
group: "Unit 3: Double and triple integrals"
summary: Triple integrals: what's inside a solid, from one stroke, one shadow and three steps.
---
## What you'll learn

- how to integrate over a box and over any other solid
- how to find the limits with a stroke and a shadow
- what a triple integral is good for

## Three layers of the onion

In a solid, every point has its own density, temperature or concentration: a function $`f(x, y, z)`$. A tiny box has the volume $`dV = dx \, dy \, dz`$. Add up $`f \, dV`$, and you have a **triple integral**. For a box, it's three normal ones, from the inside to the outside:

```math
\int_0^1 \int_0^2 \int_0^3 xyz \, dz \, dy \, dx = \int_0^1 \int_0^2 \frac{9}{2} xy \, dy \, dx = \int_0^1 9x \, dx = \frac{9}{2}
```

## A solid with slanted sides

This solid is what the plane $`x + y + z = 1`$ cuts off from the corner of a room:

```graph
alt: A solid with four corners: (0, 0, 0), (1, 0, 0), (0, 1, 0) and (0, 0, 1). An upright stroke goes from the ground to the slanted side.
slider a = 35 (0..360 step 5)
view: a, 25
x: -1.7..1.7
y: -0.8..1.5
polygon (0, 0, 0) (1, 0, 0) (0, 1, 0)
polygon (0, 0, 0) (0, 1, 0) (0, 0, 1)
polygon (0, 0, 0) (1, 0, 0) (0, 0, 1)
segment (1, 0, 0) (0, 1, 0)
segment (0, 1, 0) (0, 0, 1)
segment (1, 0, 0) (0, 0, 1)
vector (0.3, 0.3, 0) (0.3, 0.3, 0.4)
axes 1.4
```

1. **The stroke.** Hold $`x`$ and $`y`$ still, and go straight up. You go in at the ground, $`z = 0`$, and out at the plane, $`z = 1 - x - y`$. These are the inner limits.
2. **The shadow.** Look at it from above. What's left is a flat region: the triangle with $`x + y \le 1`$. For that, you know what to do: $`y`$ goes from 0 to $`1 - x`$, and $`x`$ from 0 to 1.

```math
V = \int_0^1 \int_0^{1-x} \int_0^{1-x-y} 1 \, dz \, dy \, dx = \int_0^1 \int_0^{1-x} (1 - x - y) \, dy \, dx = \int_0^1 \frac{(1-x)^2}{2} \, dx = \frac{1}{6}
```

> **A triple integral is a stroke over a shadow. The stroke gives the inner limits, and the shadow is a double integral.**

The first step always turns the integral of 1 into "top minus bottom", and that's the double integral from the beginning of this unit.

## What it's good for

Everything from the last lessons works the same:

| Question | Integral |
|---|---|
| volume | $`\iiint 1 \, dV`$ |
| mass | $`M = \iiint \rho \, dV`$ |
| center of mass | $`\bar z = \frac{1}{M} \iiint z\rho \, dV`$, the same for $`x`$ and $`y`$ |
| average | $`\frac{1}{V} \iiint f \, dV`$ |

For the solid above, $`\iiint z \, dV = \frac{1}{24}`$, so $`\bar z = \frac{1/24}{1/6} = \frac{1}{4}`$. A pyramid balances at a quarter of its height.

## Six orders

There are six ways to put three letters in order. A box doesn't care. For other solids, choose the stroke so that it goes in at **one** surface and out at **one** other surface, and so that the shadow is simple.

> [!PITFALL]
> The limits lose one letter with every step to the outside: the innermost ones may use two letters, the next ones one letter, and the outermost ones none. If a letter turns up in the wrong place, the drawing was wrong.

> [!TIP]
> `triple(1, (z, 0, 1 - x - y), (y, 0, 1 - x), (x, 0, 1))` ([try it](/math#triple%281%2C%20%28z%2C%200%2C%201%20-%20x%20-%20y%29%2C%20%28y%2C%200%2C%201%20-%20x%29%2C%20%28x%2C%200%2C%201%29%29)) takes three ranges, the innermost first.

## Practice

1. $`\int_0^1 \int_0^2 \int_0^3 dz \, dy \, dx`$
2. $`\int_0^1 \int_0^1 \int_0^1 (x + y + z) \, dz \, dy \, dx`$
3. $`\int_0^2 \int_0^3 \int_0^1 xyz^2 \, dz \, dy \, dx`$
4. A solid is below the plane $`x + 2y + 3z = 6`$, in the corner where all three letters are positive. What's the upper limit for $`z`$?
5. How large is its volume?
6. $`\int_0^1 \int_0^x \int_0^y 6 \, dz \, dy \, dx`$
7. How much space is between the ground and $`z = x^2 + y^2`$, above the unit square from $`(0, 0)`$ to $`(1, 1)`$?
8. The cube from $`(0, 0, 0)`$ to $`(2, 2, 2)`$ has the density $`\rho = z`$. How large is its mass?
9. How high is its center of mass?

:::solution Answers
1. $`6`$. The volume of a box
2. $`\frac{3}{2}`$. Each letter gives $`\frac{1}{2}`$.
3. $`3`$. $`2 \cdot \frac{9}{2} \cdot \frac{1}{3}`$. A product over a box can be taken apart, too.
4. $`\frac{6 - x - 2y}{3}`$. Solve the plane for $`z`$.
5. $`6`$. The corners on the axes are at 6, 3 and 2: $`\frac{1}{6} \cdot 6 \cdot 3 \cdot 2`$
6. $`1`$. Inside $`6y`$, then $`3x^2`$
7. $`\frac{2}{3}`$. $`\frac{1}{3} + \frac{1}{3}`$
8. $`8`$. $`2 \cdot 2 \cdot \int_0^2 z \, dz`$
9. $`\frac{4}{3}`$. $`\iiint z^2 \, dV = 4 \cdot \frac{8}{3} = \frac{32}{3}`$, divided by 8. It's above the middle, because the top is heavier.
:::

## Self-check

> [!CHECK]
> - What does the stroke tell you, and what does the shadow?
> - How many letters may the innermost limits use?
> - Why does the integral of 1 give the volume?

## Checkpoint

A box and a pyramid have flat sides. For a can, a funnel or a bowl, bring the round coordinates back: [MV44](/tracks/multivariable-calculus/mv44-cans-and-cones).
