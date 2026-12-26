---
title: "GE57: Prisms, cylinders and nets"
group: "Unit 7: Area and volume"
summary: Unfold a box, and its surface lies flat on the table.
---
## What you'll learn

- the names of solids and their parts
- how to unfold a solid into a net
- the surface of prisms and cylinders

## Solids

A **solid** takes up space. Its flat sides are **faces**, two faces meet in an **edge**, and edges meet in a **corner**. In a drawing, edges you couldn't see are dashed.

```graph
alt: A box with a width of 5, a height of 3 and a depth of 4. Hidden edges are dashed.
title: A box
grid: none
x: -1.8..9
y: -1.3..5.4
polygon (0, 0) (5, 0) (5, 3) (0, 3)
segment (5, 0) (7.2, 1.5) "4"
segment (7.2, 1.5) (7.2, 4.5)
segment (7.2, 4.5) (2.2, 4.5)
segment (5, 3) (7.2, 4.5)
segment (0, 3) (2.2, 4.5)
dashed segment (2.2, 1.5) (0, 0)
dashed segment (2.2, 1.5) (7.2, 1.5)
dashed segment (2.2, 1.5) (2.2, 4.5)
text (2.3, -0.95) "5"
text (-1.1, 1.2) "3"
```

A **prism** has two congruent, parallel faces, the **bases**, and rectangles all around. A box is a prism with a rectangle as its base. A tent is one with a triangle. A **cylinder** is built the same way, with circles as its bases. The distance between the bases is the **height**.

> [!PITFALL]
> The base isn't always at the bottom. A tent lies on one of its rectangles, and its triangles are at the front and at the back. The bases are the two faces that are congruent and parallel, wherever they are.

## Unfold it

Cut a box along some edges and lay it flat. That's its **net**. The **surface area** is the area of the net, and that's flat land again.

```graph
alt: The net of the box: four rectangles in a row, 5, 4, 5 and 4 wide and 3 high. Above and below the first one lies a rectangle of 5 by 4.
title: The same box, unfolded
grid: none
x: -1.5..19.5
y: -5.2..8
polygon (0, 0) (5, 0) (5, 3) (0, 3)
polygon (5, 0) (9, 0) (9, 3) (5, 3)
polygon (9, 0) (14, 0) (14, 3) (9, 3)
polygon (14, 0) (18, 0) (18, 3) (14, 3)
polygon (0, 3) (5, 3) (5, 7) (0, 7)
polygon (0, -4) (5, -4) (5, 0) (0, 0)
text (1.9, 4.7) "5 by 4"
text (1.9, 1.2) "5 by 3"
text (6, 1.2) "4 by 3"
text (10.9, 1.2) "5 by 3"
text (15, 1.2) "4 by 3"
text (1.9, -2.3) "5 by 4"
```

```math
2 \cdot 5 \cdot 4 + 2 \cdot 5 \cdot 3 + 2 \cdot 4 \cdot 3 = 94
```

Look at the four rectangles in the row. Together they're **one** long rectangle. It's as high as the box, and as long as the way around the base. That works for every prism:

> **The surface of a prism is two bases plus perimeter times height:** $`S = 2B + p \cdot h`$.

$`B`$ is the area of the base, and $`p`$ is its perimeter. Here, $`2 \cdot 20 + 18 \cdot 3 = 94`$ again.

## Unroll a can

Cut the label of a can and unroll it. It's a rectangle: as high as the can, and as long as the circumference.

```graph
alt: A cylinder with the radius r and the height h, and next to it its label, unrolled: a rectangle as high as the cylinder.
title: The label is a rectangle
grid: none
x: -3..17.5
y: -2..5.4
curve (2*cos(t), 4 + 0.6*sin(t)) for t in 0..2pi
curve (2*cos(t), 0.6*sin(t)) for t in pi..2pi
dashed curve (2*cos(t), 0.6*sin(t)) for t in 0..pi
segment (-2, 0) (-2, 4)
segment (2, 0) (2, 4)
segment (0, 4) (2, 4) "r"
text (2.2, 1.8) "h"
polygon (4, 0) (16.566, 0) (16.566, 4) (4, 4)
text (9.4, -1.3) "2πr"
```

> **The surface of a cylinder is** $`S = 2\pi r^2 + 2\pi r h`$.

It's the same rule as for the prism, with the circle as the base.

*A can has a radius of 4 cm and is 10 cm high:*

```math
2 \cdot \pi \cdot 4^2 + 2 \cdot \pi \cdot 4 \cdot 10 = 112\pi
```

That's about 352 cm² of metal.

> [!TIP]
> Ask which faces are really there. A pipe has no bases, a glass has one, and a can has two. For the walls of a room you want neither the floor nor the ceiling.

## Practice

1. A box is 6 by 5 by 2. How large is its surface?
2. A cube has edges of 7. How large is its surface?
3. The base of a prism is a right triangle with sides of 3, 4 and 5. The prism is 10 high. How large is its surface?
4. A cylinder has a radius of 3 and a height of 7. How large is its surface? Leave $`\pi`$ in your answer.
5. How many faces, edges and corners does a prism with a hexagon as its base have?
6. A cube has a surface of 150. How long is an edge?
7. A room is 5 m by 4 m and 2.5 m high. How large are its walls together?
8. A paint roller is 25 cm long and has a radius of 4 cm. How many square centimeters does it paint in one turn? Round to a whole number.
9. A box has a surface of 148. It's 6 long and 4 wide. How high is it?

:::solution Answers
1. 104, because $`2 \cdot 30 + 22 \cdot 2 = 104`$.
2. 294. It has 6 faces: $`6 \cdot 7^2 = 294`$.
3. 132. The base has $`\frac{1}{2} \cdot 3 \cdot 4 = 6`$, and $`2 \cdot 6 + 12 \cdot 10 = 132`$.
4. $`60\pi`$, because $`2 \cdot \pi \cdot 3^2 + 2 \cdot \pi \cdot 3 \cdot 7 = 60\pi`$.
5. 8 faces, 18 edges and 12 corners: $`6 + 2 = 8`$, $`3 \cdot 6 = 18`$ and $`2 \cdot 6 = 12`$.
6. 5. One face has $`150 \div 6 = 25`$, and $`\sqrt{25} = 5`$.
7. 45 m², because $`18 \cdot 2.5 = 45`$.
8. 628, because $`2 \cdot \pi \cdot 4 \cdot 25 \approx 628`$.
9. 5. From $`2 \cdot 24 + 20x = 148`$ comes $`x = 5`$.
:::

## Self-check

> [!CHECK]
> - How do you recognize the bases of a prism?
> - Which rectangle do the sides of a prism make when you unfold them?
> - Why does the circumference turn up in the surface of a can?

## Checkpoint

You know how much metal the can needs. How much soup goes in? [GE58](/tracks/geometry/ge58-volume).
