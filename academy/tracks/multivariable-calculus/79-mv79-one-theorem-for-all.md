---
title: "MV79: One theorem for all"
group: "Unit 5: Flux and the big theorems"
summary: The edge knows the sum of all the changes inside.
---
## What you'll learn

- the one idea behind all the big theorems
- how to choose the right one
- what you can do now, and where it leads

## Five times the same

Look at them side by side:

| Name | On the edge | Inside | Lesson |
|---|---|---|---|
| main theorem of calculus | $`f(b) - f(a)`$ | $`\int_a^b f' \, dx`$ | [CA37](/tracks/calculus/ca37-two-values-are-enough) |
| for gradients | $`f(B) - f(A)`$ | $`\int_C \nabla f \cdot d\vec{r}`$ | [MV57](/tracks/multivariable-calculus/mv57-only-the-ends-count) |
| Green | $`\oint \vec{F} \cdot d\vec{r}`$ | $`\iint (Q_x - P_y) \, dA`$ | [MV65](/tracks/multivariable-calculus/mv65-what-the-edge-knows) |
| Stokes | $`\oint \vec{F} \cdot d\vec{r}`$ | $`\iint (\nabla \times \vec{F}) \cdot \vec{n} \, dS`$ | [MV75](/tracks/multivariable-calculus/mv75-the-soap-film) |
| Gauss | $`\iint \vec{F} \cdot \vec{n} \, dS`$ | $`\iiint \nabla \cdot \vec{F} \, dV`$ | [MV77](/tracks/multivariable-calculus/mv77-shut-the-box) |

Inside, there's always a derivative. On the edge, there's the thing itself, without one. The edge of a line is two points. The edge of a surface is a loop. The edge of a solid is a closed surface.

> **Add up all the small changes inside, and you get what's on the edge.**

And the reason was always the same as well: between two neighbors, everything cancels. Mathematicians write all five in one line, $`\int_{\partial M} \omega = \int_M d\omega`$. You don't have to read it yet. But you already know what it says.

## An edge has no edge

A loop has no ends. A closed surface has no edge. If you take the edge twice, there's nothing left. On the other side, that's a rule about derivatives, and you know it, too:

- the curl of a gradient is 0,
- the divergence of a curl is 0.

Two pictures of one fact.

## Which one do I take?

1. **Along a path with two ends?** Look for a potential.
2. **Along a loop?** In the plane take Green, in space Stokes. Choose the easiest surface.
3. **Out of a closed surface?** Take Gauss.
4. **Through a surface with an edge?** If the divergence is 0, swap it for a flat one. If not, close it with a lid, take Gauss, and take the lid away again.
5. **Is there a hole inside?** Cut it out with a small circle or a small sphere.

If nothing helps, there's still the direct way: letters, normal, integral. It always works.

## Four lines about light

In 1865, James Clerk Maxwell wrote down everything about electricity and magnetism. Today it takes four lines, and each one is a divergence or a curl. In empty space, with the right units, they are

```math
\nabla \cdot \vec{E} = 0 \qquad \nabla \cdot \vec{B} = 0 \qquad \nabla \times \vec{E} = -\vec{B}_t \qquad \nabla \times \vec{B} = \vec{E}_t
```

A magnetic field that changes makes an electric whirl, and the other way around. Play this forward, and you get a wave that runs through empty space. It's light. You can read these lines now.

> [!PITFALL]
> Each theorem has conditions: the edge has to be whole, the direction has to fit, and inside there may be no hole. Check them before you calculate.

> [!TIP]
> `laplacian(x^2 - y^2 + z^2)` ([try it](/math#laplacian%28x%5E2%20-%20y%5E2%20%2B%20z%5E2%29)) is the divergence of the gradient. It's what Gauss needs if the field is a gradient.

## Practice

Choose your theorem.

1. $`\int_C \nabla f \cdot d\vec{r}`$ with $`f = xyz`$, from $`(0, 0, 0)`$ to $`(1, 2, 3)`$?
2. $`\oint (-y, x) \cdot d\vec{r}`$ around a region with the area 5, counterclockwise?
3. How much of $`(x, y)`$ flows out of the same region?
4. $`\oint (yz, xz, xy) \cdot d\vec{r}`$ around any loop?
5. How much of $`(x, 2y, 3z)`$ flows out of the unit ball?
6. How much of the curl of $`(x^2 z, e^y, xy)`$ flows out of the unit ball?
7. How much of the gradient of $`x^2 + y^2 + z^2`$ flows out of the unit ball?
8. How much of $`(0, 0, 1)`$ goes up through the upper half of a sphere with the radius 3?
9. $`\int_0^2 3x^2 \, dx`$? It's the same theorem!

:::solution Answers
1. $`6`$. $`1 \cdot 2 \cdot 3 - 0`$
2. $`10`$. Green, with the curl 2
3. $`10`$. Green again, with the divergence 2
4. $`0`$. It's the gradient of $`xyz`$.
5. $`8\pi`$. Gauss: $`6 \cdot \frac{4}{3}\pi`$
6. $`0`$. A curl has no sources.
7. $`8\pi`$. The divergence of the gradient is 6.
8. $`9\pi`$. The divergence is 0, so take the flat disk.
9. $`8`$. $`2^3 - 0`$
:::

## Self-check

> [!CHECK]
> - What do all five theorems have in common?
> - Why is the edge of an edge empty?
> - What do you do with a surface that isn't closed?

## Checkpoint

You started with two numbers in and one out ([MV0](/tracks/multivariable-calculus/mv00-two-numbers-in-one-out)). Now you can climb hills in any direction, find the best place under a rule, fill solids with tiny boxes, follow the wind, and read the laws of light. That's all of calculus.

Where to go from here? If you like the pictures, [linear algebra](/tracks/linear-algebra/la00-a-list-with-a-meaning) shows what's behind matrices and determinants. If you like chance, the bell curve waits in [statistics](/tracks/statistics/st00-questions-with-many-answers). And if you'd like to use it: every weather report, every bridge and every game with real-looking water runs on what you've learned here.
