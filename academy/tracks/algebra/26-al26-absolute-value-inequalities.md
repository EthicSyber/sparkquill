---
title: "AL26: Closer than, further than"
group: "Unit 3: Inequalities"
summary: An absolute value that's less than a number is an "and", and one that's greater is an "or". The number line shows why.
---
## What you'll learn

- why $`|x| < 3`$ is one piece and $`|x| > 3`$ is two
- how to solve both kinds
- how to write "give or take" with one inequality

## Closer is in between

$`|x|`$ is the distance from zero. So $`|x| < 3`$ asks for every number **closer** to zero than 3. They lie between $`-3`$ and 3:

```graph
alt: A number line. A thick line goes from -3 to 3, with a hollow end on both sides.
title: |x| < 3
number line: -6..6
mark -3 < x < 3
```

As a chain that's $`-3 < x < 3`$: an "and".

## Further is outside

$`|x| > 3`$ asks for every number **further** from zero than 3. They lie on both sides, with a gap in the middle:

```graph
alt: A number line with two thick lines. One goes from -3 with a hollow end to the left, the other from 3 with a hollow end to the right.
title: |x| > 3
number line: -6..6
mark x < -3 or x > 3
```

That's $`x < -3 \text{ or } x > 3`$: an "or".

| With bars | Without bars | Picture |
|---|---|---|
| less than 3, $`\vert x \vert < 3`$ | $`-3 < x < 3`$ | one piece in the middle |
| greater than 3, $`\vert x \vert > 3`$ | $`x < -3 \text{ or } x > 3`$ | two pieces outside |

You don't need to learn the table by heart. Ask "closer or further?" and draw it.

## Solve "less than"

```math
\begin{aligned}
|2x + 1| &< 7 && \text{closer than 7 to zero} \\
-7 &< 2x + 1 < 7 && \text{subtract 1 from all three parts} \\
-8 &< 2x < 6 && \text{divide all three parts by 2} \\
-4 &< x < 3
\end{aligned}
```

Test an end: $`|2 \cdot 3 + 1| = 7`$. Test 0: $`|1| < 7`$ is true, and 0 is in the piece.

## Solve "greater than"

```math
\begin{aligned}
|x - 4| &\ge 2 && \text{at least 2 away from zero} \\
x - 4 &\le -2 \text{ or } x - 4 \ge 2 && \text{add 4 to both sides, in each part} \\
x &\le 2 \text{ or } x \ge 6
\end{aligned}
```

> [!PITFALL]
> In the left part, the number gets a minus **and** the sign turns. $`x - 4 \ge -2`$ would be wrong: that's not far away from zero on the left, it's nearly everything.

## Bars alone first, again

```math
\begin{aligned}
5 - 2|x| &> 1 && \text{subtract 5 from both sides} \\
-2|x| &> -4 && \text{divide both sides by } -2 \text{, turn the sign} \\
|x| &< 2 && \text{closer than 2 to zero} \\
-2 &< x < 2
\end{aligned}
```

It started with $`>`$ and is a "less than" in the end. That's why you isolate the bars before you decide between "and" and "or".

## When nothing needs solving

A distance is never negative, so look at the number first:

- $`|x + 5| < -1`$: less than a negative number? Never. **No solution.**
- $`|x + 5| > -1`$: more than a negative number? Always. **Every number** is a solution.

## Give or take

A bolt should be 20 mm wide, give or take 0.5 mm. That's a sentence about distance: the width $`w`$ is at most 0.5 away from 20.

```math
\begin{aligned}
|w - 20| &\le 0.5 && \text{at most 0.5 away from zero} \\
-0.5 &\le w - 20 \le 0.5 && \text{add 20 to all three parts} \\
19.5 &\le w \le 20.5
\end{aligned}
```

The middle stands inside the bars, the tolerance outside. Opinion polls, weather forecasts and measuring tools all speak this way.

## Practice

Solve and draw.

1. $`|x| < 5`$
2. $`|x| \ge 2`$
3. $`|x - 3| \le 4`$
4. $`|x + 1| > 6`$
5. $`|2x - 3| < 9`$
6. $`|3x + 6| \ge 3`$
7. $`2|x| + 1 \le 9`$
8. $`|x - 8| < -2`$
9. $`4 - |x| < 1`$
10. A room should have 21 degrees, give or take 2. Write it with bars, with $`t`$ for the temperature, and then without.

:::solution Answers
1. $`-5 < x < 5`$
2. $`x \le -2 \text{ or } x \ge 2`$
3. $`-1 \le x \le 7`$
4. $`x < -7 \text{ or } x > 5`$
5. $`-3 < x < 6`$, from $`-6 < 2x < 12`$.
6. $`x \le -3 \text{ or } x \ge -1`$, from $`3x \le -9 \text{ or } 3x \ge -3`$.
7. $`-4 \le x \le 4`$. First $`|x| \le 4`$.
8. No solution. A distance is never less than $`-2`$.
9. $`x < -3 \text{ or } x > 3`$. From $`-|x| < -3`$ comes $`|x| > 3`$.
10. $`|t - 21| \le 2`$, so $`19 \le t \le 23`$.
:::

## Self-check

> [!CHECK]
> - Which one is a chain, $`|x| < 8`$ or $`|x| > 8`$? Why?
> - Why isn't it enough to look at the sign before the bars are alone?
> - Which numbers does $`|x - 10| \le 3`$ describe, in words?

## Checkpoint

That's everything about inequalities with one letter. Next: [AL27](/tracks/algebra/al27-half-planes), where a second letter turns the number line into the whole plane.
