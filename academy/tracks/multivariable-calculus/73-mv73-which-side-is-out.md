---
title: "MV73: Which side is out"
group: "Unit 5: Flux and the big theorems"
summary: A surface with two sides needs a front. Not every surface has two.
---
## What you'll learn

- how to choose a side of a surface
- how the edge and the normal belong together
- what's strange about a Möbius strip

## Front and back

A net in a river has two sides. If you count what flows through, you have to say which direction gets the plus. On a surface, you say it with the normal: **the side where it sticks out is the front**.

At each point, there are two arrows of length 1 that stand at a right angle: $`\vec{n}`$ and $`-\vec{n}`$. Choose one, and keep to that side everywhere. That's called an **orientation**.

- For a graph, people usually take the one that points **up**: $`(-f_x, -f_y, 1)`$.
- For a closed surface, such as a sphere or a box, they take the one that points **out**.
- For everything else, someone has to tell you.

If your cross product points to the wrong side, change its sign.

## The edge follows

If a surface has an edge, its direction is fixed as soon as you've chosen the front:

> **Walk along the edge with your head in the direction of the normal. Then the surface has to be on your left.**

Or take your right hand: if the thumb points along the normal, the fingers show the way around. For a flat disk with the normal up, seen from above, that's counterclockwise. It's the same rule as in Green's theorem.

A sphere has no edge at all. Nor does a torus. Such surfaces are called **closed**.

## A surface with one side

Take a strip of paper, twist it by half a turn, and glue the ends together. That's a **Möbius strip**.

```graph
alt: A Möbius strip: a band that's twisted by half a turn before its ends are joined. A slider moves a point along the middle line.
title: Walk around once, and up is down
slider a = 35 (0..360 step 5)
view: a, 35
x: -3.0..3.0
y: -2.1..2.2
slider b = 0 (0..720 step 20)
surface ((2 + v*cos(u/2))*cos(u), (2 + v*cos(u/2))*sin(u), v*sin(u/2)) for u in 0..2pi, v in -0.6..0.6
vector (2cos(b*pi/180), 2sin(b*pi/180), 0) (2cos(b*pi/180) - 0.9sin(b*pi/360)*cos(b*pi/180), 2sin(b*pi/180) - 0.9sin(b*pi/360)*sin(b*pi/180), 0.9cos(b*pi/360))
```

Follow the arrow once around, 360 degrees. It comes back upside down! After two rounds, it's right again. So there's no way to choose a front: this surface only has **one** side. An ant can walk to every place on it without crossing the edge.

You can't count a flow through a Möbius strip. All the theorems in this unit are about surfaces with two sides.

> [!PITFALL]
> The formula doesn't know which side you want. Always put in one point, and look where the arrow points.

> [!TIP]
> `surfacenormal((sin(p)*cos(t), sin(p)*sin(t), cos(p)), (pi/2, 0))` ([try it](/math#surfacenormal%28%28sin%28p%29%2Acos%28t%29%2C%20sin%28p%29%2Asin%28t%29%2C%20cos%28p%29%29%2C%20%28pi%2F2%2C%200%29%29)): the point is $`(1, 0, 0)`$, and so is the normal. So it points out.

## Practice

1. Does $`(-2x, -2y, 1)`$ point up or down?
2. What's the other normal of length 1, if one is $`(0, 0, 1)`$?
3. Which normal of length 1 points up from the plane $`z = 2x + 2y`$?
4. A flat disk has its normal up. You look at it from above. Which way around does the edge run?
5. The same disk, but you look at it from below. Which way around does the edge run now?
6. Which side do people choose for a closed surface?
7. How many edges does a tube without lids have?
8. How many edges does a Möbius strip have?
9. At $`p = \pi`$, a sphere has its south pole. Which normal of length 1 points out there?

:::solution Answers
1. Up. The last part is positive.
2. $`(0, 0, -1)`$
3. $`(-\frac{2}{3}, -\frac{2}{3}, \frac{1}{3})`$. $`(-2, -2, 1)`$ has the length 3.
4. Counterclockwise
5. Clockwise. It's the same way, seen from the other side.
6. The outside
7. $`2`$. One at the top and one at the bottom
8. $`1`$. Follow it with your finger: it goes around twice.
9. $`(0, 0, -1)`$. Out is down there.
:::

## Self-check

> [!CHECK]
> - What does it mean to choose an orientation?
> - How do you find the direction of the edge?
> - Why does a Möbius strip have no front?

## Checkpoint

Front and back are clear, so the water may flow now. [MV74](/tracks/multivariable-calculus/mv74-through-the-net).
