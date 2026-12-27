---
title: "CA56: Heavy lifting"
group: "Unit 4: More ways to integrate"
summary: Work is force times distance, and if the force changes, it's an integral.
---
## What you'll learn

- how much work a changing force does
- how to handle springs, chains and pumps
- what it takes to leave the Earth

## Force times distance

If you push with 50 newtons over 3 meters, you do 150 joules of **work** ([TR62](/tracks/trigonometry/tr62-shadows-and-work)). But most forces change on the way. Over a tiny distance $`dx`$, the force hardly changes, so the work there is $`F(x) \, dx`$. Add it all up:

```math
W = \int_a^b F(x) \, dx
```

Work is the area below the force.

## A spring

The further you pull a spring, the harder it pulls back: $`F(x) = kx`$. The number $`k`$ tells you how stiff it is. *How much work is it to stretch a spring with $`k = 100`$ newtons per meter by $`0.2`$ meters?*

```math
W = \int_0^{0.2} 100x \, dx = \left[50x^2\right]_0^{0.2} = 2
```

2 joules. For the **next** $`0.2`$ meters it's $`\int_{0.2}^{0.4} 100x \, dx = 6`$ joules, three times as much.

```graph
alt: The force of a spring, F = 100 x, a straight line through the origin. The area below it from 0 to 0.2 is a small triangle of 2 joules, and from 0.2 to 0.4 there is a larger piece of 6 joules.
title: The second stretch costs three times as much
x: -0.05..0.5
y: -6..48
xstep: 0.1
ystep: 10
y = 100x for 0..0.45
area 100x for 0..0.2
segment (0.2, 0) (0.2, 20)
segment (0.4, 0) (0.4, 40)
text (0.145, 5) "2 J"
text (0.31, 12) "6 J"
```

## A chain

*A chain, 20 meters long, hangs from a roof. Each meter weighs 3 kilograms. How much work is it to pull it up?* Calculate with 10 newtons per kilogram. The piece at the depth $`x`$ weighs $`30 \, dx`$ newtons and has to go up by $`x`$:

```math
W = \int_0^{20} 30x \, dx = 15 \cdot 20^2 = 6000
```

That's the same as if the whole weight of 600 newtons hung in the middle, 10 meters down. This is no accident, as you'll see in [CA57](/tracks/calculus/ca57-the-point-of-balance).

## A pump

*A round tank is 3 meters deep, has a radius of 1 meter and is full of water. How much work is it to pump everything out over the edge?* Think in layers. A layer at the depth $`x`$ has the volume $`\pi \cdot 1^2 \, dx`$. A cubic meter of water weighs 10,000 newtons, and the layer has to go up by $`x`$:

```math
W = \int_0^3 10000\pi x \, dx = 45000\pi \approx 141000
```

About 141,000 joules, or $`0.04`$ kilowatt-hours. A pump needs a minute or two for that, and pays a cent.

All these problems have the same plan: **cut it into pieces that all go the same way up, find the weight of one piece, multiply by its way, add up.**

## Away from Earth

Gravity gets weaker with the square of the distance from the center of the Earth. At the surface, with the radius $`R`$, it pulls on a kilogram with 10 newtons. So it's $`F(x) = \frac{10R^2}{x^2}`$. *How much work is it to take a kilogram infinitely far away?*

```math
W = \int_R^{\infty} \frac{10R^2}{x^2} \, dx = \left[-\frac{10R^2}{x}\right]_R^{\infty} = 10R
```

It's finite ([CA51](/tracks/calculus/ca51-all-the-way-to-infinity)). With $`R = 6.4`$ million meters, that's 64 million joules per kilogram, and it means that a rocket has to reach 11 kilometers per second. Give it that once, and it never comes back.

> [!PITFALL]
> Measure $`x`$ from a clear place, and say which one. In the tank, $`x`$ is the depth below the edge. If you measure from the bottom instead, a layer goes up by $`3 - x`$.

> [!TIP]
> Do the units: newtons times meters are joules. If something else comes out, a factor is missing. Let the tools do the last step, such as [`integrate(10000pi*x, 0, 3)`](/math#integrate%2810000pi%2Ax%2C%200%2C%203%29).

## Practice

Calculate with 10 newtons per kilogram, and with 10,000 newtons per cubic meter of water.

1. A spring has $`k = 50`$ newtons per meter. How much work is it to stretch it by $`0.4`$ meters?
2. How much is it for the next $`0.4`$ meters?
3. A force is $`F(x) = 6x^2`$ newtons. How much work does it do from $`x = 1`$ to $`x = 3`$?
4. A rope is 10 meters long, and each meter weighs 2 kilograms. How much work is it to pull it up?
5. The same rope has a bucket of 5 kilograms at its end. How much is it now?
6. You pull up only the first 5 meters of the rope, without a bucket. How much work is that?
7. A tank is 2 meters long, 3 meters wide and 2 meters deep, and full of water. How much work is it to pump it empty over the edge?
8. A force is $`F(x) = \dfrac{100}{x^2}`$ newtons. How much work does it do from $`x = 5`$ to infinity?

:::solution Answers
1. $`4`$ joules
2. $`12`$ joules
3. $`52`$ joules
4. $`1000`$ joules
5. $`1500`$ joules
6. $`750`$ joules
7. $`120000`$ joules
8. $`20`$ joules
:::

## Self-check

> [!CHECK]
> - Why is work an area?
> - What's the plan for a pump problem?
> - Why does it take a finite amount of work to leave the Earth?

## Checkpoint

A chain acts as if all its weight were in the middle. Where's the middle of other shapes? [CA57](/tracks/calculus/ca57-the-point-of-balance).
