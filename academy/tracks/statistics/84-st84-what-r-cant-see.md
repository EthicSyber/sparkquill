---
title: "ST84: What r can't see"
group: "Unit 6: Connections"
summary: Four pictures, one number, and it's wrong for three of them.
---
## What you'll learn

- why you always look at the picture first
- how one single dot can make or break a correlation
- why $`r = 0`$ doesn't mean "no connection"

## Anscombe's trick

In 1973, the statistician Francis Anscombe made up four little sets of data. All four have the same means, the same standard deviations, the same best line, and the same correlation: 0.816. On paper, you can't tell them apart.

Here's the second one:

```graph
alt: Eleven dots on a curve that climbs, bends and begins to fall, with a straight line through them that misses the shape.
title: A curve
x: 2..16
y: -1..14
fit (10, 9.14) (8, 8.14) (13, 8.74) (9, 8.77) (11, 9.26) (14, 8.1) (6, 6.13) (4, 3.1) (12, 9.13) (7, 7.26) (5, 4.74) "r"
scatter (10, 9.14) (8, 8.14) (13, 8.74) (9, 8.77) (11, 9.26) (14, 8.1) (6, 6.13) (4, 3.1) (12, 9.13) (7, 7.26) (5, 4.74)
```

That's no cloud around a line. It's a perfect **curve**. And this is the third one:

```graph
alt: Ten dots exactly on a line, and one dot far above it. The line that fits best is pulled up by that one dot and misses the others.
title: A line with a stranger
x: 2..16
y: -1..14
fit (10, 7.46) (8, 6.77) (13, 12.74) (9, 7.11) (11, 7.81) (14, 8.84) (6, 6.08) (4, 5.39) (12, 8.15) (7, 6.42) (5, 5.73) "r"
scatter (10, 7.46) (8, 6.77) (13, 12.74) (9, 7.11) (11, 7.81) (14, 8.84) (6, 6.08) (4, 5.39) (12, 8.15) (7, 6.42) (5, 5.73)
```

Ten dots lie exactly on a line. Without the eleventh one, $`r`$ would be 1. A single stranger pulls the line away from all the others.

In the fourth one, all the dots stand above each other, except for one far on the right. That one alone makes the "connection".

> **The correlation only sees lines. Look at the dots first, and only then at the number.**

## A perfect connection with r = 0

Take $`y = x^2`$ for -3, -2, -1, 0, 1, 2 and 3. If you know $`x`$, you know $`y`$ exactly. It can't be any closer! But on the left the dots fall, and on the right they climb. The products cancel out, and $`r = 0`$.

```graph
alt: Seven dots on a parabola, and a flat line through them.
title: No line, but a connection
x: -4.5..4.5
y: -1.5..10
fit (-3, 9) (-2, 4) (-1, 1) (0, 0) (1, 1) (2, 4) (3, 9) "r"
scatter (-3, 9) (-2, 4) (-1, 1) (0, 0) (1, 1) (2, 4) (3, 9)
```

So with $`r = 0`$, you may only say: there's no **straight** connection.

## Play the stranger

Here are five dots with hardly any connection, and a sixth one that you can drag. Pull it far into a corner.

```graph
alt: Five dots close together in the lower left, and a sixth one that you can drag. In the upper right corner it makes the correlation large.
title: One dot makes a correlation
x: -0.5..11
y: -0.8..11
drag P = (3, 2) step 0.5
fit (1, 2) (2, 3) (2, 1) (3, 3) (1, 1.5) P "r"
scatter (1, 2) (2, 3) (2, 1) (3, 3) (1, 1.5)
```

What to do with a stranger? You know it from [ST9](/tracks/statistics/st09-boxes-and-strangers): find out where it comes from. A typo, you fix. A real value stays in. If you want, you give the result **with** it and **without** it.

## Two groups in one cloud

Sometimes a cloud is really two. Shoe size and the length of the hair, for example: over all people, they've got a negative correlation, because men have larger feet and often shorter hair. Among the women alone, and among the men alone, there's hardly any. So color the groups, and look again.

> [!PITFALL]
> Never trust a correlation that comes without a picture. If you read one in a report, ask for the dots.

> [!TIP]
> Every tool of this unit can draw. Type `corr([-3, -2, -1, 0, 1, 2, 3], [9, 4, 1, 0, 1, 4, 9])` ([try it](/math#corr%28%5B-3%2C%20-2%2C%20-1%2C%200%2C%201%2C%202%2C%203%5D%2C%20%5B9%2C%204%2C%201%2C%200%2C%201%2C%204%2C%209%5D%29)), and click on "Draw the graph".

## Practice

1. Two sets of data have the same means, the same standard deviations and the same $`r`$. Do they have to look alike?
2. Anscombe's third picture has 10 dots exactly on a climbing line, and one stranger. What's $`r`$ without the stranger?
3. The dots are (-1, 1), (0, 0) and (1, 1). What's the sum of the products of the distances?
4. Does $`y`$ depend on $`x`$ in question 3?

The dots are (0, 0), (0, 2), (2, 0) and (2, 2).

5. What's $`r`$?
6. A fifth dot is added at (1, 1). What's $`r`$ now?
7. Now it's moved to (100, 100) instead. Is $`r`$ close to 1?

Think it through.

8. Somebody finds $`r = 0`$. Have they proved that there's no connection?
9. A strange value turns out to be real. Do you delete it?

:::solution Answers
1. No
2. 1
3. 0
4. Yes
5. 0
6. 0
7. Yes
8. No
9. No
:::

## Self-check

> [!CHECK]
> - What do Anscombe's four pictures have in common?
> - How can $`r`$ be 0 although $`y`$ depends on $`x`$ completely?
> - What do you do with a dot that lies far away?

## Checkpoint

One wild value can ruin $`r`$. What if you only look at who's first, second and third? [ST85](/tracks/statistics/st85-places-instead-of-values).
