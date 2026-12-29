---
title: "AB0: Back in its place"
group: "Unit 1: Symmetry and groups"
summary: Pick something up, move it, put it down. If nobody can tell, you found a symmetry.
---
## What you'll learn

- what a symmetry is
- how to count the symmetries of a shape
- why doing nothing counts, too

## Can anyone tell?

Cut a triangle with three equal sides out of cardboard, and lay it on a sheet of paper. Draw a line around it. Now close your eyes. A friend picks up the triangle, turns it or flips it over, and puts it back into its outline.

You open your eyes. Did anything happen? You can't tell. The triangle looks exactly as before.

> [!NOTE]
> A **symmetry** of a shape is a way to put it back into its own outline.

To see what happened, write small numbers on the corners:

```graph
alt: Three triangles with the numbers 1, 2 and 3 at their corners. At the start, 1 is at the top, 2 on the left and 3 on the right. After a turn to the left by 120 degrees, 3 is at the top, 1 on the left and 2 on the right. After a flip from side to side, 1 stays at the top, and 2 and 3 have changed places.
title: Three of the six ways
grid: none
x: -2..10
y: -2.5..2
segment (0, 1.2) (-1.0392, -0.6)
segment (-1.0392, -0.6) (1.0392, -0.6)
segment (1.0392, -0.6) (0, 1.2)
text (0, 1.584) "1"
text (-1.3718, -0.792) "2"
text (1.3718, -0.792) "3"
text (0, -2.1) "start"
segment (4, 1.2) (2.9608, -0.6)
segment (2.9608, -0.6) (5.0392, -0.6)
segment (5.0392, -0.6) (4, 1.2)
text (4, 1.584) "3"
text (2.6282, -0.792) "1"
text (5.3718, -0.792) "2"
text (4, -2.1) "turned"
segment (8, 1.2) (6.9608, -0.6)
segment (6.9608, -0.6) (9.0392, -0.6)
segment (9.0392, -0.6) (8, 1.2)
text (8, 1.584) "1"
text (6.6282, -0.792) "3"
text (9.3718, -0.792) "2"
text (8, -2.1) "flipped"
```

## Count them

How many ways are there? Put corner 1 down first. It can go to any of the **3** places. Its neighbor, corner 2, can then go to the left of it or to the right. That's **2** ways. After that, the triangle is fixed, and corner 3 has no choice.

```math
3 \cdot 2 = 6
```

Here they are:

- three **turns**: by 0°, 120° and 240°
- three **flips**, each one over a line through a corner and the middle of the opposite side

A turn by 360° isn't a new one. Every corner ends up where it was, just as with a turn by 0°. For a symmetry, only the result matters, and not the way there.

> [!PITFALL]
> Don't forget the turn by 0°. **Doing nothing** is a symmetry: the shape is in its outline afterwards. It seems silly now, but soon we can't do without it, like the 0 when you add.

## More corners

A polygon whose sides and angles are all equal is called **regular**. For $`n`$ corners, the same thought works: corner 1 has $`n`$ places, and corner 2 has 2 sides to choose from.

> [!NOTE]
> A regular polygon with $`n`$ corners has $`2n`$ symmetries: $`n`$ turns and $`n`$ flips.

## Less regular things

A shape can have fewer symmetries.

| Shape | Symmetries | Which ones |
|---|---|---|
| rectangle that isn't a square | 4 | nothing, a half turn, two flips |
| the letter A | 2 | nothing, a flip from side to side |
| the letter S | 2 | nothing, a half turn |
| the letter F | 1 | nothing |
| circle | endless | every turn, and a flip over every line through the middle |

So everything has at least one symmetry. The more it has, the more regular it looks to us.

## In space

A cube can be put back into its box, too, this time with turns only. Any of its 8 corners can go to the front at the top right. Then you can still turn the cube around that corner in 3 ways, because 3 edges meet there.

```math
8 \cdot 3 = 24
```

Snowflakes, crystals, wallpaper, molecules and even the laws of physics have symmetries. This track is about what they have in common. You'll find out that they calculate with each other, almost like numbers.

> [!TIP]
> `symmetries(3)` ([try it](/math#symmetries%283%29)) lists all six ways for the triangle. The page shows you where each corner goes.

## Practice

How many symmetries does it have? In the plane, turns and flips both count.

1. A square
2. A regular hexagon, with 6 corners
3. The letter H
4. The letter N
5. The letter R

And now:

6. A regular pentagon has 5 corners. By how many degrees is its smallest turn?
7. A regular polygon has 18 symmetries. How many corners does it have?
8. A regular polygon looks the same after a turn by 45°, and no smaller turn works. How many symmetries does it have?
9. A tetrahedron is a pyramid with 4 corners and 4 equal triangles. How many ways are there to put it back into its box with turns? Count like for the cube.

:::solution Answers
1. $`8`$, 4 turns and 4 flips.
2. $`12`$, 6 turns and 6 flips.
3. $`4`$: nothing, a half turn, and flips over the upright and the level line.
4. $`2`$: nothing and a half turn.
5. $`1`$. Only doing nothing works.
6. $`72`$ degrees, because $`\frac{360}{5} = 72`$.
7. $`9`$, because $`2 \cdot 9 = 18`$.
8. $`16`$. $`\frac{360}{45} = 8`$ corners, and $`2 \cdot 8 = 16`$.
9. $`12`$. There are 4 corners, and 3 edges meet at each one: $`4 \cdot 3 = 12`$.
:::

## Self-check

> [!CHECK]
> - What's a symmetry?
> - Why does a triangle with equal sides have 6 of them?
> - Which symmetry does every shape have?
