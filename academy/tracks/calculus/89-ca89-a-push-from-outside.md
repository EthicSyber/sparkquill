---
title: "CA89: A push from outside"
group: "Unit 6: Differential equations"
summary: Guess the shape of the answer, put it in, and compare.
---
## What you'll learn

- how to solve $`a y'' + b y' + c y = f(x)`$
- how to guess the right kind of function
- what to do when the guess fails

## One is enough

If something pushes from outside, the right side isn't 0 any more. You know from [CA84](/tracks/calculus/ca84-the-helpful-factor) how the solutions look:

> **All solutions = one solution + all solutions with 0 on the right side.**

You already have the second part. So all you need is **one** solution, no matter which. And for that, a good guess is enough.

*Solve $`y'' + 3y' + 2y = 4x`$.* The right side is a line. Try a line, $`y = Kx + L`$. Then $`y' = K`$ and $`y'' = 0`$:

```math
3K + 2(Kx + L) = 4x
```

Compare both sides. In front of $`x`$, you need $`2K = 4`$, so $`K = 2`$. Without $`x`$, you need $`3K + 2L = 0`$, so $`L = -3`$. One solution is $`2x - 3`$. With 0 on the right side, the zeros are $`-1`$ and $`-2`$. Together:

```math
y = 2x - 3 + A e^{-x} + B e^{-2x}
```

## What to guess

Guess the same kind of function, with open numbers:

| Right side | Try |
|---|---|
| $`6`$ | $`K`$ |
| $`4x`$ | $`Kx + L`$ |
| $`x^2 + 1`$ | $`Kx^2 + Lx + M`$ |
| $`5e^{3x}`$ | $`K e^{3x}`$ |
| $`\sin(2x)`$ | $`K \cos(2x) + L \sin(2x)`$ |

For a sum, guess a sum. And always take all the lower powers, and both the sine and the cosine, because derivatives bring them in.

*One solution of $`y'' + y' = 10 \cos(2x)`$?* With $`y = K \cos(2x) + L \sin(2x)`$, the left side is

```math
(-4K + 2L) \cos(2x) + (-4L - 2K) \sin(2x)
```

The sine has to disappear, so $`K = -2L`$. The cosine needs $`8L + 2L = 10`$, so $`L = 1`$ and $`K = -2`$: it's $`\sin(2x) - 2\cos(2x)`$.

## When the guess fails

*Solve $`y'' - y = 6e^x`$.* Try $`K e^x`$, and the left side is $`K e^x - K e^x = 0`$. It can never be $`6e^x`$. No wonder: $`e^x`$ solves the equation with 0 on the right side.

> **If your guess is already a solution with 0 on the right side, multiply it by $`x`$.**

So try $`y = K x e^x`$. Then $`y'' = K(x + 2)e^x`$, and what's left is $`2K e^x = 6e^x`$:

```math
y = 3x e^x + A e^x + B e^{-x}
```

```graph
alt: The solution of y'' + 3y' + 2y = 4x with a height h at the start that you can choose, and the slope 0. All the curves soon run along the dashed line y = 2x - 3.
title: In the end, the push decides
x: -0.5..6
y: -4..8
xstep: 1
ystep: 2
slider h = 3 (-3..6 step 0.5)
y = 2x - 3 + (2h + 4)*e^(-x) - (h + 1)*e^(-2x) for 0..6
dashed curve (t, 2t - 3) for t in -0.5..6
point (0, h)
show "start" = h
```

> [!PITFALL]
> Use the start only at the very end. $`A`$ and $`B`$ come from the **whole** solution, with the part from the push in it.

> [!TIP]
> [`y'' + 3y' + 2y = 4x`](/math#y%27%27%20%2B%203y%27%20%2B%202y%20%3D%204x) shows the guess and the numbers. For a right side such as $`\frac{1}{\cos x}`$, no guess works. The tool then lets $`A`$ and $`B`$ change with $`x`$.

## Practice

Find one solution, without $`A`$ and $`B`$.

1. $`y'' + 2y' + 4y = 12`$
2. $`y'' + y = 3x`$
3. $`y'' - 3y' + 2y = 6e^{4x}`$
4. $`y'' + 4y = 9 \sin x`$

Find all solutions, or the one that fits the facts.

5. $`y'' - 4y = 8`$
6. $`y'' + 3y' + 2y = 6e^x`$
7. $`y'' - y' = 5e^x`$
8. $`y'' + y = 2x`$ with $`y(0) = 1`$ and $`y'(0) = 2`$

:::solution Answers
1. $`y = 3`$
2. $`y = 3x`$
3. $`y = e^{4x}`$
4. $`y = 3 \sin x`$
5. $`y = -2 + A e^{2x} + B e^{-2x}`$
6. $`y = e^x + A e^{-x} + B e^{-2x}`$
7. $`y = 5x e^x + A e^x + B`$
8. $`y = 2x + \cos x`$
:::

## Self-check

> [!CHECK]
> - Why is one solution enough?
> - What do you guess for $`\cos(3x)`$, and why isn't the cosine alone enough?
> - When do you need an extra $`x`$?

## Checkpoint

That extra $`x`$ looks harmless. It breaks glasses and shakes bridges: [CA90](/tracks/calculus/ca90-in-step).
