---
title: "MV17: Peak, valley or pass"
group: "Unit 2: Peaks and valleys"
summary: Three kinds of level places, how they look in space and how they look on a map.
---
## What you'll learn

- the three kinds of level places
- how to recognize them on a map
- why looking along the axes isn't enough

## Three pictures

```graph
alt: The surface z = 4 - x² - y² with its highest point.
title: A peak
slider a = 35 (0..360 step 5)
view: a, 25, 0.6
x: -2.3..2.3
y: -1.1..2.5
surface 4 - x^2 - y^2 for x in -1.4..1.4, y in -1.4..1.4
point (0, 0, 4)
```

```graph
alt: The surface z = x² + y² with its lowest point.
title: A valley
slider a = 35 (0..360 step 5)
view: a, 25, 0.6
x: -2.3..2.3
y: -0.4..3.3
surface x^2 + y^2 for x in -1.4..1.4, y in -1.4..1.4
point (0, 0, 0)
```

```graph
alt: The surface z = x² - y². It goes up along the x-axis and down along the y-axis. The point in the middle is level.
title: A pass
slider a = 35 (0..360 step 5)
view: a, 25, 0.6
x: -2.5..2.5
y: -2.2..2.2
surface x^2 - y^2 for x in -1.5..1.5, y in -1.5..1.5
curve (t, 0, t^2) for t in -1.5..1.5
curve (0, t, -t^2) for t in -1.5..1.5
point (0, 0, 0)
```

- At a **peak**, every point nearby is lower. The official name is *local maximum*.
- In a **valley**, every point nearby is higher: a *local minimum*.
- On a **pass**, it goes up in some directions and down in others. It's called a *saddle point*, because a saddle has this shape: up toward the horse's head and tail, down where the legs go.

The word *local* means: close by. A peak doesn't have to be the highest place in the world. It's enough that it's higher than everything around it.

> **Every peak and every valley of a smooth surface is a critical point. But not every critical point is a peak or a valley.**

With curves, a level place that's neither a peak nor a valley is rare, such as $`x^3`$ at 0. With surfaces, passes are everywhere. Between two peaks of a mountain range, there's always one.

## On a map

```graph
alt: A map of the function x³ - 3x + y². Around (1, 0), the level curves are closed rings. At (-1, 0), the level curve with the height 2 crosses itself.
title: Rings and a crossing
x: -2.6..2.6
y: -2.2..2.2
size: equal
levels x^3 - 3x + y^2 at -1.5, -1, 0, 1, 2, 3, 4
point (1, 0) "valley"
point (-1, 0) "pass"
```

Close to a peak or a valley, the level curves are closed **rings**, one inside the other. The numbers tell you which one it is: rising toward the middle means peak, falling means valley.

At a pass, the level curve **crosses itself**, like an X. Two of the four parts are higher, two are lower. Hikers know this picture from their maps.

## The axes don't see everything

Take $`f = x^2 + y^2 + 3xy`$ at the origin.

- Along the x-axis, $`y = 0`$: $`f = x^2`$. That goes up.
- Along the y-axis, $`x = 0`$: $`f = y^2`$. That goes up as well.

A valley? Now walk along the diagonal $`y = -x`$:

```math
f = x^2 + x^2 - 3x^2 = -x^2
```

That goes **down**. So it's a pass, and both axes have missed it. The culprit is the mixed term $`3xy`$: it's 0 on both axes, but not in between.

> [!PITFALL]
> "It's a valley along $`x`$ and a valley along $`y`$, so it's a valley" is wrong. There are endlessly many directions, and you've checked two.

> [!TIP]
> `secondtest(x^2 + y^2 + 3x*y, (0, 0))` ([try it](/math#secondtest%28x%5E2%20%2B%20y%5E2%20%2B%203x%2Ay%2C%20%280%2C%200%29%29)) tells you what kind it is. How it does that without trying every direction comes next.

## Practice

What kind of place is the critical point?

1. $`f = x^2 + y^2 + 5`$ at $`(0, 0)`$
2. $`f = 7 - x^2 - 3y^2`$ at $`(0, 0)`$
3. $`f = x^2 - 4y^2`$ at $`(0, 0)`$
4. $`f = xy`$ at $`(0, 0)`$
5. $`f = x^2 + y^2 - 3xy`$. How high is it at $`(1, 1)`$?
6. So what kind of place is $`(0, 0)`$ for the function in number 5?
7. On a map, there are closed rings around a point, with the heights 5, 6 and 7 from the outside to the inside. What's in the middle?
8. A level curve crosses itself like an X. What's at the crossing?
9. $`f = (x - 2)^2 + (y + 1)^2 - 4`$. How low is the bottom of the valley?

:::solution Answers
1. A valley. Squares can only add something.
2. A peak. Squares can only take something away.
3. A pass. Up along $`x`$, down along $`y`$
4. A pass. On $`y = x`$ it's $`x^2`$, and on $`y = -x`$ it's $`-x^2`$.
5. $`-1`$. $`1 + 1 - 3`$
6. A pass. Along the diagonal $`y = x`$ it goes down, along the axes up.
7. A peak. The numbers rise toward the middle.
8. A pass
9. $`-4`$. Both squares are 0 at $`(2, -1)`$.
:::

## Self-check

> [!CHECK]
> - What does "local" mean in "local maximum"?
> - How do you tell a peak from a valley on a map?
> - Why does the term $`3xy`$ hide from both axes?

## Checkpoint

You can't try every direction. Luckily, one number knows them all: [MV18](/tracks/multivariable-calculus/mv18-the-number-that-decides).
