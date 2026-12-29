---
title: "NM64: State, rule, step"
group: "Unit 5: Simulating motion"
summary: Know where you are, know how it changes, and take a small step. That's every simulation.
---
## What you'll learn

- the three parts of every simulation
- how to follow a cup of coffee while it cools down
- what a step costs

## Coffee, minute by minute

A cup of coffee has 80 degrees, and the room has 20. In [CA81](/tracks/calculus/ca81-cooling-down), you found out that the coffee loses heat in proportion to the gap. Here, it's 10% of the gap per minute:

```math
y' = -0.1(y - 20)
```

You could solve this with a formula. But for most things in the world, there's no formula. A computer only needs three things:

1. **The state:** what's true right now. The coffee has 80 degrees.
2. **The rule:** how fast the state changes. The gap is 60, so it's 6 degrees less per minute.
3. **The step:** a short time in which you pretend that nothing about the change changes.

With a step of 2 minutes, the coffee loses $`2 \cdot 6 = 12`$ degrees. That's the new state, 68 degrees. And now everything starts again.

## The table

| Minute | Temperature | Change per minute | Change in this step |
|---|---|---|---|
| 0 | 80 | −6 | −12 |
| 2 | 68 | −4.8 | −9.6 |
| 4 | 58.4 | −3.84 | −7.68 |
| 6 | 50.72 | −3.072 | −6.144 |
| 8 | 44.576 | −2.4576 | −4.9152 |
| 10 | 39.6608 | | |

That's **Euler's method**, which you know from [CA78](/tracks/calculus/ca78-step-by-step):

> **new state = old state + step · change**

```graph
alt: The temperature of the coffee over ten minutes. Five straight steps go from 80 degrees to 39.7 degrees. The real curve is a bit higher everywhere.
title: Five steps, and the real curve above them
x: -0.5..10.8
y: 0..88
xstep: 2
ystep: 20
y = 20 + 60e^(-x/10) for x in 0..10
dashed line (0, 20) (10, 20)
segment (0, 80) (2, 68)
segment (2, 68) (4, 58.4)
segment (4, 58.4) (6, 50.72)
segment (6, 50.72) (8, 44.576)
segment (8, 44.576) (10, 39.6608)
point (0, 80)
point (2, 68)
point (4, 58.4)
point (6, 50.72)
point (8, 44.576)
point (10, 39.6608)
text (7.6, 12) "20 degrees in the room"
```

The real value after ten minutes is $`20 + 60 e^{-1} \approx 42.07`$. The steps say 39.66. They're too low, because in each step the coffee cools as fast as at the step's beginning. The real coffee slows down on the way.

## Smaller steps

| Steps | After 10 minutes | Error |
|---|---|---|
| 1 | 20 | 22.1 |
| 5 | 39.66 | 2.41 |
| 10 | 40.92 | 1.15 |
| 20 | 41.51 | 0.56 |

Half the step, half the error. So Euler's method has the **order 1**, in the words of [NM14](/tracks/numerical-methods/nm14-fewer-steps). For one more digit, you need ten times as many steps.

## What a step costs

For the coffee, the rule is a short formula. For the weather, the rule means looking at millions of places and doing a lot of math for each one. The rule takes nearly all the time. So people don't count steps. They count how often a method has to **look at the rule**. Euler looks once per step.

The rest of this unit is about getting more out of every look.

> [!PITFALL]
> Always take the change from the **old** state. Write the new state down only when all the math for this step is finished.

> [!TIP]
> `euler(y' = -0.1(y - 20), y(0) = 80, 10, 5)` ([try it](/math#euler%28y%27%20%3D%20-0.1%28y%20-%2020%29%2C%20y%280%29%20%3D%2080%2C%2010%2C%205%29)) makes the table above.

## Practice

Use Euler's method.

1. $`y' = -0.5y`$ and $`y(0) = 100`$. What's $`y`$ after one step of the width 1?
2. What is it after the second step?
3. $`y' = 2x`$ and $`y(1) = 1`$. What's $`y(2)`$ with two steps?
4. A tank holds 300 liters. Every minute, 5 liters run in, and 4% of what's in the tank runs out. How much is in the tank after one step of a minute?
5. How much is it after the second step?
6. At which amount does nothing change any more?
7. With 10 steps, an error is 1.2. About how large is it with 40 steps?
8. You go from 0 to 3 with steps of 0.05. How many steps is that?
9. How often do you look at the rule then?

:::solution Answers
1. $`50`$. $`100 - 1 \cdot 0.5 \cdot 100 = 50`$
2. $`25`$. $`50 - 0.5 \cdot 50 = 25`$
3. $`3.5`$. The slopes are 2 and 3, so $`1 + 0.5 \cdot 2 + 0.5 \cdot 3 = 3.5`$.
4. $`293`$ liters. $`300 + 5 - 0.04 \cdot 300 = 293`$
5. $`286.28`$ liters. $`293 + 5 - 0.04 \cdot 293 = 286.28`$
6. $`125`$ liters. Then 4% are exactly 5 liters. $`\frac{5}{0.04} = 125`$
7. $`0.3`$. $`\frac{1.2}{4} = 0.3`$
8. $`60`$. $`\frac{3}{0.05} = 60`$
9. 60 times, once per step.
:::

## Self-check

> [!CHECK]
> - What are the three parts of a simulation?
> - Why do Euler's steps get too low for the coffee?
> - Why do people count looks at the rule instead of steps?
