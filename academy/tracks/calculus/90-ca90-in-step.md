---
title: "CA90: In step"
group: "Unit 6: Differential equations"
summary: Push a swing at the right moment, again and again, and it goes higher and higher.
---
## What you'll learn

- how a spring answers to a push that repeats
- why the right rhythm makes the swings grow
- why friction saves the bridge

## A rhythm from outside

A spring with $`y'' + 4y = 0`$ swings with its own rhythm, $`\omega = 2`$. Now something pushes with another rhythm $`w`$:

```math
y'' + 4y = \cos(w x)
```

There's no $`y'`$, so a cosine alone will do. Put in $`y = K \cos(wx)`$, and you get $`K(4 - w^2) = 1`$:

```math
K = \frac{1}{4 - w^2}
```

For $`w = 1`$ it's $`\frac{1}{3}`$. For $`w = 1.9`$ it's already 2.56, with the same push. And for $`w = 2`$? You'd divide by 0.

## In step

For $`w = 2`$, the guess fails, and you need the extra $`x`$ from [CA89](/tracks/calculus/ca89-a-push-from-outside). *Solve $`y'' + 4y = 4\cos(2x)`$, starting at rest.* Try $`y = x\left(K \cos(2x) + L \sin(2x)\right)`$. Everything with an $`x`$ in front cancels, and it stays

```math
-4K \sin(2x) + 4L \cos(2x) = 4 \cos(2x)
```

So $`K = 0`$, $`L = 1`$, and

```math
y = x \sin(2x)
```

It fits $`y(0) = 0`$ and $`y'(0) = 0`$, so that's the whole solution. The factor $`x`$ lets the swings grow, further and further, although each push is small.

> **Resonance: if you push in the rhythm of the spring itself, the swings grow without end.**

```graph
alt: A spring with its own rhythm 2 is pushed with a rhythm w you can choose. Far from 2 the swings stay small. Close to 2 they swell up and calm down again. The closer w is to 2, the higher they get. Two dashed lines show how the swings grow when w is exactly 2.
title: Get closer to 2
x: -1..25
y: -20..20
xstep: 5
ystep: 5
slider w = 1.8 (1..1.99 step 0.01)
y = 4*(cos(w*x) - cos(2x))/(4 - w^2) for 0..25
dashed curve (t, t) for t in 0..20
dashed curve (t, -t) for t in 0..20
show "rhythm of the push" = w
```

Every child on a swing knows it. You don't need strength. You need the right moment.

## Good and bad

- A radio picks one station out of hundreds: its circuit swings with only one rhythm.
- A singer can break a glass by hitting its tone.
- In 1831, soldiers marched over a bridge near Manchester in step, and it broke. Since then, armies break step on bridges.

## Friction

Real springs lose energy. *What does $`y'' + 0.2y' + 4y = \cos(2x)`$ do in the long run?* Try $`K \cos(2x) + L \sin(2x)`$. The $`y''`$ and the $`4y`$ cancel, and only the friction is left:

```math
-0.4K \sin(2x) + 0.4L \cos(2x) = \cos(2x)
```

So $`L = 2.5`$: the swings stay at the height 2.5. The start fades away with $`e^{-0.1x}`$. Half the friction means twice the height.

> **With friction, resonance is high but not endless. In the long run only the push counts.**

> [!NOTE]
> The bridge at Tacoma, which fell in 1940, is often told as a story about resonance. It was more complicated: the wind didn't push in a rhythm. The bridge's own twisting made the wind push harder and harder.

> [!PITFALL]
> Compare the push with the rhythm of the spring, $`\omega`$, and not with $`\omega^2`$. $`y'' + 9y = \cos(9x)`$ isn't in step. $`y'' + 9y = \cos(3x)`$ is.

> [!TIP]
> [`y'' + 4y = 4cos(2x), y(0) = 0, y'(0) = 0`](/math#y%27%27%20%2B%204y%20%3D%204cos%282x%29%2C%20y%280%29%20%3D%200%2C%20y%27%280%29%20%3D%200) notices the resonance and adds the $`x`$.

## Practice

1. Which rhythm $`w`$ brings $`y'' + 49y = \cos(wx)`$ into resonance?
2. $`y'' + 4y = \cos(3x)`$ has a solution $`K \cos(3x)`$. What's $`K`$?
3. $`y'' + 25y = 9\cos(4x)`$ has a solution $`K \cos(4x)`$. What's $`K`$?
4. Is $`y'' + 16y = \sin(4x)`$ in step?
5. Solve $`y'' + y = 2\cos x`$ with $`y(0) = 0`$ and $`y'(0) = 0`$.
6. Solve $`y'' + 9y = 6\cos(3x)`$ with $`y(0) = 2`$ and $`y'(0) = 0`$.
7. $`y'' + 0.5y' + 9y = \cos(3x)`$. How high are the swings in the long run?
8. Solve $`y'' + y = 3\cos(2x)`$ with $`y(0) = 0`$ and $`y'(0) = 0`$.

:::solution Answers
1. $`w = 7`$
2. $`K = -\dfrac{1}{5}`$
3. $`K = 1`$
4. Yes. The swings grow without end.
5. $`y = x \sin x`$
6. $`y = x \sin(3x) + 2\cos(3x)`$
7. $`\dfrac{2}{3}`$, because $`0.5 \cdot 3 \cdot L = 1`$.
8. $`y = \cos x - \cos(2x)`$
:::

## Self-check

> [!CHECK]
> - What does the factor $`x`$ do to the swings?
> - How do you see from the equation whether the push is in step?
> - What does friction change?

## Checkpoint

One more stop, and then you can look back on the whole road: [CA91](/tracks/calculus/ca91-what-calculus-is-for).
