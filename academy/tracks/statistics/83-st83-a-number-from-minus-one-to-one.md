---
title: "ST83: A number from -1 to 1"
group: "Unit 6: Connections"
summary: Take away the units, and what's left is pure connection.
---
## What you'll learn

- how to work out the correlation
- what its size and its sign say
- how to guess it from a picture

## Count in standard deviations

The covariance changes with the units. You know the cure from [ST13](/tracks/statistics/st13-how-unusual-is-that): don't count in hours or hits. Count in **standard deviations**.

So divide the covariance by both standard deviations. For the five players, they're $`\sqrt{2.5} \approx 1.581`$ hours and $`\sqrt{1.5} \approx 1.225`$ hits:

```math
r = \frac{s_{xy}}{s_x \cdot s_y} = \frac{1.5}{1.581 \cdot 1.225} \approx 0.77
```

This is the **correlation** $`r`$. The hours at the top cancel the hours at the bottom, and so do the hits. With minutes in place of hours, you get exactly the same 0.77.

If you start from the sums, the $`n - 1`$ cancels, too:

```math
r = \frac{\sum (x - \bar{x})(y - \bar{y})}{\sqrt{\sum (x - \bar{x})^2 \cdot \sum (y - \bar{y})^2}} = \frac{6}{\sqrt{10 \cdot 6}} \approx 0.77
```

> **The correlation goes from -1 to 1. At 1, all the dots lie on a line that climbs. At -1, on one that falls. At 0, there's no line in them.**

It can't go beyond 1. No list can go together with $`y`$ better than $`y`$ itself, or a line made from it.

## Get a feeling for it

The number below the picture is the correlation. Move the slider, and first guess, then look.

```graph
alt: A cloud of 24 dots with the line that fits best. The slider sets the correlation from -1 to 1, and the cloud gets narrower the further it is from 0.
title: What does a correlation look like?
x: -3..3
y: -3..3
slider c = 0.8 (-1..1 step 0.1)
fit (-0.19, -0.19c + 0.37sqrt(1 - c^2)) (0.76, 0.76c + 0.55sqrt(1 - c^2)) (-0.15, -0.15c - 0.73sqrt(1 - c^2)) (-0.26, -0.26c + 1.96sqrt(1 - c^2)) (-1.03, -1.03c + 0.57sqrt(1 - c^2)) (-0.14, -0.14c + 1.38sqrt(1 - c^2)) (1.51, 1.51c - 0.53sqrt(1 - c^2)) (0.66, 0.66c - 0.75sqrt(1 - c^2)) (1.42, 1.42c - 0.23sqrt(1 - c^2)) (0.44, 0.44c - 0.05sqrt(1 - c^2)) (0.62, 0.62c + 0.81sqrt(1 - c^2)) (0.36, 0.36c + 0.35sqrt(1 - c^2)) (-1.94, -1.94c - 0.65sqrt(1 - c^2)) (1.19, 1.19c - 0.94sqrt(1 - c^2)) (0.76, 0.76c - 0.49sqrt(1 - c^2)) (0.75, 0.75c + 1.49sqrt(1 - c^2)) (-1.97, -1.97c - 1.07sqrt(1 - c^2)) (-2.04, -2.04c + 0.13sqrt(1 - c^2)) (-0.98, -0.98c + 0.43sqrt(1 - c^2)) (-0.45, -0.45c - 1.70sqrt(1 - c^2)) (0.51, 0.51c + 0.14sqrt(1 - c^2)) (0.07, 0.07c + 1.53sqrt(1 - c^2)) (0.78, 0.78c - 2.18sqrt(1 - c^2)) (-0.67, -0.67c - 0.39sqrt(1 - c^2)) "r"
scatter (-0.19, -0.19c + 0.37sqrt(1 - c^2)) (0.76, 0.76c + 0.55sqrt(1 - c^2)) (-0.15, -0.15c - 0.73sqrt(1 - c^2)) (-0.26, -0.26c + 1.96sqrt(1 - c^2)) (-1.03, -1.03c + 0.57sqrt(1 - c^2)) (-0.14, -0.14c + 1.38sqrt(1 - c^2)) (1.51, 1.51c - 0.53sqrt(1 - c^2)) (0.66, 0.66c - 0.75sqrt(1 - c^2)) (1.42, 1.42c - 0.23sqrt(1 - c^2)) (0.44, 0.44c - 0.05sqrt(1 - c^2)) (0.62, 0.62c + 0.81sqrt(1 - c^2)) (0.36, 0.36c + 0.35sqrt(1 - c^2)) (-1.94, -1.94c - 0.65sqrt(1 - c^2)) (1.19, 1.19c - 0.94sqrt(1 - c^2)) (0.76, 0.76c - 0.49sqrt(1 - c^2)) (0.75, 0.75c + 1.49sqrt(1 - c^2)) (-1.97, -1.97c - 1.07sqrt(1 - c^2)) (-2.04, -2.04c + 0.13sqrt(1 - c^2)) (-0.98, -0.98c + 0.43sqrt(1 - c^2)) (-0.45, -0.45c - 1.70sqrt(1 - c^2)) (0.51, 0.51c + 0.14sqrt(1 - c^2)) (0.07, 0.07c + 1.53sqrt(1 - c^2)) (0.78, 0.78c - 2.18sqrt(1 - c^2)) (-0.67, -0.67c - 0.39sqrt(1 - c^2))
```

Most people guess too high at first. At 0.5, you hardly see a line. The cloud only leans a little.

| $`r`$ | Example (roughly) |
|---|---|
| 0.95 | the left and the right foot of the same person |
| 0.9 | the height of identical twins |
| 0.5 | the height of parents and children |
| 0.2 | the height and the income of grown-ups |
| 0 | the height and the last digit of the phone number |

If a connection is "strong" depends on the subject. In physics, 0.95 can be a sign that something's wrong with the device. For people, 0.5 is a lot.

## What r doesn't change with

You can add the same number to every $`x`$, or multiply all of them by a positive number. Celsius or Fahrenheit, dollars or euros: $`r`$ stays the same. It also stays the same if you swap $`x`$ and $`y`$. If you multiply one list by a **negative** number, only the sign flips.

And it's **not** the slope! The steepness depends on the units. The correlation only says how close the dots are to **some** line.

> [!PITFALL]
> $`r = 0.8`$ doesn't mean "80% of the dots are on the line", and it isn't twice as strong as 0.4. You'll see in [ST89](/tracks/statistics/st89-how-much-is-explained) how to compare them.

> [!TIP]
> `corr([1, 2, 3, 4, 5], [2, 4, 5, 4, 5])` ([try it](/math#corr%28%5B1%2C%202%2C%203%2C%204%2C%205%5D%2C%20%5B2%2C%204%2C%205%2C%204%2C%205%5D%29)) works out $`r`$ with all the steps.

## Practice

1. The covariance is 6, and the standard deviations are 2 and 4. What's $`r`$?
2. The sum of the products is 10, and the sums of squares are 5 and 80. What's $`r`$?
3. All the dots lie on $`y = 7 - 2x`$. What's $`r`$?

The correlation of $`x`$ and $`y`$ is 0.6. What is it if

4. you change $`x`$ from meters to feet?
5. you multiply every $`y`$ by -1?
6. you swap $`x`$ and $`y`$?

Think it through.

7. Somebody finds $`r = 1.3`$. Can that be right?
8. Which one is the stronger connection, $`r = 0.7`$ or $`r = -0.9`$?
9. You measure the height of 20 people in centimeters and then in inches. What's the correlation of both lists?

:::solution Answers
1. 0.75
2. 0.5
3. -1
4. 0.6
5. -0.6
6. 0.6
7. No
8. -0.9
9. 1
:::

## Self-check

> [!CHECK]
> - How do you get from the covariance to the correlation?
> - Between which numbers is it, and what do the ends mean?
> - What happens to $`r`$ if you change the units?

## Checkpoint

One number for a whole cloud. That's very handy, and very dangerous. [ST84](/tracks/statistics/st84-what-r-cant-see).
