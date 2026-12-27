---
title: "TR41: More turns inside"
group: "Unit 4: Inverse functions and equations"
summary: If 2x runs through two turns while x runs through one, there are twice as many solutions.
---
## What you'll learn

- how to pick the solutions in a given stretch
- how to solve equations with $`2x`$, $`3x`$ or $`\frac{x}{2}`$ inside
- how to tell in advance how many solutions there will be

## Only one turn

*Solve $`\cos x = -\frac{1}{2}`$ for $`0 \le x < 2\pi`$.* Find all solutions, and then keep those in the stretch:

- $`\frac{2\pi}{3} + 2\pi n`$: only $`n = 0`$ fits, and gives $`\frac{2\pi}{3}`$.
- $`-\frac{2\pi}{3} + 2\pi n`$: with $`n = 0`$, it's too small. With $`n = 1`$, it's $`\frac{4\pi}{3}`$.

So there are two solutions, $`\frac{2\pi}{3}`$ and $`\frac{4\pi}{3}`$. The sign $`<`$ on the right means that $`2\pi`$ itself doesn't count, because it's the same point as 0.

## Something more than x

*Solve $`\sin 2x = \frac{1}{2}`$ for $`0 \le x < 2\pi`$.* Read it as: the sine of **something** is $`\frac{1}{2}`$. Solve for that something first, with all of its solutions, and only then divide:

```math
\begin{aligned}
\sin 2x &= \frac{1}{2} \\
2x &= \frac{\pi}{6} + 2\pi n && \text{the first angle} \\
2x &= \frac{5\pi}{6} + 2\pi n && \text{the second one} \\
x &= \frac{\pi}{12} + \pi n && \text{divide everything by 2} \\
x &= \frac{5\pi}{12} + \pi n
\end{aligned}
```

Now put in numbers for $`n`$. $`n = 0`$ and $`n = 1`$ stay in the stretch, so there are **four** solutions:

```math
\frac{\pi}{12} \qquad \frac{5\pi}{12} \qquad \frac{13\pi}{12} \qquad \frac{17\pi}{12}
```

> **Write down $`+ 2\pi n`$ first, and divide afterwards. The $`2\pi n`$ is divided, too.**

> [!PITFALL]
> If you take only $`\frac{\pi}{6}`$ and $`\frac{5\pi}{6}`$, divide them by 2 and stop, you've lost two of the four. The $`n`$ keeps them for you.

## Why four?

While $`x`$ goes around once, $`2x`$ goes around **twice**. So the wave has two periods in the stretch ([TR16](/tracks/trigonometry/tr16-how-long)), and the level line meets each of them twice. Try other numbers:

```graph
alt: The graph of the sine of b times x from 0 to 2 pi and a level line at one half. A slider changes b. With b = 2, the line meets the wave four times, and with b = 3 six times.
title: y = sin(bx) and y = 1/2
x: -0.3..6.6
y: -2..2
xstep: pi/2
ystep: 1
slider b = 2 (1..6 step 1)
y = sin(b*x) for 0..6.2832
dashed line (0, 0.5) (1, 0.5)
show "Meetings" = 2b
```

With $`3x`$, there are six solutions, and with $`\frac{x}{2}`$, there can be fewer than two, because the wave doesn't finish its period.

## With a shift

*Solve $`\cos\left(x - \frac{\pi}{4}\right) = 1`$.* The something is $`x - \frac{\pi}{4}`$:

```math
\begin{aligned}
\cos\left(x - \frac{\pi}{4}\right) &= 1 \\
x - \frac{\pi}{4} &= 2\pi n && \text{the cosine is 1 at 0} \\
x &= \frac{\pi}{4} + 2\pi n && \text{add the shift}
\end{aligned}
```

> [!TIP]
> Give the [math tools](/math#solve%28sin%282x%29%20=%201/2,%200%20%3C=%20x%20%3C%202pi%29) the stretch after a comma: `solve(sin(2x) = 1/2, 0 <= x < 2pi)`. In degrees, write `solve(sin(2x°) = 1/2, 0 <= x < 360)`.

## Practice

1. Solve $`\sin x = -\frac{\sqrt{3}}{2}`$ for $`0 \le x < 2\pi`$.
2. Solve $`\tan x = -1`$ for $`0 \le x < 2\pi`$.
3. Solve $`\cos 2x = \frac{1}{2}`$ for $`0 \le x < 2\pi`$.
4. Solve $`\sin 3x = 1`$ for $`0 \le x < 2\pi`$.
5. Solve $`\tan 2x = 1`$ for $`0 \le x < \pi`$.
6. Solve $`\sin\frac{x}{2} = \frac{1}{2}`$ for $`0 \le x < 2\pi`$.
7. Solve $`\sin\left(x + \frac{\pi}{6}\right) = 1`$ for $`0 \le x < 2\pi`$.
8. Find all solutions of $`\cos 4x = 0`$.
9. How many solutions does $`\cos 5x = \frac{1}{3}`$ have for $`0 \le x < 2\pi`$?

:::solution Answers
1. $`x = \frac{4\pi}{3}`$ or $`x = \frac{5\pi}{3}`$
2. $`x = \frac{3\pi}{4}`$ or $`x = \frac{7\pi}{4}`$
3. $`x = \frac{\pi}{6}`$ or $`x = \frac{5\pi}{6}`$ or $`x = \frac{7\pi}{6}`$ or $`x = \frac{11\pi}{6}`$
4. $`x = \frac{\pi}{6}`$ or $`x = \frac{5\pi}{6}`$ or $`x = \frac{3\pi}{2}`$
5. $`x = \frac{\pi}{8}`$ or $`x = \frac{5\pi}{8}`$
6. $`x = \frac{\pi}{3}`$ or $`x = \frac{5\pi}{3}`$
7. $`x = \frac{\pi}{3}`$
8. $`x = \frac{\pi}{8} + \frac{\pi n}{4}`$
9. $`10`$, two in each of the five periods.
:::

## Self-check

> [!CHECK]
> - When do you divide, before or after you write $`+ 2\pi n`$?
> - Why does $`\sin 2x = \frac{1}{2}`$ have four solutions in one turn?
> - What happens to the $`2\pi n`$ when you divide by 3?

## Checkpoint

So far, the sine stood alone on its side. Now it's wrapped up in other things: [TR42](/tracks/trigonometry/tr42-unwrap-it-first).
