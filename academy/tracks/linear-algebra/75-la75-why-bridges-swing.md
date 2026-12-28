---
title: "LA75: Why bridges swing"
group: "Unit 5: Eigenvalues"
summary: Everything that can swing has its own rhythms, and they're the roots of eigenvalues.
---
## What you'll learn

- what normal modes are
- how to find the rhythms of a swinging thing
- what happens when somebody pushes in the right rhythm

## Two carts and three springs

Two carts stand between two walls, and springs connect wall, cart, cart and wall. $`x`$ and $`y`$ say how far each cart is from its place. If you push the first one to the right, the left spring pulls it back, and the middle one pushes it back. The forces give

```math
\begin{aligned}
x'' &= -2x + y \\
y'' &= x - 2y
\end{aligned}
```

The same numbers as for the two rooms in [LA74](/tracks/linear-algebra/la74-motion-in-its-own-directions), but now with the **second** derivative. With

```math
K = \begin{bmatrix}2 & -1 \\ -1 & 2\end{bmatrix}
```

that's $`\vec{x}\,'' = -K\vec{x}`$. For a single cart, $`x'' = -\omega^2 x`$ is solved by $`x = \cos(\omega t)`$. So an eigenvector of $`K`$ with the eigenvalue $`\lambda`$ swings with

```math
\omega = \sqrt{\lambda}
```

## The modes

$`K`$ has the eigenvalue 1 for $`(1, 1)`$ and 3 for $`(1, -1)`$:

- **Together**: both carts move the same way, and the middle spring does nothing. $`\omega = 1`$.
- **Against each other**: the middle spring is squeezed and pulled, so it's faster. $`\omega = \sqrt{3}`$.

These are the **normal modes**. Every other motion is a mix of them. Move the time, and change how much of each mode there is:

```graph
alt: Two carts between two walls. A slider moves the time, and two more sliders set how much the carts swing together and against each other.
title: Two carts, two modes
x: 0..9
y: -1.5..1.5
grid: none
slider s = 0 (0..25 step 0.1)
slider a = 0.8 (0..0.8 step 0.2)
slider b = 0 (0..0.8 step 0.2)
segment (0, -0.8) (0, 0.8)
segment (9, -0.8) (9, 0.8)
dashed segment (0, 0) (9, 0)
point (3 + a*cos(s) + b*cos(1.732*s), 0) "1"
point (6 + a*cos(s) - b*cos(1.732*s), 0) "2"
```

A chain of 100 carts has 100 modes. A guitar string has endlessly many, and you hear them as the tones of [LA61](/tracks/linear-algebra/la61-a-sound-in-pieces).

## Push in the right rhythm

You know it from a swing: small pushes in its own rhythm make it go higher and higher. Pushes in any other rhythm cancel out. That's **resonance**.

In June 2000, the Millennium Bridge opened in London, and thousands of people walked across. Every step pushes a little to the side, and the bridge had a mode that swings sideways with about one swing per second, just like people who walk. It began to sway. Then everybody walked in its rhythm to keep their balance, and that made it even worse. Two days later, the bridge was closed, and it took almost two years to build in dampers.

So before a bridge is built, engineers cut it into thousands of small pieces in the computer, write down the matrix $`K`$, and look for its **smallest** eigenvalues. Those are the slow modes, which people, wind and earthquakes can reach. If one of them is in a bad place, they make the bridge stiffer or heavier.

> [!NOTE]
> The Tacoma Narrows Bridge broke in the wind in 1940, and people often call that resonance. It's a bit different. The wind didn't push in a fixed rhythm. The twisting bridge changed the wind so that it pushed harder and harder. The mode was the bridge's own, though.

> [!PITFALL]
> $`\omega`$ isn't the number of swings per second. It's an angle per second. One whole swing is $`2\pi`$, so there are $`\frac{\omega}{2\pi}`$ swings per second.

> [!TIP]
> `eigen([[2, -1], [-1, 2]])` ([try it](/math#eigen%28%5B%5B2%2C%20-1%5D%2C%20%5B-1%2C%202%5D%5D%29)) finds the modes of the two carts.

## Practice

1. What does $`K`$ make of $`(1, -1)`$?
2. A mode has the eigenvalue 4. What's $`\omega`$?
3. How long does one swing take, if the eigenvalue is 9?
4. $`(2, 0) = (1, 1) + (1, -1)`$. You pull the first cart by 2 and let go. Where is it at the time $`t`$?

With a softer spring in the middle, $`K = \begin{bmatrix}5 & -2 \\ -2 & 5\end{bmatrix}`$.

5. What's the smaller eigenvalue?
6. Which direction belongs to it?
7. And what's the larger eigenvalue?

And about bridges:

8. You double all the masses. Then all the numbers in $`K`$ are half as large. What does an eigenvalue of 1 become?
9. A footbridge has a mode with the eigenvalue 40. What's $`\omega`$, rounded to one decimal?

:::solution Answers
1. $`(3, -3)`$
2. $`2`$
3. $`\frac{2\pi}{3}`$ seconds, because $`\omega = 3`$.
4. $`\cos(t) + \cos(\sqrt{3}t)`$
5. $`3`$
6. $`(1, 1)`$ or any multiple of it. Both carts move together.
7. $`7`$
8. $`\frac{1}{2}`$. Heavier things swing more slowly.
9. $`6.3`$. That's about one swing per second, the rhythm of walking. Better change the plans!
:::

## Self-check

> [!CHECK]
> - What's a normal mode?
> - Why is the root of the eigenvalue the speed of the swing?
> - Why do engineers look for the smallest eigenvalues?

## Checkpoint

A bridge has a matrix with thousands of rows, and the web has billions. How do you find eigenvalues without an equation? [LA76](/tracks/linear-algebra/la76-just-keep-multiplying)
