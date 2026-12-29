---
title: "AB35: How to hold a cube"
group: "Unit 3: Groups at work"
summary: A die can lie on the table in 24 ways. There are only five solids like this, and only three groups behind them.
---
## What you'll learn

- the turns of the five regular solids
- the kinds of turns of a cube
- how many different dice there are

## Five solids

In a regular solid, all faces are the same regular polygon, and every corner looks the same. There are only five. To count the turns, put any face at the bottom, and turn the solid on it:

| Solid | Faces | Ways to turn a face | Turns |
|---|---|---|---|
| tetrahedron | 4 triangles | 3 | 12 |
| cube | 6 squares | 4 | 24 |
| octahedron | 8 triangles | 3 | 24 |
| dodecahedron | 12 pentagons | 5 | 60 |
| icosahedron | 20 triangles | 3 | 60 |

It's no accident that some numbers are there twice. Put a dot in the middle of each face of a cube, and connect neighbors. You get an octahedron. Whatever turns the cube, turns the octahedron inside. So they have the same group. The dodecahedron and the icosahedron are such a pair, too.

A football with 12 pentagons and 20 hexagons is cut from an icosahedron. So it has the same 60 turns.

## The 24 turns of a cube

Every turn of a solid has an axis. For the cube, there are three kinds:

| Axis through | How many axes | Turned by | Turns |
|---|---|---|---|
| nothing moves | | 0° | 1 |
| the middles of two faces | 3 | 90° or 270° | 6 |
| the middles of two faces | 3 | 180° | 3 |
| two opposite corners | 4 | 120° or 240° | 8 |
| the middles of two opposite edges | 6 | 180° | 6 |

```math
1 + 6 + 3 + 8 + 6 = 24
```

Hold a cube at two opposite corners and turn it by a third. That's the one that surprises people.

## Which group is it?

24 is $`4!`$. Is it $`S_4`$? Then the turns have to move 4 things in all possible ways. Which 4 things? The four long **diagonals** from corner to corner.

> Each turn moves the diagonals. Suppose one keeps all four in place, maybe turned around. If it turned all of them around, every corner would go to the opposite one, and that's a mirror, not a turn. If it turns some around and others not, two neighbors would be torn apart. So it's $`e`$. That means that different turns move the diagonals differently, and with 24 turns, every order is there. ∎

So the turns of a cube are $`S_4`$. The tetrahedron has $`A_4`$, and the two large solids have $`A_5`$, with 60 members.

## How many dice?

Write the numbers 1 to 6 on a cube. There are $`6! = 720`$ ways. But if you turn a die, it's still the same die. Each die shows up 24 times. So there are $`\frac{720}{24} = 30`$ different dice.

On a real die, opposite sides add up to 7. How many are left? Put 1 at the bottom. Then 6 is on top. Turn the die until 2 looks at you, and 5 is behind. Now only 3 and 4 are open: left or right. That's **2** dice, and they're mirror images.

> [!PITFALL]
> Dividing by 24 only worked because no turn keeps a numbered die, except $`e`$. If two faces have the same color, a turn can keep the whole cube, and the division goes wrong. The next lesson repairs it.

> [!TIP]
> `solid(6)` ([try it](/math#solid%286%29)) lists the turns of a cube. It takes 4, 6, 8, 12 or 20 faces.

## Practice

1. How many half turns does a cube have?
2. How many turns of a cube have the order 3?
3. How many turns of a tetrahedron have the order 3?
4. How many turns does an icosahedron have?
5. How many of them keep a given edge?
6. How many different ways are there to number a die with 4 faces from 1 to 4?
7. And with 8 faces from 1 to 8?
8. How many ways are there to number the 6 sides of a hexagon from 1 to 6, if you can only turn it?
9. A cube has a dot on one face and nothing else. In how many different ways can it lie on the table, if you see all sides?

:::solution Answers
1. $`9`$. 3 around the faces and 6 around the edges.
2. $`8`$. They go around the corners.
3. $`8`$. 4 axes, and two thirds for each.
4. $`60`$. $`20 \cdot 3 = 60`$.
5. $`2`$. It has 30 edges, and $`\frac{60}{30} = 2`$.
6. $`2`$. $`\frac{4!}{12} = 2`$.
7. $`1680`$. $`\frac{8!}{24} = 1680`$.
8. $`120`$. $`\frac{6!}{6} = 120`$.
9. $`6`$. Only the place of the dot counts: that's the orbit of a face.
:::

## Self-check

> [!CHECK]
> - How do you count the turns of a solid without listing them?
> - Which three kinds of axes does a cube have?
> - Which four things show that the group of the cube is $`S_4`$?
