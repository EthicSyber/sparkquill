---
title: "NM23: What goes in comes out"
group: "Unit 2: Solving equations step by step"
summary: Press the cosine key again and again. The number that stays is a solution.
---
## What you'll learn

- what a fixed point is
- how to solve an equation by going round and round
- how to draw it as a web

## One key is enough

Set your calculator to radians, type 1, and press the cosine key. You get 0.5403. Press it again: 0.8576. And again: 0.6543. Keep going:

| Press | Number |
|---|---|
| 0 | $`1`$ |
| 1 | $`0.5403`$ |
| 2 | $`0.8576`$ |
| 3 | $`0.6543`$ |
| 4 | $`0.7935`$ |
| 10 | $`0.7442`$ |
| 20 | $`0.7392`$ |
| 40 | $`0.7391`$ |

At some point, the display doesn't change anymore. It says 0.739085. The cosine of this number is the number itself, so you've solved

```math
x = \cos x
```

The equation that has no formula fell with a single key.

## Fixed points

> **A fixed point of $`g`$ is a number that $`g`$ doesn't change: $`g(x) = x`$.**

If the numbers $`x`$, $`g(x)`$, $`g(g(x))`$ and so on settle down, they settle at a fixed point. What else? If the number doesn't change anymore, then what comes out is what went in.

So this is the recipe, called **fixed-point iteration**:

1. Write the equation as $`x = g(x)`$, with $`x`$ alone on the left.
2. Take a guess, and put it in on the right.
3. Take what comes out, and put that in.

Newton's method is a fixed-point iteration, too. Its $`g(x)`$ is $`x - \frac{f(x)}{f'(x)}`$, and that changes nothing exactly if $`f(x) = 0`$.

## The web

You can watch it. Draw $`y = g(x)`$ and the line $`y = x`$. Where they cross is the fixed point.

```graph
alt: The curve y = cosine of x and the line y = x. A path starts at 1 on the axis, goes to the curve, to the line, to the curve and so on, and turns inward like a web toward the point where the curve and the line cross, near 0.739.
title: A web around the solution
x: 0..1.3
y: 0..1.2
xstep: 0.5
ystep: 0.5
y = cos(x) for x in 0..1.3
y = x for x in 0..1.2
segment (1, 0) (1, 0.5403)
segment (1, 0.5403) (0.5403, 0.5403)
segment (0.5403, 0.5403) (0.5403, 0.8576)
segment (0.5403, 0.8576) (0.8576, 0.8576)
segment (0.8576, 0.8576) (0.8576, 0.6543)
segment (0.8576, 0.6543) (0.6543, 0.6543)
segment (0.6543, 0.6543) (0.6543, 0.7935)
segment (0.6543, 0.7935) (0.7935, 0.7935)
```

From your guess, go up to the curve: that's $`g(x)`$. Then go sideways to the line. There, the height has become the new $`x`$. Up or down to the curve, sideways to the line, and so on. For the cosine, the way winds around the point like a web. For other functions, it climbs down like a staircase.

## The golden ratio

Take $`x = 1 + \frac{1}{x}`$ and start at 1. You get

```math
1 \to 2 \to 1.5 \to 1.6667 \to 1.6 \to 1.625
```

These are fractions of neighboring Fibonacci numbers: $`\frac{2}{1}`$, $`\frac{3}{2}`$, $`\frac{5}{3}`$, $`\frac{8}{5}`$, $`\frac{13}{8}`$. They settle at the golden ratio, 1.6180. If you multiply the equation by $`x`$, you can see why: $`x^2 = x + 1`$.

> [!PITFALL]
> For the cosine, use **radians**. In degrees, the calculator settles at 0.99985. That's a fixed point as well, but of another function.

> [!TIP]
> `fixedpoint(x = cos(x), 1)` ([try it](/math#fixedpoint%28x%20%3D%20cos%28x%29%2C%201%29)) presses the key for you, up to 60 times.

## Practice

1. $`g(x) = \frac{x}{2} + 3`$. Start at 0. What comes out after one step?
2. And after two steps?
3. What's the fixed point of $`g`$?
4. $`g(x) = \sqrt{x + 6}`$. What's the positive fixed point?
5. $`g(x) = x^2`$ has two fixed points. What's their sum?
6. Does $`g(x) = x + 1`$ have a fixed point?
7. $`g(x) = \frac{1}{2} (x + \frac{9}{x})`$. What's the positive fixed point?
8. $`x = 1 + \frac{1}{x}`$, and you're at $`\frac{8}{5}`$. What comes next? Give a fraction.
9. You press the root key again and again, starting at 100. Where do the numbers settle?

:::solution Answers
1. $`3`$. $`0 + 3`$
2. $`4.5`$. $`1.5 + 3`$
3. $`6`$. $`\frac{6}{2} + 3 = 6`$
4. $`3`$. $`\sqrt{3 + 6} = 3`$
5. $`1`$. They're 0 and 1.
6. No. Every number is changed by 1.
7. $`3`$. That's Newton's method for $`\sqrt{9}`$.
8. $`\frac{13}{8}`$. $`1 + \frac{5}{8}`$
9. $`1`$. 10, 3.16, 1.78, 1.33 and so on. $`\sqrt{1} = 1`$
:::

## Self-check

> [!CHECK]
> - What's a fixed point?
> - Why is the number that settles a solution?
> - How do you draw the steps as a web?

## Checkpoint

It worked for the cosine and for the golden ratio. But type 2, and press the square key again and again. That runs away. Why does one settle, and the other one doesn't? [NM24](/tracks/numerical-methods/nm24-will-it-settle).
