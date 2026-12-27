---
title: "CA17: Hills and valleys"
group: "Unit 2: What derivatives are good for"
summary: Where the derivative changes its sign, the curve turns around.
---
## What you'll learn

- how to find every hill and every valley
- how to tell them apart
- what corners have to do with it

## What happens at the top

Walk over a hill. You go up, you're level for a moment, and then you go down. The slope changes from $`+`$ to $`-`$. In a valley it's the other way around.

A hill is called a **local maximum**, and a valley a **local minimum**. "Local" means: compared with the places right next to it. There may be higher hills somewhere else.

## The first derivative test

Find the places where $`f'`$ is 0 or has no value. They're called **critical**. Then look at the sign on both sides:

| Before | After | What's there |
|---|---|---|
| $`+`$ | $`-`$ | a hill |
| $`-`$ | $`+`$ | a valley |
| $`+`$ | $`+`$ | neither, the curve climbs on |
| $`-`$ | $`-`$ | neither, the curve falls on |

*Where are the hills and valleys of $`f(x) = x^3 - 6x^2 + 9x + 1`$?*

```math
f'(x) = 3x^2 - 12x + 9 = 3(x - 1)(x - 3)
```

The slope is above 0 up to 1, below 0 from 1 to 3, and above 0 again. So there's a hill at $`x = 1`$ and a valley at $`x = 3`$. How high are they? Put the places into $`f`$: $`f(1) = 5`$ and $`f(3) = 1`$. The hill is at $`(1, 5)`$, and the valley at $`(3, 1)`$.

## A terrace

Now $`f(x) = \frac{x^4}{4} - x^3 + 2`$:

```math
f'(x) = x^3 - 3x^2 = x^2(x - 3)
```

The slope is 0 at 0 and at 3. But $`x^2`$ never goes below 0, so the sign changes only at 3. At 0 there's just a **terrace**: the curve falls, rests, and falls on.

```graph
alt: The curve y = x to the fourth over 4 minus x cubed plus 2. It falls, is level for a moment at (0, 2), falls on to the valley at (3, -4.75), and climbs from there. Level dashed tangents touch it at 0 and at 3.
title: A terrace and a valley
x: -3..6
y: -6..6
xstep: 1
ystep: 1
y = x^4/4 - x^3 + 2
dashed segment (-1.2, 2) (1.2, 2)
dashed segment (1.8, -4.75) (4.2, -4.75)
point (0, 2)
point (3, -4.75)
```

## Corners count, too

$`f(x) = |x|`$ has a valley at 0, but its derivative is never 0. The slope jumps from $`-1`$ to $`1`$, and at 0 it has no value. That's why the critical places include those **without** a derivative. The curve itself needs a value there: $`\frac{1}{x}`$ has none at 0, so 0 isn't critical for it.

> [!PITFALL]
> Read the question well. *Where* is the hill? That's an $`x`$. *How high* is it? That's $`f(x)`$. Never put the place into $`f'`$ to find the height, or you'll always get 0.

> [!TIP]
> [`extremes(x^3 - 6x^2 + 9x + 1)`](/math#extremes%28x%5E3%20-%206x%5E2%20%2B%209x%20%2B%201%29) lists the hills and valleys with their places and values.

## Practice

1. Where is the valley of $`f(x) = x^2 - 8x + 3`$?
2. Where is the hill of $`f(x) = x^3 - 3x^2`$?
3. What's the value of $`f(x) = x^3 - 3x^2`$ in its valley?
4. The derivative is $`f'(x) = (x - 2)^2 (x + 1)`$. Where is there a valley?
5. What's at $`x = 2`$ in problem 4?
6. Where is the valley of $`f(x) = x + \dfrac{9}{x}`$ for $`x > 0`$?
7. What's the value there?
8. How high is the hill of $`f(x) = x e^{-x}`$?
9. Where is the valley of $`f(x) = |x - 5|`$?

:::solution Answers
1. $`4`$
2. $`0`$
3. $`-4`$, at $`x = 2`$.
4. $`-1`$
5. A terrace. The slope is above 0 on both sides.
6. $`3`$
7. $`6`$
8. $`\dfrac{1}{e}`$, at $`x = 1`$.
9. $`5`$, where the curve has a corner.
:::

## Self-check

> [!CHECK]
> - What does "local" mean?
> - How do you tell a hill from a valley?
> - Which places are critical?

## Checkpoint

There's a second test, and often it's faster: [CA18](/tracks/calculus/ca18-which-way-it-bends).
