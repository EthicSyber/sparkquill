---
title: "PC49: How fast right now?"
group: "Unit 4: Limits and rates of change"
summary: A speedometer shows a speed for one single moment. How can that be?
---
## What you'll learn

- the difference between average and instantaneous speed
- how a limit gives you the speed at one moment
- that the same idea works for everything that changes

## Speed needs time

You drop a stone from a bridge. After $`t`$ seconds, it has fallen about $`s(t) = 5t^2`$ meters. *How fast is it after exactly 2 seconds?*

Speed is distance divided by time. But in a single moment, no time passes and the stone doesn't move. That's $`\frac{0}{0}`$. So take a short stretch of time, and make it shorter and shorter:

| From 2 to | Distance | Time | Average speed |
|---|---|---|---|
| 3 | 25 | 1 | 25 |
| 2.1 | 2.05 | 0.1 | 20.5 |
| 2.01 | 0.2005 | 0.01 | 20.05 |
| 2.001 | 0.020005 | 0.001 | 20.005 |

The averages run toward 20. That's the speed at 2 seconds: 20 meters per second.

## With a limit

Don't stop at a table. Let the stretch have the length $`h`$:

```math
\begin{aligned}
\frac{s(2 + h) - s(2)}{h} &= \frac{5(2 + h)^2 - 20}{h} \\
&= \frac{20 + 20h + 5h^2 - 20}{h} \\
&= \frac{20h + 5h^2}{h} \\
&= 20 + 5h
\end{aligned}
```

Now let $`h`$ go to 0, and 20 is left.

> **The instantaneous rate of change at $`a`$ is** $`\lim_{h \to 0} \dfrac{f(a + h) - f(a)}{h}`$.

It's the average rate of change ([AT8](/tracks/algebra-2/at08-how-fast-it-changes)), over a stretch that shrinks to nothing.

> [!PITFALL]
> You can't put in $`h = 0`$ at the start, because that's always $`\frac{0}{0}`$. Simplify first, until the $`h`$ below is gone.

## Not only speed

| What $`f`$ tells you | What its rate of change is |
|---|---|
| distance after a time | speed |
| speed after a time | acceleration |
| liters in a tank | how fast it fills or drains |
| infected people | new infections per day |
| the cost of $`x`$ pieces | what one more piece costs |

A tank holds $`V(t) = 100 - 12t + 0.5t^2`$ liters after $`t`$ minutes. *How fast is it draining at the start?*

```math
\frac{V(h) - V(0)}{h} = \frac{-12h + 0.5h^2}{h} = -12 + 0.5h
```

At the start, it loses 12 liters per minute. The minus says that it's getting less.

> [!TIP]
> [`diffquotient(5x^2, 2)`](/math#diffquotient%285x%5E2%2C%202%29) shows all the steps for the stone.

## Practice

The stone with $`s(t) = 5t^2`$ belongs to problems 1 to 3.

1. What's its average speed from 1 to 3 seconds?
2. What's $`\frac{s(1 + h) - s(1)}{h}`$, simplified?
3. How fast is it after exactly 1 second?
4. $`f(x) = x^2 + 1`$. What's the rate of change at 3?
5. $`f(x) = 7x - 4`$. What's the rate of change at 10?
6. $`f(x) = x^2 - 6x`$. What's the rate of change at 3?
7. $`f(x) = \frac{1}{x}`$. What's the rate of change at 2?
8. A car has driven $`s(t) = 2t^2 + 3t`$ meters after $`t`$ seconds. How fast is it at 4 seconds, in meters per second?

:::solution Answers
1. $`20`$ meters per second
2. $`10 + 5h`$
3. $`10`$ meters per second
4. $`6`$
5. $`7`$. A line changes at the same rate everywhere.
6. $`0`$. That's the vertex, where the parabola turns.
7. $`-\dfrac{1}{4}`$
8. $`19`$
:::

## Self-check

> [!CHECK]
> - Why can't you calculate the speed at a moment by dividing?
> - What do you have to do before h may become 0?
> - What does a negative rate of change mean?

## Checkpoint

On a graph, the same number is a slope: [PC50](/tracks/precalculus/pc50-the-line-that-touches).
