---
title: "RA64: Point by point"
group: "Unit 5: Sequences of functions"
summary: A sequence can be made of functions, too. The simplest kind of limit looks at one place at a time, and it hides a trap.
---
## What you'll learn

- what the limit of a sequence of functions is, place by place
- why the number $`N`$ can depend on the place
- how smooth curves can have a limit with a jump

## A new kind of sequence

Up to now, the members of a sequence were numbers. Now each one is a whole function:

```math
f_1(x) = x, \quad f_2(x) = x^2, \quad f_3(x) = x^3, \quad \dots, \quad f_n(x) = x^n
```

You've met such sequences all the time. The partial sums of a power series are functions. So are the Taylor polynomials, and the steps of many recipes. You'd like to say that they go to a function, and that this function has all the good sides of its approximations. The second part isn't true in general, and this unit is about when it is.

> [!NOTE]
> Functions $`f_n`$ on a set $`D`$ converge **point by point** (or pointwise) to $`f`$ if for every single $`x`$ in $`D`$, the numbers $`f_n(x)`$ go to $`f(x)`$.

So put in a place first. What's left is a sequence of numbers, and you know everything about those from unit 1.

## The powers

Look at $`f_n(x) = x^n`$ on $`[0, 1]`$.

- For $`x = \frac{1}{2}`$, you get $`\frac{1}{2}, \frac{1}{4}, \frac{1}{8}, \dots`$, and that goes to 0.
- The same happens for each $`x`$ from 0 up to 1, but without 1 itself.
- For $`x = 1`$, you get $`1, 1, 1, \dots`$, and the limit is 1.

```graph
alt: The curves x, x^2, x^4, x^10 and x^40 on the interval from 0 to 1. The higher the power, the longer the curve stays close to 0, and the steeper it climbs to 1 at the end.
title: The powers of x get flatter and flatter, except at 1
x: 0..1.1
y: 0..1.1
xstep: 0.5
ystep: 0.5
y = x for 0..1
y = x^2 for 0..1
y = x^4 for 0..1
y = x^10 for 0..1
y = x^40 for 0..1
point (1, 1)
```

So the limit function is

```math
f(x) = \begin{cases} 0 & \text{for } 0 \le x < 1 \\ 1 & \text{for } x = 1 \end{cases}
```

Every single $`x^n`$ is as smooth as a function can be. The limit has a **jump**. Something got lost on the way.

## Some places are slow

Let $`\varepsilon = \frac{1}{100}`$. From which $`n`$ on is $`x^n`$ below it?

| $`x`$ | from $`n =`$ |
|---|---|
| 0.5 | 7 |
| 0.9 | 44 |
| 0.99 | 459 |
| 0.999 | 4603 |

Each place gets its own $`N`$, and that's allowed: "for every $`x`$ and every $`\varepsilon`$, there's an $`N`$". The place comes first, so $`N`$ may depend on it. But the closer you come to 1, the longer you wait, and there's no end to that. No $`N`$ is good enough for all places at once.

You know this pattern from [RA44](/tracks/real-analysis/ra44-one-delta-for-all). There, it was one $`\delta`$ for all places. The next lesson does the same for $`N`$.

## More examples

- $`\frac{x}{n}`$ goes to 0 at every place on the whole line.
- $`\frac{nx}{1 + nx}`$ on $`[0, 1]`$: at 0, it's always 0. For $`x > 0`$, divide above and below by $`n`$, and you get $`\frac{x}{\frac{1}{n} + x} \to 1`$. So the limit jumps at 0.
- $`(1 + \frac{x}{n})^n`$ goes to $`e^x`$. For $`x = 1`$, that's [RA13](/tracks/real-analysis/ra13-a-number-called-e).
- $`\sin(nx)`$ has no limit at most places, for example at $`x = \frac{\pi}{2}`$: $`1, 0, -1, 0, 1, \dots`$

> [!PITFALL]
> First put in $`x`$, then let $`n`$ go to infinity. If you let $`x`$ move together with $`n`$, you find other numbers. For $`x = 1 - \frac{1}{n}`$, $`x^n`$ goes to $`\frac{1}{e}`$ and not to 0.

> [!TIP]
> `pointlimit(x^n, [0, 1/2, 1])` ([try it](/math#pointlimit%28x%5En%2C%20%5B0%2C%201%2F2%2C%201%5D%29)) finds the limit at each place of a list, with the first few values.

## Practice

What does the sequence go to at this place?

1. $`x^n`$ at $`x = \frac{9}{10}`$
2. $`\frac{x}{n}`$ at $`x = 1000`$
3. $`\frac{nx}{1 + nx}`$ at $`x = \frac{1}{100}`$
4. $`x + \frac{1}{n}`$ at $`x = 5`$
5. $`\sqrt{x^2 + \frac{1}{n}}`$ at $`x = -3`$
6. $`n^2 x (1 - x)^n`$ at $`x = 1`$

And now:

7. From which $`n`$ on is $`(\frac{1}{2})^n < \frac{1}{1000}`$?
8. For which $`x`$ does $`x^n`$ converge? Is $`x = -1`$ one of them?
9. $`f_n(x) = \frac{1}{1 + nx^2}`$. What's the limit at 0, and what is it everywhere else? Give the one at 0.

:::solution Answers
1. $`0`$. $`\frac{9}{10}`$ is below 1.
2. $`0`$. It takes a while, but it gets there.
3. $`1`$. Even at a small place.
4. $`5`$.
5. $`3`$. The root of 9.
6. $`0`$. $`1 - x`$ is 0 there, for every $`n`$.
7. $`10`$. $`2^{10} = 1024`$
8. No. It converges for $`-1 < x \le 1`$. At $`-1`$, the values jump between $`-1`$ and 1.
9. $`1`$. Everywhere else, it's 0. So the limit has a gap at 0.
:::
