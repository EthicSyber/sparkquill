---
title: "AT6: Flip and stretch"
group: "Unit 1: Functions"
summary: Multiply outside, and the heights change. Multiply inside, and the graph changes sideways.
---
## What you'll learn

- how to flip a graph over an axis
- how to stretch and squeeze it
- in which order to do several changes

## A minus sign flips

Put a minus sign in front of the function, and every height changes its sign. Up becomes down:

> **The graph of $`-f(x)`$ is the graph of $`f(x)`$, flipped over the x-axis.**

Put the minus sign **inside**, and the machine gets the opposite number. What was on the right is now on the left:

> **The graph of $`f(-x)`$ is the graph of $`f(x)`$, flipped over the y-axis.**

The square root shows the difference well:

```graph
alt: Three curves from the origin. The root of x goes to the right and up. Minus the root of x goes to the right and down. The root of -x goes to the left and up.
title: Two ways to flip a root
x: -6..6
y: -4..4
xstep: 1
ystep: 1
y = sqrt(x) for 0..6 "√x"
y = -sqrt(x) for 0..6 "-√x"
y = sqrt(-x) for -6..0
text (-5, 2.7) "√(-x)"
```

$`\sqrt{-x}`$ isn't forbidden. Its domain is $`x \le 0`$, because then $`-x`$ is 0 or more.

## A factor outside stretches the heights

In $`3 f(x)`$, every result is multiplied by 3. So each point ends up 3 times as far from the x-axis.

> **The graph of $`a f(x)`$ is the graph of $`f(x)`$, stretched away from the x-axis by the factor $`a`$.** If $`a`$ is between 0 and 1, it's squeezed toward the axis.

The zeros stay where they are, because 3 times 0 is still 0.

```graph
alt: A curve with zeros at -2, 0 and 2, and the same curve with its heights multiplied by a slider from -2 to 2. The zeros never move.
title: y = a(x³ - 4x)
x: -4..4
y: -8..8
xstep: 1
ystep: 2
slider a = 2 (-2..2 step 0.5)
y = x^3 - 4x
y = a(x^3 - 4x)
point (-2, 0)
point (0, 0)
point (2, 0)
```

With $`a = -2`$, it's flipped and stretched.

## A factor inside squeezes sideways

In $`f(2x)`$, the machine gets twice as much as $`x`$. So it reaches everything at **half** the place:

> **The graph of $`f(bx)`$ is the graph of $`f(x)`$, with every $`x`$ divided by $`b`$.**

If $`f`$ has a zero at 6, then $`f(2x)`$ has one at 3. And $`f\left(\frac{1}{2}x\right)`$ has one at 12.

> [!PITFALL]
> Changes on the inside do the opposite of what they look like. $`x - 3`$ goes to the right, and $`2x`$ makes the graph narrower. Ask every time: which $`x`$ gives the machine what it needs?

## Several changes

*How does $`-2(x - 1)^2 + 5`$ come from $`x^2`$?* Follow what happens to a number, from the inside to the outside:

1. subtract 1 inside: 1 to the right
2. times 2: heights doubled
3. the minus sign: flipped over the x-axis
4. plus 5: 5 up

The order on the outside matters. Stretch first, then add: that's $`2x^2 + 5`$. Add first, then stretch: that's $`2(x^2 + 5) = 2x^2 + 10`$. So stick to the order of operations. It's the same one you use for calculating.

## Practice

1. The graph of $`y = \sqrt{x}`$ is flipped over the x-axis. What's the new equation?
2. The graph of $`y = x^2 - 3x`$ is flipped over the y-axis. What's the new equation?
3. The graph of $`y = x^2 - 3x`$ is flipped over the x-axis. What's the new equation?
4. The heights of $`y = |x|`$ are multiplied by 4, and then the graph is moved 3 down. What's the new equation?
5. The graph of $`y = x^2`$ is moved 3 up, and then its heights are multiplied by 2. What's the new equation, multiplied out?
6. The point $`(4, 6)`$ lies on the graph of $`f`$. Which point lies on the graph of $`-f(x)`$?
7. The point $`(4, 6)`$ lies on the graph of $`f`$. Which point lies on the graph of $`\frac{1}{2} f(x)`$?
8. The point $`(4, 6)`$ lies on the graph of $`f`$. Which point lies on the graph of $`f(2x)`$?
9. The zeros of $`f`$ are 3 and -9. What are the zeros of $`f(3x)`$?
10. What's the range of $`f(x) = -3|x + 1| + 4`$?

:::solution Answers
1. $`y = -\sqrt{x}`$
2. $`y = x^2 + 3x`$. In $`(-x)^2 - 3(-x)`$, only the second term changes.
3. $`y = -x^2 + 3x`$. The minus sign reaches every term.
4. $`y = 4|x| - 3`$
5. $`y = 2x^2 + 6`$, from $`2(x^2 + 3)`$.
6. $`(4, -6)`$
7. $`(4, 3)`$
8. $`(2, 6)`$. The machine gets its 4 when $`x`$ is 2.
9. $`1`$ and $`-3`$. Every place is divided by 3.
10. $`y \le 4`$. It opens downward, and its highest point is $`(-1, 4)`$.
:::

## Self-check

> [!CHECK]
> - What's the difference between $`-f(x)`$ and $`f(-x)`$?
> - Why don't the zeros move in $`5 f(x)`$?
> - In which order do you read several changes?

## Checkpoint

Some graphs don't change at all when you flip them. They get a name of their own: [AT7](/tracks/algebra-2/at07-even-and-odd).
