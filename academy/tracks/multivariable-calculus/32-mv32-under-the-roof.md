---
title: "MV32: Under the roof"
group: "Unit 3: Double and triple integrals"
summary: How much space is under a surface? Fill it with boxes and count.
---
## What you'll learn

- what a double integral is
- how to get close to it with a few boxes
- what it means if the surface goes below the ground

## A tent with a crooked roof

A square of 2 by 2 meters has a roof above it. At the point $`(x, y)`$, it's $`z = 1 + xy`$ meters high. How much air is in there?

```graph
alt: The roof z = 1 + xy above the square from (0, 0) to (2, 2). It's 1 high at three corners and 5 high at the far one.
title: A roof over a square
view: 215, 30, 0.6
x: -1.9..1.4
y: -0.3..4.3
surface 1 + x*y for x in 0..2, y in 0..2
polygon (0, 0, 0) (2, 0, 0) (2, 2, 0) (0, 2, 0)
segment (2, 2, 0) (2, 2, 5)
segment (2, 0, 0) (2, 0, 1)
segment (0, 2, 0) (0, 2, 1)
segment (0, 0, 0) (0, 0, 1)
```

If the roof were flat, you'd multiply: area times height. But this one is 1 meter high at one corner and 5 meters at the opposite one.

You've seen this problem before. For the area under a curve, you took thin strips, because a thin strip is almost a rectangle ([CA33](/tracks/calculus/ca33-thin-rectangles)). Now take thin **towers**.

## Four boxes

Cut the square into 4 smaller ones, each 1 by 1. On each of them, put a box that's as high as the roof above its **middle**:

```graph
alt: The same roof as four boxes. Their heights are 1.25, 1.75, 1.75 and 3.25.
title: Four boxes instead
view: 215, 30, 0.6
x: -1.9..1.4
y: -0.3..3.4
polygon (1, 1, 3.25) (2, 1, 3.25) (2, 2, 3.25) (1, 2, 3.25)
polygon (1, 1, 0) (1, 2, 0) (1, 2, 3.25) (1, 1, 3.25)
polygon (1, 1, 0) (2, 1, 0) (2, 1, 3.25) (1, 1, 3.25)
polygon (1, 0, 1.75) (2, 0, 1.75) (2, 1, 1.75) (1, 1, 1.75)
polygon (1, 0, 0) (1, 1, 0) (1, 1, 1.75) (1, 0, 1.75)
polygon (1, 0, 0) (2, 0, 0) (2, 0, 1.75) (1, 0, 1.75)
polygon (0, 1, 1.75) (1, 1, 1.75) (1, 2, 1.75) (0, 2, 1.75)
polygon (0, 1, 0) (0, 2, 0) (0, 2, 1.75) (0, 1, 1.75)
polygon (0, 1, 0) (1, 1, 0) (1, 1, 1.75) (0, 1, 1.75)
polygon (0, 0, 1.25) (1, 0, 1.25) (1, 1, 1.25) (0, 1, 1.25)
polygon (0, 0, 0) (0, 1, 0) (0, 1, 1.25) (0, 0, 1.25)
polygon (0, 0, 0) (1, 0, 0) (1, 0, 1.25) (0, 0, 1.25)
```

| Middle | Height |
|---|---|
| $`(0.5, 0.5)`$ | $`1 + 0.25 = 1.25`$ |
| $`(0.5, 1.5)`$ | $`1 + 0.75 = 1.75`$ |
| $`(1.5, 0.5)`$ | $`1 + 0.75 = 1.75`$ |
| $`(1.5, 1.5)`$ | $`1 + 2.25 = 3.25`$ |

The heights add up to 8, and every bottom has the area 1. So the volume is about $`8 \cdot 1 = 8`$ cubic meters.

## More and more boxes

With 100 boxes, or a million, the steps in the roof disappear. The number that the sums come closer and closer to is the **double integral**:

```math
\iint_D f(x, y) \, dA
```

- $`D`$ is the region on the ground.
- $`dA`$ is the tiny area at the bottom of one tower.
- $`f(x, y)`$ is its height, so $`f(x, y) \, dA`$ is its volume.
- The two signs say: add them all up, in both directions.

> **A double integral adds up height times a tiny area, over a whole region. If $`f`$ is positive, it's the volume under the surface.**

For every continuous function on a region with an edge, the sums settle on one number, no matter how you cut.

## Below the ground

If $`f`$ is negative, the "height" of a box is negative, and its volume counts with a minus. So the integral is what's above the ground **minus** what's below. For $`f = x`$ on a square around the origin, both parts are equally large, and the integral is 0.

You can use this. If one half of a region is the mirror image of the other, and the function just changes its sign there, the integral is 0, and you don't have to calculate anything.

> [!PITFALL]
> The integral has the units of $`f`$ **times an area**. If $`f`$ is a height in meters, you get cubic meters. If $`f`$ is people per square kilometer, you get people.

> [!TIP]
> `gridsum(1 + x*y, (x, 0, 2, 2), (y, 0, 2, 2))` ([try it](/math#gridsum%281%20%2B%20x%2Ay%2C%20%28x%2C%200%2C%202%2C%202%29%2C%20%28y%2C%200%2C%202%2C%202%29%29)) builds the four boxes. Make the last number in both brackets larger, and watch the sum.

## Practice

1. A flat roof is 3 m high, above a floor of 4 m by 5 m. How large is $`\iint_D 3 \, dA`$?
2. $`f = x + y`$ on the square from $`(0, 0)`$ to $`(2, 2)`$. How high is the roof above the middle of the square?
3. What does one single box give?
4. Take four boxes. What do their four heights add up to?
5. And the volume from four boxes?
6. $`f = xy`$ on the rectangle $`0 \le x \le 4`$, $`0 \le y \le 2`$. What does one box give?
7. How large is $`\iint_D 1 \, dA`$, if $`D`$ is a circle with the radius 3?
8. $`D`$ is the square $`-1 \le x \le 1`$, $`-1 \le y \le 1`$. How large is $`\iint_D x^3 \, dA`$?
9. A field is 2 km by 3 km, and there are 50 sheep on every square kilometer. How many sheep is that?

:::solution Answers
1. $`60`$. Area times height: $`20 \cdot 3`$
2. $`2`$. The middle is $`(1, 1)`$.
3. $`8`$. The area is 4, and the height 2.
4. $`8`$. $`1 + 2 + 2 + 3`$
5. $`8`$. Each bottom has the area 1. For a slanted plane, every number of boxes gives the exact value.
6. $`16`$. The area is 8, and the height in the middle, at $`(2, 1)`$, is 2.
7. $`9\pi`$. A roof of the height 1 has a volume that's as large as the area below it.
8. $`0`$. The left half and the right half cancel each other out.
9. $`300`$. $`50 \cdot 6`$, a double integral of a constant
:::

## Self-check

> [!CHECK]
> - What do $`f(x, y)`$ and $`dA`$ stand for?
> - Why does the middle of a box give a better height than one of its corners?
> - When is a double integral 0, although the function isn't?

## Checkpoint

Boxes give you a good guess. For the exact number, nobody adds a million of them. There's a way that only needs what you know already: [MV33](/tracks/multivariable-calculus/mv33-slice-the-loaf).
