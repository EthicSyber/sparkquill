---
title: "MV76: Any film will do"
group: "Unit 5: Flux and the big theorems"
summary: If only the edge counts, choose the surface that you like best.
---
## What you'll learn

- why the flux of a curl is the same through all films with the same edge
- how to swap a hard surface for an easy one
- how to see if a field is the curl of another one

## Same wire, same number

Stokes' theorem says: the flux of $`\nabla \times \vec{F}`$ through a surface is the integral around its edge. But then the surface itself doesn't matter!

> **All surfaces with the same edge get the same flux of a curl.**

So if someone gives you a wild surface, look at its edge, and choose another one that's flat.

**Example.** How much of the curl of $`\vec{F} = (-y, x, xz)`$ goes up through the upper half of a sphere with the radius 2? The curl is $`(0, -z, 2)`$. On the sphere, that would be some work. But the edge is a circle on the ground. Take the flat disk instead! There, $`z = 0`$ and the normal is $`(0, 0, 1)`$. The dot product is 2, and the area is $`4\pi`$. So it's $`8\pi`$.

## Two films make a balloon

Put two films on the same wire, one above and one below. Together, they enclose a space. What comes in through the lower one goes out through the upper one, exactly. So nothing is left over:

> **The flux of a curl out of a closed surface is 0.**

You can see it in another way, too: a closed surface has no edge, and an integral around no edge is 0. Or remember [MV62](/tracks/multivariable-calculus/mv62-the-little-wheel): a curl has no sources.

## Is it a curl?

When does this trick work for a field $`\vec{G}`$? It has to be the curl of something. There's a simple test: **its divergence has to be 0**. If the field has a value everywhere, that's enough. Compare:

| Field | Test | Then it's | And what doesn't matter |
|---|---|---|---|
| $`\vec{F}`$ | the curl is 0 | a gradient | the way between two points |
| $`\vec{G}`$ | the divergence is 0 | a curl | the film in a wire |

The magnetic field is like that. It never has a source, so its divergence is 0, always. That's why an electrician can ask how much of it goes "through a coil", and doesn't have to say through which surface.

> [!PITFALL]
> This only works for fields without a divergence. For $`(x, y, z)`$, a dome and a disk with the same edge give different numbers, because there are sources between them.

> [!TIP]
> `divergence((y*z, x^2, x*y))` ([try it](/math#divergence%28%28y%2Az%2C%20x%5E2%2C%20x%2Ay%29%29)) tests whether a field can be a curl. Compare `stokes((-y, x, x*z), (r*cos(t), r*sin(t), 0), (r, 0, 2), (t, 0, 2pi))` ([try it](/math#stokes%28%28-y%2C%20x%2C%20x%2Az%29%2C%20%28r%2Acos%28t%29%2C%20r%2Asin%28t%29%2C%200%29%2C%20%28r%2C%200%2C%202%29%2C%20%28t%2C%200%2C%202pi%29%29)) with your own calculation.

## Practice

1. $`\vec{F} = (-y, x, e^z)`$. How much of its curl goes up through the dome $`(r\cos t, r\sin t, 1 - r^2)`$ for $`r`$ from 0 to 1?
2. How much of the same curl goes out of a whole sphere?
3. Can $`(x, y, z)`$ be the curl of a field? Yes or no?
4. Can $`(y, z, x)`$ be the curl of a field? Yes or no?
5. For which $`k`$ can $`(kx, y, z)`$ be the curl of a field?
6. How much of $`(0, 0, 3)`$ goes up through the cone $`(r\cos t, r\sin t, 1 - r)`$ for $`r`$ from 0 to 1?
7. A field without a divergence has the flux 5 up through one film. How large is it up through another film with the same edge?
8. How much of this field goes out through both films together, if the first one is the upper one?
9. How much of $`(x, y, z)`$ goes up through the upper half of the unit sphere, minus what goes up through the disk below it?

:::solution Answers
1. $`2\pi`$. The curl is $`(0, 0, 2)`$, and the disk has the area $`\pi`$.
2. $`0`$. A sphere has no edge.
3. No. The divergence is 3.
4. Yes. The divergence is 0.
5. $`-2`$. $`k + 1 + 1 = 0`$
6. $`3\pi`$. Take the disk on the ground.
7. $`5`$
8. $`0`$. 5 goes out at the top, and 5 comes in at the bottom.
9. $`2\pi`$. Through the disk goes nothing. The difference comes from sources between them.
:::

## Self-check

> [!CHECK]
> - Why may you swap one film for another?
> - Which test tells you if a field can be a curl?
> - What's the flux of a curl out of a closed surface?

## Checkpoint

And if there **are** sources inside of the balloon? Then they're exactly what comes out. [MV77](/tracks/multivariable-calculus/mv77-shut-the-box).
