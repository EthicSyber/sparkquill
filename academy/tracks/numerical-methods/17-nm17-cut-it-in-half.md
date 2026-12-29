---
title: "NM17: Cut it in half"
group: "Unit 2: Solving equations step by step"
summary: Bisection never fails, and you know in advance how long it takes.
---
## What you'll learn

- how to catch a zero by cutting a bracket in half
- how to count the steps before you start
- why a slow method can still be the best one

## Which half?

$`f(x) = x^3 + x - 1`$ is $`-1`$ at 0 and 1 at 1. So there's a zero in between. Look at the middle: $`f(0.5) = -0.375`$ is negative. The change of sign must be on the right, from 0.5 to 1. Throw the left half away, and do it again.

| Step | Bracket | Middle | Value there | Keep |
|---|---|---|---|---|
| 1 | 0 to 1 | 0.5 | $`-0.375`$ | right |
| 2 | 0.5 to 1 | 0.75 | $`0.1719`$ | left |
| 3 | 0.5 to 0.75 | 0.625 | $`-0.1309`$ | right |
| 4 | 0.625 to 0.75 | 0.6875 | $`0.0125`$ | left |
| 5 | 0.625 to 0.6875 | 0.65625 | $`-0.0611`$ | right |

This is called **bisection**. You need nothing but the sign of the function, and the zero can't escape.

```graph
alt: The curve y = x cubed plus x minus 1 from 0 to 1. Below it are brackets, each one half as long as the one before: from 0 to 1, from 0.5 to 1, from 0.5 to 0.75, from 0.625 to 0.75. All of them hold the zero near 0.68.
title: The bracket gets shorter and shorter
x: -0.1..1.1
y: -2..1.2
xstep: 0.25
ystep: 1
y = x^3 + x - 1 for x in 0..1
segment (0, -1.2) (1, -1.2)
segment (0.5, -1.4) (1, -1.4)
segment (0.5, -1.6) (0.75, -1.6)
segment (0.625, -1.8) (0.75, -1.8)
dashed line (0.6823, 0) (0.6823, 1)
```

## Count before you start

After each step, the bracket is half as long. After $`n`$ steps, a bracket of length $`L`$ is only $`\frac{L}{2^n}`$ long. If you want to get below 0.001, you look for the first $`n`$ with

```math
\frac{1}{2^n} \le 0.001
```

$`2^{10} = 1024`$, so 10 steps are enough. It doesn't matter at all what the function looks like.

> **Ten steps make the bracket about 1000 times shorter. That's three more digits.**

If you take the middle of the last bracket as your answer, you're off by at most half of its length.

## As a program

In Python, the whole method is a few lines long:

```python
def bisect(f, a, b, room):
    while b - a > room:
        middle = (a + b) / 2
        if f(a) * f(middle) <= 0:
            b = middle
        else:
            a = middle
    return (a + b) / 2
```

If $`f(a)`$ and $`f(\text{middle})`$ have different signs, their product is negative, and the zero is in the left half.

There's one trap. Between two numbers of the computer, there may be no other one, as you saw in [NM6](/tracks/numerical-methods/nm06-gaps-between-numbers). If `room` is too small, the bracket stops shrinking, and the loop never ends. So good programs also count their steps.

> [!PITFALL]
> Compare with the sign, not with the size. The value at 0.5 can be tiny while the zero is still far away.

> [!TIP]
> `bisect(x^3 + x - 1, 0, 1, 10)` ([try it](/math#bisect%28x%5E3%20%2B%20x%20-%201%2C%200%2C%201%2C%2010%29)) shows the brackets, and `cuts(0, 1, 0.001)` ([try it](/math#cuts%280%2C%201%2C%200.001%29)) counts the steps.

## Practice

1. $`f(x) = x^2 - 3`$ on the bracket from 1 to 2. What's the first middle?
2. Which half do you keep?
3. What's the next middle?
4. A bracket is 8 long. How long is it after 5 cuts?
5. A bracket is 1 long. How many cuts do you need to get to 0.01 or below?
6. And from 4 down to 0.01?
7. A bracket goes from 2.4 to 2.6. You take the middle. By how much can you be off at most?
8. After 10 cuts, a bracket is 0.001 long. About how long is it after 20 cuts?
9. Bisection needs $`n`$ steps. How many more does it need for a bracket that's twice as long?

:::solution Answers
1. $`1.5`$. $`\frac{1 + 2}{2}`$
2. The right one. $`f(1.5) = -0.75`$ is negative, and $`f(2) = 1`$ is positive.
3. $`1.75`$. That's between 1.5 and 2.
4. $`0.25`$. $`\frac{8}{2^5} = \frac{8}{32}`$
5. $`7`$. $`2^6 = 64`$ is too small, and $`2^7 = 128`$ is enough.
6. $`9`$. $`\frac{4}{2^8} = 0.015625`$ is still too long, and $`\frac{4}{2^9} = 0.0078125`$ isn't.
7. $`0.1`$. That's half of the length.
8. $`0.000001`$. Ten more cuts make it about 1000 times shorter again.
9. $`1`$. The first cut brings you back to the shorter one.
:::

## Self-check

> [!CHECK]
> - How do you know which half to keep?
> - Why can you count the steps in advance?
> - What does bisection need from a function, and what doesn't it need?

## Checkpoint

Bisection is slow, but it always works. That's why it's part of nearly every good program. But it only looks at the sign and never at the size of a value. Can you do better if you use both? [NM18](/tracks/numerical-methods/nm18-aim-with-a-line).
