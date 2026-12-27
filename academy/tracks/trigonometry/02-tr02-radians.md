---
title: "TR2: Radians"
group: "Unit 1: Angles and the unit circle"
summary: Lay the radius along the circle. The angle that belongs to it is the natural unit.
---
## What you'll learn

- what a radian is
- how to change between degrees and radians
- the angles that you should know in both units

## Why not 360?

The 360 goes back to ancient Babylon. It's handy, because many numbers divide it. But the circle knows nothing of it.

Here's a unit that needs nothing but the circle. Take the radius, bend it, and lay it along the circle. The angle that it covers is **one radian**.

```graph
alt: A circle with a radius drawn to the right. A slider turns a second radius, and the arc between them is highlighted. At 1 radian the arc is as long as the radius.
title: The radius along the circle
size: equal
x: -1.6..1.6
y: -1.3..1.3
xstep: 1
ystep: 1
slider w = 1 (0..6.2 step 0.1)
circle (0, 0) 1
segment (0, 0) (1, 0)
segment (0, 0) (cos(w), sin(w))
curve (1.04*cos(t), 1.04*sin(t)) for t in 0..w
show "Radians, or radii along the circle" = w
show "Degrees" = w*180/pi
```

So the angle in radians says **how many radii fit along its arc**:

```math
\theta = \frac{\text{arc}}{\text{radius}}
```

The Greek letter $`\theta`$, theta, is the usual name for an angle. A length divided by a length has no unit, so an angle in radians is a plain number. That's why nobody writes a unit after it. If there's no degree sign, it's radians.

## A full turn

The whole circumference is $`2\pi r`$ ([GE48](/tracks/geometry/ge48-pi)). Divided by $`r`$, that's $`2\pi`$. So a full turn is $`2\pi \approx 6.28`$ radians, and half a turn is

> $`180^\circ = \pi`$

Everything else follows from this one line. One radian is a little less than 60°:

```math
\frac{180^\circ}{\pi} \approx 57.3^\circ
```

## Change the unit

| From | To | Multiply by |
|---|---|---|
| degrees | radians | $`\frac{\pi}{180}`$ |
| radians | degrees | $`\frac{180}{\pi}`$ |

*150° in radians:*

```math
150 \cdot \frac{\pi}{180} = \frac{150}{180} \cdot \pi = \frac{5\pi}{6}
```

*$`\frac{3\pi}{4}`$ in degrees:* put 180° in the place of $`\pi`$. That's the quick way.

```math
\frac{3 \cdot 180^\circ}{4} = 135^\circ
```

*And 2 radians, without a $`\pi`$?* Then it's a rounded number: $`2 \cdot \frac{180^\circ}{\pi} \approx 114.6^\circ`$.

> [!PITFALL]
> $`\pi`$ isn't "180". It's still 3.14159… $`\pi`$ **radians** are 180 **degrees**, just as 1 meter is 100 centimeters.

## Know these in both units

| Degrees | 30° | 45° | 60° | 90° | 180° | 270° | 360° |
|---|---|---|---|---|---|---|---|
| Radians | $`\frac{\pi}{6}`$ | $`\frac{\pi}{4}`$ | $`\frac{\pi}{3}`$ | $`\frac{\pi}{2}`$ | $`\pi`$ | $`\frac{3\pi}{2}`$ | $`2\pi`$ |

Think of half a turn as a cake: $`\frac{\pi}{6}`$ is a sixth of it, and $`\frac{5\pi}{6}`$ is five of those pieces.

In radians, a full turn is $`2\pi`$. So coterminal angles are $`2\pi`$ apart. *Where does $`\frac{17\pi}{6}`$ end?*

```math
\frac{17\pi}{6} - 2\pi = \frac{17\pi}{6} - \frac{12\pi}{6} = \frac{5\pi}{6}
```

> [!TIP]
> A calculator has a switch for the unit: DEG or RAD. In the [math tools](/math), numbers are radians unless you write the degree sign: `sin(30°)` and `sin(pi/6)` are both 1/2, but `sin(30)` is about -0.99.

## Practice

For 1 to 4, give the angle in radians. For 5 to 8, give it in degrees.

1. $`120^\circ`$
2. $`225^\circ`$
3. $`-30^\circ`$
4. $`18^\circ`$
5. $`\frac{2\pi}{3}`$
6. $`\frac{7\pi}{4}`$
7. $`-\frac{\pi}{2}`$
8. $`3`$, rounded to one decimal
9. Which angle from 0 up to $`2\pi`$ is coterminal with $`\frac{11\pi}{4}`$?
10. Which is larger, 1 radian or 60°?

:::solution Answers
1. $`\frac{2\pi}{3}`$
2. $`\frac{5\pi}{4}`$
3. $`-\frac{\pi}{6}`$
4. $`\frac{\pi}{10}`$
5. $`120^\circ`$, from $`\frac{2 \cdot 180^\circ}{3}`$.
6. $`315^\circ`$
7. $`-90^\circ`$
8. $`171.9^\circ`$. It's a little less than half a turn, because 3 is a little less than $`\pi`$.
9. $`\frac{3\pi}{4}`$, from $`\frac{11\pi}{4} - \frac{8\pi}{4}`$.
10. 60°. One radian is only about 57.3°.
:::

## Self-check

> [!CHECK]
> - What does the angle 1, without a unit, look like?
> - Why is a full turn $`2\pi`$?
> - Which one equation gives you both conversions?

## Checkpoint

The new unit pays off at once. Arcs and slices become very short formulas: [TR3](/tracks/trigonometry/tr03-arcs-and-sectors).
