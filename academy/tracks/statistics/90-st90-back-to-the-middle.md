---
title: "ST90: Back to the middle"
group: "Unit 6: Connections"
summary: Why very tall parents have children who are a bit less tall.
---
## What you'll learn

- why extreme values are followed by less extreme ones
- why there are two best lines
- how to spot this effect when somebody sells it as a success

## Galton's discovery

In the 1880s, Francis Galton measured hundreds of parents and their grown-up children. Tall parents had tall children. But the children of the **tallest** parents were, on average, a little less tall than they were. And the children of the smallest parents were a little taller than them. Galton called it "regression", going back. That's why finding the best line is called **regression** to this day.

Take round numbers: fathers and sons are both 175 cm on average, with a standard deviation of 7 cm, and $`r = 0.5`$. You know the slope from [ST87](/tracks/statistics/st87-a-formula-for-the-best-line): $`m = r \cdot \frac{7}{7} = 0.5`$.

A father is 189 cm, so he's 14 cm above the mean. His son is, on average, only half of that above it:

```math
175 + 0.5 \cdot 14 = 182
```

182 cm. Still tall, but nearer to the middle.

```graph
alt: A cloud with a correlation of 0.5. The dashed line is the one where y equals x. The line that fits best is flatter. A slider sets the correlation, and at 1 both lines are the same.
title: Dashed: y = x. Solid: the best line
x: -3..3
y: -3..3
slider c = 0.5 (0..1 step 0.1)
fit (-0.19, -0.19c + 0.37sqrt(1 - c^2)) (0.76, 0.76c + 0.55sqrt(1 - c^2)) (-0.15, -0.15c - 0.73sqrt(1 - c^2)) (-0.26, -0.26c + 1.96sqrt(1 - c^2)) (-1.03, -1.03c + 0.57sqrt(1 - c^2)) (-0.14, -0.14c + 1.38sqrt(1 - c^2)) (1.51, 1.51c - 0.53sqrt(1 - c^2)) (0.66, 0.66c - 0.75sqrt(1 - c^2)) (1.42, 1.42c - 0.23sqrt(1 - c^2)) (0.44, 0.44c - 0.05sqrt(1 - c^2)) (0.62, 0.62c + 0.81sqrt(1 - c^2)) (0.36, 0.36c + 0.35sqrt(1 - c^2)) (-1.94, -1.94c - 0.65sqrt(1 - c^2)) (1.19, 1.19c - 0.94sqrt(1 - c^2)) (0.76, 0.76c - 0.49sqrt(1 - c^2)) (0.75, 0.75c + 1.49sqrt(1 - c^2)) (-1.97, -1.97c - 1.07sqrt(1 - c^2)) (-2.04, -2.04c + 0.13sqrt(1 - c^2)) (-0.98, -0.98c + 0.43sqrt(1 - c^2)) (-0.45, -0.45c - 1.70sqrt(1 - c^2)) (0.51, 0.51c + 0.14sqrt(1 - c^2)) (0.07, 0.07c + 1.53sqrt(1 - c^2)) (0.78, 0.78c - 2.18sqrt(1 - c^2)) (-0.67, -0.67c - 0.39sqrt(1 - c^2)) "r"
dashed line (0, 0) (1, 1)
scatter (-0.19, -0.19c + 0.37sqrt(1 - c^2)) (0.76, 0.76c + 0.55sqrt(1 - c^2)) (-0.15, -0.15c - 0.73sqrt(1 - c^2)) (-0.26, -0.26c + 1.96sqrt(1 - c^2)) (-1.03, -1.03c + 0.57sqrt(1 - c^2)) (-0.14, -0.14c + 1.38sqrt(1 - c^2)) (1.51, 1.51c - 0.53sqrt(1 - c^2)) (0.66, 0.66c - 0.75sqrt(1 - c^2)) (1.42, 1.42c - 0.23sqrt(1 - c^2)) (0.44, 0.44c - 0.05sqrt(1 - c^2)) (0.62, 0.62c + 0.81sqrt(1 - c^2)) (0.36, 0.36c + 0.35sqrt(1 - c^2)) (-1.94, -1.94c - 0.65sqrt(1 - c^2)) (1.19, 1.19c - 0.94sqrt(1 - c^2)) (0.76, 0.76c - 0.49sqrt(1 - c^2)) (0.75, 0.75c + 1.49sqrt(1 - c^2)) (-1.97, -1.97c - 1.07sqrt(1 - c^2)) (-2.04, -2.04c + 0.13sqrt(1 - c^2)) (-0.98, -0.98c + 0.43sqrt(1 - c^2)) (-0.45, -0.45c - 1.70sqrt(1 - c^2)) (0.51, 0.51c + 0.14sqrt(1 - c^2)) (0.07, 0.07c + 1.53sqrt(1 - c^2)) (0.78, 0.78c - 2.18sqrt(1 - c^2)) (-0.67, -0.67c - 0.39sqrt(1 - c^2))
```

> **If r is below 1, then for a value that's far out, the other one is on average nearer to the middle. This is regression to the mean.**

Counted in standard deviations: with $`x`$ at 2, you expect $`y`$ at $`2r`$.

## Why?

To be 189 cm tall, you need tall genes **and** good luck: food, health, and a lucky mix. The son gets half of the genes, but not the luck. Each time luck is part of the game, the winner was probably also lucky. And luck doesn't repeat itself.

So will everybody be the same height one day? No! It works backwards, too. Very tall sons have fathers who are a bit less tall. There are always new giants, and they come from the large crowd in the middle.

## Two best lines

That's why there are two lines. If you predict the son from the father, you divide by the squares in $`x`$. If you predict the father from the son, you divide by the squares in $`y`$.

For the five players: hits from hours, $`\frac{6}{10} = 0.6`$ hits per hour. Hours from hits, $`\frac{6}{6} = 1`$ hour per hit. If both were the same line, you'd get $`\frac{1}{0.6} \approx 1.67`$. The product of both slopes is

```math
0.6 \cdot 1 = 0.6 = r^2
```

Only if $`r`$ is 1 or -1, both lines are the same.

## Success that isn't one

- A flight teacher praises after a perfect landing, and the next one is worse. He shouts after a terrible one, and the next one is better. So shouting helps? No. After an extreme landing, the next one is usually nearer to the middle, whatever you say.
- A town puts up speed cameras at the ten crossings with the most accidents of last year. A year later, there are fewer accidents. Some of that would have happened without any cameras.
- An athlete is on the cover of a magazine after the best season ever. The next season is worse. That's no curse.

You've met this in [ST73](/tracks/statistics/st73-before-and-after). The cure is the same: a second group that doesn't get anything, chosen by lot.

> [!PITFALL]
> If you choose people **because** they're extreme, they'll be less extreme the next time, even if you do nothing. Never call that an effect.

> [!TIP]
> Swap the two lists, and look at the second line: `linreg([2, 4, 5, 4, 5], [1, 2, 3, 4, 5])` ([try it](/math#linreg%28%5B2%2C%204%2C%205%2C%204%2C%205%5D%2C%20%5B1%2C%202%2C%203%2C%204%2C%205%5D%29)).

## Practice

Two tests both have the mean 50 and the standard deviation 10. Their correlation is 0.5.

1. What's the slope of the best line?
2. Somebody has 70 points in the first test. How many do you expect in the second one?
3. Somebody has 40 points in the first test. How many do you expect in the second one?

Work it out.

4. Fathers and sons: mean 175, $`r = 0.5`$, the same spread. A father is 161 cm. How tall do you expect his son to be?
5. The slope for $`y`$ from $`x`$ is 0.9, and for $`x`$ from $`y`$ it's 0.4. What's $`r^2`$?
6. Both best lines are the same line that climbs. What's $`r`$?

Think it through.

7. The ten worst students of a test get a pill, and are better in the next test. Does that prove that the pill works?
8. The ten worst students get nothing at all. On average, do you expect them to be better or worse the next time?
9. Does regression to the mean say that everybody will be the same some day?

:::solution Answers
1. 0.5
2. 60
3. 45
4. 168
5. 0.36
6. 1
7. No
8. Better
9. No
:::

## Self-check

> [!CHECK]
> - What does regression to the mean say?
> - Why are there two best lines?
> - How do you find out if a camera really helped?

## Checkpoint

Lines are honest where the dots are. Further out, they tell fairy tales. [ST91](/tracks/statistics/st91-too-far-out).
