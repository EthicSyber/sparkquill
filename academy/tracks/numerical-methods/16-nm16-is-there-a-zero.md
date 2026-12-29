---
title: "NM16: Is there a zero at all?"
group: "Unit 2: Solving equations step by step"
summary: Before you look for a solution, find out where it lives.
---
## What you'll learn

- how to turn every equation into a search for a zero
- how a small table shows where the zeros are
- what a table can miss

## Everything on one side

There's no formula that solves $`x = \cos x`$, and none for $`x^5 - x = 1`$ either. In this unit, that doesn't matter anymore. You'll guess, look how far you're off, and guess better.

The first step is always the same. Bring everything to one side:

```math
x^3 + 1 = 4x \quad \text{becomes} \quad x^3 - 4x + 1 = 0
```

Now you don't compare two sides anymore. You look for a **zero** of one function: a place where $`f(x) = x^3 - 4x + 1`$ is 0.

## A table of signs

You don't know where the zeros are. So put in a few numbers, and look only at the sign:

| $`x`$ | $`-3`$ | $`-2`$ | $`-1`$ | $`0`$ | $`1`$ | $`2`$ | $`3`$ |
|---|---|---|---|---|---|---|---|
| $`f(x)`$ | $`-14`$ | $`1`$ | $`4`$ | $`1`$ | $`-2`$ | $`1`$ | $`16`$ |
| Sign | − | + | + | + | − | + | + |

From $`-3`$ to $`-2`$, the function goes from below the axis to above it. It can't jump, so it has to be 0 somewhere in between. You know this from [PC45](/tracks/precalculus/pc45-there-must-be-a-zero):

> **If a function without jumps has different signs at two places, there's a zero between them.**

The sign changes three times, so you've found three zeros: one between $`-3`$ and $`-2`$, one between 0 and 1, and one between 1 and 2. A polynomial with $`x^3`$ can't have more than three. So that's all of them.

```graph
alt: The curve y = x cubed minus 4x plus 1 from -2.6 to 2.6. It crosses the axis three times: between -3 and -2, between 0 and 1, and between 1 and 2.
title: Two neighbors with different signs
x: -3..3
y: -5..6
xstep: 1
ystep: 1
y = x^3 - 4x + 1 for x in -2.6..2.6
point (-2, 1)
point (-1, 4)
point (0, 1)
point (1, -2)
point (2, 1)
```

Such a pair of places with a zero in between is called a **bracket**. In the next lessons, you'll make brackets smaller.

## What a table can miss

If the sign doesn't change, there can still be zeros:

- **Two zeros close together.** Between them, the sign changes and changes back. $`x^2 - x + 0.24`$ is positive at 0 and at 1, but its zeros are 0.4 and 0.6.
- **A zero that only touches.** $`(x - 2)^2`$ is 0 at 2, and positive everywhere else.

And if the sign does change, it doesn't have to be a zero. $`\frac{1}{x - 1}`$ is $`-1`$ at 0 and $`1`$ at 2. But at 1, there's a pole, and the function jumps.

So a drawing helps, and a finer table helps, too.

> [!PITFALL]
> No change of sign doesn't mean "no zero". It means "I don't know yet".

> [!TIP]
> `signchanges(x^3 - 4x + 1, -3, 3, 6)` ([try it](/math#signchanges%28x%5E3%20-%204x%20%2B%201%2C%20-3%2C%203%2C%206%29)) makes the table and tells you the brackets. The last number says into how many parts the way is cut.

## Practice

1. Write $`x^2 = 7`$ as $`f(x) = 0`$. What's $`f(3)`$?
2. $`x^2 = 7`$ has a zero between two neighboring whole numbers. What's the smaller one?
3. $`f(x) = x^3 - 20`$. Between which two whole numbers is the zero? Give the smaller one.
4. $`f(x) = x^3 - 3x + 1`$. What's $`f(1)`$?
5. In a table of this function from $`-2`$ to 2 with whole numbers, how often does the sign change?
6. $`f(0) = 2`$ and $`f(1) = 3`$. Can you be sure that there's no zero between 0 and 1?
7. $`f(x) = \frac{1}{x}`$ has different signs at $`-1`$ and 1. Is there a zero between them?
8. $`x = 5 - e^x`$. Everything on the left: $`f(x) = x + e^x - 5`$. Between which two whole numbers is the zero? Give the smaller one.
9. How often can a polynomial with $`x^5`$ change its sign at most?

:::solution Answers
1. $`2`$. $`f(x) = x^2 - 7`$, and $`3^2 - 7 = 2`$
2. $`2`$. $`2^2 - 7 = -3`$ and $`3^2 - 7 = 2`$
3. $`2`$. $`2^3 - 20 = -12`$ and $`3^3 - 20 = 7`$
4. $`-1`$. $`1 - 3 + 1`$
5. $`3`$. The values are $`-1`$, 3, 1, $`-1`$ and 3.
6. No. The curve could dive below the axis and come back.
7. No. It jumps at 0.
8. $`1`$. $`f(1) \approx -1.28`$ and $`f(2) \approx 4.39`$
9. $`5`$. It has at most five zeros.
:::

## Self-check

> [!CHECK]
> - Why does a change of the sign promise a zero?
> - When does it not?
> - What do you do if the sign never changes?

## Checkpoint

You can find out where a zero lives. Next, you'll catch it, with the safest method there is. [NM17](/tracks/numerical-methods/nm17-cut-it-in-half).
