---
title: "NM69: Place and speed"
group: "Unit 5: Simulating motion"
summary: A thing that moves needs two numbers, and each one has its own rule.
---
## What you'll learn

- why the state of a moving thing is a place and a speed
- how to turn a second derivative into two first ones
- how to simulate a fall with air

## One number isn't enough

A photo shows a ball at a height of 20 meters. Where will it be in a second? You can't know. Is it flying up, or falling down? The place alone doesn't tell you the future. You need the **place and the speed**.

So the state has two numbers, and each one gets a rule:

- The place changes with the speed: $`x' = v`$.
- The speed changes with the push: $`v' = a`$. That's the acceleration.

## Two rules instead of one

Newton's law gives you a second derivative, such as $`x'' = -9.81`$ for a falling ball. Give the first derivative its own letter, $`v = x'`$. Then $`x''`$ is just $`v'`$, and you have two equations with first derivatives:

| Equation | Rules |
|---|---|
| $`x'' = -9.81`$ | $`x' = v`$ and $`v' = -9.81`$ |
| $`y'' = -4y`$ | $`y' = v`$ and $`v' = -4y`$ |
| $`y'' + 3y' + 2y = 0`$ | $`y' = v`$ and $`v' = -2y - 3v`$ |

This always works. An equation with a third derivative needs three letters, and so on. That's why simulation programs only know first derivatives, but any number of letters.

## By hand

*A ball falls from 20 meters, and we take $`10`$ for the pull. Steps of half a second, with Euler:*

| Time | Height | Speed | Change of height | Change of speed |
|---|---|---|---|---|
| 0 | 20 | 0 | 0 | −5 |
| 0.5 | 20 | −5 | −2.5 | −5 |
| 1 | 17.5 | −10 | −5 | −5 |
| 1.5 | 12.5 | −15 | −7.5 | −5 |
| 2 | 5 | −20 | | |

Both columns change **at the same time**, with the old values. The speed is exactly right. The height isn't: the real ball hits the ground after 2 seconds.

## Now with air

Here's what makes simulations great. Air slows down a badminton shuttlecock, and the faster it is, the more: $`v' = -9.81 + 0.25 v^2`$. A small change in the rule, and everything else stays the same:

```graph
alt: The height of a shuttlecock that falls from 20 meters. With air, it's still at 10 meters after two seconds. Without air, it hits the ground after two seconds.
title: Height in meters over time in seconds
x: -0.15..3.9
y: -2..23
xstep: 1
ystep: 5
y = 20 - 4ln((e^(1.566x) + e^(-1.566x))/2) for x in 0..3.63
dashed curve (t, 20 - 4.905t^2) for t in 0..2.019
point (2, 10.24)
text (2.95, 13) "with air"
text (0.75, 7) "without air"
```

With air, the shuttlecock soon stops getting faster. The rule tells you when: nothing changes at $`9.81 = 0.25 v^2`$. That's a speed of about 6.3 meters per second.

All methods from this unit work with several letters. For RK4, look at the rules of **all** letters four times, and move all letters together.

> [!PITFALL]
> The sign matters. Here, up is positive, so a falling thing has a negative speed. The air pushes up, against the motion. For a ball that flies **up**, the air would push down, and the rule would need $`-0.25 v^2`$.

> [!TIP]
> `simulate([v, -9.81 + 0.25v^2], (h, 20), (v, 0), 2, 20)` ([try it](/math#simulate%28%5Bv%2C%20-9.81%20%2B%200.25v%5E2%5D%2C%20%28h%2C%2020%29%2C%20%28v%2C%200%29%2C%202%2C%2020%29)) follows the shuttlecock. In the square brackets, there's one rule for each letter, in the same order as the starts.

## Practice

1. $`y'' = -9y`$. With $`y' = v`$, what's $`v'`$?
2. $`y'' + 5y' + 6y = 0`$. With $`y' = v`$, what's $`v'`$?
3. How many letters do you need for $`y''' = x`$?
4. How many numbers are in the state of a planet that moves in a plane?
5. How many are there for three planets in space?
6. $`x = 0`$, $`v = 6`$, and the rules are $`x' = v`$ and $`v' = -2`$. Where are you after one step of Euler's with the width 1?
7. Where are you after the second step?
8. Where would you really be after 2 seconds?
9. A paper ball follows $`v' = -10 + 0.4v^2`$. How fast does it get in the end?

:::solution Answers
1. $`-9y`$
2. $`-6y - 5v`$
3. $`3`$
4. $`4`$. Two for the place, and two for the speed.
5. $`18`$. Each planet has three numbers for the place and three for the speed.
6. At $`6`$. The speed is now 4.
7. At $`10`$. $`6 + 4 = 10`$
8. At $`8`$. $`6 \cdot 2 - \frac{2 \cdot 2^2}{2} = 8`$
9. $`5`$ meters per second. $`v^2 = \frac{10}{0.4} = 25`$
:::

## Self-check

> [!CHECK]
> - Why isn't the place alone enough?
> - How do you turn a second derivative into two rules?
> - What does "at the same time" mean for a step with two letters?
