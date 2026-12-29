---
title: "NM65: Look ahead first"
group: "Unit 5: Simulating motion"
summary: One extra look at the slope makes each step a lot better.
---
## What you'll learn

- how to look at the slope ahead before you step: Heun's method
- how to use the slope in the middle: the midpoint method
- why two looks are better than two steps

## The trouble with the first slope

Euler takes the slope at the start of a step and uses it all the way. But the slope changes on the way. It would be nice to use the **mean** slope of the whole step.

For that, you'd need the slope at the end. And for that, you'd need to know where the end is. So guess it! Take a step with Euler, only to have a look around.

## Heun's method

1. Look at the slope here.
2. Go a step with it, and look at the slope there.
3. Go **back**, and take the step again with the mean of both slopes.

Take $`y' = x + y`$ with $`y(0) = 1`$ and one step of the width 1:

- The slope here is $`0 + 1 = 1`$.
- Euler would land at $`y = 2`$. The slope there is $`1 + 2 = 3`$.
- The mean is 2. So the new value is $`1 + 1 \cdot 2 = 3`$.

The real value is $`2e - 2 \approx 3.44`$. Euler's 2 was much worse.

```graph
alt: One step from the point (0, 1) with the width 1. The step along the first slope ends too low, at 2. The step along the mean of both slopes ends at 3, close to the real curve.
title: Look ahead, then go back and step
x: -0.1..1.35
y: 0..4
xstep: 0.5
ystep: 1
slopes x + y
follow x + y from (0, 1) "solution"
dashed segment (0, 1) (1, 2)
segment (0, 1) (1, 3)
point (0, 1)
hollow point (1, 2) "Euler"
point (1, 3) "Heun"
```

## The slope in the middle

The second way is as good. Go only **half a step** to look, and then use the slope from there for the whole step. That's the **midpoint method**:

- The slope here is 1. Half a step leads to $`x = 0.5`$ and $`y = 1.5`$.
- The slope there is $`0.5 + 1.5 = 2`$.
- The whole step with it leads to $`1 + 1 \cdot 2 = 3`$.

Here both ways say the same. Usually, they differ a little.

## Is it worth it?

Each step now costs two looks instead of one. So compare them with the same number of looks, again for $`y' = x + y`$ from 0 to 1:

| Looks | Euler's error | Heun's error |
|---|---|---|
| 4 | $`0.554`$ | $`0.155`$ |
| 8 | $`0.305`$ | $`0.047`$ |
| 40 | $`0.066`$ | $`0.0022`$ |
| 80 | $`0.034`$ | $`0.00056`$ |

Twice as many looks make Euler's error half as large, and Heun's error a **quarter**. Heun's method and the midpoint method have the **order 2**.

You've seen this before. If the rule only has $`x`$ in it, you're just adding up an area. Then Euler's method uses the height at the left edge, Heun's method is the trapezoid rule from [NM54](/tracks/numerical-methods/nm54-areas-from-a-table), and the midpoint method is the middle rule from [NM55](/tracks/numerical-methods/nm55-middle-or-edges).

> [!PITFALL]
> After you've looked ahead, go back to the **old** value. The guess was only there for looking around. Don't add the mean slope to it.

> [!TIP]
> `heun(y' = x + y, y(0) = 1, 1, 4)` ([try it](/math#heun%28y%27%20%3D%20x%20%2B%20y%2C%20y%280%29%20%3D%201%2C%201%2C%204%29)) and `midstep(y' = x + y, y(0) = 1, 1, 4)` ([try it](/math#midstep%28y%27%20%3D%20x%20%2B%20y%2C%20y%280%29%20%3D%201%2C%201%2C%204%29)) show both slopes of each step.

## Practice

For questions 1 to 4, take $`y' = y`$ with $`y(0) = 1`$ and one step of the width 1. The real value is $`e`$.

1. What's the result with Euler's method?
2. Which slope does Heun's method find at the end of Euler's step?
3. What's the result with Heun's method?
4. What's the result with the midpoint method?
5. $`y' = 2x`$ and $`y(0) = 0`$. What's $`y(2)`$ with one step of Heun's method?
6. $`y' = -2y`$ and $`y(0) = 8`$. What's $`y(0.5)`$ with one step of Heun's method?
7. $`y' = x y`$ and $`y(0) = 2`$. What's $`y(1)`$ with one step of the midpoint method?
8. With 10 steps, the error of Heun's method is 0.08. About how large is it with 40 steps?
9. How many looks at the slope does Heun's method need for 40 steps?

:::solution Answers
1. $`2`$. $`1 + 1 \cdot 1 = 2`$
2. $`2`$, because $`y' = y`$ and Euler lands at 2.
3. $`2.5`$. The mean of 1 and 2 is 1.5.
4. $`2.5`$. In the middle, $`y`$ is 1.5, and so is the slope.
5. $`4`$. The slopes are 0 and 4, their mean is 2, and $`0 + 2 \cdot 2 = 4`$. That's exactly right.
6. $`4`$. The slope here is −16, Euler lands at 0, the slope there is 0, and $`8 + 0.5 \cdot (-8) = 4`$.
7. $`3`$. The slope here is 0. In the middle, it's $`0.5 \cdot 2 = 1`$.
8. $`0.005`$. $`\frac{0.08}{4^2} = 0.005`$
9. $`80`$. $`2 \cdot 40 = 80`$
:::

## Self-check

> [!CHECK]
> - What are the three parts of a step with Heun's method?
> - Which slope does the midpoint method use?
> - What happens to the error when you take twice as many steps?
