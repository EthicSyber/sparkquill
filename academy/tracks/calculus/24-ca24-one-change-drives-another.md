---
title: "CA24: One change drives another"
group: "Unit 2: What derivatives are good for"
summary: If two things are tied together by an equation, their speeds are tied together, too.
---
## What you'll learn

- how to get an equation between two speeds
- a recipe for these problems
- when to put in the numbers

## The ladder

A ladder is 5 m long and leans against a wall. Its foot slides away from the wall at 1 m per second. *How fast does its top come down when the foot is 3 m from the wall?*

Call the foot $`x`$ and the top $`y`$. Both change with the time $`t`$. But at every moment, the theorem of Pythagoras holds:

```math
x^2 + y^2 = 25
```

Take the derivative of both sides **by the time**. $`x`$ and $`y`$ are functions of $`t`$, so the chain rule adds a factor to each of them, just like in [CA11](/tracks/calculus/ca11-when-y-hides):

```math
2x\frac{dx}{dt} + 2y\frac{dy}{dt} = 0
```

That's the equation between the two speeds. Now put in the moment. The foot is at 3, so the top is at $`\sqrt{25 - 9} = 4`$, and $`\frac{dx}{dt} = 1`$:

```math
2 \cdot 3 \cdot 1 + 2 \cdot 4 \cdot \frac{dy}{dt} = 0 \qquad \frac{dy}{dt} = -\frac{3}{4}
```

The top comes down with 0.75 m per second. The minus sign says that $`y`$ gets smaller.

```graph
alt: A ladder 5 long from (a, 0) on the floor to the wall. A slider moves its foot from 0.5 to 4.9. The speed of the top is shown: it is slow at first and gets faster and faster as the ladder comes down.
title: The foot is steady, the top isn't
x: -1..6
y: -1..6
xstep: 1
ystep: 1
slider a = 3 (0.5..4.9 step 0.1)
segment (0, 0) (0, 6)
segment (0, 0) (6, 0)
segment (a, 0) (0, sqrt(25 - a^2))
point (a, 0)
point (0, sqrt(25 - a^2))
show "speed of the foot" = 1
show "speed of the top" = -a/sqrt(25 - a^2)
```

## The recipe

1. Name everything that changes, and draw it.
2. Find an equation that is true **at every moment**.
3. Take the derivative of both sides by the time.
4. Put in the numbers for the moment, and solve for the speed you want.

## A balloon

Air goes into a balloon, 100 cm³ every second. *How fast does the radius grow when it's 5 cm?* The equation is the volume of a sphere ([GE60](/tracks/geometry/ge60-spheres)):

```math
V = \frac{4}{3}\pi r^3 \qquad \frac{dV}{dt} = 4\pi r^2 \frac{dr}{dt}
```

Put in the numbers: $`100 = 4\pi \cdot 25 \cdot \frac{dr}{dt}`$. So the radius grows by $`\frac{1}{\pi} \approx 0.32`$ cm per second. When it's 10 cm, it grows only a quarter as fast. The same air has to cover a skin four times as large.

> [!PITFALL]
> Put in the numbers **last**. If you write $`3^2 + y^2 = 25`$ first, the foot is nailed to the floor. Its derivative is 0, and nothing moves any more. Only things that never change, such as the length of the ladder, may be numbers from the start.

> [!TIP]
> Check the sign and the unit at the end. Something that shrinks has a speed below 0.

## Practice

1. The radius of an oil spill grows by 2 m per second. How fast does its area grow when the radius is 5 m, in m² per second?
2. The side of a square grows by 3 cm per minute. How fast does the area grow when the side is 10 cm, in cm² per minute?
3. The side of a cube grows by 1 cm per second. How fast does the volume grow when the side is 4 cm, in cm³ per second?
4. A ladder is 13 m long. Its foot slides away at 2 m per second. What's $`\frac{dy}{dt}`$ for the top when the foot is 5 m from the wall?
5. One car is 3 km east of a crossing and drives away from it at 40 km/h. Another one is 4 km north and drives away at 30 km/h. How fast does the distance between them grow, in km/h?
6. A point moves along $`y = x^2`$. Its $`x`$ grows by 2 per second. How fast does $`y`$ grow at $`x = 3`$?
7. A balloon gets $`36\pi`$ cm³ of air per second. How fast does the radius grow when it's 3 cm, in cm per second?
8. A lamp is 6 m high. A person who is 2 m tall walks away from it at 1.5 m per second. How fast does the tip of the shadow move, in m per second?

:::solution Answers
1. $`20\pi`$, because $`2\pi \cdot 5 \cdot 2 = 20\pi`$.
2. $`60`$
3. $`48`$
4. $`-\dfrac{5}{6}`$. The top is 12 m high at this moment.
5. $`48`$, because $`(3 \cdot 40 + 4 \cdot 30) / 5 = 48`$.
6. $`12`$
7. $`1`$
8. $`\dfrac{9}{4}`$. Similar triangles say that the tip is always $`\frac{3}{2}`$ times as far from the lamp as the person.
:::

## Self-check

> [!CHECK]
> - By which letter do you take the derivative?
> - Why do the numbers come last?
> - What does a speed below 0 mean?

## Checkpoint

A tangent is good for more than slopes. It can do arithmetic: [CA25](/tracks/calculus/ca25-close-enough).
