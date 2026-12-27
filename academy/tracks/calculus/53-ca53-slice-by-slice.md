---
title: "CA53: Slice by slice"
group: "Unit 4: More ways to integrate"
summary: A volume is the sum of its slices.
---
## What you'll learn

- how to get a volume from the area of a slice
- why a cone is a third of a cylinder
- the volume of anything a lathe can turn

## From slices to a volume

You get an area by adding up thin strips. You get a **volume** by adding up thin slices, like a loaf of bread. A slice at the place $`x`$ has the area $`A(x)`$ and the thickness $`dx`$:

```math
V = \int_a^b A(x) \, dx
```

*A pyramid is 6 high and has a square base with sides of 4. What's its volume?* Measure $`x`$ from the tip downward. The slice at $`x`$ is a square, and its side grows evenly from 0 to 4, so it's $`\frac{4x}{6} = \frac{2x}{3}`$:

```math
V = \int_0^6 \left(\frac{2x}{3}\right)^2 dx = \left[\frac{4x^3}{27}\right]_0^6 = 32
```

That's a third of the box around it, $`\frac{1}{3} \cdot 16 \cdot 6`$. In [GE59](/tracks/geometry/ge59-pyramids-and-cones) you had to believe that third. Now you know where it comes from: it's the 3 in $`\frac{x^3}{3}`$.

## Spin it

Take the area below $`y = \sqrt{x}`$ from 0 to 4, and spin it around the x-axis. The result is a **solid of revolution**, here a kind of bowl on its side. Each slice is a **disc**, and its radius is the height of the curve:

```graph
alt: The curve root of x from 0 to 4 and its mirror image below the axis. Together they are the outline of a solid. Two flat ellipses, at x = 2 and at the open end x = 4, show discs.
title: The radius of each disc is the height of the curve
x: -0.5..5
y: -2.6..2.6
xstep: 1
ystep: 1
y = sqrt(x) for 0..4
y = -sqrt(x) for 0..4
curve (4 + 0.45*cos(t), 2*sin(t)) for t in 0..2pi
dashed curve (2 + 0.32*cos(t), sqrt(2)*sin(t)) for t in 0..2pi
segment (2, 0) (2, sqrt(2))
text (2.25, 0.7) "r"
```

```math
V = \int_a^b \pi \left(f(x)\right)^2 \, dx
```

For the root, the square is a gift:

```math
V = \int_0^4 \pi \left(\sqrt{x}\right)^2 \, dx = \pi \int_0^4 x \, dx = 8\pi
```

## The ball

Spin the half circle $`y = \sqrt{r^2 - x^2}`$, and you get a ball:

```math
V = \int_{-r}^r \pi \left(r^2 - x^2\right) dx = \pi \left[r^2 x - \frac{x^3}{3}\right]_{-r}^r = \frac{4}{3} \pi r^3
```

One line, for a result that Archimedes was so proud of that he wanted it on his gravestone ([GE60](/tracks/geometry/ge60-spheres)).

## A trumpet without an end

Spin $`y = \frac{1}{x}`$ from 1 to infinity. The trumpet is infinitely long, but it holds only

```math
V = \int_1^{\infty} \frac{\pi}{x^2} \, dx = \pi
```

You could fill it with a bit more than 3 liters of paint, if a unit is 10 centimeters. Remember that number. In [CA55](/tracks/calculus/ca55-how-long-is-a-curve) it leads to a strange question.

> [!PITFALL]
> Square first, then integrate. $`\pi \int f^2 \, dx`$ isn't the same as $`\pi \left(\int f \, dx\right)^2`$.

> [!TIP]
> [`volume(sqrt(x), 0, 4)`](/math#volume%28sqrt%28x%29%2C%200%2C%204%29) spins an area around the x-axis and shows the slice.

## Practice

In problems 1 to 5, the area below the curve spins around the x-axis.

1. $`y = x^2`$ from 0 to 1
2. $`y = 2x`$ from 0 to 3
3. $`y = \sqrt{\sin x}`$ from 0 to $`\pi`$
4. $`y = e^x`$ from 0 to 1
5. $`y = \dfrac{1}{x}`$ from 1 to 4
6. What's the volume of a ball with the radius 3?
7. The slices of a tent are squares with the side $`4 - x`$, for $`x`$ from 0 to 4. What's its volume?
8. A ball with the radius 5 is cut 3 from its center. How large is the smaller piece?

:::solution Answers
1. $`\dfrac{\pi}{5}`$
2. $`36\pi`$, a cone.
3. $`2\pi`$
4. $`\dfrac{\pi (e^2 - 1)}{2}`$
5. $`\dfrac{3\pi}{4}`$
6. $`36\pi`$
7. $`\dfrac{64}{3}`$
8. $`\dfrac{52\pi}{3}`$
:::

## Self-check

> [!CHECK]
> - What do you integrate to get a volume?
> - What's the area of a slice when a curve spins around the x-axis?
> - How can something infinitely long have a finite volume?

## Checkpoint

What about a solid with a hole? And one that spins around the other axis? [CA54](/tracks/calculus/ca54-rings-and-shells).
