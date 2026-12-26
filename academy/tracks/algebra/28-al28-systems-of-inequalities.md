---
title: "AL28: Several limits at once"
group: "Unit 3: Inequalities"
summary: Budgets, times and minimums all count together. The answer is the region where every half plane overlaps.
---
## What you'll learn

- what the solutions of a system of inequalities look like
- how to find the corners of the region
- how to turn a question with several limits into a picture

## Where the halves overlap

Each inequality allows half of the plane. When both have to be true, the solutions are the points in **both** halves: where the two shadings overlap.

```math
\begin{cases} y > x - 2 \\ y \le -x + 4 \end{cases}
```

```graph
alt: The part above the dashed line y = x - 2 and the part below the solid line y = -x + 4. They overlap on the left of the point (3, 1), where the lines cross.
title: Two conditions
x: -4..7
y: -4..7
y > x - 2
y <= -x + 4
point (3, 1) "(3, 1)"
```

The overlap is the darker part, to the left of the crossing. Test a point in it: $`(0, 0)`$ gives $`0 > -2`$ and $`0 \le 4`$, both true. Test one outside: $`(5, 0)`$ gives $`0 > 3`$, which is false, and one false claim is enough to be out.

This is the "and" from [AL24](/tracks/algebra/al24-and-or-between), with one more letter.

## Corners

The region has a **corner** where the two edges cross. That's a system of equations, and you know those from [AL17](/tracks/algebra/al17-two-equations-at-once) on: $`x - 2 = -x + 4`$ gives $`x = 3`$ and $`y = 1`$.

Is the corner itself a solution? Only if **both** edges count. Here $`1 > 3 - 2`$ is false, so $`(3, 1)`$ isn't one.

## When there's no overlap

$`y > x + 3`$ and $`y < x - 1`$ have parallel edges, and the first allows only what's above the upper line, the second only what's below the lower one. They share nothing, so there's no solution.

Turn the signs, $`y < x + 3`$ and $`y > x - 1`$, and the solutions are the strip between the lines.

## A question with several limits

You bake for a party: cakes take 40 minutes of work, trays of cookies take 20. You have 4 hours, and you need at least 8 things on the table.

**1. Say what the letters are.** $`x`$ cakes and $`y`$ trays of cookies.

**2. One inequality for each limit.** 4 hours are 240 minutes, so $`40x + 20y \le 240`$, which is $`2x + y \le 12`$ when you divide by 20. At least 8 things: $`x + y \ge 8`$.

**3. Don't forget the quiet ones.** You can't bake $`-3`$ cakes: $`x \ge 0`$ and $`y \ge 0`$.

```graph
alt: The region below the solid line 2x + y = 12 and above the solid line x + y = 8, to the right of the y-axis. It's a triangle with the corners (0, 8), (0, 12) and (4, 4).
title: What fits into 4 hours
x: 0..9
y: 0..14
xstep: 1
ystep: 2
y <= 12 - 2x
y >= 8 - x
point (0, 8) "(0, 8)"
point (0, 12) "(0, 12)"
point (4, 4) "(4, 4)"
```

**4. Find the corners.** The edges cross where both are equal: subtract $`x + y = 8`$ from $`2x + y = 12`$, and $`x = 4`$, so $`y = 4`$. The other two corners are on the y-axis, at 8 and at 12.

**5. Answer the question.** Every point with whole numbers in the triangle is a plan that works: 2 cakes and 7 trays, for example. And the picture shows at once that you can't bake more than 4 cakes.

> [!PITFALL]
> "At least" and "at most" are easy to mix up here, because there are several of them. Test your finished region with one plan you'd accept and one you wouldn't.

> [!NOTE]
> Companies plan this way with thousands of limits at once: which truck drives where, what a factory makes this week. The best plan always sits at a corner. This is called **linear programming**, and it starts with the picture you've just drawn.

## Practice

1. Is $`(1, 3)`$ a solution of $`y > 2x`$ and $`x + y < 5`$?
2. Is $`(2, 3)`$ a solution of $`y > 2x`$ and $`x + y < 5`$?
3. Is $`(4, 0)`$ a solution of $`x - y \ge 4`$ and $`x + 2y \le 4`$?
4. Where is the corner of $`y \ge x - 1`$ and $`y \le -2x + 5`$? Is it a solution?
5. Where is the corner of $`y < 3x`$ and $`x + y \ge 8`$? Is it a solution?
6. Do $`y > 2x + 5`$ and $`y < 2x + 1`$ have a common solution?
7. Do $`y < 2x + 5`$ and $`y > 2x + 1`$ have a common solution?
8. Tickets cost 5 for children and 9 for adults. You may spend at most 90, and you need at least 12 tickets. Write two inequalities, with $`x`$ children and $`y`$ adults, and one plan that works.

:::solution Answers
1. Yes. $`3 > 2`$ and $`4 < 5`$ are both true.
2. No. $`3 > 4`$ is false. One false claim is enough.
3. Yes. It's on both edges, and both count: $`4 \ge 4`$ and $`4 \le 4`$.
4. $`(2, 1)`$, from $`x - 1 = -2x + 5`$. Yes, both edges count.
5. $`(2, 6)`$, from $`x + 3x = 8`$. No, the edge of $`y < 3x`$ doesn't count.
6. No. The lines are parallel, and the halves point away from each other.
7. Yes, for example $`(0, 3)`$, in the strip between the lines.
8. $`5x + 9y \le 90`$ and $`x + y \ge 12`$. One plan is $`(10, 3)`$: 13 tickets for 77.
:::

## The whole unit on one page

| You have | You want | Do this | Lesson |
|---|---|---|---|
| words like "at least" | a sign | ask whether the number itself is allowed | AL21 |
| x with something added or in front | x alone | the same moves as in an equation | AL22 |
| a negative number in front of x | x alone | divide and turn the sign | AL23 |
| "between" | both ends | work on all three parts of the chain | AL24 |
| bars and an equals sign | both answers | get the bars alone, then two cases | AL25 |
| bars and "less than" | one piece | a chain | AL26 |
| bars and "greater than" | two pieces | an "or" | AL26 |
| x and y | the right side of a line | draw the edge, test one point | AL27 |
| several inequalities | the region | keep the overlap, find the corners | AL28 |

## Self-check

> [!CHECK]
> - When is a corner of the region a solution itself?
> - How can a system of two inequalities have no solution?
> - Which two inequalities are easy to forget in a question about things you count?

## Checkpoint

That's unit 3. You can solve, draw and combine inequalities, and you know what bars around a number mean. Play the [Inequalities](/decks/inequalities) deck, where you type the answers. Next: [AL29](/tracks/algebra/al29-what-a-power-is), which starts **powers**: what $`x \cdot x`$ can do that $`2x`$ can't.
