---
title: "PC27: Three unknowns"
group: "Unit 3: Systems and matrices"
summary: Three equations, three letters, and the same trick as before, only twice.
---
## What you'll learn

- how to solve three equations with three letters
- how to put it in order, so that you don't go around in circles
- how to find a parabola through three points

## One letter less

You know how to solve two equations with two letters ([AL17](/tracks/algebra/al17-two-equations-at-once)). With three, you do one thing first: **make it two again**.

```math
\begin{aligned}
x + y + z &= 6 \\
2x - y + z &= 3 \\
x + 2y - z &= 2
\end{aligned}
```

Pick a letter that's easy to get rid of. Here it's $`z`$. Add the first and the third equation, and $`z`$ is gone:

```math
2x + 3y = 8
```

You need a second equation without $`z`$, so do it again with another pair. The second plus the third gives:

```math
3x + y = 5
```

Now it's an old problem. $`y = 5 - 3x`$ goes into the first of the two:

```math
\begin{aligned}
2x + 3(5 - 3x) &= 8 \\
15 - 7x &= 8 \\
x &= 1
\end{aligned}
```

Then go back up. $`y = 5 - 3 \cdot 1 = 2`$, and the very first equation says $`1 + 2 + z = 6`$, so $`z = 3`$.

> **Get rid of the same letter twice, with two different pairs. Solve what's left, and then go back up.**

> [!PITFALL]
> Get rid of the **same** letter both times. If you remove $`z`$ from one pair and $`x`$ from the other, you still have three letters.

## Check it in all three

Put $`(1, 2, 3)`$ into every equation, not only into the ones you used last: $`1 + 2 + 3 = 6`$, $`2 - 2 + 3 = 3`$ and $`1 + 4 - 3 = 2`$. Each equation is a plane ([PC24](/tracks/precalculus/pc24-planes)), and $`(1, 2, 3)`$ is the one point where the three planes meet.

## A story with three letters

*At a café, two coffees, a roll and a juice cost 12. A coffee, two rolls and a juice cost 11. A coffee, a roll and two juices cost 13. What does each one cost?*

```math
\begin{aligned}
2c + r + j &= 12 \\
c + 2r + j &= 11 \\
c + r + 2j &= 13
\end{aligned}
```

You could do it as above, but look first. All three together are $`4c + 4r + 4j = 36`$, so one of each costs $`9`$. The first order is one of each and another coffee, so a coffee costs $`12 - 9 = 3`$. In the same way, a roll costs $`2`$ and a juice $`4`$.

## A parabola through three points

Two points fix a line. Three points fix a parabola $`y = ax^2 + bx + c`$, and the unknown numbers are $`a`$, $`b`$ and $`c`$. *Which parabola goes through* $`(1, 2)`$, $`(2, 3)`$ *and* $`(3, 6)`$*?* Put in each point:

```math
\begin{aligned}
a + b + c &= 2 \\
4a + 2b + c &= 3 \\
9a + 3b + c &= 6
\end{aligned}
```

$`c`$ goes away if you subtract: $`3a + b = 1`$ and $`5a + b = 3`$. So $`2a = 2`$, and $`a = 1`$, $`b = -2`$ and $`c = 3`$.

```graph
alt: The parabola y = x squared minus 2x plus 3 through the points (1, 2), (2, 3) and (3, 6).
title: Three points, one parabola
x: -2..5
y: 0..8
xstep: 1
ystep: 1
y = x^2 - 2x + 3
point P = (1, 2)
point Q = (2, 3)
point R = (3, 6)
```

Measurements work like this: a few points, and a curve that has to go through them.

> [!TIP]
> [`solve(x + y + z = 6, 2x - y + z = 3, x + 2y - z = 2)`](/math#solve%28x%20+%20y%20+%20z%20=%206,%202x%20-%20y%20+%20z%20=%203,%20x%20+%202y%20-%20z%20=%202%29) shows every step.

## Practice

Solve problems 1 to 4, and write each answer as $`(x, y, z)`$.

1. $`x + y + z = 9`$, $`y + z = 7`$, $`z = 4`$
2. $`x + y + z = 6`$, $`x - y + z = 2`$, $`x + y - z = 0`$
3. $`x + 2y + z = 8`$, $`2x - y + z = 3`$, $`x + y - z = 0`$
4. $`2x + y = 7`$, $`y + 2z = 5`$, $`x + z = 3`$
5. Three numbers add up to 18. The second one is twice the first, and the third one is 3 more than the second. What are they?
6. Which parabola goes through $`(0, 1)`$, $`(1, 0)`$ and $`(2, 3)`$?
7. A cinema sells 50 tickets for 360. Adults pay 10, students 6 and children 4, and there are twice as many students as children. How many adults are there?
8. How many equations do you need, at least, to pin down five letters?

:::solution Answers
1. $`(2, 3, 4)`$. Start at the end and go up.
2. $`(1, 2, 3)`$. The first minus the second gives $`2y = 4`$, and the first minus the third gives $`2z = 6`$.
3. $`(1, 2, 3)`$
4. $`(2, 3, 1)`$
5. $`(3, 6, 9)`$
6. $`y = 2x^2 - 3x + 1`$. The first point gives $`c = 1`$ at once.
7. $`20`$, with 20 students and 10 children.
8. $`5`$, one for each letter.
:::

## Self-check

> [!CHECK]
> - Why do you need the same letter to disappear twice?
> - What do three planes have to do with three equations?
> - Why do three points fix a parabola?

## Checkpoint

You write $`x`$, $`y`$ and $`z`$ again and again, although only the numbers change. Leave them out: [PC28](/tracks/precalculus/pc28-only-the-numbers).
