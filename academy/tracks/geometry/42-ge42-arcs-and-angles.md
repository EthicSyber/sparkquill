---
title: "GE42: Arcs and angles at the center"
group: "Unit 6: Circles"
summary: A slice of the circle is as large as its angle, however big the circle is.
---
## What you'll learn

- how to measure an arc in degrees
- how arcs, angles at the center and chords belong together
- how to add and subtract arcs

## A piece of the circle

Two points cut a circle into two pieces, called **arcs**. The angle between the radii to those points is the **central angle**.

```graph
alt: A circle with the center O and the points A and B. The angle between the radii O A and O B is 70 degrees. The short arc lies inside the angle, and the long arc goes around the other way.
title: A central angle of 70°
grid: none
x: -5.6..5.6
y: -4.8..4.8
point O = (0, 0)
circle O 4
point A = (4*cos(10°), 4*sin(10°))
point B = (4*cos(80°), 4*sin(80°))
point C = (4*cos(220°), 4*sin(220°))
segment O A
segment O B
angle A O B "70°"
```

> **An arc has as many degrees as its central angle.**

So the short arc from $`A`$ to $`B`$ has 70°, and the long one is what's left of the full turn: $`360 - 70 = 290`$ degrees. The short one is the **minor** arc, and the long one is the **major** arc. When people say "arc $`AB`$", they mean the short one. For the long one, they name a third point on it: arc $`ACB`$.

A diameter cuts the circle into two **half circles** of 180° each.

> [!PITFALL]
> Degrees measure the **share** of the circle, not a length. An arc of 70° on a wedding ring and one of 70° on a race track have the same degrees and very different lengths. The length comes in [GE48](/tracks/geometry/ge48-pi).

## Equal arcs, equal chords

*Two chords of a circle are equally long. Are their central angles equal?*

```graph
alt: A circle with the center O and two chords of the same length, A B and C D. With the radii, they make two triangles with three pairs of equal sides.
title: Two equal chords
grid: none
x: -5.6..5.6
y: -4.8..4.8
point O = (0, 0)
circle O 4
point A = (4*cos(20°), 4*sin(20°))
point B = (4*cos(85°), 4*sin(85°))
point C = (4*cos(190°), 4*sin(190°))
point D = (4*cos(255°), 4*sin(255°))
segment A B
segment C D
segment O A
segment O B
segment O C
segment O D
equal A B
equal C D
angle A O B
angle C O D
```

All four radii are equal, and so are the chords. By SSS, the triangles are congruent, and the angles at $`O`$ are equal. The other way around it's SAS. So:

> **In one circle, equal chords have equal central angles and equal arcs, and the other way around.**

## Add them up

Arcs side by side add up, like angles. *$`A`$, $`B`$, $`C`$ and $`D`$ lie on a circle in this order. Arc $`AB`$ is 80°, arc $`BC`$ is 110°, and arc $`CD`$ is 95°. How large is arc $`DA`$?*

```math
360 - 80 - 110 - 95 = 75
```

*Three arcs that make up a circle are in the ratio 2 to 3 to 4.*

```math
\begin{aligned}
2x + 3x + 4x &= 360 && \text{add like terms} \\
9x &= 360 && \text{divide by 9} \\
x &= 40
\end{aligned}
```

They have 80°, 120° and 160°.

> [!TIP]
> A clock is a ready-made circle. From one number to the next it's $`360 \div 12 = 30`$ degrees. At 4 o'clock, the hands make 120°.

## How far apart?

*A circle has a radius of 10, and an arc has 50°. How long is its chord?* Half the chord lies opposite half the angle, in a right triangle with the radius as hypotenuse:

```math
2 \cdot 10 \cdot \sin 25^\circ \approx 8.45
```

## Practice

1. A central angle is 135°. How many degrees does the major arc have?
2. A pie is cut into 8 equal slices. How large is the central angle of each?
3. $`A`$, $`B`$ and $`C`$ lie on a circle. Arc $`AB`$ is 130°, and arc $`BC`$ is 100°. How large is arc $`CA`$?
4. Which angle do the hands of a clock make at 5 o'clock?
5. A regular polygon has its corners on a circle, and each of its sides belongs to an arc of 24°. How many sides does it have?
6. The major arc is 4 times as large as the minor one. How large is the minor one?
7. An arc of a circle is 120°, and the radius is 6. How long is its chord? Give a simplified root.
8. Two arcs that make up a circle are $`3x + 20`$ and $`2x + 90`$. How large is the first one?
9. Two circles of different size each have an arc of 60°. Are their chords equally long?

:::solution Answers
1. 225°, because $`360 - 135 = 225`$.
2. 45°, because $`360 \div 8 = 45`$.
3. 130°, because $`360 - 130 - 100 = 130`$.
4. 150°, because $`5 \cdot 30 = 150`$.
5. 15, because $`360 \div 24 = 15`$.
6. 72°. From $`x + 4x = 360`$ comes $`x = 72`$.
7. $`6\sqrt{3}`$. Half of it lies opposite 60° in a 30-60-90 triangle with the hypotenuse 6, so it's $`3\sqrt{3}`$.
8. 170°. From $`3x + 20 + 2x + 90 = 360`$ comes $`x = 50`$, and $`3 \cdot 50 + 20 = 170`$.
9. No. With 60°, the chord is as long as the radius, and the radii differ.
:::

## Self-check

> [!CHECK]
> - What does an arc of 40° tell you, and what doesn't it tell you?
> - Which rule proves that equal chords have equal central angles?
> - What do all arcs of a circle add up to?

## Checkpoint

Now take the angle away from the center and put its corner **on** the circle. Something surprising happens: [GE43](/tracks/geometry/ge43-inscribed-angles).
