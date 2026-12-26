---
title: "GE2: Angles and degrees"
group: "Unit 1: Points, lines and angles"
summary: An angle is a turn, and its size has nothing to do with how long its sides are.
---
## What you'll learn

- what an angle is, and how to name it
- how angles are measured
- the kinds of angles, from acute to straight

## Two rays from one point

An **angle** is made of two rays that start at the same point. The point is the **vertex** of the angle, and the rays are its **sides**.

The size of an angle says how far you have to **turn** one side until it lies on the other one. Think of a door: closed, a little open, wide open. The door stays the same, and only the turn changes.

```graph
alt: An angle with its vertex at B. One side goes to the right through C, the other one through A. A slider turns the side through A.
grid: none
x: -5..5
y: -0.5..5
slider a = 50 (0..180 step 5)
point B = (0, 0)
point C = (4, 0)
point A = (4*cos(a°), 4*sin(a°))
ray B A
ray B C
angle C B A
show "Degrees" = a
```

## Degrees

A full turn, all the way around, is divided into 360 parts. One of them is a **degree**, written 1°. So a full turn is 360°, half a turn is 180°, and a quarter turn is 90°:

```math
360 \div 4 = 90
```

Why 360 and not 100? It's an old choice from Babylon that stayed because 360 is easy to share: it divides evenly by 2, 3, 4, 5, 6, 8, 9, 10 and 12.

On paper you measure an angle with a **protractor**. Put its middle on the vertex, turn it until the zero line lies on one side of the angle, and read the number where the other side passes. Most protractors have two rows of numbers. Use the row that starts with 0 on your first side.

## Kinds of angles

| Name | Size | Looks like |
|---|---|---|
| **acute** | more than 0° and less than 90° | sharp, like the tip of a pencil |
| **right** | exactly 90° | the corner of a sheet of paper |
| **obtuse** | more than 90° and less than 180° | wide open |
| **straight** | exactly 180° | a line, with the vertex on it |
| **reflex** | more than 180° and less than 360° | the long way around |

A right angle isn't marked with an arc, but with a small square.

```graph
alt: Three angles next to each other. The first is 40 degrees and marked with an arc. The second is a right angle, marked with a small square. The third is 130 degrees.
title: Acute, right and obtuse
grid: none
x: 0.3..14.7
y: -0.8..4
point A = (1, 0)
point B = (4, 0)
point C = (1 + 3*cos(40°), 3*sin(40°))
segment A B
segment A C
angle B A C "40°"
point D = (6, 0)
point E = (9, 0)
point F = (6, 3)
segment D E
segment D F
angle E D F
point G = (11.5, 0)
point H = (13.8, 0)
point K = (11.5 + 2.8*cos(130°), 2.8*sin(130°))
segment G H
segment G K
angle H G K "130°"
```

> [!TIP]
> Decide whether an angle is acute or obtuse **before** you read the protractor. Then you can't pick the wrong row of numbers: an angle that is clearly sharp can't be 140°.

## Name an angle

An angle gets three letters: a point on one side, **the vertex**, and a point on the other side. The one in the first drawing is $`\angle ABC`$ or $`\angle CBA`$. The vertex always stands in the middle.

If there's only one angle at a vertex, a single letter is enough: $`\angle B`$. In a busy drawing, angles often just get numbers: $`\angle 1`$, $`\angle 2`$.

How do you write its size? Schoolbooks use $`m\angle ABC = 50^\circ`$, where the m stands for "the measure of". These lessons write $`\angle ABC = 50^\circ`$ for short.

Two angles with the same size are **congruent**, as with segments, and they get the same number of arcs.

> [!PITFALL]
> Longer sides don't make a larger angle. The sides are rays, so they go on without end anyway, and how much of them you draw is up to you. Only the turn between them counts.

## The clock

*How large is the angle between the hands of a clock at 4 o'clock?*

The 12 hours divide the full turn into equal parts, and each one is

```math
360 \div 12 = 30
```

degrees. At 4 o'clock there are four of them between the hands, so the angle is $`4 \cdot 30 = 120`$ degrees. It's obtuse.

## Practice

Acute, right, obtuse, straight or reflex?

1. 89°
2. 91°
3. 270°
4. Half a turn

Answer with a number of degrees where you're asked for a size.

5. How large is the angle between the hands of a clock at 2 o'clock?
6. How large is a fifth of a full turn?
7. An angle has the points $`P`$, $`Q`$ and $`R`$ and is called $`\angle PRQ`$. Which point is the vertex?
8. You draw the sides of a 35° angle twice as long. How large is it now?
9. How far does the minute hand of a clock turn in 25 minutes?

:::solution Answers
1. Acute, but only just.
2. Obtuse.
3. Reflex. It's three quarters of a full turn.
4. Straight, because half a turn is 180°.
5. 60°, because $`2 \cdot 30 = 60`$.
6. 72°, because $`360 \div 5 = 72`$.
7. $`R`$, because it's in the middle.
8. Still 35°. Only the turn between the sides counts.
9. 150°. It turns $`360 \div 60 = 6`$ degrees each minute, and $`25 \cdot 6 = 150`$.
:::

## Self-check

> [!CHECK]
> - Where does the vertex stand in the name of an angle?
> - What does the small square in a drawing mean?
> - Why doesn't it matter how long you draw the sides?

## Checkpoint

An angle is a number now, so you can calculate with it. That's [GE3](/tracks/geometry/ge03-angles-that-add-up).
