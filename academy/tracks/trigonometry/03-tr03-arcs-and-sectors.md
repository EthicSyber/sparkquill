---
title: "TR3: Arcs and sectors"
group: "Unit 1: Angles and the unit circle"
summary: In radians, an arc is the angle times the radius. Nothing else.
---
## What you'll learn

- how to find the length of an arc
- how to find the area of a sector
- why radians make both of them short

## The arc

A radian counts how many radii fit along the arc: $`\theta = \frac{s}{r}`$, with $`s`$ for the length of the arc. Solve that for $`s`$:

> $`s = r\theta`$, with $`\theta`$ in radians

*A wheel with a radius of 30 cm turns by 2 radians. How far does it roll?* As far as the arc is long: $`30 \cdot 2 = 60`$ cm.

*A pendulum is 90 cm long and swings through 40°. How long is the way of its tip?* First the unit, then the formula:

```math
40 \cdot \frac{\pi}{180} = \frac{2\pi}{9}
```

```math
s = 90 \cdot \frac{2\pi}{9} = 20\pi \approx 62.83
```

In geometry you took the part of the circumference, $`\frac{40}{360} \cdot 2\pi r`$ ([GE56](/tracks/geometry/ge56-sectors-and-segments)). It's the same number. The radian has the fraction already built in.

## The sector

A sector is a slice. Its part of the full disk is $`\frac{\theta}{2\pi}`$, and the disk has the area $`\pi r^2`$:

```math
\frac{\theta}{2\pi} \cdot \pi r^2 = \frac{1}{2} r^2 \theta
```

> $`A = \frac{1}{2} r^2 \theta`$, with $`\theta`$ in radians

It looks like the area of a triangle, half of base times height. Put $`s = r\theta`$ in, and it is one: $`\frac{1}{2} r^2 \theta = \frac{1}{2} r \cdot r\theta`$. The arc is the base, and the radius is the height.

```graph
alt: A sector of a circle with a radius that can be changed from 1 to 4 and an angle from 0.2 to 6.2 radians. The length of the arc and the area are shown.
title: A slice
size: equal
grid: none
x: -5..5
y: -4.4..4.4
slider r = 3 (1..4 step 0.5)
slider w = 1.2 (0.2..6.2 step 0.2)
circle (0, 0) r
segment (0, 0) (r, 0)
segment (0, 0) (r*cos(w), r*sin(w))
curve (1.03*r*cos(t), 1.03*r*sin(t)) for t in 0..w
show "Arc" = r*w
show "Area of the slice" = r^2*w/2
```

*A lawn sprinkler reaches 8 m and turns through 135°. Which area does it water?* 135° is $`\frac{3\pi}{4}`$:

```math
A = \frac{1}{2} \cdot 8^2 \cdot \frac{3\pi}{4} = 24\pi \approx 75.4
```

About 75 square meters.

> [!PITFALL]
> Both formulas are only true in radians. With 40 in the place of 40°, the pendulum would travel $`90 \cdot 40 = 3600`$ cm. That's 36 m, on a string of 90 cm.

## The other way around

*An arc of 15 cm lies on a circle with a radius of 6 cm. How large is its angle?*

```math
\theta = \frac{15}{6} = 2.5
```

That's 2.5 radians, or about 143.2°.

*Two cities lie on the same meridian, 1,110 km apart. The Earth has a radius of 6,371 km. By how many degrees do they differ in latitude?* The angle is $`\frac{1110}{6371} \approx 0.1742`$ radians, and

```math
\frac{1110}{6371} \cdot \frac{180^\circ}{\pi} \approx 9.98^\circ
```

So a degree of latitude is about 111 km. Measured the other way, from the angle and the distance, this is how Eratosthenes found the size of the Earth more than 2,200 years ago.

## Practice

Give exact answers with $`\pi`$ where the angle has one.

1. A circle has the radius 5, and an arc has the angle 3 (in radians). How long is the arc?
2. A circle has the radius 12. How long is the arc of $`\frac{\pi}{4}`$?
3. A circle has the radius 9. How long is the arc of $`80^\circ`$?
4. A sector has the radius 4 and the angle 1.5 (in radians). What's its area?
5. A sector has the radius 6 and the angle $`\frac{2\pi}{3}`$. What's its area?
6. An arc of 14 lies on a circle with the radius 4. How large is its angle, in radians?
7. An arc of $`5\pi`$ has the angle $`\frac{5\pi}{6}`$. How large is the radius?
8. A sector has the area 25 and the radius 5. How large is its angle, in radians?
9. A pizza with a radius of 15 cm is cut into 8 equal slices. What's the area of one, in square centimeters?
10. The minute hand of a tower clock is 3 m long. How far does its tip travel in 20 minutes, in meters?

:::solution Answers
1. $`15`$
2. $`3\pi`$
3. $`4\pi`$. The angle is $`\frac{4\pi}{9}`$.
4. $`12`$, from $`\frac{1}{2} \cdot 16 \cdot 1.5`$.
5. $`12\pi`$
6. $`3.5`$
7. $`6`$, from $`5\pi \div \frac{5\pi}{6}`$.
8. $`2`$. Solve $`\frac{1}{2} \cdot 25 \cdot \theta = 25`$.
9. $`\frac{225\pi}{8}`$, about 88.4. One slice has the angle $`\frac{\pi}{4}`$.
10. $`2\pi`$, about 6.28. A third of a turn is $`\frac{2\pi}{3}`$.
:::

## Self-check

> [!CHECK]
> - Why is $`s = r\theta`$ nothing but the definition of the radian?
> - What does the area of a sector have in common with the area of a triangle?
> - What do you do first when an angle is given in degrees?

## Checkpoint

Now take the simplest circle of all, with the radius 1. It turns angles into sines and cosines: [TR4](/tracks/trigonometry/tr04-the-unit-circle).
