---
title: "RA47: A point that stays"
group: "Unit 3: Continuity"
summary: A continuous function from an interval into itself always leaves some point where it is.
---
## What you'll learn

- why every map of an interval into itself has a fixed point
- what that says about maps, coffee and iteration
- what you now know about continuity, on one page

## Somebody stays seated

Take a rubber band that lies along a ruler from 0 to 1. Stretch it, press it together, fold it, as you like, but keep it between 0 and 1, and don't tear it. Then at least one point of the band is exactly where it was before.

> [!NOTE]
> **Fixed points.** If $`g`$ is continuous on $`[a, b]`$ and all its values are in $`[a, b]`$, then there's a $`c`$ with $`g(c) = c`$.

> **Why?** Look at $`f(x) = g(x) - x`$. It's continuous. At the left end, $`g(a) \ge a`$, so $`f(a) \ge 0`$. At the right end, $`g(b) \le b`$, so $`f(b) \le 0`$. Nothing is skipped, so there's a $`c`$ with $`f(c) = 0`$. ∎

In the picture, the graph starts on the left side of the square and ends on the right side. So it has to cross the diagonal $`y = x`$.

```graph
alt: A square from 0 to 1 with its diagonal y = x, dashed, and the curve y = cos(x). The curve starts at (0, 1), ends at (1, 0.54), and crosses the diagonal at about 0.74.
title: The graph has to cross the diagonal
x: 0..1.2
y: 0..1.2
xstep: 0.5
ystep: 0.5
y = cos(x) for 0..1
dashed segment (0, 0) (1, 1)
dashed segment (1, 0) (1, 1)
dashed segment (0, 1) (1, 1)
point (0.7391, 0.7391) "c"
```

All conditions are needed. $`x + 1`$ has no fixed point, but it doesn't stay in any interval. $`x^2`$ on $`(0, 1)`$ stays in there, but its fixed points 0 and 1 are missing. And a function with a jump can jump over the diagonal.

In the plane, the theorem is true as well (Brouwer), but much harder to prove. Put a map of your town on a table in your town: exactly one point of the map lies on the place that it shows. Or stir a cup of coffee: afterwards, at least one point of the surface is where it was.

## Does the iteration find it?

In [NM23](/tracks/numerical-methods/nm23-what-goes-in-comes-out), you solved equations by going round and round: $`x_{n + 1} = g(x_n)`$. If this sequence goes to $`L`$, and $`g`$ is continuous, then $`g(L) = L`$ ([RA36](/tracks/real-analysis/ra36-sequences-decide)). But it doesn't have to go anywhere. For $`g(x) = 1 - x`$ on $`[0, 1]`$, the fixed point is $`\frac{1}{2}`$. If you start at 0, you get $`0, 1, 0, 1, \dots`$

So this theorem says that there is a fixed point, and not how to find it. When does the iteration work for sure? If $`g`$ is Lipschitz with $`L < 1`$, every step makes the distances shorter. That's the theorem about contractions, and it's one of the high points of unit 5.

## Continuity on one page

| What you have | What you get | Where |
|---|---|---|
| continuous at $`a`$, $`f(a) > 0`$ | positive in a whole strip | [RA35](/tracks/real-analysis/ra35-no-gap-here) |
| continuous at $`a`$, $`x_n \to a`$ | $`f(x_n) \to f(a)`$ | [RA36](/tracks/real-analysis/ra36-sequences-decide) |
| sums, products, chains | continuous again | [RA37](/tracks/real-analysis/ra37-build-new-ones) |
| rising | only jumps, and only countably many | [RA38](/tracks/real-analysis/ra38-kinds-of-gaps) |
| continuous on $`[a, b]`$ | no height is skipped | [RA42](/tracks/real-analysis/ra42-nothing-is-skipped) |
| continuous on $`[a, b]`$ | a highest and a lowest value | [RA43](/tracks/real-analysis/ra43-highest-and-lowest) |
| continuous on $`[a, b]`$ | one $`\delta`$ for all places | [RA44](/tracks/real-analysis/ra44-one-delta-for-all) |
| strictly rising and continuous | a continuous inverse | [RA46](/tracks/real-analysis/ra46-the-way-back-has-no-gap) |

Nearly all of it comes from one idea: numbers without holes, and sets that limits can't leave. In the next unit, the same tools go to work on slopes and areas.

> [!PITFALL]
> The theorem promises **at least** one fixed point. $`g(x) = x`$ has all of them.

> [!TIP]
> `staysin(cos(x), 0, 1)` ([try it](/math#staysin%28cos%28x%29%2C%200%2C%201%29)) checks whether the interval stays in itself, and finds the points that stay.

## Practice

Does the theorem promise a fixed point?

1. $`\cos(x)`$ on $`[0, 1]`$
2. $`x + \frac{1}{2}`$ on $`[0, 1]`$
3. $`x^2`$ on $`(0, 1)`$
4. $`\frac{x^2 + 3}{4}`$ on $`[0, 2]`$

What's the fixed point?

5. $`g(x) = \frac{x}{2} + 3`$
6. $`g(x) = 1 - x`$
7. $`g(x) = \frac{x^2 + 3}{4}`$, the one in $`[0, 2]`$
8. $`g(x) = \frac{1}{2}\left(x + \frac{9}{x}\right)`$ on $`[1, 9]`$

And now:

9. $`g(x) = 1 - x`$, and you start at $`\frac{1}{4}`$. What do you get after two steps?

:::solution Answers
1. Yes. All values are between $`\cos(1)`$ and 1.
2. No. The values leave the interval.
3. No. The interval isn't closed, and the fixed points 0 and 1 are missing.
4. Yes. The values go from $`\frac{3}{4}`$ to $`\frac{7}{4}`$.
5. $`6`$.
6. $`\frac{1}{2}`$.
7. $`1`$. From $`x^2 - 4x + 3 = 0`$, you get 1 and 3, and only 1 is in the interval.
8. $`3`$. That's how you take roots step by step.
9. $`\frac{1}{4}`$. You're back at the start, and it goes on like that forever.
:::
