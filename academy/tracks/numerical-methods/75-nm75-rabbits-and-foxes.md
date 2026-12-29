---
title: "NM75: Rabbits and foxes"
group: "Unit 5: Simulating motion"
summary: More rabbits make more foxes, more foxes make fewer rabbits, and round it goes.
---
## What you'll learn

- how two kinds of animals depend on each other
- how to find the point where nothing changes
- why the numbers go around in rings

## Two rules

On an island live $`x`$ rabbits and $`y`$ foxes. Time is in years.

- **Rabbits:** without foxes, they'd grow by 80% per year. But the more rabbits and foxes there are, the more often they meet, and that ends badly for the rabbit.
- **Foxes:** without rabbits, 60% of them starve per year. Every meal helps them to have pups.

```math
x' = 0.8x - 0.04 x y
```

```math
y' = 0.01 x y - 0.6 y
```

How often they meet is the product $`x y`$. This model was found in the 1920s by Alfred Lotka and Vito Volterra, and it has no solution as a formula for $`x`$ over time. So simulate it.

## Where nothing changes

First, look for the state of rest, as in [CA83](/tracks/calculus/ca83-places-of-rest). Put $`x`$ and $`y`$ in front:

- Rabbits: $`x \cdot (0.8 - 0.04y) = 0`$, so $`y = 20`$.
- Foxes: $`y \cdot (0.01x - 0.6) = 0`$, so $`x = 60`$.

With 60 rabbits and 20 foxes, both stay as they are. Notice the swap: the number of **foxes** comes from the rule for the **rabbits**, and the other way round.

## Around and around

Start with 80 rabbits and 15 foxes. In a year:

| Year | Rabbits | Foxes |
|---|---|---|
| 0 | 80 | 15 |
| 2 | 81 | 26 |
| 4 | 44 | 26 |
| 6 | 39 | 17 |
| 8 | 60 | 13 |
| 10 | 89 | 18 |

```graph
alt: Three closed rings around the point with 60 rabbits and 20 foxes. The rings go around counterclockwise: first the rabbits grow, then the foxes, then the rabbits fall, then the foxes.
title: Rabbits to the right, foxes up
x: 0..150
y: 0..46
xstep: 20
ystep: 10
curve (60.00 + 20.97cos(t) + 15.13sin(t) - 0.32cos(2t) + 4.06sin(2t) - 0.60cos(3t) + 0.18sin(3t) - 0.05cos(4t) - 0.08sin(4t), 20.00 - 4.29cos(t) + 6.12sin(t) - 0.82cos(2t) - 0.70sin(2t) + 0.09cos(3t) - 0.13sin(3t) + 0.02cos(4t)) for t in 0..2pi
curve (60.00 + 6.26cos(t) + 6.76sin(t) - 0.24cos(2t) + 0.46sin(2t) - 0.03cos(3t), 20.00 - 1.95cos(t) + 1.81sin(t) - 0.06cos(2t) - 0.12sin(2t)) for t in 0..2pi
curve (60.00 + 45.99cos(t) + 16.51sin(t) + 7.18cos(2t) + 12.96sin(2t) - 1.67cos(3t) + 4.07sin(3t) - 1.29cos(4t) + 0.28sin(4t) - 0.28cos(5t) - 0.28sin(5t) + 0.03cos(6t) - 0.12sin(6t) + 0.04cos(7t), 20.00 - 4.08cos(t) + 13.62sin(t) - 3.93cos(2t) - 0.35sin(2t) - 0.33cos(3t) - 1.09sin(3t) + 0.25cos(4t) - 0.23sin(4t) + 0.09cos(5t) + 0.04sin(5t) + 0.03sin(6t)) for t in 0..2pi
point (60, 20) "rest"
hollow point (80, 15)
```

After about 9.2 years, everything is back at the start. There are four parts in each round:

1. Few foxes: the rabbits grow.
2. Many rabbits: the foxes grow, too.
3. Many foxes: the rabbits get fewer.
4. Few rabbits: the foxes starve, and it starts again.

The foxes always come **after** the rabbits. Old lists of furs from Canada show such waves for hares and lynxes, about every ten years.

## A surprise

*Hunters now shoot 10% of all rabbits and 10% of all foxes per year. What happens?* The rabbits grow by 70% instead of 80%, and 70% of the foxes disappear instead of 60%:

- Foxes: $`\frac{0.7}{0.04} = 17.5`$
- Rabbits: $`\frac{0.7}{0.01} = 70`$

There are **more** rabbits than before! Whatever hits both kinds helps the one that gets eaten. Insects show the same: a poison that kills everything can lead to more pests afterward.

## Which method?

The rings are closed. Euler's method would make a spiral out of them, as for the spring in [NM70](/tracks/numerical-methods/nm70-the-spring-that-wont-stop), until one kind dies out for no reason. RK4 with small steps works well here.

> [!PITFALL]
> A model isn't the world. Here, rabbits always have enough grass, and half a fox is allowed. If the simulation says 0.3 rabbits, the real ones are gone.

> [!TIP]
> `simulate([0.8x - 0.04x*y, 0.01x*y - 0.6y], (x, 80), (y, 15), 10, 200)` ([try it](/math#simulate%28%5B0.8x%20-%200.04x%2Ay%2C%200.01x%2Ay%20-%200.6y%5D%2C%20%28x%2C%2080%29%2C%20%28y%2C%2015%29%2C%2010%2C%20200%29)) follows both for ten years.

## Practice

On another island, $`x' = 0.5x - 0.01xy`$ and $`y' = 0.002xy - 0.4y`$.

1. With how many foxes do the rabbits stay as they are?
2. With how many rabbits do the foxes stay as they are?
3. There are 100 rabbits and 60 foxes. How fast do the rabbits change?
4. How fast do the foxes change?
5. How many rabbits are there after one of Euler's steps with the width 1?
6. There are 100 rabbits and no foxes. How many rabbits does the same step give?
7. A poison kills another 10% of both kinds per year. With how many rabbits do the foxes now stay as they are?
8. With how many foxes do the rabbits stay as they are?
9. In a table, one kind is highest in year 3 and the other one in year 5. Which one is the fox?

:::solution Answers
1. $`50`$. $`\frac{0.5}{0.01} = 50`$
2. $`200`$. $`\frac{0.4}{0.002} = 200`$
3. $`-10`$ per year. $`0.5 \cdot 100 - 0.01 \cdot 100 \cdot 60 = -10`$
4. $`-12`$ per year. $`0.002 \cdot 100 \cdot 60 - 0.4 \cdot 60 = -12`$
5. $`90`$. $`100 - 10 = 90`$
6. $`150`$. $`100 + 0.5 \cdot 100 = 150`$
7. $`250`$. $`\frac{0.5}{0.002} = 250`$
8. $`40`$. $`\frac{0.4}{0.01} = 40`$
9. The one from year 5. The foxes come after the rabbits.
:::

## Self-check

> [!CHECK]
> - Why is there a product of $`x`$ and $`y`$ in both rules?
> - How do you find the state of rest?
> - Whom does it help if hunters shoot both kinds?
