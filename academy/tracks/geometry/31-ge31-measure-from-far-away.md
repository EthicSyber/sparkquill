---
title: "GE31: Measure what you can't reach"
group: "Unit 4: Similar shapes"
summary: The height of a tree and the width of a river, with a stick and some similar triangles.
---
## What you'll learn

- how a shadow tells you a height
- how to use a mirror, or a ruler at arm's length
- how to measure across a river

## Shadows

The sun is so far away that its rays are practically parallel. So at one moment, it meets everything at the same angle. A tree and a stick, both upright, make similar right triangles with their shadows, by AA.

```graph
alt: A tall upright segment, the tree, and a short one, the stick. From the top of each, a ray of the sun goes down to the end of its shadow, at the same angle. The stick is 1.5 high with a shadow of 2, and the shadow of the tree is 14.
title: The same sun for both
grid: none
x: -1..13
y: -1.1..6.6
point A = (0, 0)
point B = (8, 0)
point C = (0, 6)
polygon A B C
point D = (10, 0)
point E = (12, 0)
point F = (10, 1.5)
polygon D E F
angle B A C
angle E D F
angle 2 A B C
angle 2 D E F
text (4, -0.6) "14 m"
text (-0.6, 3) "?"
text (11, -0.6) "2 m"
text (9.2, 0.75) "1.5 m"
```

*The stick is 1.5 m high and has a shadow of 2 m. The shadow of the tree is 14 m long:*

```math
\begin{aligned}
\frac{x}{14} &= \frac{1.5}{2} && \text{multiply by 14} \\
x &= 10.5
\end{aligned}
```

The tree is 10.5 m high. The story goes that Thales measured the pyramids like this, about 2600 years ago.

> [!PITFALL]
> Measure both shadows at the **same time**. An hour later, the sun stands somewhere else, and the angle isn't the same.

## A mirror on the ground

No sun? Put a mirror flat on the ground and step back until you see the top of the tree in it. Light leaves a mirror at the angle at which it came in. So the two right triangles are similar again.

*Your eyes are 1.6 m above the ground. You stand 2 m from the mirror, and the tree is 15 m from it.*

```math
\frac{x}{1.6} = \frac{15}{2}
```

$`x = 1.6 \cdot 15 \div 2 = 12`$, so the tree is 12 m high.

> [!NOTE]
> Never do this with the sun in the mirror. It's as dangerous as looking into the sun directly.

## Across a river

*How wide is a river?* You stand at $`B`$, straight across from a tree at $`A`$. Walk along the bank to $`C`$ and put a stick there. Go on to $`D`$, then turn away from the river at a right angle and walk until the stick hides the tree. That's $`E`$.

```graph
alt: A tree at A, straight across the river from B. C and D lie further along the bank. From D, a segment leads away from the river to E. The points A, C and E lie on one line.
title: An hourglass over the river
grid: none
x: -1..8.5
y: -3.6..5.4
point A = (0, 4.5)
point B = (0, 0)
point C = (4.5, 0)
point D = (7, 0)
point E = (7, -2.5)
segment A B
segment B D
segment D E
segment A E
angle A B C
angle C D E
angle 2 B C A
angle 2 D C E
```

The angles at $`C`$ are vertical angles, and there are right angles at $`B`$ and $`D`$. So $`\triangle ABC \sim \triangle EDC`$.

*You measured $`BC = 45`$, $`CD = 25`$ and $`DE = 30`$, all in meters:*

```math
\begin{aligned}
\frac{x}{30} &= \frac{45}{25} && \text{multiply by 30} \\
x &= 54
\end{aligned}
```

The river is 54 m wide, and nobody got wet.

> [!TIP]
> If you choose $`CD`$ as long as $`BC`$, the triangles are even congruent. Then $`DE`$ **is** the width, and there's nothing to compute.

## With a ruler at arm's length

Hold a ruler upright at arm's length, 60 cm from your eye, and look at a tower 300 m away. It covers 8 cm on the ruler. The ruler and the tower are parallel, so the triangles from your eye are similar:

```math
\frac{x}{8} = \frac{300}{60}
```

$`x = 8 \cdot 300 \div 60 = 40`$. The tower is 40 m high. The centimeters are on both sides of the drawing at the same place, so they fit: tower to ruler is like distance to arm.

## Practice

1. A stick of 1 m has a shadow of 0.8 m. A house has a shadow of 7.2 m. How high is it?
2. A child is 1.2 m tall and has a shadow of 3 m. The shadow of a lamp post is 11 m. How high is it?
3. Your eyes are 1.5 m high, and you see the top of a wall in a mirror 1 m in front of you. The mirror is 4 m from the wall. How high is the wall?
4. Across a river, you measured $`BC = 60`$, $`CD = 20`$ and $`DE = 26`$ m. How wide is it?
5. A ramp rises 0.5 m over 6 m on the ground. How high is it 4.5 m from its start?
6. A tree of 9 m has a shadow of 12 m. How far from the tree can a person of 1.8 m stand and still be completely in its shadow?
7. A flashlight 30 cm from a card of 10 cm makes a shadow on the wall. The wall is 150 cm from the light. How high is the shadow?
8. Why does the shadow method need level ground?

:::solution Answers
1. 9. From $`\frac{x}{7.2} = \frac{1}{0.8}`$ comes $`x = 9`$, in meters.
2. 4.4. From $`\frac{x}{11} = \frac{1.2}{3}`$ comes $`x = 4.4`$, in meters.
3. 6. From $`\frac{x}{1.5} = \frac{4}{1}`$ comes $`x = 6`$, in meters.
4. 78. From $`\frac{x}{26} = \frac{60}{20}`$ comes $`x = 78`$, in meters.
5. 0.375. From $`\frac{x}{0.5} = \frac{4.5}{6}`$ comes $`x = 0.375`$, in meters.
6. 9.6. The person's own shadow would be $`1.8 \cdot 12 \div 9 = 2.4`$ long, and it has to end where the tree's shadow ends: $`12 - 2.4 = 9.6`$.
7. 50. From $`\frac{x}{10} = \frac{150}{30}`$ comes $`x = 50`$, in centimeters.
8. Without it, the angle between tree and shadow isn't the same as the one between stick and shadow, and the triangles aren't similar.
:::

## Self-check

> [!CHECK]
> - Which two angles are equal in the shadow method?
> - Why must both shadows be measured at the same time?
> - Which points match in the drawing with the river?

## Checkpoint

Lengths grow by the scale factor. What about the paint you need, or the weight? [GE32](/tracks/geometry/ge32-twice-as-large).
