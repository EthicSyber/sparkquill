---
title: "GE47: Products of pieces"
group: "Unit 6: Circles"
summary: Multiply the two pieces of one chord. Every other chord through the same point gives the same number.
---
## What you'll learn

- how two crossing chords cut each other
- the same for secants and tangents from outside
- how to find the radius of an arch

## Two chords

The chords $`AB`$ and $`CD`$ cross at $`P`$. Move the second one and watch the products:

```graph
alt: A circle with two chords that cross at P. A slider turns the second chord. The product of its pieces, P C times P D, always equals P A times P B.
grid: none
x: -5.8..5.8
y: -5.8..5.8
slider w = 70 (15..165 step 5)
point P = (1, 0)
circle (0, 0) 5
point A = (-5, 0)
point B = (5, 0)
point C = (1 + (-cos(w°) - sqrt(cos(w°)^2 + 24))*cos(w°), (-cos(w°) - sqrt(cos(w°)^2 + 24))*sin(w°))
point D = (1 + (-cos(w°) + sqrt(cos(w°)^2 + 24))*cos(w°), (-cos(w°) + sqrt(cos(w°)^2 + 24))*sin(w°))
segment A B
segment C D
show "PA" = dist(P, A)
show "PB" = dist(P, B)
show "PA · PB" = dist(P, A)*dist(P, B)
show "PC" = dist(P, C)
show "PD" = dist(P, D)
show "PC · PD" = dist(P, C)*dist(P, D)
```

> **If two chords cross at $`P`$, then $`PA \cdot PB = PC \cdot PD`$.**

| Step | Reason |
|---|---|
| 1. $`\angle PAC = \angle PDB`$ | inscribed angles over the same arc, $`BC`$ |
| 2. $`\angle APC = \angle DPB`$ | vertical angles |
| 3. $`\triangle APC \sim \triangle DPB`$ | AA |
| 4. $`\frac{PA}{PD} = \frac{PC}{PB}`$ | matching sides |
| 5. $`PA \cdot PB = PC \cdot PD`$ | cross multiply |

*$`PA`$ is 6, $`PB`$ is 4 and $`PC`$ is 3. How long is $`PD`$?*

```math
\begin{aligned}
6 \cdot 4 &= 3x && \text{multiply} \\
24 &= 3x && \text{divide by 3} \\
8 &= x
\end{aligned}
```

## From outside

The same holds when $`P`$ lies outside, and the two lines are secants. $`PA`$ and $`PB`$ are then the distances from $`P`$ to the **two points** where the line meets the circle:

> **For two secants from $`P`$, $`PA \cdot PB = PC \cdot PD`$.**

*A secant from $`P`$ meets the circle after 5 and after 12. Another one meets it after 4. Where does it leave the circle?* $`5 \cdot 12 \div 4 = 15`$, so after 15.

> [!PITFALL]
> Outside, both distances start at $`P`$. If the chord on the first secant is 7 long and starts 5 away from $`P`$, the pieces are 5 and **12**, not 5 and 7.

## A tangent

Turn a secant until it just touches the circle. Its two points move together into one, and both distances become the length of the tangent:

> **If $`PT`$ is a tangent, $`PT^2 = PA \cdot PB`$.**

*A tangent from $`P`$ is 6 long. A secant from $`P`$ meets the circle after 4. How long is the chord on it?* From $`6^2 = 4 \cdot PB`$ comes $`PB = 9`$, so the chord is $`9 - 4 = 5`$ long.

## The radius of an arch

*An arch is 24 m wide and 6 m high in the middle. What's the radius of its circle?*

```graph
alt: An arch, drawn as part of a circle. The level chord A B has two halves of 12. In the middle, the arch is 6 high. The line goes on down through the whole circle.
title: 12 · 12 = 6 · ?
grid: none
x: -17..17
y: -26..9
point A = (-12, 0)
point B = (12, 0)
point M = (0, 0)
point C = (0, 6)
point D = (0, -24)
circle (0, -9) 15
segment A B
segment C D
equal A M
equal M B
angle C M B
text (-6, -1.6) "12"
text (6, -1.6) "12"
text (-1.4, 2.6) "6"
text (-1.4, -12) "?"
```

The line through the middle goes through the center, so it's a diameter. Two chords cross at $`M`$:

```math
\begin{aligned}
6x &= 12 \cdot 12 && \text{multiply} \\
6x &= 144 && \text{divide by 6} \\
x &= 24
\end{aligned}
```

The diameter is $`6 + 24 = 30`$ m, and the radius is 15 m. A carpenter needs no more than a tape measure for that.

> [!TIP]
> Inside, outside, touching: it's always distance to the first point times distance to the second. One rule is enough to remember.

## Practice

In 1 to 3, two chords cross at $`P`$.

1. $`PA`$ is 9, $`PB`$ is 2 and $`PC`$ is 6. How long is $`PD`$?
2. $`PA`$ is 5, $`PB`$ is 8 and $`PC`$ is 4. How long is the chord $`CD`$?
3. $`PA`$ is $`x`$, $`PB`$ is 12, $`PC`$ is 4 and $`PD`$ is $`x + 6`$. How long is $`PA`$?
4. A secant from $`P`$ meets the circle after 3 and after 16. Another one meets it first after 6. How far from $`P`$ is its second point?
5. A secant from $`P`$ meets the circle after 4 and after 25. How long is the tangent from $`P`$?
6. A tangent from $`P`$ is 12 long. A secant meets the circle first after 8. How long is the chord on it?
7. An arch is 16 m wide and 4 m high. What's the radius of its circle?
8. A chord is cut into 3 and 12 by a second one. The second one is cut in half. How long is it?

:::solution Answers
1. 3, because $`9 \cdot 2 \div 6 = 3`$.
2. 14. $`PD`$ is $`5 \cdot 8 \div 4 = 10`$, and $`4 + 10 = 14`$.
3. 3. From $`12x = 4(x + 6)`$ comes $`x = 3`$.
4. 8, because $`3 \cdot 16 \div 6 = 8`$.
5. 10, because $`\sqrt{4 \cdot 25} = 10`$.
6. 10. The second point is $`12^2 \div 8 = 18`$ away, and $`18 - 8 = 10`$.
7. 10. The rest of the diameter is $`8 \cdot 8 \div 4 = 16`$, and $`(4 + 16) \div 2 = 10`$.
8. 12. Each half is $`\sqrt{3 \cdot 12} = 6`$ long, and $`2 \cdot 6 = 12`$.
:::

## Self-check

> [!CHECK]
> - Which triangles are similar when two chords cross?
> - Which two distances do you multiply for a secant?
> - How do you find the radius of an arch?

## Checkpoint

You can measure every straight line in a circle. Now for the round one: how long is the way around? [GE48](/tracks/geometry/ge48-pi).
