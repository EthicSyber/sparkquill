---
title: "GE61: Solids put together"
group: "Unit 7: Area and volume"
summary: A silo, a pencil, a drinking glass: real things are made of simple ones.
---
## What you'll learn

- how to take a real thing apart into solids
- why surfaces don't simply add up
- how to get from volume to weight

## Volumes add up

```graph
alt: A silo: a cylinder with half a sphere on top. The radius is 3 and the cylinder is 8 high.
title: A silo
grid: none
x: -6..6
y: -1.4..11.6
curve (3*cos(t), 0.9*sin(t)) for t in pi..2pi
dashed curve (3*cos(t), 0.9*sin(t)) for t in 0..pi
segment (-3, 0) (-3, 8)
segment (3, 0) (3, 8)
curve (3*cos(t), 8 + 0.9*sin(t)) for t in pi..2pi
dashed curve (3*cos(t), 8 + 0.9*sin(t)) for t in 0..pi
curve (3*cos(t), 8 + 3*sin(t)) for t in 0..pi
dashed segment (0, 8) (3, 8)
text (1.2, 8.45) "3"
text (3.3, 3.8) "8"
```

*A silo is a cylinder with half a sphere on top. The radius is 3 m, and the cylinder is 8 m high. How much fits in?*

```math
\pi \cdot 3^2 \cdot 8 + \frac{2}{3} \cdot \pi \cdot 3^3 = 90\pi
```

That's about 283 m³.

## Surfaces don't

*How large is the outside of the silo, without its floor?* The circle between the cylinder and the dome is inside. Nobody can paint it, so it doesn't count. What's left is the side of the cylinder and half of the sphere's surface:

```math
2 \cdot \pi \cdot 3 \cdot 8 + 2 \cdot \pi \cdot 3^2 = 66\pi
```

> **Add the volumes. For the surface, count only what you can touch from outside.**

> [!PITFALL]
> When you stack two boxes, the volumes add up. But of the surfaces, **two** areas go away: the top of the lower one where the upper one stands, and the floor of the upper one.

## Drill a hole

*A cube has edges of 10. A round hole with a radius of 3 goes straight through it.*

```math
10^3 - \pi \cdot 3^2 \cdot 10 = 1000 - 90\pi
```

That's about 717. The volume gets smaller. The surface gets **larger**: two circles go away, but the wall of the hole is new.

## From volume to weight

The **density** tells you how much one cubic centimeter weighs. Water has 1 g, wood about 0.7 g, iron 7.9 g, and gold 19.3 g.

> **weight = volume · density**

*An iron ball has a radius of 5 cm:* $`\frac{4}{3} \cdot \pi \cdot 5^3 \cdot 7.9 \approx 4136`$ g. That's more than 4 kg, in something the size of a grapefruit.

It also works backwards. Archimedes is said to have tested a crown that way: a crown of 1,930 g that's pure gold has a volume of $`1930 \div 19.3 = 100`$ cm³. If it pushes more water aside, there's something cheaper in it.

## The best can

*A can should hold 1,000 cm³. Which one needs the least metal?* Move the radius. The height follows from the volume, because $`h = 1000 \div (\pi r^2)`$.

```graph
alt: A can of 1000 cubic centimeters, seen from the side. A slider changes its radius, and the height follows. The surface is smallest when the radius is about 5.4.
grid: none
x: -14..14
y: -1.5..21
slider r = 4 (4..10 step 0.1)
polygon (-r, 0) (r, 0) (r, 1000/(pi*r^2)) (-r, 1000/(pi*r^2))
show "Width" = 2r
show "Height" = 1000/(pi*r^2)
show "Surface" = 2*pi*r^2 + 2000/r
```

The best one is as high as it's wide. How to **calculate** that, and not only see it, is one of the first things calculus is good for.

## Practice

1. An ice cream cone is 12 cm high and has a radius of 3 cm. Half a sphere of ice cream sits on top. How large are both together? Leave $`\pi`$ in your answer.
2. A cube with edges of 4 stands on a cube with edges of 6. How large is their volume together?
3. How large is the surface of these two cubes, with the floor?
4. A box of 10 by 10 by 20 has a round hole with a radius of 2, straight through its length of 20. How much is left? Round to a whole number.
5. A wooden beam is 200 cm long, 10 cm wide and 8 cm high. Wood has 0.7 g per cm³. How many grams does it weigh?
6. Three tennis balls with a radius of 3.3 cm just fit into a can. How high is the can, in centimeters?
7. A stone sinks in a glass with a radius of 4 cm, and the water rises by 1.5 cm. How large is the stone? Round to one decimal.
8. A pencil is a cylinder of 17 cm with a cone of 3 cm at its end. Its radius is 0.4 cm. How large is its volume? Round to one decimal.
9. A model car has the scale 1 to 20. The real car needs 6 liters of paint. How many milliliters does the model need?

:::solution Answers
1. $`54\pi`$, because $`\frac{1}{3} \cdot \pi \cdot 3^2 \cdot 12 + \frac{2}{3} \cdot \pi \cdot 3^3 = 54\pi`$.
2. 280, because $`4^3 + 6^3 = 280`$.
3. 280, too. Two squares of 4 by 4 touch each other: $`6 \cdot 4^2 + 6 \cdot 6^2 - 2 \cdot 4^2 = 280`$.
4. 1749, because $`10 \cdot 10 \cdot 20 - \pi \cdot 2^2 \cdot 20 \approx 1749`$.
5. 11200, because $`200 \cdot 10 \cdot 8 \cdot 0.7 = 11200`$.
6. 19.8, because it's three diameters: $`3 \cdot 2 \cdot 3.3 = 19.8`$.
7. 75.4, in cm³. It pushes up a cylinder of water: $`\pi \cdot 4^2 \cdot 1.5 \approx 75.4`$.
8. 9.0, in cm³: $`\pi \cdot 0.4^2 \cdot 17 + \frac{1}{3} \cdot \pi \cdot 0.4^2 \cdot 3 \approx 9.0`$.
9. 15. Paint is about area, so it's $`20^2 = 400`$ times less, and $`6000 \div 400 = 15`$.
:::

## Self-check

> [!CHECK]
> - Which faces don't count when you put two solids together?
> - How can a hole make the surface larger?
> - How do you find out what something weighs without a scale?

## The whole unit on one page

| Shape or solid | Area or volume | From |
|---|---|---|
| rectangle, parallelogram | $`b \cdot h`$ | [GE50](/tracks/geometry/ge50-what-area-is), [GE51](/tracks/geometry/ge51-parallelograms-and-triangles) |
| triangle | $`\frac{1}{2} b h`$ | [GE51](/tracks/geometry/ge51-parallelograms-and-triangles) |
| trapezoid | $`\frac{1}{2}(a + b) h`$ | [GE52](/tracks/geometry/ge52-trapezoids-and-kites) |
| kite, rhombus | $`\frac{1}{2} e f`$ | [GE52](/tracks/geometry/ge52-trapezoids-and-kites) |
| triangle without a height | $`\frac{1}{2} a b \cdot \sin C`$, or Heron | [GE53](/tracks/geometry/ge53-triangles-without-a-height) |
| regular polygon | $`\frac{1}{2} a p`$ | [GE54](/tracks/geometry/ge54-regular-polygons) |
| circle | $`\pi r^2`$ | [GE55](/tracks/geometry/ge55-area-of-a-circle) |
| sector | $`\frac{n}{360} \cdot \pi r^2`$ | [GE56](/tracks/geometry/ge56-sectors-and-segments) |
| surface of a prism or cylinder | $`2B + p h`$ | [GE57](/tracks/geometry/ge57-prisms-and-cylinders) |
| prism, cylinder | $`B h`$ | [GE58](/tracks/geometry/ge58-volume) |
| pyramid, cone | $`\frac{1}{3} B h`$ | [GE59](/tracks/geometry/ge59-pyramids-and-cones) |
| sphere | $`\frac{4}{3} \pi r^3`$, surface $`4 \pi r^2`$ | [GE60](/tracks/geometry/ge60-spheres) |

## Checkpoint

That's unit 7. Test yourself with [Area and volume](/decks/area-and-volume), or practice without end with [Endless area and volume](/decks/generate:area). The last unit puts shapes on a grid and moves them.
