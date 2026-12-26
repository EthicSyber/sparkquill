---
title: "GE58: Volume"
group: "Unit 7: Area and volume"
summary: Stack up equal layers. One layer times the height, and you're done.
---
## What you'll learn

- what volume measures
- one rule for all prisms and cylinders
- why a leaning stack holds just as much

## Counting cubes

For the space inside, the unit is a cube with edges of 1: one cubic centimeter (cm³), one cubic meter (m³).

*A box is 5 by 4 by 3.* On its floor, there's room for $`5 \cdot 4 = 20`$ cubes. That's one layer, and there are 3 layers: $`20 \cdot 3 = 60`$ cubes.

The same idea works for every solid that's the same all the way up: first the floor, then the layers.

> **The volume of a prism or a cylinder is base times height:** $`V = B \cdot h`$.

For a box, that's $`V = a \cdot b \cdot c`$, and for a cylinder $`V = \pi r^2 h`$.

*A tent has a triangle as its base, 2 m wide and 1.5 m high, and it's 3 m long:*

```math
\frac{1}{2} \cdot 2 \cdot 1.5 \cdot 3 = 4.5
```

*A can has a radius of 4 cm and is 10 cm high:* $`\pi \cdot 4^2 \cdot 10 = 160\pi`$, about 503 cm³.

## Lean it over

Push a stack of coins until it leans. Not a single coin has been added or taken away.

```graph
alt: Two cylinders with the same base and the same height. One stands straight, and the other one leans to the right.
title: The same number of coins
grid: none
x: -3..12
y: -1.6..5.4
curve (2*cos(t), 4 + 0.6*sin(t)) for t in 0..2pi
curve (2*cos(t), 0.6*sin(t)) for t in pi..2pi
dashed curve (2*cos(t), 0.6*sin(t)) for t in 0..pi
segment (-2, 0) (-2, 4)
segment (2, 0) (2, 4)
curve (8.5 + 2*cos(t), 4 + 0.6*sin(t)) for t in 0..2pi
curve (5.5 + 2*cos(t), 0.6*sin(t)) for t in pi..2pi
dashed curve (5.5 + 2*cos(t), 0.6*sin(t)) for t in 0..pi
segment (3.5, 0) (6.5, 4)
segment (7.5, 0) (10.5, 4)
```

> **If two solids have the same height, and at every level the cuts through them have the same area, their volumes are equal.** This is **Cavalieri's principle**.

So $`V = B \cdot h`$ is true for a leaning prism as well, as long as $`h`$ is the height straight up, and not the slanted edge. It's the pushed parallelogram from [GE51](/tracks/geometry/ge51-parallelograms-and-triangles), one dimension higher.

## Liters

One liter is a cube with edges of 10 cm, so it's $`10^3 = 1000`$ cm³. And one cubic meter is 1,000 liters: $`100^3 \div 1000 = 1000`$.

*An aquarium is 80 cm long, 35 cm wide, and filled 40 cm high:* $`80 \cdot 35 \cdot 40 \div 1000 = 112`$ liters.

> [!PITFALL]
> One cubic meter isn't 100 cubic centimeters, and not 10,000 either. It's $`100 \cdot 100 \cdot 100 = 1000000`$. For every direction, there's one more factor of 100.

## Backwards

*A can holds 500 cm³ and has a radius of 4 cm. How high is it?*

```math
\frac{500}{\pi \cdot 4^2} \approx 9.95
```

> [!TIP]
> Is it surface or volume? Paint, wrapping paper and metal are about the **surface**, in square units. Water, air and weight are about the **volume**, in cubic units.

## Practice

1. A box is 8 by 5 by 6. How large is its volume?
2. A cube has edges of 9. How large is its volume?
3. The base of a prism is a right triangle with legs of 6 and 8, and the prism is 11 high. How large is its volume?
4. A cylinder has a radius of 5 and a height of 8. How large is its volume? Leave $`\pi`$ in your answer.
5. A cube has a volume of 216. How long is an edge?
6. A pool is 25 m long, 10 m wide and 2 m deep. How many cubic meters of water does it hold?
7. A leaning cylinder has a radius of 3 and a height of 10, and its slanted side is 12 long. How large is its volume? Leave $`\pi`$ in your answer.
8. A pipe is 100 cm long. Its outer radius is 5 cm, and its inner radius is 4 cm. How many cubic centimeters of metal is that? Round to a whole number.
9. It rains 20 mm on a flat roof of 50 m². How many liters are that?

:::solution Answers
1. 240, because $`8 \cdot 5 \cdot 6 = 240`$.
2. 729, because $`9^3 = 729`$.
3. 264, because $`\frac{1}{2} \cdot 6 \cdot 8 \cdot 11 = 264`$.
4. $`200\pi`$, because $`\pi \cdot 5^2 \cdot 8 = 200\pi`$.
5. 6. From $`x^3 = 216`$ comes $`x = 6`$, because $`6 \cdot 6 \cdot 6`$ is 216.
6. 500, because $`25 \cdot 10 \cdot 2 = 500`$.
7. $`90\pi`$, because $`\pi \cdot 3^2 \cdot 10 = 90\pi`$. The slanted side doesn't matter.
8. 2827. The base is a ring: $`\pi \cdot (5^2 - 4^2) \cdot 100 \approx 2827`$.
9. 1000. That's 0.02 m high, so $`50 \cdot 0.02 = 1`$ m³, and $`1 \cdot 1000 = 1000`$ liters.
:::

## Self-check

> [!CHECK]
> - What are the two steps for every prism?
> - Which height counts when a stack leans?
> - How many liters fit into a cubic meter, and why?

## Checkpoint

Not everything is the same all the way up. What if it comes to a point? [GE59](/tracks/geometry/ge59-pyramids-and-cones).
