---
title: "TR17: Slide a wave"
group: "Unit 2: Waves"
summary: Everything can happen a bit later. That's a phase shift, and brackets show it.
---
## What you'll learn

- how to move a wave to the side
- how to find the shift when there's a factor inside
- why one wave has many formulas

## Later and earlier

To move a graph to the right by $`h`$, write $`x - h`$ in place of $`x`$ ([AT5](/tracks/algebra-2/at05-slide-a-graph)). For waves, this is called the **phase shift**.

```graph
alt: A sine wave that starts at the origin, and the same wave moved to the side by a slider for h. A dot marks where the moved wave starts.
title: y = sin(x - h)
x: -4..10
y: -2..2
xstep: pi/2
ystep: 1
slider h = 1 (-3..3 step 0.25)
y = sin(x)
y = sin(x - h)
point (h, 0)
```

The sine starts its hill where the inside is 0. In $`\sin(x - 1)`$, that's at $`x = 1`$. In $`\sin(x + 2)`$, it's at $`x = -2`$, so that wave is moved to the left.

## With a factor inside

*How far is $`y = \sin(2x - \pi)`$ moved?* It's tempting to say $`\pi`$. But ask again: where is the inside 0?

```math
\begin{aligned}
2x - \pi &= 0 && \text{the start of the wave} \\
x &= \frac{\pi}{2} && \text{add } \pi \text{, divide by 2}
\end{aligned}
```

The wave starts at $`\frac{\pi}{2}`$. You see the same thing when you take the 2 out of the brackets:

```math
\sin(2x - \pi) = \sin\left(2\left(x - \frac{\pi}{2}\right)\right)
```

> **In $`y = a \sin(b(x - h)) + k`$, the wave is moved to the right by $`h`$.** For that, the $`b`$ has to stand in front of the brackets.

> [!PITFALL]
> In $`\sin(bx - c)`$, the shift isn't $`c`$. It's $`\frac{c}{b}`$. First take $`b`$ out, then read off the shift.

## One wave, many names

A wave that's moved by a whole period looks the same. So $`\sin x`$ and $`\sin(x - 2\pi)`$ and $`\sin(x + 4\pi)`$ all have the same graph. And there's more:

```math
\begin{aligned}
\sin(x - \pi) &= -\sin x && \text{half a period later is upside down} \\
\sin(x + \frac{\pi}{2}) &= \cos x && \text{a quarter earlier is the cosine}
\end{aligned}
```

So a question such as "what's the shift of this wave?" can have several right answers. Usually you take the one that's closest to 0.

> [!TIP]
> To find out whether two formulas are the same wave, type `simplify(sin(x - pi) + sin(x))` into the [math tools](/math). If the result is 0, they are opposites of each other.

## Practice

1. By how much is $`y = \sin(x - 3)`$ moved to the right?
2. By how much is $`y = \cos\left(x + \frac{\pi}{4}\right)`$ moved to the left?
3. By how much is $`y = \sin(3x - 6)`$ moved to the right?
4. By how much is $`y = 5\cos(2x - \pi) + 1`$ moved to the right?
5. By how much is $`y = \sin\left(4x + \pi\right)`$ moved to the left?
6. By how much is $`y = \sin\left(\frac{x}{2} - 1\right)`$ moved to the right?
7. The graph of $`y = \sin x`$ is moved to the right by $`\frac{\pi}{6}`$. What's the new equation?
8. The graph of $`y = \sin 2x`$ is moved to the right by 5. What's the new equation?
9. Write $`\sin(x + \pi)`$ without a sum inside.
10. Write $`\cos(x - 2\pi)`$ without a difference inside.

:::solution Answers
1. $`3`$
2. $`\frac{\pi}{4}`$
3. $`2`$, because $`3x - 6 = 3(x - 2)`$.
4. $`\frac{\pi}{2}`$. The 5 and the 1 don't move it sideways.
5. $`\frac{\pi}{4}`$, because the inside is 0 at $`x = -\frac{\pi}{4}`$.
6. $`2`$, because $`\frac{x}{2} - 1`$ is 0 there.
7. $`y = \sin\left(x - \frac{\pi}{6}\right)`$
8. $`y = \sin(2(x - 5))`$, or $`\sin(2x - 10)`$. Put $`x - 5`$ in place of $`x`$.
9. $`-\sin x`$
10. $`\cos x`$, a whole period.
:::

## Self-check

> [!CHECK]
> - Which question finds the start of a wave?
> - Why isn't the shift of $`\sin(2x - 6)`$ equal to 6?
> - Which shifts leave a wave as it is?

## Checkpoint

You know all four numbers of a wave. Put them together and draw: [TR18](/tracks/trigonometry/tr18-draw-any-wave).
