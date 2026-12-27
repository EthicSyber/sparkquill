---
title: "CA88: Springs and swings"
group: "Unit 6: Differential equations"
summary: Complex zeros mean waves. With friction, the waves fade away.
---
## What you'll learn

- the equation of a spring
- how $`e^{ix}`$ turns complex zeros into sines and cosines
- the three ways a door can close

## A spring

A weight hangs on a spring. Pull it out of its place of rest, and the spring pulls back, twice as hard if you pull twice as far. With $`y`$ for the distance, Newton's law says $`m y'' = -k y`$, or

```math
y'' + \omega^2 y = 0
```

with $`\omega = \sqrt{k / m}`$. The characteristic equation is $`r^2 = -\omega^2`$, so $`r = \pm i\omega`$. What is $`e^{i\omega x}`$? Euler's formula from [CA74](/tracks/calculus/ca74-five-numbers-in-one-line) knows:

```math
e^{i\omega x} = \cos(\omega x) + i \sin(\omega x)
```

The real part and the imaginary part are both solutions, and they're real functions. Take them as building blocks:

> **$`y'' + \omega^2 y = 0`$ has the solutions $`y = A \cos(\omega x) + B \sin(\omega x)`$.**

*Solve $`y'' + 9y = 0`$ with $`y(0) = 2`$ and $`y'(0) = 3`$.* It's $`\omega = 3`$. The first fact gives $`A = 2`$. The second one gives $`3B = 3`$. So $`y = 2\cos(3x) + \sin(3x)`$.

One swing takes $`\frac{2\pi}{\omega}`$. It doesn't matter how far you pull. That's why clocks with a pendulum work.

## With friction

Friction works against the speed, so there's a term with $`y'`$. *Solve $`y'' + 2y' + 5y = 0`$.*

```math
r^2 + 2r + 5 = 0 \qquad r = -1 \pm 2i
```

The $`-1`$ gives $`e^{-x}`$, and the $`2i`$ gives waves:

```math
y = e^{-x}\left(A \cos(2x) + B \sin(2x)\right)
```

> **$`r = \alpha \pm i\beta`$ gives $`e^{\alpha x}\left(A \cos(\beta x) + B \sin(\beta x)\right)`$. The real part says how fast it fades, and the imaginary part how fast it swings.**

## Three ways to close a door

A door closer is a spring with friction. What the door does depends on $`b^2 - 4ac`$, the number under the root:

| Under the root | Zeros | What the door does |
|---|---|---|
| negative | complex | swings back and forth |
| 0 | one | closes as fast as possible |
| positive | two real ones | creeps shut |

```graph
alt: A door with the equation y'' + 2d y' + y = 0 starts at the height 1. A slider changes the friction d from 0 to 0.95. Without friction the wave goes on forever. With more friction it fades faster, inside two dashed curves.
title: Turn up the friction
x: -0.5..20
y: -1.3..1.3
xstep: 5
ystep: 0.5
slider d = 0.1 (0..0.95 step 0.05)
y = e^(-d*x)*(cos(sqrt(1 - d^2)*x) + d/sqrt(1 - d^2)*sin(sqrt(1 - d^2)*x)) for 0..20
dashed curve (t, e^(-d*t)/sqrt(1 - d^2)) for t in 0..20
dashed curve (t, -e^(-d*t)/sqrt(1 - d^2)) for t in 0..20
point (0, 1)
show "friction" = d
```

The middle case is the one engineers look for: in door closers, in the springs of a car, in the needle of a scale.

> [!PITFALL]
> In $`y'' + 9y = 0`$ the waves have a 3, not a 9. And $`y'' - 9y = 0`$ has no waves at all: there $`r = \pm 3`$.

> [!TIP]
> [`y'' + 2y' + 5y = 0`](/math#y%27%27%20%2B%202y%27%20%2B%205y%20%3D%200) finds the zeros and writes the waves.

## Practice

Find all solutions, or the one that fits the facts.

1. $`y'' + 16y = 0`$
2. $`y'' + y = 0`$ with $`y(0) = 0`$ and $`y'(0) = 5`$
3. $`y'' + 4y = 0`$ with $`y(0) = 3`$ and $`y'(0) = 8`$
4. $`y'' + 4y' + 13y = 0`$
5. $`y'' + 2y' + 2y = 0`$ with $`y(0) = 1`$ and $`y'(0) = 0`$
6. How long does one swing of $`y'' + 25y = 0`$ take?
7. For which $`b > 0`$ does the door $`y'' + b y' + 9y = 0`$ close as fast as possible?
8. Does $`y'' + 5y' + 4y = 0`$ swing or creep?

:::solution Answers
1. $`y = A \cos(4x) + B \sin(4x)`$
2. $`y = 5 \sin x`$
3. $`y = 3\cos(2x) + 4\sin(2x)`$
4. $`y = e^{-2x}\left(A \cos(3x) + B \sin(3x)\right)`$
5. $`y = e^{-x}\left(\cos x + \sin x\right)`$
6. $`\dfrac{2\pi}{5}`$
7. $`b = 6`$, because then $`b^2 - 36 = 0`$.
8. It creeps, because $`r = -1`$ and $`r = -4`$ are real.
:::

## Self-check

> [!CHECK]
> - Where do the sines and cosines come from?
> - What do the real and the imaginary part of $`r`$ tell you?
> - Which of the three cases does a good door closer use?

## Checkpoint

Nobody touches the spring after the start. What if somebody keeps pushing? [CA89](/tracks/calculus/ca89-a-push-from-outside).
