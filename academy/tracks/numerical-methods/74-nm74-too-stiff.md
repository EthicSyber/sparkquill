---
title: "NM74: Too stiff"
group: "Unit 5: Simulating motion"
summary: Some problems punish long steps. The way out is to look at the slope at the end.
---
## What you'll learn

- why some methods explode although the real solution is calm
- how to find the longest step that's safe
- how a step backward solves the problem

## Calm outside, wild inside

Take $`y' = -50(y - \cos x)`$. The solution runs to the cosine at once, and then it follows it slowly. Nothing exciting happens. So you'd like to take long steps. Here's what Euler makes of ten steps from 0 to 1, starting at $`y(0) = 0`$:

> 0, 5, −15, 65, −255, 1026, …, −1049205

The real value at 1 is about 0.557. What went wrong?

## The factor of a step

Look at the simplest case, $`y' = k y`$. Each of Euler's steps multiplies $`y`$ by the same number:

```math
y + h k y = (1 + h k) \cdot y
```

Everything depends on $`z = h k`$. For $`k = -50`$ and $`h = 0.1`$, $`z = -5`$ and the factor is $`-4`$. So every little gap to the cosine gets four times larger with each step, and changes its sign.

The gap only fades if the factor is between −1 and 1. That's a limit for the step, and each method has its own:

| Method | Factor | Fades for |
|---|---|---|
| Euler | $`1 + z`$ | $`-2 < z < 0`$ |
| Heun | $`1 + z + \frac{z^2}{2}`$ | $`-2 < z < 0`$ |
| RK4 | five terms of $`e^z`$ | $`-2.78 < z < 0`$ |
| Backward Euler | $`\frac{1}{1 - z}`$ | every negative $`z`$ |

With $`k = -50`$, Euler needs steps shorter than $`\frac{2}{50} = 0.04`$. Even RK4 needs $`0.055`$. It isn't about being exact. With longer steps, everything explodes.

A problem where the longest safe step is much shorter than the step you'd need for the shape is called **stiff**. Fast chemistry is stiff, and so are circuits, and heat in thin layers.

## Look at the end of the step

Now the last row of the table. **Backward Euler** takes the slope at the **end** of the step:

> **new $`y`$ = old $`y`$ + $`h \cdot`$ slope at the new place**

The new $`y`$ is on both sides. So it's an equation that you have to solve in each step. For $`y' = -10y`$ with $`h = 0.1`$ and $`y = 8`$:

```math
y_{\text{new}} = 8 - 0.1 \cdot 10 \cdot y_{\text{new}}
```

So $`2 y_{\text{new}} = 8`$, and the new value is 4. If the rule isn't a line, a few rounds of Newton's method solve it.

```graph
alt: The real curve jumps to 1 and then follows the cosine. Euler's method with short steps of 0.041 zigzags around it, wider and wider. Ten backward steps stay right on the curve.
title: Euler (dashed) and ten backward steps (dots)
x: -0.04..1.06
y: -2.4..4
xstep: 0.5
ystep: 1
y = cos(x) for x in 0..1
dashed segment (0, 0) (0.041, 2.05)
dashed segment (0.041, 2.05) (0.082, -0.1042)
dashed segment (0.082, -0.1042) (0.123, 2.1525)
dashed segment (0.123, 2.1525) (0.164, -0.2257)
dashed segment (0.164, -0.2257) (0.205, 2.2594)
dashed segment (0.205, 2.2594) (0.246, -0.3653)
dashed segment (0.246, -0.3653) (0.287, 2.3719)
dashed segment (0.287, 2.3719) (0.328, -0.5243)
dashed segment (0.328, -0.5243) (0.369, 2.4913)
dashed segment (0.369, 2.4913) (0.41, -0.7038)
dashed segment (0.41, -0.7038) (0.451, 2.6191)
dashed segment (0.451, 2.6191) (0.492, -0.905)
dashed segment (0.492, -0.905) (0.533, 2.7571)
dashed segment (0.533, 2.7571) (0.574, -1.1293)
dashed segment (0.574, -1.1293) (0.615, 2.9073)
dashed segment (0.615, 2.9073) (0.656, -1.3782)
dashed segment (0.656, -1.3782) (0.697, 3.0717)
dashed segment (0.697, 3.0717) (0.738, -1.6534)
dashed segment (0.738, -1.6534) (0.779, 3.2527)
point (0, 0)
point (0.1, 0.8292)
point (0.2, 0.9549)
point (0.3, 0.9553)
point (0.4, 0.9268)
point (0.5, 0.8858)
point (0.6, 0.8354)
point (0.7, 0.7766)
point (0.8, 0.71)
point (0.9, 0.6363)
point (1, 0.5563)
```

Ten backward steps give 0.556. That's almost right, and it was easy.

## The price

Each backward step costs more, because it solves an equation. Its order is only 1, but there are better ones of the same kind. For a normal problem, that's a waste. For a stiff problem, it's thousands of times faster than tiny steps.

> [!PITFALL]
> If a method explodes, a better order doesn't help much. Heun has the same limit as Euler, and RK4's limit is just a bit wider. Take a shorter step or a backward method.

> [!TIP]
> `onestep(-5)` ([try it](/math#onestep%28-5%29)) shows the factor of each method, and `backward(y' = -50(y - cos(x)), y(0) = 0, 1, 10)` ([try it](/math#backward%28y%27%20%3D%20-50%28y%20-%20cos%28x%29%29%2C%20y%280%29%20%3D%200%2C%201%2C%2010%29)) does the ten steps.

## Practice

1. $`y' = -4y`$. By what does Euler's step multiply $`y`$ for $`h = 0.25`$?
2. By what does it multiply $`y`$ for $`h = 0.75`$?
3. Below which step size do Euler's values fade for $`y' = -4y`$?
4. By what does a backward step multiply $`y`$ for $`h = 0.75`$?
5. $`y' = -4y`$ and $`y = 8`$. Where does a backward step with $`h = 0.25`$ lead?
6. $`y' = -10(y - 3)`$ and $`y = 13`$. Where does Euler's step with $`h = 0.1`$ lead?
7. Where does a backward step with $`h = 0.1`$ lead?
8. The coffee from [NM64](/tracks/numerical-methods/nm64-state-rule-step) has $`k = -0.1`$. Below which step do Euler's steps fade?
9. Is the coffee stiff?

:::solution Answers
1. $`0`$. $`1 - 0.25 \cdot 4 = 0`$
2. $`-2`$. $`1 - 0.75 \cdot 4 = -2`$, so it explodes.
3. $`0.5`$. $`\frac{2}{4} = 0.5`$
4. $`0.25`$. $`\frac{1}{1 + 3} = 0.25`$
5. To $`4`$. $`\frac{8}{1 + 1} = 4`$
6. To $`3`$. $`13 - 0.1 \cdot 10 \cdot 10 = 3`$
7. To $`8`$. $`2 y_{\text{new}} = 13 + 3`$
8. 20 minutes. $`\frac{2}{0.1} = 20`$
9. No. For good values, you need much shorter steps than 20 minutes anyway.
:::

## Self-check

> [!CHECK]
> - What has to be true for the factor of a step?
> - What does "stiff" mean?
> - Why is a backward step more work?
