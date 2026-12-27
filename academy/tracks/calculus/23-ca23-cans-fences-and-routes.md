---
title: "CA23: Cans, fences and routes"
group: "Unit 2: What derivatives are good for"
summary: Two letters and one condition: use the condition to get rid of a letter, then look for the best.
---
## What you'll learn

- how to use a condition to get rid of a letter
- why cans look the way they do
- how to find the fastest route

## A fence at the river

You have 120 m of fence for a field at a river. The river side needs no fence. *How large can the field be?*

Call the side along the river $`y`$ and the other two $`x`$. Two letters are one too many. But there's a **condition**: the fence is 120 m long.

```math
2x + y = 120 \qquad y = 120 - 2x
```

Put that into the area, and only one letter is left:

```math
A = x \cdot y = x(120 - 2x) = 120x - 2x^2
```

The derivative $`120 - 4x`$ is 0 at $`x = 30`$. Then $`y = 60`$, and the field has 1800 m². The side along the river is twice as long as the others.

> **The condition gets rid of a letter. The other equation is the one you make as large or as small as possible.** Don't mix them up.

## The cheapest can

A can should hold $`16\pi`$ cm³. *Which shape needs the least metal?* The condition is the volume, and the goal is the surface ([GE57](/tracks/geometry/ge57-prisms-and-cylinders)):

```math
\pi r^2 h = 16\pi \qquad h = \frac{16}{r^2}
```

```math
S = 2\pi r^2 + 2\pi r h = 2\pi r^2 + \frac{32\pi}{r}
```

```math
S'(r) = 4\pi r - \frac{32\pi}{r^2}
```

It's 0 when $`r^3 = 8`$, so $`r = 2`$ and $`h = 4`$. The best can is exactly as high as it is wide. That's true for every volume. Real cans are often taller, because the lid is thicker and because tall cans look larger.

Is it really the least? $`r`$ can be any number above 0, so there are no ends. But there's only one level place, and $`S''(r) = 4\pi + \frac{64\pi}{r^3}`$ is above 0. So the curve falls to it and climbs ever after.

## The fastest route

You're in a boat, 4 km from a straight beach. Your camp is 10 km along the beach. You row 3 km per hour and walk 5 km per hour. *Where should you land?*

Call the landing place $`x`$. You row the hypotenuse $`\sqrt{x^2 + 16}`$ and walk the rest, $`10 - x`$:

```math
T(x) = \frac{\sqrt{x^2 + 16}}{3} + \frac{10 - x}{5}
```

```math
T'(x) = \frac{x}{3\sqrt{x^2 + 16}} - \frac{1}{5}
```

It's 0 when $`5x = 3\sqrt{x^2 + 16}`$. Square both sides, and you get $`16x^2 = 144`$, so $`x = 3`$.

```graph
alt: A boat 4 km from a beach at (0, 4) and a camp at (10, 0). A slider moves the landing place along the beach from 0 to 10. The route goes in a straight line to the landing place and then along the beach. The time in hours is shown; it is shortest at x = 3.
title: Where should you land?
x: -1..11
y: -1..5
xstep: 1
ystep: 1
slider a = 8 (0..10 step 0.1)
segment (0, 4) (a, 0)
segment (a, 0) (10, 0)
dashed segment (0, 4) (0, 0)
point (0, 4)
point (a, 0)
point (10, 0)
text (0.7, 4.4) "boat"
text (10, 0.5) "camp"
show "hours" = sqrt(a^2 + 16)/3 + (10 - a)/5
```

It takes about 3.07 hours. Straight to the beach and then walking would take 3.33 hours, and rowing all the way 3.59 hours. Light does the same thing: when it goes from air into water, it takes the fastest route. That's why it bends.

> [!PITFALL]
> Get rid of the second letter **before** you take the derivative. $`A = x \cdot y`$ has no useful derivative as long as $`y`$ hides an $`x`$.

> [!TIP]
> For a distance, make its **square** as small as possible. The place is the same, and the root is gone.

## Practice

1. You have 200 m of fence for a field at a river. How large can the field be, in m²?
2. A rectangle has the area 36. How small can its perimeter be?
3. $`x`$ and $`y`$ are above 0, and $`xy = 16`$. What's the smallest value of $`x + 4y`$?
4. A box has a square bottom, no lid, and holds 32 dm³. How little material does it need, in dm²?
5. How high is that box, in dm?
6. A can should hold $`54\pi`$ cm³. Which radius needs the least metal, in cm?
7. Which place $`x`$ on the curve $`y = \sqrt{x}`$ is closest to the point $`(3, 0)`$?
8. The boat is 8 km from the beach, and the camp is 20 km along it. You row 3 km per hour and walk 5 km per hour. Where do you land?

:::solution Answers
1. $`5000`$, with the sides 50 m and 100 m.
2. $`24`$. It's a square.
3. $`16`$, for $`x = 8`$ and $`y = 2`$.
4. $`48`$. The bottom is 4 dm by 4 dm.
5. $`2`$
6. $`3`$
7. $`\dfrac{5}{2}`$. The square of the distance is $`(x - 3)^2 + x`$.
8. $`6`$
:::

## Self-check

> [!CHECK]
> - What's the condition good for?
> - How do you know there's nothing better if there are no ends?
> - Why may you use the square of a distance?

## Checkpoint

Next, things move: [CA24](/tracks/calculus/ca24-one-change-drives-another).
