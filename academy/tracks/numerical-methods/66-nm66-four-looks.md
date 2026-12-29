---
title: "NM66: Four looks"
group: "Unit 5: Simulating motion"
summary: The method of Runge and Kutta looks four times in each step, and it's hard to beat.
---
## What you'll learn

- how the four looks work together
- why the slopes in the middle count twice
- how good this method is

## Four slopes

Around 1900, Carl Runge and Wilhelm Kutta asked: what if you look even more often in each step? Their most famous method looks four times. It's usually just called **RK4**.

1. **Slope 1:** look here.
2. **Slope 2:** go half a step with slope 1, and look there.
3. **Slope 3:** go back, go half a step with slope 2, and look there.
4. **Slope 4:** go back, go a whole step with slope 3, and look there.

Then mix them:

```math
\text{slope} = \frac{s_1 + 2 s_2 + 2 s_3 + s_4}{6}
```

And take the real step with this slope, from the old place.

## One step by hand

Take $`y' = y`$ with $`y(0) = 1`$ and the width 1. The real value is $`e \approx 2.71828`$.

| Look | Place | Value there | Slope |
|---|---|---|---|
| 1 | 0 | 1 | 1 |
| 2 | 0.5 | $`1 + 0.5 \cdot 1`$ | 1.5 |
| 3 | 0.5 | $`1 + 0.5 \cdot 1.5`$ | 1.75 |
| 4 | 1 | $`1 + 1 \cdot 1.75`$ | 2.75 |

```math
\frac{1 + 2 \cdot 1.5 + 2 \cdot 1.75 + 2.75}{6} = \frac{10.25}{6} \approx 1.7083
```

So the new value is about $`2.7083`$. A single giant step, and it's off by just 0.01!

```graph
alt: One step of the width 1 for y' = y from the point (0, 1). Four points show where the slope is measured: at (0, 1), at (0.5, 1.5), at (0.5, 1.75) and at (1, 2.75). The real curve goes to 2.718.
title: Four places to look, all found from the start
x: -0.1..1.35
y: 0..3.4
xstep: 0.5
ystep: 1
y = e^x for x in 0..1.2
point (0, 1) "1"
point (0.5, 1.5) "2"
point (0.5, 1.75) "3"
point (1, 2.75) "4"
dashed segment (0, 1) (0.5, 1.5)
dashed segment (0, 1) (0.5, 1.75)
dashed segment (0, 1) (1, 2.75)
```

It's no accident. Look at the first five terms of the series for $`e`$ from [CA70](/tracks/calculus/ca70-everything-from-one-point):

```math
1 + 1 + \frac{1}{2} + \frac{1}{6} + \frac{1}{24} \approx 2.7083
```

The four looks catch exactly these terms.

## Why the middle counts twice

If the rule only has $`x`$ in it, slopes 2 and 3 are the same. Then the middle gets $`\frac{4}{6}`$, and each end gets $`\frac{1}{6}`$. That's Simpson's rule from [NM56](/tracks/numerical-methods/nm56-two-parts-and-one-part). Runge and Kutta made it work for rules with $`y`$, too.

## The race

Here are the errors for $`y' = x + y`$ from 0 to 1, with $`y(0) = 1`$. In each row, all methods look equally often:

| Looks | Euler | Heun | RK4 |
|---|---|---|---|
| 4 | $`0.554`$ | $`0.155`$ | $`0.020`$ |
| 8 | $`0.305`$ | $`0.047`$ | $`0.0019`$ |
| 40 | $`0.066`$ | $`0.0022`$ | $`0.0000042`$ |
| 80 | $`0.034`$ | $`0.00056`$ | $`0.00000027`$ |

Half the step makes the error of RK4 about **16 times smaller**. Its order is 4. For ten times as many steps, that's four more digits.

> [!PITFALL]
> Every look starts from the **old** value, not from the place of the look before. Slope 3 uses slope 2, but it goes half a step from the start.

> [!NOTE]
> Why not five looks? With five looks, you still only get the order 4. For the order 5, you need six. Four is a sweet spot.

> [!TIP]
> `rungekutta(y' = y, y(0) = 1, 1, 1)` ([try it](/math#rungekutta%28y%27%20%3D%20y%2C%20y%280%29%20%3D%201%2C%201%2C%201%29)) shows the four slopes, and `steprace(y' = x + y, y(0) = 1, 1, 8)` ([try it](/math#steprace%28y%27%20%3D%20x%20%2B%20y%2C%20y%280%29%20%3D%201%2C%201%2C%208%29)) lets the methods race.

## Practice

For questions 1 to 5, take $`y' = 2y`$ with $`y(0) = 1`$ and one step of the width 0.5.

1. What's slope 1?
2. What's slope 2?
3. What's slope 3?
4. What's slope 4?
5. What's the new value? Round it to three places.
6. The slopes are 3, 4, 4 and 5, the step is 0.6 wide, and the old value is 10. What's the new value?
7. With 10 steps, the error of RK4 is 0.0032. About how large is it with 20 steps?
8. How many looks at the slope does RK4 need for 25 steps?
9. The rule only has $`x`$ in it. Which rule for areas do you get?

:::solution Answers
1. $`2`$
2. $`3`$. Half a step leads to $`1 + 0.25 \cdot 2 = 1.5`$.
3. $`3.5`$. Half a step leads to $`1 + 0.25 \cdot 3 = 1.75`$.
4. $`5.5`$. The whole step leads to $`1 + 0.5 \cdot 3.5 = 2.75`$.
5. About $`2.708`$. $`1 + 0.5 \cdot \frac{2 + 6 + 7 + 5.5}{6} \approx 2.708`$
6. $`12.4`$. The mix is $`\frac{3 + 8 + 8 + 5}{6} = 4`$, and $`10 + 0.6 \cdot 4 = 12.4`$.
7. $`0.0002`$. $`\frac{0.0032}{2^4} = 0.0002`$
8. $`100`$. $`4 \cdot 25 = 100`$
9. Simpson's rule
:::

## Self-check

> [!CHECK]
> - From where does every look start?
> - How are the four slopes mixed?
> - How much smaller does the error get with half the step?
