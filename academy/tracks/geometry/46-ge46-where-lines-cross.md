---
title: "GE46: Where two lines cross"
group: "Unit 6: Circles"
summary: Inside the circle you add the arcs, outside you subtract them. Then you take half.
---
## What you'll learn

- the angle between two chords
- the angle between two secants or tangents
- one rule for all of them

## Inside

Two chords cross inside a circle. The angle there isn't central and isn't inscribed. But you can build it from inscribed ones.

```graph
alt: The chords A C and B D cross at P inside a circle. The segment A D is drawn as well. The angle at P between A and B is marked with one arc, and the angles at A and D with two.
title: Two chords
grid: none
x: -5.6..5.6
y: -4.8..4.8
point O = (0, 0)
circle O 4
point A = (4*cos(215°), 4*sin(215°))
point C = (4*cos(65°), 4*sin(65°))
point B = (4*cos(300°), 4*sin(300°))
point D = (4*cos(130°), 4*sin(130°))
segment A C
segment B D
segment A D
point P = (-0.84675, 0.60148)
angle A P B
angle 2 P A D
angle 2 A D P
```

Look at $`\triangle APD`$. $`\angle APB`$ is an exterior angle of it, so it's as large as the angles at $`A`$ and $`D`$ together. The one at $`A`$ is $`\angle CAD`$, half of the arc $`CD`$. The one at $`D`$ is $`\angle ADB`$, half of the arc $`AB`$. So:

> **The angle between two chords is half the sum of the two arcs it cuts off**, its own and the one behind it.

*The arc $`AB`$ is 85°, and the arc $`CD`$ is 65°:*

```math
\frac{85 + 65}{2} = 75
```

## Outside

Now let two secants meet outside, at $`P`$. They cut off a far arc and a near one.

```graph
alt: Two secants start at a point P outside the circle. Each cuts the circle twice, so between them they cut off a near arc and a far arc.
title: Two secants
grid: none
x: -5..9.6
y: -4.6..4.6
point O = (0, 0)
circle O 4
point P = (8, 0)
ray P (0, 2.5)
ray P (0, -2)
```

The same argument, only turned around: this time, the angle at $`P`$ is what's left when you take the small inscribed angle from the large one.

> **The angle between two secants is half the difference of the two arcs it cuts off.**

*The far arc is 110°, and the near one is 40°:*

```math
\frac{110 - 40}{2} = 35
```

It stays true when one of the lines, or both, only touch the circle.

*Two tangents from $`P`$ touch the circle at $`A`$ and $`B`$, and the minor arc is 130°.* The far arc is $`360 - 130 = 230`$ degrees, so the angle at $`P`$ is

```math
\frac{230 - 130}{2} = 50
```

That fits what you know from [GE45](/tracks/geometry/ge45-tangents): $`180 - 130 = 50`$.

## On the circle

And right on the circle? A tangent and a chord that start at the same point:

```graph
alt: A circle with a level tangent at T. The chord T A goes up from T. The angle between the tangent and the chord is marked.
title: Tangent and chord
grid: none
x: -6..6
y: -4.9..4.8
point O = (0, 0)
circle O 4
point T = (0, -4)
point A = (4*cos(20°), 4*sin(20°))
line (-5, -4) (5, -4)
segment T A
segment O T
segment O A
angle (5, -4) T A "55°"
angle T O A "110°"
```

> **The angle between a tangent and a chord is half of the arc inside it.**

$`\triangle OTA`$ is isosceles. With an angle of 110° at $`O`$, the one at $`T`$ is $`(180 - 110) \div 2 = 35`$. The tangent makes 90° with $`OT`$, so 55° are left, and that's half of 110°.

## One rule for all

| Where the corner is | The angle is |
|---|---|
| in the center | the arc |
| inside | half the **sum** of the arcs |
| on the circle | half of the arc |
| outside | half the **difference** of the arcs |

You can remember all of it as one movement. Start inside and pull the corner outward. The arc behind it shrinks, is 0 on the circle, and then counts as negative.

> [!PITFALL]
> Don't mix up inside and outside. The angle outside has to be **smaller** than the inscribed one, because you see the far arc from farther away. So subtract.

> [!TIP]
> Write the arcs on the circle first, all of them, until they add up to 360°. Then every angle is one step away.

## Practice

1. Two chords cross inside a circle and cut off arcs of 70° and 48°. How large is the angle between them?
2. Two secants from a point outside cut off arcs of 95° and 31°. How large is the angle at that point?
3. A tangent and a chord make an angle of 64°. How large is the arc inside it?
4. Two tangents from a point make an angle of 44°. How large is the minor arc between the points where they touch?
5. Two chords make an angle of 80°. One of the two arcs is 100°. How large is the other?
6. Two secants make an angle of 25°. The near arc is 40°. How large is the far one?
7. A tangent and a secant from a point outside cut off arcs of 150° and 60°. How large is the angle between them?
8. Two chords cross at a right angle. What do the two arcs they cut off, opposite each other, add up to?

:::solution Answers
1. 59°, because $`(70 + 48) \div 2 = 59`$.
2. 32°, because $`(95 - 31) \div 2 = 32`$.
3. 128°, because $`2 \cdot 64 = 128`$.
4. 136°, because $`180 - 44 = 136`$.
5. 60°, because $`2 \cdot 80 - 100 = 60`$.
6. 90°, because $`2 \cdot 25 + 40 = 90`$.
7. 45°, because $`(150 - 60) \div 2 = 45`$.
8. 180°, because $`2 \cdot 90 = 180`$.
:::

## Self-check

> [!CHECK]
> - Which triangle proves the rule for two chords?
> - When do you add the arcs, and when do you subtract?
> - What happens to the second arc when the corner reaches the circle?

## Checkpoint

The angles are done. The **lengths** of the pieces follow a rule of their own: [GE47](/tracks/geometry/ge47-products-of-pieces).
