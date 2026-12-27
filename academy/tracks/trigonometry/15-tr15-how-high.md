---
title: "TR15: How high"
group: "Unit 2: Waves"
summary: One number sets how far a wave swings, and another one sets the line it swings around.
---
## What you'll learn

- what the amplitude and the midline are
- how to find both from the formula
- how to find both from the highest and the lowest value

## Two numbers outside

You know from [AT6](/tracks/algebra-2/at06-flip-and-stretch) what numbers **outside** a function do: a factor stretches the heights, and a number that's added lifts the graph. Try both on the sine:

```graph
alt: A sine wave between -1 and 1, and a second wave whose height and position are set by two sliders. A dashed line shows the middle of the second wave.
title: y = a sin(x) + k
x: -0.5..13
y: -5..7
xstep: pi
ystep: 1
slider a = 2 (-4..4 step 0.5)
slider k = 1 (-2..3 step 0.5)
y = sin(x)
y = a*sin(x) + k
dashed segment (-0.5, k) (13, k)
show "Highest" = k + |a|
show "Lowest" = k - |a|
```

> In $`y = a \sin x + k`$, the **midline** is the line $`y = k`$. The **amplitude** is $`|a|`$, the way from the midline up to the top, or down to the bottom.

An amplitude is a distance, so it's never negative. What does the minus in $`-2\sin x`$ do, then? It flips the wave over its midline. The first hill becomes a valley.

## From the formula to the heights

*What are the highest and the lowest value of $`y = 5 - 3\cos x`$?*

The midline is $`y = 5`$, and the amplitude is 3. So the wave goes 3 up and 3 down from 5:

```math
5 + 3 = 8 \qquad 5 - 3 = 2
```

The range is $`2 \le y \le 8`$. The period is still $`2\pi`$, because nothing changed inside.

> [!PITFALL]
> The height from the bottom to the top is **twice** the amplitude. Here it's 6, but the amplitude is 3.

## From the heights to the formula

*The water in a harbor rises to 7 m and falls to 3 m. What are the midline and the amplitude?*

The midline is halfway between the two, so it's their average. The amplitude is half of the difference:

```math
\begin{aligned}
k &= \frac{7 + 3}{2} = 5 && \text{the average} \\
a &= \frac{7 - 3}{2} = 2 && \text{half of the difference}
\end{aligned}
```

So the water swings between 3 and 7 like $`y = 2 \sin x + 5`$. How fast it does that is a different question, and it comes next.

## Practice

1. What's the amplitude of $`y = 7\sin x`$?
2. What's the amplitude of $`y = -4\cos x + 1`$?
3. What's the midline of $`y = 3\sin x - 6`$?
4. What's the highest value of $`y = 2\cos x + 9`$?
5. What's the lowest value of $`y = 10 - 4\sin x`$?
6. What's the lowest value of $`y = \frac{1}{2}\sin x + 3`$?
7. A wave has the highest value 20 and the lowest value 8. What's its amplitude?
8. A wave has the highest value 5 and the lowest value -9. What's its midline?
9. A sine wave has the amplitude 6, the midline $`y = -1`$ and the period $`2\pi`$. It starts at the midline at $`x = 0`$ and goes up. What's its formula?
10. The same wave as in problem 9 is flipped over its midline. What's its formula?

:::solution Answers
1. $`7`$
2. $`4`$. The minus flips the wave, but the distance is 4.
3. $`y = -6`$
4. $`11`$, from $`9 + 2`$.
5. $`6`$, from $`10 - 4`$.
6. $`\frac{5}{2}`$, from $`3 - \frac{1}{2}`$.
7. $`6`$, from $`\frac{20 - 8}{2}`$.
8. $`y = -2`$, from $`\frac{5 - 9}{2}`$.
9. $`y = 6\sin x - 1`$
10. $`y = -6\sin x - 1`$
:::

## Self-check

> [!CHECK]
> - What does the amplitude measure, and from where?
> - What does a negative factor do to a wave?
> - How do you get the midline from the highest and the lowest value?

## Checkpoint

You can set the height of a wave. Now set its length: [TR16](/tracks/trigonometry/tr16-how-long).
