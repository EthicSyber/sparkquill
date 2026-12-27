---
title: "PC42: Zero over zero"
group: "Unit 4: Limits and rates of change"
summary: 0/0 isn't an answer. It's a request to do some algebra first.
---
## What you'll learn

- why $`\frac{0}{0}`$ can come out as anything
- how to factor and cancel
- why canceling is allowed here

## It can be anything

Put 0 into each of these, and it says $`\frac{0}{0}`$ every time:

```math
\frac{5x}{x} \qquad \frac{x^2}{x} \qquad \frac{x}{x^2}
```

But the first one is 5 wherever it has a value, so its limit is 5. The second one is $`x`$, with the limit 0. The third one is $`\frac{1}{x}`$, and it has none. So $`\frac{0}{0}`$ says nothing about the limit. It only says: **both parts have a factor in common that hides the answer.**

## Factor and cancel

If a polynomial is 0 at 2, then $`x - 2`$ is one of its factors ([AL55](/tracks/algebra/al55-find-a-zero-first)). If the top **and** the bottom are 0 at 2, both have it:

```math
\begin{aligned}
\lim_{x \to 2} \frac{x^2 + x - 6}{x^2 - 4} &= \lim_{x \to 2} \frac{(x - 2)(x + 3)}{(x - 2)(x + 2)} \\
&= \lim_{x \to 2} \frac{x + 3}{x + 2} \\
&= \frac{5}{4}
\end{aligned}
```

> **Put it in. If it's 0/0, factor, cancel, and put it in again.**

## Is that allowed?

The two fractions aren't quite the same function: the first one has no value at 2, and the second one does. But they agree **everywhere else**, and a limit doesn't look at the place itself. So they have the same limit.

```graph
alt: The curve y = (x + 3)/(x + 2) with a hollow point at (2, 1.25).
title: One point is missing, and the limit fills it in
x: -1..6
y: 0..3
xstep: 1
ystep: 0.5
y = (x + 3)/(x + 2)
hollow point (2, 1.25)
```

## Cubes, and more than once

*What's $`\lim_{x \to 1} \frac{x^3 - 1}{x - 1}`$?* The difference of cubes helps ([AL53](/tracks/algebra/al53-special-forms)):

```math
\frac{x^3 - 1}{x - 1} = x^2 + x + 1
```

So the limit is 3. If you don't see the factors, divide the polynomials. It works out without a remainder, because both are 0 there.

Sometimes it says $`\frac{0}{0}`$ again after the first round. Then the factor is there twice, and you cancel once more:

```math
\lim_{x \to 1} \frac{x^2 - 2x + 1}{x^3 - 2x^2 + x} = \lim_{x \to 1} \frac{(x - 1)^2}{x(x - 1)^2} = \lim_{x \to 1} \frac{1}{x} = 1
```

> [!PITFALL]
> Keep writing $`\lim`$ until you've put the number in. $`\frac{x^2 - 4}{x - 2}`$ isn't equal to 4. Only its limit is.

> [!TIP]
> [`limit((x^2 + x - 6)/(x^2 - 4), x, 2)`](/math#limit%28%28x%5E2%20%2B%20x%20-%206%29%2F%28x%5E2%20-%204%29%2C%20x%2C%202%29) shows these steps for every fraction.

## Practice

1. $`\lim_{x \to 5} \dfrac{x^2 - 25}{x - 5}`$
2. $`\lim_{x \to 0} \dfrac{x^2 + 7x}{x}`$
3. $`\lim_{x \to 3} \dfrac{x^2 - 5x + 6}{x - 3}`$
4. $`\lim_{x \to -2} \dfrac{x + 2}{x^2 - 4}`$
5. $`\lim_{x \to 1} \dfrac{x^2 + 3x - 4}{x^2 - 1}`$
6. $`\lim_{x \to 2} \dfrac{x^3 - 8}{x - 2}`$
7. $`\lim_{x \to 0} \dfrac{(x + 3)^2 - 9}{x}`$
8. $`\lim_{x \to 4} \dfrac{x - 4}{x^2 + 1}`$
9. $`\lim_{x \to 3} \dfrac{x^2 + ax - 12}{x - 3}`$ exists. What's $`a`$?

:::solution Answers
1. $`10`$
2. $`7`$
3. $`1`$
4. $`-\dfrac{1}{4}`$
5. $`\dfrac{5}{2}`$
6. $`12`$
7. $`6`$
8. $`0`$. That's $`\frac{0}{17}`$, and you're done at once.
9. $`1`$, because the top has to be 0 at 3, too.
:::

## Self-check

> [!CHECK]
> - What does 0/0 tell you?
> - Why does the canceled fraction have the same limit?
> - What do you do if it says 0/0 a second time?

## Checkpoint

With roots there's nothing to factor. There's another trick: [PC43](/tracks/precalculus/pc43-roots-in-the-way).
