---
title: "RA12: Where a recipe leads"
group: "Unit 1: Numbers and limits"
summary: Each term is made from the one before. If there's a limit, one equation finds it.
---
## What you'll learn

- how to find the limit of a recursive sequence
- why you have to prove that it exists first
- why the Babylonian way to take roots works

## A recipe

A **recursive** sequence has a start and a recipe: $`x_1 = 1`$ and $`x_{n + 1} = \sqrt{x_n + 6}`$. Calculate:

```math
1, \quad 2.6458, \quad 2.9404, \quad 2.9900, \quad 2.9983, \dots
```

It seems to go to 3. How could you find that without a calculator? Suppose that there's a limit $`L`$. Then $`x_{n + 1} \to L`$, too, because it's the same sequence, one step later. Square the recipe, and take limits on both sides:

```math
x_{n + 1}^2 = x_n + 6 \quad \text{becomes} \quad L^2 = L + 6
```

So $`L = 3`$ or $`L = -2`$. All terms are positive, so it's 3.

## First of all: is there a limit?

That was only half of the work. Look at $`x_1 = 1`$ and $`x_{n + 1} = 2x_n + 1`$. If there's a limit, then $`L = 2L + 1`$, so $`L = -1`$. But the terms are 1, 3, 7, 15 and so on. The equation doesn't know that there's no limit.

> [!NOTE]
> The equation for $`L`$ only says what the limit is **if** there's one. First show that the sequence is monotone and bounded.

For $`x_{n + 1} = \sqrt{x_n + 6}`$, use dominoes, as in [DM13](/tracks/discrete-math/dm13-dominoes):

> **Why?** **Bounded:** $`x_1 = 1 < 3`$. If $`x_n < 3`$, then $`x_{n + 1} = \sqrt{x_n + 6} < \sqrt{9} = 3`$. **Rising:** $`x_2 = \sqrt{7} > x_1`$. If $`x_{n + 1} > x_n`$, then $`\sqrt{x_{n + 1} + 6} > \sqrt{x_n + 6}`$, so $`x_{n + 2} > x_{n + 1}`$. A rising sequence with a ceiling converges, and then the equation says that it's 3. ∎

## Roots from Babylon

Almost 4000 years ago, people in Babylon knew $`\sqrt{2}`$ to six digits. One way to get there: if $`x`$ is too large, then $`\frac{2}{x}`$ is too small, so take the middle.

```math
x_{n + 1} = \frac{1}{2}\left(x_n + \frac{2}{x_n}\right)
```

From $`x_1 = 1`$, you get $`\frac{3}{2}`$, $`\frac{17}{12}`$ and $`\frac{577}{408} \approx 1.4142157`$.

> **Why does it converge?** Calculate how far the square is above 2:
>
> ```math
> x_{n + 1}^2 - 2 = \frac{1}{4}\left(x_n + \frac{2}{x_n}\right)^2 - 2 = \frac{1}{4}\left(x_n - \frac{2}{x_n}\right)^2 \ge 0
> ```
>
> So from the second term on, $`x_n \ge \sqrt{2}`$. Then $`\frac{2}{x_n} \le x_n`$, so the middle isn't above $`x_n`$. The sequence falls, and it's bounded below. The limit has $`L = \frac{1}{2}(L + \frac{2}{L})`$, so $`L^2 = 2`$. ∎

It's Newton's method from [CA26](/tracks/calculus/ca26-newtons-shortcut) for $`x^2 - 2`$. Here you have a proof that it always works.

> [!PITFALL]
> If the equation has several solutions, the start and the signs decide which one is the limit. Don't just take the first one.

> [!TIP]
> `babylon(2, 1, 4)` ([try it](/math#babylon%282%2C%201%2C%204%29)) does the steps with exact fractions, and `fixedpoint(x = sqrt(x + 6), 1, 8)` ([try it](/math#fixedpoint%28x%20%3D%20sqrt%28x%20%2B%206%29%2C%201%2C%208%29)) works for any recipe.

## Practice

Suppose that the sequence converges. What's the limit?

1. $`x_1 = 0`$, $`x_{n + 1} = \frac{x_n}{2} + 5`$
2. $`x_1 = 1`$, $`x_{n + 1} = \sqrt{x_n + 12}`$
3. $`x_1 = 1`$, $`x_{n + 1} = \frac{1}{2}\left(x_n + \frac{49}{x_n}\right)`$
4. $`x_1 = 1`$, $`x_{n + 1} = \sqrt{2x_n}`$

Does it converge?

5. $`x_1 = 1`$, $`x_{n + 1} = 3x_n - 1`$
6. $`x_1 = 4`$, $`x_{n + 1} = \frac{x_n}{2}`$
7. $`x_1 = 1`$, $`x_{n + 1} = -x_n`$

And now:

8. One step of the Babylonian way for $`\sqrt{10}`$ from $`x = 3`$. What do you get?
9. $`x_1 = 1`$ and $`x_{n + 1} = 1 + \frac{1}{x_n}`$ converges. What's the limit?

:::solution Answers
1. $`10`$. $`L = \frac{L}{2} + 5`$.
2. $`4`$. $`L^2 - L - 12 = (L - 4)(L + 3)`$, and the terms are positive.
3. $`7`$. $`L^2 = 49`$, and the terms are positive.
4. $`2`$. $`L^2 = 2L`$, and the terms rise from 1, so it isn't 0.
5. No. 1, 2, 5, 14 and so on isn't bounded.
6. Yes. It goes to 0.
7. No. 1, $`-1`$, 1, $`-1`$ and so on.
8. $`\frac{19}{6}`$. $`\frac{1}{2}(3 + \frac{10}{3})`$. Its square is about 10.03.
9. $`\frac{1 + \sqrt{5}}{2}`$. $`L^2 = L + 1`$, and the terms are positive.
:::

## Self-check

> [!CHECK]
> - Why does the equation for $`L`$ need a limit that exists?
> - How do dominoes help here?
> - Why is each Babylonian step a middle?
