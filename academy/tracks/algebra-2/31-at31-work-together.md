---
title: "AT31: Work together"
group: "Unit 3: Polynomials, fractions and roots"
summary: Rates add up, times don't. That one idea solves questions about pumps, trips and shared costs.
---
## What you'll learn

- how to work out how long two take together
- how to use an unknown speed

## Add the rates

*One hose fills a pool in 6 hours, another one in 3. How long do both take?* Not 9 hours, and not 4.5. The two times say nothing you could add. But look at **one hour**: the first hose fills $`\frac{1}{6}`$ of the pool, and the second $`\frac{1}{3}`$. If both take $`x`$ hours, they fill $`\frac{1}{x}`$ in one hour:

```math
\begin{aligned}
\frac{1}{6} + \frac{1}{3} &= \frac{1}{x} \\
\frac{1}{2} &= \frac{1}{x} \\
x &= 2
\end{aligned}
```

> **What takes $`t`$ hours gets $`\frac{1}{t}`$ done in one hour. Those rates can be added.**

> [!TIP]
> Check whether the result makes sense. Together they have to be faster than the faster one alone.

## One of them is unknown

*Two servers copy a backup in 4 hours. One of them alone needs 6 hours more than the other alone. How long does each one need?* The faster one needs $`x`$ hours, and the slower one $`x + 6`$:

```math
\begin{aligned}
\frac{1}{x} + \frac{1}{x + 6} &= \frac{1}{4} \\
4(x + 6) + 4x &= x(x + 6) \\
8x + 24 &= x^2 + 6x \\
0 &= x^2 - 2x - 24 \\
0 &= (x - 6)(x + 4)
\end{aligned}
```

6 or -4. A time can't be negative, so the faster one needs 6 hours and the slower one 12.

> [!PITFALL]
> There are two checks now. A solution can be forbidden because of a denominator, or make no sense in the question.

## Distance, speed, time

Time is distance over speed. So if you're looking for a speed, it ends up below the line. *A trip is 120 km. If you go 20 km/h faster, you save one hour. How fast are you?*

```math
\begin{aligned}
\frac{120}{x} - \frac{120}{x + 20} &= 1 \\
120(x + 20) - 120x &= x(x + 20) \\
2400 &= x^2 + 20x \\
0 &= (x - 40)(x + 60)
\end{aligned}
```

You go 40 km/h, and the trip takes 3 hours. At 60 km/h it takes 2.

> [!NOTE]
> You go there at 60 km/h, and back at 40. The average isn't 50, because you spend more time at the lower speed. For a way of 120 km, it's 240 km in 2 + 3 hours: 48 km/h.

## Practice

1. One printer takes 10 minutes for a job, another one 15. How many minutes do both take together?
2. A pump fills a tank in 4 hours. A leak empties it in 12. How many hours does it take to fill the tank with the leak?
3. Two people clean a hall in 12 minutes together. One of them alone needs 20. How many minutes does the other one need alone?
4. Two pipes fill a pool in 6 hours together. One alone takes 5 hours longer than the other alone. How many hours does the faster one need?
5. A train goes 180 km. If it were 30 km/h faster, it would save one hour. How fast is it, in km/h?
6. You go up a hill at 30 km/h, and the same way back at 60. What's the average speed, in km/h?
7. A positive whole number plus 4 times its reciprocal is 5. The number isn't 1. What is it?
8. A group shares a cost of 240 dollars. With 4 more people, everybody would pay 10 dollars less. How many people are in the group?

:::solution Answers
1. 6, from $`\frac{1}{10} + \frac{1}{15} = \frac{1}{6}`$.
2. 6, from $`\frac{1}{4} - \frac{1}{12} = \frac{1}{6}`$.
3. 30, from $`\frac{1}{12} - \frac{1}{20} = \frac{1}{30}`$.
4. 10. The equation is $`\frac{1}{x} + \frac{1}{x + 5} = \frac{1}{6}`$, and its other solution is -3.
5. 60, from $`\frac{180}{x} - \frac{180}{x + 30} = 1`$.
6. 40. For 60 km each way, that's 120 km in 3 hours.
7. 4, from $`x + \frac{4}{x} = 5`$.
8. 8, from $`\frac{240}{x} - \frac{240}{x + 4} = 10`$.
:::

## Self-check

> [!CHECK]
> - Why can't you add the times?
> - What do you do with a leak?
> - When do you drop a solution?

## Checkpoint

So far you've avoided the forbidden numbers. Now look at them closely, because that's where the graph does something new: [AT32](/tracks/algebra-2/at32-where-a-graph-breaks).
