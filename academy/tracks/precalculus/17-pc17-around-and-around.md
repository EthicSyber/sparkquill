---
title: "PC17: Around and around"
group: "Unit 2: Curves that move, points in space"
summary: Cosine and sine are a clock that runs in circles.
---
## What you'll learn

- how to write a circle and an ellipse with a clock
- how to choose the start, the direction and the speed
- how to get the equation back

## The unit circle is a clock

You've known this curve since [TR4](/tracks/trigonometry/tr04-the-unit-circle). At the angle $`t`$, the point on the unit circle is $`(\cos t, \sin t)`$. Make it $`r`$ times as large, and move the center to $`(h, k)`$:

```math
x = h + r\cos t \qquad y = k + r\sin t
```

It starts on the right, turns to the left, as angles do, and is back at $`t = 2\pi`$.

## Get the equation back

*Which curve is $`x = 2 + 3\cos t`$ and $`y = -1 + 3\sin t`$?* Don't solve for $`t`$. Solve for the cosine and the sine:

```math
\cos t = \frac{x - 2}{3} \qquad \sin t = \frac{y + 1}{3}
```

You know one thing about these two: their squares add up to 1. So

```math
\begin{aligned}
\left(\frac{x - 2}{3}\right)^2 + \left(\frac{y + 1}{3}\right)^2 &= 1 \\
(x - 2)^2 + (y + 1)^2 &= 9
\end{aligned}
```

> **Get the cosine and the sine on their own. Then square and add.**

## Stretch it

With two different numbers, the circle becomes an ellipse:

```math
x = a\cos t \qquad y = b\sin t
```

The same trick gives $`\frac{x^2}{a^2} + \frac{y^2}{b^2} = 1`$, the equation from [PC5](/tracks/precalculus/pc05-two-pins-and-a-thread). That's also how every ellipse on these pages is drawn. The computer can't draw an equation directly, but it can walk along with a clock.

```graph
alt: An ellipse drawn by a point with x = a times cos t and y = b times sin t. Sliders change the time, a and b. With a = b, it is a circle.
title: x = a cos t, y = b sin t
size: equal
x: -6..6
y: -5..5
xstep: 1
ystep: 1
slider s = 50 (0..360 step 5)
slider a = 5 (1..5 step 0.5)
slider b = 3 (1..4.5 step 0.5)
dashed curve (a*cos(t), b*sin(t)) for t in 0..2pi
curve (a*cos(t), b*sin(t)) for t in 0..s*pi/180
point P = (a*cos(s°), b*sin(s°))
show "angle in degrees" = s
```

> [!PITFALL]
> On an ellipse, $`t`$ is **not** the angle to the point. At $`t = 45^\circ`$, the point is at $`\left(\frac{a}{\sqrt{2}}, \frac{b}{\sqrt{2}}\right)`$, and that's lower than 45° if $`b`$ is smaller than $`a`$.

## Start, direction and speed

| Change | What happens |
|---|---|
| $`x = r\cos t`$, $`y = r\sin t`$ | starts on the right, counterclockwise |
| $`x = r\cos t`$, $`y = -r\sin t`$ | starts on the right, clockwise |
| $`x = r\sin t`$, $`y = r\cos t`$ | starts at the top, clockwise, like the hand of a clock |
| $`x = r\sin t`$, $`y = -r\cos t`$ | starts at the bottom, counterclockwise |

And with $`\cos(kt)`$ and $`\sin(kt)`$, one turn takes $`\frac{2\pi}{k}`$, or $`\frac{360^\circ}{k}`$, the period from [TR16](/tracks/trigonometry/tr16-how-long).

## A Ferris wheel

*A wheel has the radius 15 m, and its center is 17 m above the ground. One turn takes 60 seconds, and you get on at the bottom.* In one second, it turns by 6°:

```math
x = 15\sin(6^\circ t) \qquad y = 17 - 15\cos(6^\circ t)
```

At $`t = 0`$, you're at $`(0, 2)`$, two meters up. After 20 seconds, it's $`17 - 15\cos 120^\circ = 24.5`$ meters.

> [!TIP]
> [`eliminate(x = 2 + 3cos(t), y = -1 + 3sin(t))`](/math#eliminate%28x%20=%202%20+%203cos%28t%29,%20y%20=%20-1%20+%203sin%28t%29%29) finds the equation, the center and the radius.

## Practice

1. A point starts at $`(4, 0)`$ and goes around the origin counterclockwise, once in $`2\pi`$. What are $`x`$ and $`y`$ at the time $`t`$?
2. $`x = 5\cos t`$ and $`y = 5\sin t`$. Where is the point at $`t = \frac{\pi}{2}`$?
3. What's the equation of $`x = 4 + 2\cos t`$, $`y = 2\sin t`$?
4. What's the equation of $`x = 6\cos t`$, $`y = 2\sin t`$?
5. How long does one turn of $`x = \cos\frac{\pi t}{10}`$, $`y = \sin\frac{\pi t}{10}`$ take?
6. In which direction does $`x = \sin t`$, $`y = \cos t`$ go around?
7. In a Ferris wheel, your height is $`y = 30 - 25\cos(3^\circ t)`$ meters. How high do you get?
8. And how high are you after 40 seconds?
9. The second hand of a clock is 10 cm long, and starts at the top: $`x = 10\sin(6^\circ t)`$, $`y = 10\cos(6^\circ t)`$. Where is its tip after 15 seconds?
10. What's the highest point of $`x = 3 + 2\cos t`$, $`y = 5\sin t`$?

:::solution Answers
1. $`x = 4\cos t, y = 4\sin t`$
2. $`(0, 5)`$
3. $`(x - 4)^2 + y^2 = 4`$
4. $`\frac{x^2}{36} + \frac{y^2}{4} = 1`$
5. $`20`$, from $`2\pi : \frac{\pi}{10}`$.
6. Clockwise. It starts at the top and goes to the right.
7. $`55`$ meters
8. $`42.5`$ meters, because $`\cos 120^\circ = -\frac{1}{2}`$.
9. $`(10, 0)`$, a quarter of a turn.
10. $`(3, 5)`$, where $`\sin t = 1`$ and $`\cos t = 0`$.
:::

## Self-check

> [!CHECK]
> - Why don't you solve for $`t`$ when there's a cosine and a sine?
> - What do you change to go around in the other direction?
> - How do you make a turn take 60 seconds?

## Checkpoint

A ball doesn't come back in a circle. Throw it: [PC18](/tracks/precalculus/pc18-throw-something).
