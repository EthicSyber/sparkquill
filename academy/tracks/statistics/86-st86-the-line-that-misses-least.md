---
title: "ST86: The line that misses least"
group: "Unit 6: Connections"
summary: Everybody's line misses a bit. Whose misses least?
---
## What you'll learn

- how to measure how badly a line misses
- why you square the gaps
- what "least squares" means

## Three lines

You know the five players: 1, 2, 3, 4 and 5 hours of practice, and 2, 4, 5, 4 and 5 hits. Three people draw a line through the dots:

- Fred: $`\hat{y} = 4`$. "Practice doesn't matter."
- Gina: $`\hat{y} = x + 1`$. "One hit more for every hour."
- Hugo: $`\hat{y} = 0.5x + 2.5`$. "Half a hit more."

Who's right? Measure for every dot how far it is above or below the line. That's the **gap**, or the **residual**: what really happened, less what the line says.

| | Fred | Gina | Hugo |
|---|---|---|---|
| Gaps | -2, 0, 1, 0, 1 | 0, 1, 1, -1, -1 | -1, 0.5, 1, -0.5, 0 |
| Sum of the gaps | 0 | 0 | 0 |
| Sum of the squares | 6 | 4 | 2.5 |

The sum of the gaps doesn't help. The dots above and below cancel out, and it's 0 for all three. It's the same problem that you had with the spread of a list in [ST10](/tracks/statistics/st10-the-usual-distance). And the same trick works: **square** the gaps, and add them up. Now Hugo wins.

> **The best line has the smallest sum of squared gaps. That's why it's called the least squares line.**

## Beat Hugo

Can you do better? The strokes are the gaps, and below the picture is the sum of their squares.

```graph
alt: Five dots, a line with two sliders for its slope and its height at 0, and a stroke from each dot to the line. Below is the sum of the squares of the gaps. At first it's 4.
title: Make the sum as small as you can
x: -0.4..6
y: -0.6..7
slider m = 1 (0..2 step 0.1)
slider b = 1 (0..5 step 0.1)
y = m*x + b
gaps m*x + b to (1, 2) (2, 4) (3, 5) (4, 4) (5, 5) "sum of squares"
scatter (1, 2) (2, 4) (3, 5) (4, 4) (5, 5)
```

Below 2.4, you can't get. That's $`\hat{y} = 0.6x + 2.2`$, and there's no better line. In the next lesson, you'll find it without trying.

## Why squares?

You could also add up the sizes of the gaps, without a sign. That's allowed, and some people do. But squares have three advantages:

1. One large gap counts more than many small ones. Two gaps of 1 make 2, and one gap of 2 makes 4. So the line tries not to be terribly wrong anywhere.
2. There's always exactly **one** best line, and a simple formula for it.
3. It goes with the mean. The best **flat** line through some dots is their mean: that's the number with the smallest sum of squares to all of them.

The first one is a weakness, too. A single stranger pulls the line a long way, as you've seen in [ST84](/tracks/statistics/st84-what-r-cant-see).

In 1801, the astronomers lost a small planet. Ceres had disappeared behind the sun after a few weeks. Carl Friedrich Gauss, 24 years old, put the best path through the few places they had measured. He later said that he had already known least squares at that time. In December, they pointed the telescope to where he said, and there it was.

> [!PITFALL]
> The gaps go **straight up or down**, and not the shortest way to the line. You want to predict $`y`$, so you measure the mistake in $`y`$.

> [!TIP]
> `residuals([1, 2, 3, 4, 5], [2, 4, 5, 4, 5])` ([try it](/math#residuals%28%5B1%2C%202%2C%203%2C%204%2C%205%5D%2C%20%5B2%2C%204%2C%205%2C%204%2C%205%5D%29)) lists the gaps of the best line, and draws them.

## Practice

The dots are (1, 1), (2, 4) and (3, 4). The line is $`\hat{y} = x + 1`$.

1. What's the gap for the first dot?
2. What's the gap for the second dot?
3. What's the gap for the third dot?
4. What's the sum of the squares?

The same dots, but with the flat line $`\hat{y} = 2`$.

5. What's the sum of the squares now?
6. What's the height of the best **flat** line for the values 2, 3 and 7?

Think it through.

7. How many small gaps of 1 weigh as much as one gap of 2, if you square them?
8. A line goes exactly through all the dots. Is it the least squares line?
9. A dot is at (3, 12), and the line says 7 there. How large is the gap?

:::solution Answers
1. -1
2. 1
3. 0
4. 2
5. 9
6. 4
7. 4
8. Yes
9. 5
:::

## Self-check

> [!CHECK]
> - What's the gap between a dot and a line?
> - Why don't you just add up the gaps?
> - What does the best line have the least of?

## Checkpoint

Trying with sliders is fun with five dots. With 5000, you want a formula. [ST87](/tracks/statistics/st87-a-formula-for-the-best-line).
