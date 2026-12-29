---
title: "RA79: Why calculus works"
group: "Unit 5: Sequences of functions"
summary: A last, beautiful sum that uses nearly everything, and the whole track on one page.
---
## What you'll learn

- how all the tools work together in one proof
- which idea carries the whole building
- where the road goes from here

## A dream that's true

In 1697, Johann Bernoulli asked for the area under $`x^{-x}`$ from 0 to 1. No antiderivative helps here. And still, the answer is wonderful:

```math
\int_0^1 \frac{1}{x^x}\,dx = \sum_{n = 1}^{\infty} \frac{1}{n^n} = 1 + \frac{1}{4} + \frac{1}{27} + \frac{1}{256} + \dots
```

It's called the sophomore's dream, because it looks like the kind of rule that a beginner makes up. But it's true.

```graph
alt: The curve of 1 over x to the x, from 0 to 1. It starts at 1, climbs to about 1.44 near 0.37, and comes back to 1.
title: The area under this curve is 1 + 1/4 + 1/27 + 1/256 + ...
x: 0..1.1
y: 0..1.6
xstep: 0.5
ystep: 0.5
y = 1/x^x for 0.001..1
point (0, 1)
point (1, 1)
```

> **Why?** Powers with any exponent are defined by $`e`$ and $`\ln`$ ([RA63](/tracks/real-analysis/ra63-a-logarithm-from-an-area)), and $`e`$ by its series ([RA73](/tracks/real-analysis/ra73-the-exponential-from-nothing)):
>
> ```math
> x^{-x} = e^{-x\ln(x)} = \sum_{n = 0}^{\infty} \frac{(-x\ln(x))^n}{n!}
> ```
>
> **A roof.** On $`(0, 1]`$, $`-x\ln(x)`$ is never below 0. Its slope $`-\ln(x) - 1`$ is 0 at $`\frac{1}{e}`$, and the value there is $`\frac{1}{e}`$. At 0, it goes to 0, so fill the hole with 0. So each term has the roof $`\frac{1}{e^n \cdot n!}`$, and these add up. By the M-test ([RA70](/tracks/real-analysis/ra70-a-roof-of-numbers)), the series converges uniformly on $`[0, 1]`$. So you may integrate term by term ([RA68](/tracks/real-analysis/ra68-first-the-limit-or-the-area)).
>
> **The areas.** Integrate by parts again and again. Each round takes one factor $`-\ln(x)`$ away, and the parts at 0 and 1 vanish:
>
> ```math
> \int_0^1 x^n(-\ln(x))^k\,dx = \frac{k}{n + 1}\int_0^1 x^n(-\ln(x))^{k - 1}\,dx
> ```
>
> Start with $`k = n`$. After $`n`$ rounds, you get $`\frac{n!}{(n + 1)^{n}} \cdot \frac{1}{n + 1} = \frac{n!}{(n + 1)^{n + 1}}`$. The $`n!`$ cancels:
>
> ```math
> \int_0^1 x^{-x}\,dx = \sum_{n = 0}^{\infty} \frac{1}{(n + 1)^{n + 1}}
> ```
>
> Count from 1 instead of 0. ∎

The sum converges at a breathtaking speed. Four terms give $`1.2909\dots`$, and the exact value is $`1.29128\dots`$

Look at what this one proof used: the logarithm, the exponential, the highest place on an interval, a limit that closes a hole, a comparison of sums, uniform convergence, and the fundamental theorem. Every unit was needed.

## One idea carries everything

Go backward, and ask "why?" at every step.

| Claim | Because of | Lesson |
|---|---|---|
| Every differential equation with a good right side has one solution | contractions of functions | [RA78](/tracks/real-analysis/ra78-every-start-has-a-future) |
| Power series behave like polynomials | uniform convergence | [RA72](/tracks/real-analysis/ra72-power-series-are-smooth) |
| Areas and slopes undo each other | the mean value theorem | [RA61](/tracks/real-analysis/ra61-the-two-halves-meet) |
| Somewhere, the average slope is reached | a highest place | [RA53](/tracks/real-analysis/ra53-the-average-is-reached) |
| Continuous functions have a highest place | sequences with a limit point | [RA43](/tracks/real-analysis/ra43-highest-and-lowest) |
| Bounded sequences have a limit point | rising sequences with a roof have a limit | [RA14](/tracks/real-analysis/ra14-pick-and-choose) |
| Rising sequences with a roof have a limit | the smallest upper bound | [RA11](/tracks/real-analysis/ra11-up-but-never-over) |
| Every bounded set has a smallest upper bound | the real numbers have no holes | [RA2](/tracks/real-analysis/ra02-no-holes-left) |

At the bottom, there's a single sentence about numbers. Nothing in calculus works on the fractions alone: $`x^2 - 2`$ would skip its zero, a curve could climb and never have a highest place, and a function with the slope 0 wouldn't have to be constant. That's why Dedekind and Cantor cared so much about what a number is. The answer to "why does calculus work?" is: **because the line has no holes.**

## The three questions

When you meet a new claim, you can now ask what mathematicians ask:

1. **Does it exist?** (A limit, a highest place, a slope, an area, a solution.)
2. **Is it for each one, or for all at once?** (Continuous or uniformly continuous. Point by point or uniform.)
3. **May I swap that?** (Two sums. A limit and an integral. A limit and a slope.)

Most mistakes in calculus are a "yes" to one of these without a reason.

## Where to go

- **Measure theory** measures any set, like the blanket in [RA29](/tracks/real-analysis/ra29-a-blanket-for-all-fractions). Lebesgue's integral is built on it. Limits and integrals get along there much better.
- **Topology** keeps only open sets ([RA40](/tracks/real-analysis/ra40-open-and-closed)), and forgets distances altogether.
- **Functional analysis** treats functions as points in a space, as you did in [RA66](/tracks/real-analysis/ra66-the-largest-distance) and [RA78](/tracks/real-analysis/ra78-every-start-has-a-future).
- **Complex analysis** takes slopes with complex numbers. There, one derivative is enough to get all of them, and flat functions like the one in [RA75](/tracks/real-analysis/ra75-flat-but-not-zero) can't exist.

This is the last lesson of the last math track here. From counting on your fingers to a proof that the future of a differential equation is determined, it's one road, and each stone on it lies on the one before. You've seen where the first stone lies. Well done.

> [!PITFALL]
> A proof isn't a decoration for something that you already know. It tells you how far a claim reaches, and where it stops.

> [!TIP]
> `nint(1/x^x, 0, 1)` ([try it](/math#nint%281%2Fx%5Ex%2C%200%2C%201%29)) finds the area as a decimal, and `decimal(sum(1/n^n, n, 1, 10))` ([try it](/math#decimal%28sum%281%2Fn%5En%2C%20n%2C%201%2C%2010%29%29)) the sum. Compare them.

## Practice

The last ones. Take your time.

1. What's the largest value of $`-x\ln(x)`$ on $`(0, 1]`$?
2. What's $`\int_0^1 x(-\ln(x))\,dx`$?
3. What's the fourth term of $`\sum_{n = 1}^{\infty} \frac{1}{n^n}`$?
4. What does $`x^x`$ go to for $`x \to 0`$ from the right?

True or false?

5. A sequence of continuous functions that converges point by point has a continuous limit.
6. If a bounded function on $`[a, b]`$ has only finitely many gaps, it has an integral.
7. A smooth function is always equal to its Taylor series.
8. Every Cauchy sequence of real numbers has a limit.
9. A function with the slope 0 on $`\{x : x \ne 0\}`$ is constant there.

:::solution Answers
1. $`\frac{1}{e}`$. At $`x = \frac{1}{e}`$.
2. $`\frac{1}{4}`$. $`\frac{n!}{(n + 1)^{n + 1}}`$ with $`n = 1`$
3. $`\frac{1}{256}`$. $`4^4 = 256`$
4. $`1`$. $`x\ln(x)`$ goes to 0, and $`e^0 = 1`$.
5. False. $`x^n`$ on $`[0, 1]`$ has a limit with a jump.
6. True. Finitely many places have the length 0.
7. False. $`e^{-\frac{1}{x^2}}`$ isn't.
8. True. That's another way to say that there are no holes.
9. False. It can be 1 on the left and 2 on the right. The set isn't an interval.
:::
